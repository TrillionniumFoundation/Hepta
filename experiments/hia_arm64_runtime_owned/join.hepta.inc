hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":32}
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
  v31:u64 = const() {"value":1048576}
  v32:bool = compare.lt(v30,v31)
  jump b4(v19,v20,v21,v22,v32)
block b4(v24:readbuf,v25:mutbuf,v26:mutbuf,v27:u64,v28:bool)
  branch v28 b6(v24,v25,v26,v27,v28) b5(v24,v25,v26,v27)
block b5(v33:readbuf,v34:mutbuf,v35:mutbuf,v36:u64)
  v43:u64 = const() {"value":1}
  v44:u64 = int.sub.wrap(v36,v43)
  v45:usize = int.cast(v44) {"mode":"wrap"}
  v46:u8 = buffer.load(v33,v45)
  v47:u64 = int.cast(v46) {"mode":"wrap"}
  v48:u64 = const() {"value":10}
  v49:bool = compare.ne(v47,v48)
  jump b6(v33,v34,v35,v36,v49)
block b6(v38:readbuf,v39:mutbuf,v40:mutbuf,v41:u64,v42:bool)
  branch v42 b7(v38,v39,v40) b8(v38,v39,v40,v41)
block b7(v50:readbuf,v51:mutbuf,v52:mutbuf)
  v58:u64 = const() {"value":4294967295}
  v59:u32 = int.cast(v58) {"mode":"wrap"}
  ret(v59)
block b8(v54:readbuf,v55:mutbuf,v56:mutbuf,v57:u64)
  v60:u64 = const() {"value":0}
  jump b9(v54,v55,v56,v57,v60,v60,v60,v60,v60,v60,v60)
block b9(v61:readbuf,v62:mutbuf,v63:mutbuf,v64:u64,v65:u64,v66:u64,v67:u64,v68:u64,v69:u64,v70:u64,v71:u64)
  v72:bool = compare.lt(v65,v64)
  branch v72 b10(v61,v62,v63,v64,v65,v66,v67,v68,v69,v70,v71) b11(v61,v62,v63,v66,v67,v68,v69,v70,v71)
block b10(v73:readbuf,v74:mutbuf,v75:mutbuf,v76:u64,v77:u64,v78:u64,v79:u64,v80:u64,v81:u64,v82:u64,v83:u64)
  v95:u64 = const() {"value":0}
  v96:bool = compare.eq(v77,v95)
  branch v96 b13(v73,v74,v75,v76,v77,v78,v79,v80,v81,v82,v83,v95,v95,v96) b12(v73,v74,v75,v76,v77,v78,v79,v80,v81,v82,v83,v95,v95)
block b11(v84:readbuf,v85:mutbuf,v86:mutbuf,v89:u64,v90:u64,v91:u64,v92:u64,v93:u64,v94:u64)
  v1125:u64 = const() {"value":2}
  v1126:bool = compare.lt(v94,v1125)
  v1127:u64 = const() {"value":0}
  v1128:bool = compare.eq(v91,v1127)
  v1129:bool = bool.or(v1126,v1128)
  v1130:bool = compare.gt(v92,v91)
  v1131:bool = bool.or(v1129,v1130)
  v1132:u64 = int.add.wrap(v90,v91)
  v1133:bool = compare.gt(v93,v1132)
  v1134:bool = bool.or(v1131,v1133)
  v1135:u64 = const() {"value":4294967295}
  v1136:u32 = int.cast(v1135) {"mode":"wrap"}
  v1137:u32 = int.cast(v89) {"mode":"wrap"}
  v1138:u32 = select(v1134,v1136,v1137)
  ret(v1138)
block b12(v97:readbuf,v98:mutbuf,v99:mutbuf,v100:u64,v101:u64,v102:u64,v103:u64,v104:u64,v105:u64,v106:u64,v107:u64,v108:u64,v109:u64)
  v125:u64 = const() {"value":1}
  v126:u64 = int.sub.wrap(v101,v125)
  v127:usize = int.cast(v126) {"mode":"wrap"}
  v128:u8 = buffer.load(v97,v127)
  v129:u64 = int.cast(v128) {"mode":"wrap"}
  v130:u64 = const() {"value":10}
  v131:bool = compare.eq(v129,v130)
  jump b13(v97,v98,v99,v100,v101,v102,v103,v104,v105,v106,v107,v108,v109,v131)
block b13(v111:readbuf,v112:mutbuf,v113:mutbuf,v114:u64,v115:u64,v116:u64,v117:u64,v118:u64,v119:u64,v120:u64,v121:u64,v122:u64,v123:u64,v124:bool)
  branch v124 b14(v111,v112,v113,v114,v115,v116,v117,v118,v119,v120,v121,v122,v123) b40(v111,v112,v113,v114,v115,v116,v117,v118,v119,v120,v121,v122,v123)
block b14(v132:readbuf,v133:mutbuf,v134:mutbuf,v135:u64,v136:u64,v137:u64,v138:u64,v139:u64,v140:u64,v141:u64,v142:u64,v143:u64,v144:u64)
  v158:u64 = const() {"value":8}
  v159:u64 = int.add.wrap(v136,v158)
  v160:bool = compare.le(v159,v135)
  branch v160 b16(v132,v133,v134,v135,v136,v137,v138,v139,v140,v141,v142,v143,v144) b17(v132,v133,v134,v135,v136,v137,v138,v139,v140,v141,v142,v143,v144,v160)
block b16(v161:readbuf,v162:mutbuf,v163:mutbuf,v164:u64,v165:u64,v166:u64,v167:u64,v168:u64,v169:u64,v170:u64,v171:u64,v172:u64,v173:u64)
  v189:usize = int.cast(v165) {"mode":"wrap"}
  v190:u64 = buffer.load.u64.le(v161,v189)
  v191:u64 = const() {"value":3345456959416527208}
  v192:bool = compare.eq(v190,v191)
  jump b17(v161,v162,v163,v164,v165,v166,v167,v168,v169,v170,v171,v172,v173,v192)
block b17(v175:readbuf,v176:mutbuf,v177:mutbuf,v178:u64,v179:u64,v180:u64,v181:u64,v182:u64,v183:u64,v184:u64,v185:u64,v186:u64,v187:u64,v188:bool)
  branch v188 b18(v175,v176,v177,v178,v179,v180,v181,v182,v183,v184,v185,v186,v187) b19(v175,v176,v177,v178,v179,v180,v181,v182,v183,v184,v185,v186,v187)
block b18(v193:readbuf,v194:mutbuf,v195:mutbuf,v196:u64,v197:u64,v198:u64,v199:u64,v200:u64,v201:u64,v202:u64,v203:u64,v204:u64,v205:u64)
  v219:u64 = call(v193,v197) {"function":"f1"}
  v220:u64 = call(v193,v197,v219) {"function":"f5"}
  v221:u64 = const() {"value":0}
  v222:bool = compare.eq(v220,v221)
  branch v222 b20(v193,v194,v195) b21(v193,v194,v195,v196,v197,v198,v199,v200,v201,v202,v203,v204,v205,v219)
block b19(v206:readbuf,v207:mutbuf,v208:mutbuf,v209:u64,v210:u64,v211:u64,v212:u64,v213:u64,v214:u64,v215:u64,v216:u64,v217:u64,v218:u64)
  v410:u64 = const() {"value":8}
  v411:u64 = int.add.wrap(v210,v410)
  v412:bool = compare.le(v411,v209)
  branch v412 b32(v206,v207,v208,v209,v210,v211,v212,v213,v214,v215,v216,v217,v218) b33(v206,v207,v208,v209,v210,v211,v212,v213,v214,v215,v216,v217,v218,v412)
block b20(v223:readbuf,v224:mutbuf,v225:mutbuf)
  v251:u64 = const() {"value":4294967295}
  v252:u32 = int.cast(v251) {"mode":"wrap"}
  ret(v252)
block b21(v237:readbuf,v238:mutbuf,v239:mutbuf,v240:u64,v241:u64,v242:u64,v243:u64,v244:u64,v245:u64,v246:u64,v247:u64,v248:u64,v249:u64,v250:u64)
  v253:u64 = const() {"value":0}
  v254:bool = compare.ne(v247,v253)
  branch v254 b22(v237,v238,v239,v240,v242,v243,v244,v245,v246,v247,v248,v250) b31(v237,v238,v239,v240,v241,v242,v243,v244,v245,v246,v247,v248,v249)
block b22(v255:readbuf,v256:mutbuf,v257:mutbuf,v258:u64,v260:u64,v261:u64,v262:u64,v263:u64,v264:u64,v265:u64,v266:u64,v268:u64)
  v283:u64 = const() {"value":0}
  v284:bool = compare.eq(v262,v283)
  branch v284 b24(v255,v256,v257) b25(v255,v256,v257,v258,v260,v261,v262,v263,v264,v265,v266,v268)
block b24(v285:readbuf,v286:mutbuf,v287:mutbuf)
  v313:u64 = const() {"value":4294967295}
  v314:u32 = int.cast(v313) {"mode":"wrap"}
  ret(v314)
block b25(v299:readbuf,v300:mutbuf,v301:mutbuf,v302:u64,v304:u64,v305:u64,v306:u64,v307:u64,v308:u64,v309:u64,v310:u64,v312:u64)
  v315:u64 = const() {"value":1}
  v316:bool = compare.eq(v309,v315)
  branch v316 b30(v299,v300,v301,v302,v304,v305,v306,v307,v309,v310,v312) b27(v299,v300,v301,v302,v304,v305,v306,v307,v308,v309,v310,v312)
block b27(v331:readbuf,v332:mutbuf,v333:mutbuf,v334:u64,v336:u64,v337:u64,v338:u64,v339:u64,v340:u64,v341:u64,v342:u64,v344:u64)
  v345:bool = compare.gt(v339,v338)
  branch v345 b28(v331,v332,v333) b30(v331,v332,v333,v334,v336,v337,v338,v340,v341,v342,v344)
block b28(v346:readbuf,v347:mutbuf,v348:mutbuf)
  v374:u64 = const() {"value":4294967295}
  v375:u32 = int.cast(v374) {"mode":"wrap"}
  ret(v375)
block b30(v376:readbuf,v377:mutbuf,v378:mutbuf,v379:u64,v381:u64,v382:u64,v383:u64,v385:u64,v386:u64,v387:u64,v389:u64)
  v390:u64 = int.add.wrap(v382,v383)
  v391:u64 = const() {"value":0}
  v392:u64 = const() {"value":1}
  v393:u64 = int.sub.wrap(v389,v392)
  jump b31(v376,v377,v378,v379,v393,v381,v390,v391,v391,v385,v386,v387,v392)
block b31(v394:readbuf,v395:mutbuf,v396:mutbuf,v397:u64,v398:u64,v399:u64,v400:u64,v401:u64,v402:u64,v403:u64,v404:u64,v405:u64,v406:u64)
  v408:u64 = const() {"value":1}
  v409:u64 = int.add.wrap(v404,v408)
  jump b40(v394,v395,v396,v397,v398,v399,v400,v401,v402,v403,v409,v405,v406)
block b32(v413:readbuf,v414:mutbuf,v415:mutbuf,v416:u64,v417:u64,v418:u64,v419:u64,v420:u64,v421:u64,v422:u64,v423:u64,v424:u64,v425:u64)
  v441:usize = int.cast(v417) {"mode":"wrap"}
  v442:u64 = buffer.load.u64.le(v413,v441)
  v443:u64 = const() {"value":4294967295}
  v444:u64 = bit.and(v442,v443)
  v445:u64 = const() {"value":1713401446}
  v446:bool = compare.eq(v444,v445)
  jump b33(v413,v414,v415,v416,v417,v418,v419,v420,v421,v422,v423,v424,v425,v446)
block b33(v427:readbuf,v428:mutbuf,v429:mutbuf,v430:u64,v431:u64,v432:u64,v433:u64,v434:u64,v435:u64,v436:u64,v437:u64,v438:u64,v439:u64,v440:bool)
  branch v440 b34(v427,v428,v429,v430,v431,v432,v433,v434,v435,v436,v437,v439) b35(v427,v428,v429,v430,v431,v432,v433,v434,v435,v436,v437,v438,v439)
block b34(v447:readbuf,v448:mutbuf,v449:mutbuf,v450:u64,v451:u64,v452:u64,v453:u64,v454:u64,v455:u64,v456:u64,v457:u64,v459:u64)
  v473:u64 = const() {"value":4}
  jump b40(v447,v448,v449,v450,v451,v452,v453,v454,v455,v456,v457,v473,v459)
block b35(v460:readbuf,v461:mutbuf,v462:mutbuf,v463:u64,v464:u64,v465:u64,v466:u64,v467:u64,v468:u64,v469:u64,v470:u64,v471:u64,v472:u64)
  v474:u64 = const() {"value":0}
  v475:bool = compare.eq(v464,v474)
  branch v475 b36(v460,v461,v462) b40(v460,v461,v462,v463,v464,v465,v466,v467,v468,v469,v470,v471,v472)
block b36(v476:readbuf,v477:mutbuf,v478:mutbuf)
  v502:u64 = const() {"value":4294967295}
  v503:u32 = int.cast(v502) {"mode":"wrap"}
  ret(v503)
block b40(v530:readbuf,v531:mutbuf,v532:mutbuf,v533:u64,v534:u64,v535:u64,v536:u64,v537:u64,v538:u64,v539:u64,v540:u64,v541:u64,v542:u64)
  v543:u64 = const() {"value":16}
  v544:u64 = int.add.wrap(v534,v543)
  v545:bool = compare.le(v544,v533)
  branch v545 b41(v530,v531,v532,v533,v534,v535,v536,v537,v538,v539,v540,v541,v542) b42(v530,v531,v532,v533,v534,v535,v536,v537,v538,v539,v540,v541,v542,v545)
block b41(v546:readbuf,v547:mutbuf,v548:mutbuf,v549:u64,v550:u64,v551:u64,v552:u64,v553:u64,v554:u64,v555:u64,v556:u64,v557:u64,v558:u64)
  v574:usize = int.cast(v550) {"mode":"wrap"}
  v575:u8 = buffer.load(v546,v574)
  v576:u64 = int.cast(v575) {"mode":"wrap"}
  v577:u64 = const() {"value":123}
  v578:bool = compare.eq(v576,v577)
  jump b42(v546,v547,v548,v549,v550,v551,v552,v553,v554,v555,v556,v557,v558,v578)
block b42(v560:readbuf,v561:mutbuf,v562:mutbuf,v563:u64,v564:u64,v565:u64,v566:u64,v567:u64,v568:u64,v569:u64,v570:u64,v571:u64,v572:u64,v573:bool)
  branch v573 b43(v560,v561,v562,v563,v564,v565,v566,v567,v568,v569,v570,v571,v572) b47(v560,v561,v562,v563,v564,v565,v566,v567,v568,v569,v570,v571,v572)
block b43(v579:readbuf,v580:mutbuf,v581:mutbuf,v582:u64,v583:u64,v584:u64,v585:u64,v586:u64,v587:u64,v588:u64,v589:u64,v590:u64,v591:u64)
  v605:usize = int.cast(v583) {"mode":"wrap"}
  v606:u64 = buffer.load.u64.le(v579,v605)
  v607:u64 = const() {"value":7598807797348049531}
  v608:bool = compare.eq(v606,v607)
  branch v608 b45(v579,v580,v581,v582,v583,v584,v585,v586,v587,v588,v589,v590,v591) b46(v579,v580,v581,v582,v583,v584,v585,v586,v587,v588,v589,v590,v591,v608)
block b45(v609:readbuf,v610:mutbuf,v611:mutbuf,v612:u64,v613:u64,v614:u64,v615:u64,v616:u64,v617:u64,v618:u64,v619:u64,v620:u64,v621:u64)
  v637:u64 = const() {"value":8}
  v638:u64 = int.add.wrap(v613,v637)
  v639:usize = int.cast(v638) {"mode":"wrap"}
  v640:u64 = buffer.load.u64.le(v609,v639)
  v641:u64 = const() {"value":281474976710655}
  v642:u64 = bit.and(v640,v641)
  v643:u64 = const() {"value":112297190256239}
  v644:bool = compare.eq(v642,v643)
  jump b46(v609,v610,v611,v612,v613,v614,v615,v616,v617,v618,v619,v620,v621,v644)
block b46(v623:readbuf,v624:mutbuf,v625:mutbuf,v626:u64,v627:u64,v628:u64,v629:u64,v630:u64,v631:u64,v632:u64,v633:u64,v634:u64,v635:u64,v636:bool)
  v645:u64 = const() {"value":14}
  v646:u64 = select(v636,v645,v634)
  jump b47(v623,v624,v625,v626,v627,v628,v629,v630,v631,v632,v633,v646,v635)
block b47(v647:readbuf,v648:mutbuf,v649:mutbuf,v650:u64,v651:u64,v652:u64,v653:u64,v654:u64,v655:u64,v656:u64,v657:u64,v658:u64,v659:u64)
  v660:u64 = const() {"value":0}
  v661:bool = compare.ne(v658,v660)
  branch v661 b48(v647,v648,v649,v650,v651,v652,v653,v654,v655,v656,v657,v658) b49(v647,v648,v649,v650,v651,v652,v653,v654,v655,v656,v657,v659)
block b48(v662:readbuf,v663:mutbuf,v664:mutbuf,v665:u64,v666:u64,v667:u64,v668:u64,v669:u64,v670:u64,v671:u64,v672:u64,v673:u64)
  v688:u64 = int.add.wrap(v666,v673)
  v689:u64 = call(v662,v688) {"function":"f2"}
  v690:u64 = call(v662,v688,v689) {"function":"f3"}
  v691:u64 = const() {"value":192}
  v692:bool = compare.ge(v690,v691)
  v693:bool = compare.ge(v689,v665)
  v694:bool = bool.or(v692,v693)
  v695:u64 = int.add.wrap(v668,v690)
  v696:bool = compare.ge(v695,v691)
  v697:bool = bool.or(v694,v696)
  branch v697 b50(v662,v663,v664) b51(v662,v663,v664,v665,v666,v667,v668,v669,v670,v671,v672,v673,v688,v689,v690)
block b49(v675:readbuf,v676:mutbuf,v677:mutbuf,v678:u64,v679:u64,v680:u64,v681:u64,v682:u64,v683:u64,v684:u64,v685:u64,v687:u64)
  v1032:u64 = const() {"value":0}
  v1033:bool = compare.eq(v687,v1032)
  branch v1033 b68(v675,v676,v677,v678,v679,v680,v681,v682,v683,v684,v685) b72(v675,v676,v677,v678,v679,v680,v681,v682,v683,v684,v685)
block b50(v698:readbuf,v699:mutbuf,v700:mutbuf)
  v730:u64 = const() {"value":4294967295}
  v731:u32 = int.cast(v730) {"mode":"wrap"}
  ret(v731)
block b51(v714:readbuf,v715:mutbuf,v716:mutbuf,v717:u64,v718:u64,v719:u64,v720:u64,v721:u64,v722:u64,v723:u64,v724:u64,v725:u64,v727:u64,v728:u64,v729:u64)
  v732:u64 = const() {"value":4}
  v733:bool = compare.eq(v725,v732)
  branch v733 b52(v714,v715,v716,v717,v718,v719,v720,v721,v722,v723,v724,v727,v728,v729) b53(v714,v715,v716,v717,v718,v719,v720,v721,v722,v723,v724,v727,v728,v729)
block b52(v734:readbuf,v735:mutbuf,v736:mutbuf,v737:u64,v738:u64,v739:u64,v740:u64,v741:u64,v742:u64,v743:u64,v744:u64,v747:u64,v748:u64,v749:u64)
  v766:bool = compare.ne(v749,v741)
  branch v766 b55(v734,v735,v736,v737,v738,v739,v740,v741,v742,v743,v744,v747,v748,v749,v766) b54(v734,v735,v736,v737,v738,v739,v740,v741,v742,v743,v744,v747,v748,v749)
block b53(v750:readbuf,v751:mutbuf,v752:mutbuf,v753:u64,v754:u64,v755:u64,v756:u64,v757:u64,v758:u64,v759:u64,v760:u64,v763:u64,v764:u64,v765:u64)
  v842:usize = int.cast(v764) {"mode":"wrap"}
  v843:u8 = buffer.load(v750,v842)
  v844:u64 = int.cast(v843) {"mode":"wrap"}
  v845:u64 = const() {"value":34}
  v846:bool = compare.ne(v844,v845)
  branch v846 b58(v750,v751,v752) b59(v750,v751,v752,v753,v754,v755,v756,v757,v758,v759,v760,v763,v764,v765)
block b54(v767:readbuf,v768:mutbuf,v769:mutbuf,v770:u64,v771:u64,v772:u64,v773:u64,v774:u64,v775:u64,v776:u64,v777:u64,v780:u64,v781:u64,v782:u64)
  v801:usize = int.cast(v781) {"mode":"wrap"}
  v802:u8 = buffer.load(v767,v801)
  v803:u64 = int.cast(v802) {"mode":"wrap"}
  v804:u64 = const() {"value":40}
  v805:bool = compare.ne(v803,v804)
  jump b55(v767,v768,v769,v770,v771,v772,v773,v774,v775,v776,v777,v780,v781,v782,v805)
block b55(v784:readbuf,v785:mutbuf,v786:mutbuf,v787:u64,v788:u64,v789:u64,v790:u64,v791:u64,v792:u64,v793:u64,v794:u64,v797:u64,v798:u64,v799:u64,v800:bool)
  branch v800 b56(v784,v785,v786) b57(v784,v785,v786,v787,v788,v789,v790,v791,v792,v793,v794,v797,v798,v799)
block b56(v806:readbuf,v807:mutbuf,v808:mutbuf)
  v838:u64 = const() {"value":4294967295}
  v839:u32 = int.cast(v838) {"mode":"wrap"}
  ret(v839)
block b57(v822:readbuf,v823:mutbuf,v824:mutbuf,v825:u64,v826:u64,v827:u64,v828:u64,v829:u64,v830:u64,v831:u64,v832:u64,v835:u64,v836:u64,v837:u64)
  v840:u64 = const() {"value":1}
  v841:u64 = int.add.wrap(v829,v840)
  jump b61(v822,v823,v824,v825,v826,v827,v828,v841,v830,v831,v832,v835,v836,v837)
block b58(v847:readbuf,v848:mutbuf,v849:mutbuf)
  v879:u64 = const() {"value":4294967295}
  v880:u32 = int.cast(v879) {"mode":"wrap"}
  ret(v880)
block b59(v863:readbuf,v864:mutbuf,v865:mutbuf,v866:u64,v867:u64,v868:u64,v869:u64,v870:u64,v871:u64,v872:u64,v873:u64,v876:u64,v877:u64,v878:u64)
  v881:u64 = const() {"value":1}
  v882:u64 = int.add.wrap(v878,v881)
  v883:bool = compare.gt(v882,v871)
  v884:u64 = select(v883,v882,v871)
  jump b61(v863,v864,v865,v866,v867,v868,v869,v870,v884,v872,v873,v876,v877,v878)
block b61(v901:readbuf,v902:mutbuf,v903:mutbuf,v904:u64,v905:u64,v906:u64,v907:u64,v908:u64,v909:u64,v910:u64,v911:u64,v914:u64,v915:u64,v916:u64)
  v917:bool = compare.lt(v905,v914)
  branch v917 b62(v901,v902,v903,v904,v905,v906,v907,v908,v909,v910,v911,v914,v915,v916) b63(v901,v902,v903,v904,v906,v907,v908,v909,v910,v911,v915,v916)
block b62(v918:readbuf,v919:mutbuf,v920:mutbuf,v921:u64,v922:u64,v923:u64,v924:u64,v925:u64,v926:u64,v927:u64,v928:u64,v931:u64,v932:u64,v933:u64)
  v950:u64 = const() {"value":1048576}
  v951:bool = compare.ge(v923,v950)
  branch v951 b64(v918,v919,v920) b65(v918,v919,v920,v921,v922,v923,v924,v925,v926,v927,v928,v931,v932,v933)
block b63(v934:readbuf,v935:mutbuf,v936:mutbuf,v937:u64,v939:u64,v940:u64,v941:u64,v942:u64,v943:u64,v944:u64,v948:u64,v949:u64)
  v994:u64 = int.add.wrap(v940,v949)
  v995:u64 = call(v935,v939,v994) {"function":"f4"}
  v996:u64 = const() {"value":0}
  v997:bool = compare.eq(v995,v996)
  branch v997 b66(v934,v935,v936) b9(v934,v935,v936,v937,v948,v995,v940,v941,v942,v943,v944)
block b64(v952:readbuf,v953:mutbuf,v954:mutbuf)
  v984:u64 = const() {"value":4294967295}
  v985:u32 = int.cast(v984) {"mode":"wrap"}
  ret(v985)
block b65(v968:readbuf,v969:mutbuf,v970:mutbuf,v971:u64,v972:u64,v973:u64,v974:u64,v975:u64,v976:u64,v977:u64,v978:u64,v981:u64,v982:u64,v983:u64)
  v986:usize = int.cast(v972) {"mode":"wrap"}
  v987:u8 = buffer.load(v968,v986)
  v988:u64 = int.cast(v987) {"mode":"wrap"}
  v989:usize = int.cast(v973) {"mode":"wrap"}
  v990:u8 = int.cast(v988) {"mode":"wrap"}
  _ = buffer.store(v969,v989,v990)
  v991:u64 = const() {"value":1}
  v992:u64 = int.add.wrap(v973,v991)
  v993:u64 = int.add.wrap(v972,v991)
  jump b61(v968,v969,v970,v971,v993,v992,v974,v975,v976,v977,v978,v981,v982,v983)
block b66(v998:readbuf,v999:mutbuf,v1000:mutbuf)
  v1030:u64 = const() {"value":4294967295}
  v1031:u32 = int.cast(v1030) {"mode":"wrap"}
  ret(v1031)
block b68(v1034:readbuf,v1035:mutbuf,v1036:mutbuf,v1037:u64,v1038:u64,v1039:u64,v1040:u64,v1041:u64,v1042:u64,v1043:u64,v1044:u64)
  v1060:u64 = const() {"value":1048576}
  v1061:bool = compare.ge(v1039,v1060)
  branch v1061 b70(v1034,v1035,v1036) b71(v1034,v1035,v1036,v1037,v1038,v1039,v1040,v1041,v1042,v1043,v1044)
block b70(v1062:readbuf,v1063:mutbuf,v1064:mutbuf)
  v1088:u64 = const() {"value":4294967295}
  v1089:u32 = int.cast(v1088) {"mode":"wrap"}
  ret(v1089)
block b71(v1075:readbuf,v1076:mutbuf,v1077:mutbuf,v1078:u64,v1079:u64,v1080:u64,v1081:u64,v1082:u64,v1083:u64,v1084:u64,v1085:u64)
  v1090:usize = int.cast(v1079) {"mode":"wrap"}
  v1091:u8 = buffer.load(v1075,v1090)
  v1092:u64 = int.cast(v1091) {"mode":"wrap"}
  v1093:usize = int.cast(v1080) {"mode":"wrap"}
  v1094:u8 = int.cast(v1092) {"mode":"wrap"}
  _ = buffer.store(v1076,v1093,v1094)
  v1095:u64 = const() {"value":1}
  v1096:u64 = int.add.wrap(v1080,v1095)
  jump b72(v1075,v1076,v1077,v1078,v1079,v1096,v1081,v1082,v1083,v1084,v1085)
block b72(v1097:readbuf,v1098:mutbuf,v1099:mutbuf,v1100:u64,v1101:u64,v1102:u64,v1103:u64,v1104:u64,v1105:u64,v1106:u64,v1107:u64)
  v1110:u64 = const() {"value":1}
  v1111:u64 = int.add.wrap(v1101,v1110)
  jump b9(v1097,v1098,v1099,v1100,v1111,v1102,v1103,v1104,v1105,v1106,v1107)
end
fn f1(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  jump b1(v0,v1)
block b1(v2:readbuf,v3:u64)
  v4:usize = buffer.len(v2)
  v5:u64 = int.cast(v4) {"mode":"wrap"}
  v6:bool = compare.lt(v3,v5)
  branch v6 b2(v2,v3) b3(v2,v3)
block b2(v7:readbuf,v8:u64)
  v11:usize = int.cast(v8) {"mode":"wrap"}
  v12:u8 = buffer.load(v7,v11)
  v13:u64 = int.cast(v12) {"mode":"wrap"}
  v14:u64 = const() {"value":10}
  v15:bool = compare.eq(v13,v14)
  branch v15 b4(v7,v8) b5(v7,v8)
block b3(v9:readbuf,v10:u64)
  ret(v10)
block b4(v16:readbuf,v17:u64)
  v20:u64 = const() {"value":1}
  v21:u64 = int.add.wrap(v17,v20)
  ret(v21)
block b5(v18:readbuf,v19:u64)
  v22:u64 = const() {"value":1}
  v23:u64 = int.add.wrap(v19,v22)
  jump b1(v18,v23)
end
fn f2(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  jump b1(v0,v1)
block b1(v2:readbuf,v3:u64)
  v4:usize = buffer.len(v2)
  v5:u64 = int.cast(v4) {"mode":"wrap"}
  v6:bool = compare.lt(v3,v5)
  branch v6 b2(v2,v3) b3(v2,v3)
block b2(v7:readbuf,v8:u64)
  v11:usize = int.cast(v8) {"mode":"wrap"}
  v12:u8 = buffer.load(v7,v11)
  v13:u64 = int.cast(v12) {"mode":"wrap"}
  v14:u64 = const() {"value":48}
  v15:bool = compare.lt(v13,v14)
  v16:u64 = const() {"value":57}
  v17:bool = compare.gt(v13,v16)
  v18:bool = bool.or(v15,v17)
  branch v18 b4(v7,v8) b5(v7,v8)
block b3(v9:readbuf,v10:u64)
  ret(v10)
block b4(v19:readbuf,v20:u64)
  ret(v20)
block b5(v22:readbuf,v23:u64)
  v25:u64 = const() {"value":1}
  v26:u64 = int.add.wrap(v23,v25)
  jump b1(v22,v26)
end
fn f3(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:bool = compare.le(v2,v1)
  v4:u64 = int.sub.wrap(v2,v1)
  v5:u64 = const() {"value":8}
  v6:bool = compare.gt(v4,v5)
  v7:bool = bool.or(v3,v6)
  branch v7 b1(v0) b2(v0,v1,v2)
block b1(v8:readbuf)
  v14:u64 = const() {"value":100000000}
  ret(v14)
block b2(v11:readbuf,v12:u64,v13:u64)
  v15:u64 = int.sub.wrap(v13,v12)
  v16:u64 = const() {"value":1}
  v17:bool = compare.gt(v15,v16)
  branch v17 b3(v11,v12,v13) b4(v11,v12,v13,v17)
block b3(v18:readbuf,v19:u64,v20:u64)
  v26:usize = int.cast(v19) {"mode":"wrap"}
  v27:u8 = buffer.load(v18,v26)
  v28:u64 = int.cast(v27) {"mode":"wrap"}
  v29:u64 = const() {"value":48}
  v30:bool = compare.eq(v28,v29)
  jump b4(v18,v19,v20,v30)
block b4(v22:readbuf,v23:u64,v24:u64,v25:bool)
  branch v25 b5(v22) b6(v22,v23,v24)
block b5(v31:readbuf)
  v37:u64 = const() {"value":100000000}
  ret(v37)
block b6(v34:readbuf,v35:u64,v36:u64)
  v38:u64 = const() {"value":0}
  jump b7(v34,v35,v36,v38)
block b7(v39:readbuf,v40:u64,v41:u64,v42:u64)
  v43:bool = compare.lt(v40,v41)
  branch v43 b8(v39,v40,v41,v42) b9(v39,v42)
block b8(v44:readbuf,v45:u64,v46:u64,v47:u64)
  v52:u64 = const() {"value":10}
  v53:u64 = int.mul.wrap(v47,v52)
  v54:usize = int.cast(v45) {"mode":"wrap"}
  v55:u8 = buffer.load(v44,v54)
  v56:u64 = int.cast(v55) {"mode":"wrap"}
  v57:u64 = int.add.wrap(v53,v56)
  v58:u64 = const() {"value":48}
  v59:u64 = int.sub.wrap(v57,v58)
  v60:u64 = const() {"value":1}
  v61:u64 = int.add.wrap(v45,v60)
  jump b7(v44,v61,v46,v59)
block b9(v48:readbuf,v51:u64)
  ret(v51)
end
fn f4(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":4}
  v4:u64 = int.add.wrap(v1,v3)
  v5:u64 = const() {"value":1048576}
  v6:bool = compare.gt(v4,v5)
  branch v6 b1(v0) b2(v0,v1,v2)
block b1(v7:mutbuf)
  v13:u64 = const() {"value":0}
  ret(v13)
block b2(v10:mutbuf,v11:u64,v12:u64)
  v14:u64 = const() {"value":0}
  jump b3(v10,v11,v12,v14)
block b3(v15:mutbuf,v16:u64,v17:u64,v18:u64)
  v19:u64 = const() {"value":1000}
  v20:bool = compare.ge(v17,v19)
  branch v20 b4(v15,v16,v17,v18) b5(v15,v16,v17,v18)
block b4(v21:mutbuf,v22:u64,v23:u64,v24:u64)
  v29:u64 = const() {"value":1}
  v30:u64 = int.add.wrap(v24,v29)
  v31:u64 = const() {"value":1000}
  v32:u64 = int.sub.wrap(v23,v31)
  jump b3(v21,v22,v32,v30)
block b5(v25:mutbuf,v26:u64,v27:u64,v28:u64)
  v33:u64 = const() {"value":0}
  v34:bool = compare.ne(v28,v33)
  branch v34 b6(v25,v26,v27,v28) b8(v25,v26,v27,v28)
block b6(v35:mutbuf,v36:u64,v37:u64,v38:u64)
  v43:u64 = const() {"value":48}
  v44:u64 = int.add.wrap(v43,v38)
  v45:usize = int.cast(v36) {"mode":"wrap"}
  v46:u8 = int.cast(v44) {"mode":"wrap"}
  _ = buffer.store(v35,v45,v46)
  v47:u64 = const() {"value":1}
  v48:u64 = int.add.wrap(v36,v47)
  jump b8(v35,v48,v37,v38)
block b8(v49:mutbuf,v50:u64,v51:u64,v52:u64)
  v53:u64 = const() {"value":0}
  jump b9(v49,v50,v51,v52,v53)
block b9(v54:mutbuf,v55:u64,v56:u64,v57:u64,v58:u64)
  v59:u64 = const() {"value":100}
  v60:bool = compare.ge(v56,v59)
  branch v60 b10(v54,v55,v56,v57,v58) b11(v54,v55,v56,v57,v58)
block b10(v61:mutbuf,v62:u64,v63:u64,v64:u64,v65:u64)
  v71:u64 = const() {"value":1}
  v72:u64 = int.add.wrap(v65,v71)
  v73:u64 = const() {"value":100}
  v74:u64 = int.sub.wrap(v63,v73)
  jump b9(v61,v62,v74,v64,v72)
block b11(v66:mutbuf,v67:u64,v68:u64,v69:u64,v70:u64)
  v75:u64 = const() {"value":0}
  v76:bool = compare.ne(v69,v75)
  v77:bool = compare.ne(v70,v75)
  v78:bool = bool.or(v76,v77)
  branch v78 b12(v66,v67,v68,v69,v70) b14(v66,v67,v68,v69,v70)
block b12(v79:mutbuf,v80:u64,v81:u64,v82:u64,v83:u64)
  v89:u64 = const() {"value":48}
  v90:u64 = int.add.wrap(v89,v83)
  v91:usize = int.cast(v80) {"mode":"wrap"}
  v92:u8 = int.cast(v90) {"mode":"wrap"}
  _ = buffer.store(v79,v91,v92)
  v93:u64 = const() {"value":1}
  v94:u64 = int.add.wrap(v80,v93)
  jump b14(v79,v94,v81,v82,v83)
block b14(v95:mutbuf,v96:u64,v97:u64,v98:u64,v99:u64)
  v100:u64 = const() {"value":0}
  jump b15(v95,v96,v97,v98,v99,v100)
block b15(v101:mutbuf,v102:u64,v103:u64,v104:u64,v105:u64,v106:u64)
  v107:u64 = const() {"value":10}
  v108:bool = compare.ge(v103,v107)
  branch v108 b16(v101,v102,v103,v104,v105,v106) b17(v101,v102,v103,v104,v105,v106)
block b16(v109:mutbuf,v110:u64,v111:u64,v112:u64,v113:u64,v114:u64)
  v121:u64 = const() {"value":1}
  v122:u64 = int.add.wrap(v114,v121)
  v123:u64 = const() {"value":10}
  v124:u64 = int.sub.wrap(v111,v123)
  jump b15(v109,v110,v124,v112,v113,v122)
block b17(v115:mutbuf,v116:u64,v117:u64,v118:u64,v119:u64,v120:u64)
  v125:u64 = const() {"value":0}
  v126:bool = compare.ne(v118,v125)
  v127:bool = compare.ne(v119,v125)
  v128:bool = bool.or(v126,v127)
  v129:bool = compare.ne(v120,v125)
  v130:bool = bool.or(v128,v129)
  branch v130 b18(v115,v116,v117,v120) b20(v115,v116,v117)
block b18(v131:mutbuf,v132:u64,v133:u64,v136:u64)
  v143:u64 = const() {"value":48}
  v144:u64 = int.add.wrap(v143,v136)
  v145:usize = int.cast(v132) {"mode":"wrap"}
  v146:u8 = int.cast(v144) {"mode":"wrap"}
  _ = buffer.store(v131,v145,v146)
  v147:u64 = const() {"value":1}
  v148:u64 = int.add.wrap(v132,v147)
  jump b20(v131,v148,v133)
block b20(v149:mutbuf,v150:u64,v151:u64)
  v155:u64 = const() {"value":48}
  v156:u64 = int.add.wrap(v155,v151)
  v157:usize = int.cast(v150) {"mode":"wrap"}
  v158:u8 = int.cast(v156) {"mode":"wrap"}
  _ = buffer.store(v149,v157,v158)
  v159:u64 = const() {"value":1}
  v160:u64 = int.add.wrap(v150,v159)
  ret(v160)
end
fn f5(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:u64 = int.sub.wrap(v2,v1)
  v4:u64 = const() {"value":34}
  v5:bool = compare.lt(v3,v4)
  branch v5 b1(v0) b2(v0,v1)
block b1(v6:readbuf)
  v12:u64 = const() {"value":0}
  ret(v12)
block b2(v9:readbuf,v10:u64)
  v13:u64 = const() {"value":0}
  v14:u64 = int.add.wrap(v10,v13)
  v15:usize = int.cast(v14) {"mode":"wrap"}
  v16:u8 = buffer.load(v9,v15)
  v17:u64 = int.cast(v16) {"mode":"wrap"}
  v18:u64 = const() {"value":104}
  v19:bool = compare.ne(v17,v18)
  branch v19 b3(v9) b4(v9,v10)
block b3(v20:readbuf)
  v26:u64 = const() {"value":0}
  ret(v26)
block b4(v23:readbuf,v24:u64)
  v27:u64 = const() {"value":1}
  v28:u64 = int.add.wrap(v24,v27)
  v29:usize = int.cast(v28) {"mode":"wrap"}
  v30:u8 = buffer.load(v23,v29)
  v31:u64 = int.cast(v30) {"mode":"wrap"}
  v32:u64 = const() {"value":105}
  v33:bool = compare.ne(v31,v32)
  branch v33 b5(v23) b6(v23,v24)
block b5(v34:readbuf)
  v40:u64 = const() {"value":0}
  ret(v40)
block b6(v37:readbuf,v38:u64)
  v41:u64 = const() {"value":2}
  v42:u64 = int.add.wrap(v38,v41)
  v43:usize = int.cast(v42) {"mode":"wrap"}
  v44:u8 = buffer.load(v37,v43)
  v45:u64 = int.cast(v44) {"mode":"wrap"}
  v46:u64 = const() {"value":97}
  v47:bool = compare.ne(v45,v46)
  branch v47 b7(v37) b8(v37,v38)
block b7(v48:readbuf)
  v54:u64 = const() {"value":0}
  ret(v54)
block b8(v51:readbuf,v52:u64)
  v55:u64 = const() {"value":3}
  v56:u64 = int.add.wrap(v52,v55)
  v57:usize = int.cast(v56) {"mode":"wrap"}
  v58:u8 = buffer.load(v51,v57)
  v59:u64 = int.cast(v58) {"mode":"wrap"}
  v60:u64 = const() {"value":45}
  v61:bool = compare.ne(v59,v60)
  branch v61 b9(v51) b10(v51,v52)
block b9(v62:readbuf)
  v68:u64 = const() {"value":0}
  ret(v68)
block b10(v65:readbuf,v66:u64)
  v69:u64 = const() {"value":4}
  v70:u64 = int.add.wrap(v66,v69)
  v71:usize = int.cast(v70) {"mode":"wrap"}
  v72:u8 = buffer.load(v65,v71)
  v73:u64 = int.cast(v72) {"mode":"wrap"}
  v74:u64 = const() {"value":97}
  v75:bool = compare.ne(v73,v74)
  branch v75 b11(v65) b12(v65,v66)
block b11(v76:readbuf)
  v82:u64 = const() {"value":0}
  ret(v82)
block b12(v79:readbuf,v80:u64)
  v83:u64 = const() {"value":5}
  v84:u64 = int.add.wrap(v80,v83)
  v85:usize = int.cast(v84) {"mode":"wrap"}
  v86:u8 = buffer.load(v79,v85)
  v87:u64 = int.cast(v86) {"mode":"wrap"}
  v88:u64 = const() {"value":115}
  v89:bool = compare.ne(v87,v88)
  branch v89 b13(v79) b14(v79,v80)
block b13(v90:readbuf)
  v96:u64 = const() {"value":0}
  ret(v96)
block b14(v93:readbuf,v94:u64)
  v97:u64 = const() {"value":6}
  v98:u64 = int.add.wrap(v94,v97)
  v99:usize = int.cast(v98) {"mode":"wrap"}
  v100:u8 = buffer.load(v93,v99)
  v101:u64 = int.cast(v100) {"mode":"wrap"}
  v102:u64 = const() {"value":109}
  v103:bool = compare.ne(v101,v102)
  branch v103 b15(v93) b16(v93,v94)
block b15(v104:readbuf)
  v110:u64 = const() {"value":0}
  ret(v110)
block b16(v107:readbuf,v108:u64)
  v111:u64 = const() {"value":7}
  v112:u64 = int.add.wrap(v108,v111)
  v113:usize = int.cast(v112) {"mode":"wrap"}
  v114:u8 = buffer.load(v107,v113)
  v115:u64 = int.cast(v114) {"mode":"wrap"}
  v116:u64 = const() {"value":46}
  v117:bool = compare.ne(v115,v116)
  branch v117 b17(v107) b18(v107,v108)
block b17(v118:readbuf)
  v124:u64 = const() {"value":0}
  ret(v124)
block b18(v121:readbuf,v122:u64)
  v125:u64 = const() {"value":8}
  v126:u64 = int.add.wrap(v122,v125)
  v127:usize = int.cast(v126) {"mode":"wrap"}
  v128:u8 = buffer.load(v121,v127)
  v129:u64 = int.cast(v128) {"mode":"wrap"}
  v130:u64 = const() {"value":118}
  v131:bool = compare.ne(v129,v130)
  branch v131 b19(v121) b20(v121,v122)
block b19(v132:readbuf)
  v138:u64 = const() {"value":0}
  ret(v138)
block b20(v135:readbuf,v136:u64)
  v139:u64 = const() {"value":9}
  v140:u64 = int.add.wrap(v136,v139)
  v141:usize = int.cast(v140) {"mode":"wrap"}
  v142:u8 = buffer.load(v135,v141)
  v143:u64 = int.cast(v142) {"mode":"wrap"}
  v144:u64 = const() {"value":49}
  v145:bool = compare.ne(v143,v144)
  branch v145 b21(v135) b22(v135,v136)
block b21(v146:readbuf)
  v152:u64 = const() {"value":0}
  ret(v152)
block b22(v149:readbuf,v150:u64)
  v153:u64 = const() {"value":10}
  v154:u64 = int.add.wrap(v150,v153)
  v155:usize = int.cast(v154) {"mode":"wrap"}
  v156:u8 = buffer.load(v149,v155)
  v157:u64 = int.cast(v156) {"mode":"wrap"}
  v158:u64 = const() {"value":32}
  v159:bool = compare.ne(v157,v158)
  branch v159 b23(v149) b24(v149,v150)
block b23(v160:readbuf)
  v166:u64 = const() {"value":0}
  ret(v166)
block b24(v163:readbuf,v164:u64)
  v167:u64 = const() {"value":11}
  v168:u64 = int.add.wrap(v164,v167)
  v169:usize = int.cast(v168) {"mode":"wrap"}
  v170:u8 = buffer.load(v163,v169)
  v171:u64 = int.cast(v170) {"mode":"wrap"}
  v172:u64 = const() {"value":104}
  v173:bool = compare.ne(v171,v172)
  branch v173 b25(v163) b26(v163,v164)
block b25(v174:readbuf)
  v180:u64 = const() {"value":0}
  ret(v180)
block b26(v177:readbuf,v178:u64)
  v181:u64 = const() {"value":12}
  v182:u64 = int.add.wrap(v178,v181)
  v183:usize = int.cast(v182) {"mode":"wrap"}
  v184:u8 = buffer.load(v177,v183)
  v185:u64 = int.cast(v184) {"mode":"wrap"}
  v186:u64 = const() {"value":101}
  v187:bool = compare.ne(v185,v186)
  branch v187 b27(v177) b28(v177,v178)
block b27(v188:readbuf)
  v194:u64 = const() {"value":0}
  ret(v194)
block b28(v191:readbuf,v192:u64)
  v195:u64 = const() {"value":13}
  v196:u64 = int.add.wrap(v192,v195)
  v197:usize = int.cast(v196) {"mode":"wrap"}
  v198:u8 = buffer.load(v191,v197)
  v199:u64 = int.cast(v198) {"mode":"wrap"}
  v200:u64 = const() {"value":112}
  v201:bool = compare.ne(v199,v200)
  branch v201 b29(v191) b30(v191,v192)
block b29(v202:readbuf)
  v208:u64 = const() {"value":0}
  ret(v208)
block b30(v205:readbuf,v206:u64)
  v209:u64 = const() {"value":14}
  v210:u64 = int.add.wrap(v206,v209)
  v211:usize = int.cast(v210) {"mode":"wrap"}
  v212:u8 = buffer.load(v205,v211)
  v213:u64 = int.cast(v212) {"mode":"wrap"}
  v214:u64 = const() {"value":116}
  v215:bool = compare.ne(v213,v214)
  branch v215 b31(v205) b32(v205,v206)
block b31(v216:readbuf)
  v222:u64 = const() {"value":0}
  ret(v222)
block b32(v219:readbuf,v220:u64)
  v223:u64 = const() {"value":15}
  v224:u64 = int.add.wrap(v220,v223)
  v225:usize = int.cast(v224) {"mode":"wrap"}
  v226:u8 = buffer.load(v219,v225)
  v227:u64 = int.cast(v226) {"mode":"wrap"}
  v228:u64 = const() {"value":97}
  v229:bool = compare.ne(v227,v228)
  branch v229 b33(v219) b34(v219,v220)
block b33(v230:readbuf)
  v236:u64 = const() {"value":0}
  ret(v236)
block b34(v233:readbuf,v234:u64)
  v237:u64 = const() {"value":16}
  v238:u64 = int.add.wrap(v234,v237)
  v239:usize = int.cast(v238) {"mode":"wrap"}
  v240:u8 = buffer.load(v233,v239)
  v241:u64 = int.cast(v240) {"mode":"wrap"}
  v242:u64 = const() {"value":46}
  v243:bool = compare.ne(v241,v242)
  branch v243 b35(v233) b36(v233,v234)
block b35(v244:readbuf)
  v250:u64 = const() {"value":0}
  ret(v250)
block b36(v247:readbuf,v248:u64)
  v251:u64 = const() {"value":17}
  v252:u64 = int.add.wrap(v248,v251)
  v253:usize = int.cast(v252) {"mode":"wrap"}
  v254:u8 = buffer.load(v247,v253)
  v255:u64 = int.cast(v254) {"mode":"wrap"}
  v256:u64 = const() {"value":104}
  v257:bool = compare.ne(v255,v256)
  branch v257 b37(v247) b38(v247,v248)
block b37(v258:readbuf)
  v264:u64 = const() {"value":0}
  ret(v264)
block b38(v261:readbuf,v262:u64)
  v265:u64 = const() {"value":18}
  v266:u64 = int.add.wrap(v262,v265)
  v267:usize = int.cast(v266) {"mode":"wrap"}
  v268:u8 = buffer.load(v261,v267)
  v269:u64 = int.cast(v268) {"mode":"wrap"}
  v270:u64 = const() {"value":105}
  v271:bool = compare.ne(v269,v270)
  branch v271 b39(v261) b40(v261,v262)
block b39(v272:readbuf)
  v278:u64 = const() {"value":0}
  ret(v278)
block b40(v275:readbuf,v276:u64)
  v279:u64 = const() {"value":19}
  v280:u64 = int.add.wrap(v276,v279)
  v281:usize = int.cast(v280) {"mode":"wrap"}
  v282:u8 = buffer.load(v275,v281)
  v283:u64 = int.cast(v282) {"mode":"wrap"}
  v284:u64 = const() {"value":97}
  v285:bool = compare.ne(v283,v284)
  branch v285 b41(v275) b42(v275,v276)
block b41(v286:readbuf)
  v292:u64 = const() {"value":0}
  ret(v292)
block b42(v289:readbuf,v290:u64)
  v293:u64 = const() {"value":20}
  v294:u64 = int.add.wrap(v290,v293)
  v295:usize = int.cast(v294) {"mode":"wrap"}
  v296:u8 = buffer.load(v289,v295)
  v297:u64 = int.cast(v296) {"mode":"wrap"}
  v298:u64 = const() {"value":46}
  v299:bool = compare.ne(v297,v298)
  branch v299 b43(v289) b44(v289,v290)
block b43(v300:readbuf)
  v306:u64 = const() {"value":0}
  ret(v306)
block b44(v303:readbuf,v304:u64)
  v307:u64 = const() {"value":21}
  v308:u64 = int.add.wrap(v304,v307)
  v309:usize = int.cast(v308) {"mode":"wrap"}
  v310:u8 = buffer.load(v303,v309)
  v311:u64 = int.cast(v310) {"mode":"wrap"}
  v312:u64 = const() {"value":112}
  v313:bool = compare.ne(v311,v312)
  branch v313 b45(v303) b46(v303,v304)
block b45(v314:readbuf)
  v320:u64 = const() {"value":0}
  ret(v320)
block b46(v317:readbuf,v318:u64)
  v321:u64 = const() {"value":22}
  v322:u64 = int.add.wrap(v318,v321)
  v323:usize = int.cast(v322) {"mode":"wrap"}
  v324:u8 = buffer.load(v317,v323)
  v325:u64 = int.cast(v324) {"mode":"wrap"}
  v326:u64 = const() {"value":114}
  v327:bool = compare.ne(v325,v326)
  branch v327 b47(v317) b48(v317,v318)
block b47(v328:readbuf)
  v334:u64 = const() {"value":0}
  ret(v334)
block b48(v331:readbuf,v332:u64)
  v335:u64 = const() {"value":23}
  v336:u64 = int.add.wrap(v332,v335)
  v337:usize = int.cast(v336) {"mode":"wrap"}
  v338:u8 = buffer.load(v331,v337)
  v339:u64 = int.cast(v338) {"mode":"wrap"}
  v340:u64 = const() {"value":111}
  v341:bool = compare.ne(v339,v340)
  branch v341 b49(v331) b50(v331,v332)
block b49(v342:readbuf)
  v348:u64 = const() {"value":0}
  ret(v348)
block b50(v345:readbuf,v346:u64)
  v349:u64 = const() {"value":24}
  v350:u64 = int.add.wrap(v346,v349)
  v351:usize = int.cast(v350) {"mode":"wrap"}
  v352:u8 = buffer.load(v345,v351)
  v353:u64 = int.cast(v352) {"mode":"wrap"}
  v354:u64 = const() {"value":103}
  v355:bool = compare.ne(v353,v354)
  branch v355 b51(v345) b52(v345,v346)
block b51(v356:readbuf)
  v362:u64 = const() {"value":0}
  ret(v362)
block b52(v359:readbuf,v360:u64)
  v363:u64 = const() {"value":25}
  v364:u64 = int.add.wrap(v360,v363)
  v365:usize = int.cast(v364) {"mode":"wrap"}
  v366:u8 = buffer.load(v359,v365)
  v367:u64 = int.cast(v366) {"mode":"wrap"}
  v368:u64 = const() {"value":114}
  v369:bool = compare.ne(v367,v368)
  branch v369 b53(v359) b54(v359,v360)
block b53(v370:readbuf)
  v376:u64 = const() {"value":0}
  ret(v376)
block b54(v373:readbuf,v374:u64)
  v377:u64 = const() {"value":26}
  v378:u64 = int.add.wrap(v374,v377)
  v379:usize = int.cast(v378) {"mode":"wrap"}
  v380:u8 = buffer.load(v373,v379)
  v381:u64 = int.cast(v380) {"mode":"wrap"}
  v382:u64 = const() {"value":97}
  v383:bool = compare.ne(v381,v382)
  branch v383 b55(v373) b56(v373,v374)
block b55(v384:readbuf)
  v390:u64 = const() {"value":0}
  ret(v390)
block b56(v387:readbuf,v388:u64)
  v391:u64 = const() {"value":27}
  v392:u64 = int.add.wrap(v388,v391)
  v393:usize = int.cast(v392) {"mode":"wrap"}
  v394:u8 = buffer.load(v387,v393)
  v395:u64 = int.cast(v394) {"mode":"wrap"}
  v396:u64 = const() {"value":109}
  v397:bool = compare.ne(v395,v396)
  branch v397 b57(v387) b58(v387,v388)
block b57(v398:readbuf)
  v404:u64 = const() {"value":0}
  ret(v404)
block b58(v401:readbuf,v402:u64)
  v405:u64 = const() {"value":28}
  v406:u64 = int.add.wrap(v402,v405)
  v407:usize = int.cast(v406) {"mode":"wrap"}
  v408:u8 = buffer.load(v401,v407)
  v409:u64 = int.cast(v408) {"mode":"wrap"}
  v410:u64 = const() {"value":46}
  v411:bool = compare.ne(v409,v410)
  branch v411 b59(v401) b60(v401,v402)
block b59(v412:readbuf)
  v418:u64 = const() {"value":0}
  ret(v418)
block b60(v415:readbuf,v416:u64)
  v419:u64 = const() {"value":29}
  v420:u64 = int.add.wrap(v416,v419)
  v421:usize = int.cast(v420) {"mode":"wrap"}
  v422:u8 = buffer.load(v415,v421)
  v423:u64 = int.cast(v422) {"mode":"wrap"}
  v424:u64 = const() {"value":118}
  v425:bool = compare.ne(v423,v424)
  branch v425 b61(v415) b62(v415,v416)
block b61(v426:readbuf)
  v432:u64 = const() {"value":0}
  ret(v432)
block b62(v429:readbuf,v430:u64)
  v433:u64 = const() {"value":30}
  v434:u64 = int.add.wrap(v430,v433)
  v435:usize = int.cast(v434) {"mode":"wrap"}
  v436:u8 = buffer.load(v429,v435)
  v437:u64 = int.cast(v436) {"mode":"wrap"}
  v438:u64 = const() {"value":56}
  v439:bool = compare.eq(v437,v438)
  branch v439 b64(v429,v430,v439) b63(v429,v430)
block b63(v440:readbuf,v441:u64)
  v448:u64 = const() {"value":30}
  v449:u64 = int.add.wrap(v441,v448)
  v450:usize = int.cast(v449) {"mode":"wrap"}
  v451:u8 = buffer.load(v440,v450)
  v452:u64 = int.cast(v451) {"mode":"wrap"}
  v453:u64 = const() {"value":57}
  v454:bool = compare.eq(v452,v453)
  jump b64(v440,v441,v454)
block b64(v444:readbuf,v445:u64,v447:bool)
  branch v447 b65(v444,v445) b66(v444,v447)
block b65(v455:readbuf,v456:u64)
  v463:u64 = const() {"value":31}
  v464:u64 = int.add.wrap(v456,v463)
  v465:usize = int.cast(v464) {"mode":"wrap"}
  v466:u8 = buffer.load(v455,v465)
  v467:u64 = int.cast(v466) {"mode":"wrap"}
  v468:u64 = const() {"value":32}
  v469:bool = compare.eq(v467,v468)
  jump b66(v455,v469)
block b66(v459:readbuf,v462:bool)
  v470:u64 = const() {"value":1}
  v471:u64 = const() {"value":0}
  v472:u64 = select(v462,v470,v471)
  ret(v472)
end
