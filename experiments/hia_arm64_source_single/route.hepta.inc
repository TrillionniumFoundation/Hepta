hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":2}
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
  v32:bool = compare.ne(v30,v31)
  jump b4(v19,v20,v21,v22,v32)
block b4(v24:readbuf,v25:mutbuf,v26:mutbuf,v27:u64,v28:bool)
  branch v28 b6(v24,v25,v26,v27,v28) b5(v24,v25,v26,v27)
block b5(v33:readbuf,v34:mutbuf,v35:mutbuf,v36:u64)
  v43:usize = buffer.len(v35)
  v44:u64 = int.cast(v43) {"mode":"wrap"}
  v45:u64 = const() {"value":4194304}
  v46:bool = compare.ne(v44,v45)
  jump b6(v33,v34,v35,v36,v46)
block b6(v38:readbuf,v39:mutbuf,v40:mutbuf,v41:u64,v42:bool)
  branch v42 b7(v38,v39,v40) b8(v38,v39,v40,v41)
block b7(v47:readbuf,v48:mutbuf,v49:mutbuf)
  v55:u64 = const() {"value":0}
  v56:u32 = int.cast(v55) {"mode":"wrap"}
  ret(v56)
block b8(v51:readbuf,v52:mutbuf,v53:mutbuf,v54:u64)
  v57:u64 = const() {"value":10}
  v58:bool = compare.gt(v54,v57)
  branch v58 b9(v51,v52,v53,v54) b19(v51,v52,v53,v54)
block b9(v59:readbuf,v60:mutbuf,v61:mutbuf,v62:u64)
  v67:u64 = const() {"value":0}
  v68:u64 = const() {"value":10}
  v69:u64 = call(v59,v67,v68) {"function":"f7"}
  v70:bool = compare.ne(v69,v67)
  branch v70 b11(v59,v60,v61,v62) b12(v59,v60,v61,v62,v70)
block b11(v71:readbuf,v72:mutbuf,v73:mutbuf,v74:u64)
  v81:u64 = call(v71) {"function":"f1"}
  v82:u64 = const() {"value":1}
  v83:bool = compare.eq(v81,v82)
  jump b12(v71,v72,v73,v74,v83)
block b12(v76:readbuf,v77:mutbuf,v78:mutbuf,v79:u64,v80:bool)
  branch v80 b13(v76,v77,v78) b14(v76,v77,v78,v79)
block b13(v84:readbuf,v85:mutbuf,v86:mutbuf)
  v92:u64 = const() {"value":5}
  v93:u32 = int.cast(v92) {"mode":"wrap"}
  ret(v93)
block b14(v88:readbuf,v89:mutbuf,v90:mutbuf,v91:u64)
  v94:u64 = const() {"value":0}
  v95:u64 = const() {"value":10}
  v96:u64 = call(v88,v94,v95) {"function":"f7"}
  v97:bool = compare.ne(v96,v94)
  branch v97 b16(v88,v89,v90,v91,v97) b15(v88,v89,v90,v91)
block b15(v98:readbuf,v99:mutbuf,v100:mutbuf,v101:u64)
  v108:u64 = const() {"value":0}
  v109:u64 = const() {"value":10}
  v110:u64 = call(v98,v108,v109) {"function":"f8"}
  v111:bool = compare.ne(v110,v108)
  jump b16(v98,v99,v100,v101,v111)
block b16(v103:readbuf,v104:mutbuf,v105:mutbuf,v106:u64,v107:bool)
  branch v107 b17(v103,v104,v105) b19(v103,v104,v105,v106)
block b17(v112:readbuf,v113:mutbuf,v114:mutbuf)
  v120:u64 = const() {"value":4}
  v121:u32 = int.cast(v120) {"mode":"wrap"}
  ret(v121)
block b19(v122:readbuf,v123:mutbuf,v124:mutbuf,v125:u64)
  v126:u64 = const() {"value":262144}
  v127:bool = compare.gt(v125,v126)
  branch v127 b20(v122,v123,v124) b21(v122,v123,v124,v125)
block b20(v128:readbuf,v129:mutbuf,v130:mutbuf)
  v136:u64 = const() {"value":0}
  v137:u32 = int.cast(v136) {"mode":"wrap"}
  ret(v137)
block b21(v132:readbuf,v133:mutbuf,v134:mutbuf,v135:u64)
  v138:u64 = const() {"value":0}
  v139:u64 = call(v132,v138) {"function":"f2"}
  v140:bool = compare.eq(v139,v135)
  branch v140 b23(v132,v133,v134,v135,v139,v140) b22(v132,v133,v134,v135,v139)
block b22(v141:readbuf,v142:mutbuf,v143:mutbuf,v144:u64,v145:u64)
  v153:usize = int.cast(v145) {"mode":"wrap"}
  v154:u8 = buffer.load(v141,v153)
  v155:u64 = int.cast(v154) {"mode":"wrap"}
  v156:u64 = const() {"value":123}
  v157:bool = compare.ne(v155,v156)
  jump b23(v141,v142,v143,v144,v145,v157)
block b23(v147:readbuf,v148:mutbuf,v149:mutbuf,v150:u64,v151:u64,v152:bool)
  branch v152 b24(v147,v148,v149) b25(v147,v148,v149,v150,v151)
block b24(v158:readbuf,v159:mutbuf,v160:mutbuf)
  v168:u64 = const() {"value":0}
  v169:u32 = int.cast(v168) {"mode":"wrap"}
  ret(v169)
block b25(v163:readbuf,v164:mutbuf,v165:mutbuf,v166:u64,v167:u64)
  v170:u64 = const() {"value":0}
  jump b26(v163,v164,v165,v166,v167,v170,v170,v170)
block b26(v171:readbuf,v172:mutbuf,v173:mutbuf,v174:u64,v175:u64,v176:u64,v177:u64,v178:u64)
  v179:bool = compare.lt(v175,v174)
  branch v179 b27(v171,v172,v173,v174,v175,v176,v177,v178) b28(v171,v172,v173,v174,v176,v177,v178)
block b27(v180:readbuf,v181:mutbuf,v182:mutbuf,v183:u64,v184:u64,v185:u64,v186:u64,v187:u64)
  v196:usize = int.cast(v184) {"mode":"wrap"}
  v197:u8 = buffer.load(v180,v196)
  v198:u64 = int.cast(v197) {"mode":"wrap"}
  v199:u64 = const() {"value":34}
  v200:bool = compare.eq(v198,v199)
  branch v200 b29(v180,v181,v182,v183,v184,v185,v186,v187) b30(v180,v181,v182,v183,v184,v185,v186,v187,v198)
block b28(v188:readbuf,v189:mutbuf,v190:mutbuf,v191:u64,v193:u64,v194:u64,v195:u64)
  v847:u64 = const() {"value":0}
  v848:bool = compare.ne(v193,v847)
  branch v848 b72(v188,v189,v190) b73(v188,v189,v190,v191,v194,v195)
block b29(v201:readbuf,v202:mutbuf,v203:mutbuf,v204:u64,v205:u64,v206:u64,v207:u64,v208:u64)
  v219:u64 = const() {"value":1}
  v220:u64 = int.add.wrap(v205,v219)
  v221:u64 = call(v201,v220) {"function":"f3"}
  v222:bool = compare.eq(v221,v204)
  branch v222 b31(v201,v202,v203) b32(v201,v202,v203,v204,v206,v207,v208,v220,v221)
block b30(v210:readbuf,v211:mutbuf,v212:mutbuf,v213:u64,v214:u64,v215:u64,v216:u64,v217:u64,v218:u64)
  v746:u64 = const() {"value":123}
  v747:bool = compare.eq(v218,v746)
  v748:u64 = const() {"value":91}
  v749:bool = compare.eq(v218,v748)
  v750:bool = bool.or(v747,v749)
  branch v750 b63(v210,v211,v212,v213,v214,v215,v216,v217) b64(v210,v211,v212,v213,v214,v215,v216,v217,v218)
block b31(v223:readbuf,v224:mutbuf,v225:mutbuf)
  v245:u64 = const() {"value":0}
  v246:u32 = int.cast(v245) {"mode":"wrap"}
  ret(v246)
block b32(v234:readbuf,v235:mutbuf,v236:mutbuf,v237:u64,v239:u64,v240:u64,v241:u64,v243:u64,v244:u64)
  v247:u64 = const() {"value":1}
  v248:u64 = int.add.wrap(v244,v247)
  v249:u64 = call(v234,v248) {"function":"f2"}
  v250:bool = compare.lt(v249,v237)
  branch v250 b33(v234,v235,v236,v237,v249,v239,v240,v241,v243,v244) b34(v234,v235,v236,v237,v249,v239,v240,v241,v243,v244,v250)
block b33(v251:readbuf,v252:mutbuf,v253:mutbuf,v254:u64,v255:u64,v256:u64,v257:u64,v258:u64,v260:u64,v261:u64)
  v275:usize = int.cast(v255) {"mode":"wrap"}
  v276:u8 = buffer.load(v251,v275)
  v277:u64 = int.cast(v276) {"mode":"wrap"}
  v278:u64 = const() {"value":58}
  v279:bool = compare.eq(v277,v278)
  jump b34(v251,v252,v253,v254,v255,v256,v257,v258,v260,v261,v279)
block b34(v263:readbuf,v264:mutbuf,v265:mutbuf,v266:u64,v267:u64,v268:u64,v269:u64,v270:u64,v272:u64,v273:u64,v274:bool)
  branch v274 b35(v263,v264,v265,v266,v267,v268,v269,v270,v272,v273) b26(v263,v264,v265,v266,v267,v268,v269,v270)
block b35(v280:readbuf,v281:mutbuf,v282:mutbuf,v283:u64,v284:u64,v285:u64,v286:u64,v287:u64,v289:u64,v290:u64)
  v302:u64 = const() {"value":1}
  v303:bool = compare.eq(v285,v302)
  branch v303 b37(v280,v281,v282,v283,v284,v285,v286,v287,v289,v290) b38(v280,v281,v282,v283,v284,v285,v286,v287,v289,v290,v303)
block b37(v304:readbuf,v305:mutbuf,v306:mutbuf,v307:u64,v308:u64,v309:u64,v310:u64,v311:u64,v313:u64,v314:u64)
  v328:u64 = call(v304,v313,v314) {"function":"f4"}
  v329:u64 = const() {"value":0}
  v330:bool = compare.ne(v328,v329)
  jump b38(v304,v305,v306,v307,v308,v309,v310,v311,v313,v314,v330)
block b38(v316:readbuf,v317:mutbuf,v318:mutbuf,v319:u64,v320:u64,v321:u64,v322:u64,v323:u64,v325:u64,v326:u64,v327:bool)
  v331:u64 = const() {"value":1}
  v332:u64 = const() {"value":0}
  v333:u64 = select(v327,v331,v332)
  v334:u64 = call(v316,v325,v326) {"function":"f5"}
  v335:bool = compare.ne(v333,v332)
  v336:bool = compare.ne(v334,v332)
  v337:bool = bool.or(v335,v336)
  branch v337 b39(v316,v317,v318,v319,v320,v321,v322,v323,v333) b26(v316,v317,v318,v319,v320,v321,v322,v323)
block b39(v338:readbuf,v339:mutbuf,v340:mutbuf,v341:u64,v342:u64,v343:u64,v344:u64,v345:u64,v349:u64)
  v364:u64 = const() {"value":1}
  v365:u64 = int.add.wrap(v342,v364)
  v366:u64 = call(v338,v365) {"function":"f2"}
  v367:bool = compare.eq(v366,v341)
  branch v367 b42(v338,v339,v340,v341,v343,v344,v345,v349,v366,v367) b41(v338,v339,v340,v341,v343,v344,v345,v349,v366)
block b41(v368:readbuf,v369:mutbuf,v370:mutbuf,v371:u64,v373:u64,v374:u64,v375:u64,v379:u64,v381:u64)
  v398:usize = int.cast(v381) {"mode":"wrap"}
  v399:u8 = buffer.load(v368,v398)
  v400:u64 = int.cast(v399) {"mode":"wrap"}
  v401:u64 = const() {"value":34}
  v402:bool = compare.ne(v400,v401)
  jump b42(v368,v369,v370,v371,v373,v374,v375,v379,v381,v402)
block b42(v383:readbuf,v384:mutbuf,v385:mutbuf,v386:u64,v388:u64,v389:u64,v390:u64,v394:u64,v396:u64,v397:bool)
  branch v397 b43(v383,v384,v385) b44(v383,v384,v385,v386,v388,v389,v390,v394,v396)
block b43(v403:readbuf,v404:mutbuf,v405:mutbuf)
  v431:u64 = const() {"value":0}
  v432:u32 = int.cast(v431) {"mode":"wrap"}
  ret(v432)
block b44(v417:readbuf,v418:mutbuf,v419:mutbuf,v420:u64,v422:u64,v423:u64,v424:u64,v428:u64,v430:u64)
  v433:u64 = const() {"value":1}
  v434:u64 = int.add.wrap(v430,v433)
  v435:u64 = call(v417,v434) {"function":"f3"}
  v436:bool = compare.eq(v435,v420)
  branch v436 b45(v417,v418,v419) b46(v417,v418,v419,v420,v422,v423,v424,v435,v428,v430)
block b45(v437:readbuf,v438:mutbuf,v439:mutbuf)
  v465:u64 = const() {"value":0}
  v466:u32 = int.cast(v465) {"mode":"wrap"}
  ret(v466)
block b46(v451:readbuf,v452:mutbuf,v453:mutbuf,v454:u64,v456:u64,v457:u64,v458:u64,v461:u64,v462:u64,v464:u64)
  v467:u64 = const() {"value":0}
  v468:bool = compare.ne(v462,v467)
  branch v468 b47(v451,v452,v453,v454,v456,v457,v458,v461,v464) b48(v451,v452,v453,v454,v456,v457,v458,v461,v464)
block b47(v469:readbuf,v470:mutbuf,v471:mutbuf,v472:u64,v474:u64,v475:u64,v476:u64,v479:u64,v482:u64)
  v497:u64 = const() {"value":0}
  v498:bool = compare.ne(v475,v497)
  v499:u64 = const() {"value":1}
  v500:u64 = int.add.wrap(v482,v499)
  v501:bool = compare.le(v479,v500)
  v502:bool = bool.or(v498,v501)
  branch v502 b49(v469,v470,v471) b50(v469,v470,v471,v472,v474,v476,v479,v482)
block b48(v483:readbuf,v484:mutbuf,v485:mutbuf,v486:u64,v488:u64,v489:u64,v490:u64,v493:u64,v496:u64)
  v700:u64 = const() {"value":1}
  v701:u64 = int.add.wrap(v496,v700)
  v702:u64 = call(v483,v701,v493) {"function":"f6"}
  v703:u64 = const() {"value":0}
  v704:bool = compare.ne(v702,v703)
  v705:u64 = select(v704,v700,v490)
  jump b60(v483,v484,v485,v486,v488,v489,v705,v493)
block b49(v503:readbuf,v504:mutbuf,v505:mutbuf)
  v531:u64 = const() {"value":0}
  v532:u32 = int.cast(v531) {"mode":"wrap"}
  ret(v532)
block b50(v517:readbuf,v518:mutbuf,v519:mutbuf,v520:u64,v522:u64,v524:u64,v527:u64,v530:u64)
  v533:u64 = const() {"value":1}
  v534:u64 = int.sub.wrap(v527,v533)
  v535:usize = int.cast(v534) {"mode":"wrap"}
  v536:u8 = buffer.load(v517,v535)
  v537:u64 = int.cast(v536) {"mode":"wrap"}
  v538:u64 = const() {"value":49}
  v539:bool = compare.lt(v537,v538)
  v540:u64 = const() {"value":57}
  v541:bool = compare.gt(v537,v540)
  v542:bool = bool.or(v539,v541)
  branch v542 b51(v517,v518,v519) b52(v517,v518,v519,v520,v522,v524,v527,v530,v537)
block b51(v543:readbuf,v544:mutbuf,v545:mutbuf)
  v573:u64 = const() {"value":0}
  v574:u32 = int.cast(v573) {"mode":"wrap"}
  ret(v574)
block b52(v558:readbuf,v559:mutbuf,v560:mutbuf,v561:u64,v563:u64,v565:u64,v568:u64,v571:u64,v572:u64)
  v575:u64 = const() {"value":1}
  v576:u64 = int.add.wrap(v571,v575)
  v577:u64 = int.sub.wrap(v568,v575)
  v578:u64 = call(v558,v576,v577) {"function":"f9"}
  v579:u64 = const() {"value":0}
  v580:bool = compare.ne(v578,v579)
  branch v580 b53(v558,v559,v560,v561,v563,v565,v568) b54(v558,v559,v560,v561,v563,v565,v568,v571,v572)
block b53(v581:readbuf,v582:mutbuf,v583:mutbuf,v584:u64,v586:u64,v588:u64,v591:u64)
  v611:u64 = const() {"value":1}
  jump b60(v581,v582,v583,v584,v586,v611,v588,v591)
block b54(v596:readbuf,v597:mutbuf,v598:mutbuf,v599:u64,v601:u64,v603:u64,v606:u64,v609:u64,v610:u64)
  v612:u64 = const() {"value":1}
  v613:u64 = int.add.wrap(v609,v612)
  v614:u64 = int.sub.wrap(v606,v612)
  v615:u64 = call(v596,v613,v614) {"function":"f10"}
  v616:u64 = const() {"value":0}
  v617:bool = compare.ne(v615,v616)
  branch v617 b55(v596,v597,v598,v599,v601,v603,v606,v610) b56(v596,v597,v598,v599,v601,v603,v606,v617)
block b55(v618:readbuf,v619:mutbuf,v620:mutbuf,v621:u64,v623:u64,v625:u64,v628:u64,v632:u64)
  v650:u64 = const() {"value":51}
  v651:bool = compare.le(v632,v650)
  jump b56(v618,v619,v620,v621,v623,v625,v628,v651)
block b56(v634:readbuf,v635:mutbuf,v636:mutbuf,v637:u64,v639:u64,v641:u64,v644:u64,v649:bool)
  branch v649 b57(v634,v635,v636,v637,v639,v641,v644) b58(v634,v635,v636)
block b57(v652:readbuf,v653:mutbuf,v654:mutbuf,v655:u64,v657:u64,v659:u64,v662:u64)
  v682:u64 = const() {"value":2}
  jump b60(v652,v653,v654,v655,v657,v682,v659,v662)
block b58(v667:readbuf,v668:mutbuf,v669:mutbuf)
  v683:u64 = const() {"value":0}
  v684:u32 = int.cast(v683) {"mode":"wrap"}
  ret(v684)
block b60(v706:readbuf,v707:mutbuf,v708:mutbuf,v709:u64,v711:u64,v712:u64,v713:u64,v716:u64)
  v720:u64 = const() {"value":1}
  v721:u64 = int.add.wrap(v716,v720)
  jump b26(v706,v707,v708,v709,v721,v711,v712,v713)
block b63(v751:readbuf,v752:mutbuf,v753:mutbuf,v754:u64,v755:u64,v756:u64,v757:u64,v758:u64)
  v769:u64 = const() {"value":1}
  v770:u64 = int.add.wrap(v756,v769)
  jump b70(v751,v752,v753,v754,v755,v770,v757,v758)
block b64(v760:readbuf,v761:mutbuf,v762:mutbuf,v763:u64,v764:u64,v765:u64,v766:u64,v767:u64,v768:u64)
  v771:u64 = const() {"value":125}
  v772:bool = compare.eq(v768,v771)
  v773:u64 = const() {"value":93}
  v774:bool = compare.eq(v768,v773)
  v775:bool = bool.or(v772,v774)
  branch v775 b65(v760,v761,v762,v763,v764,v765,v766,v767) b70(v760,v761,v762,v763,v764,v765,v766,v767)
block b65(v776:readbuf,v777:mutbuf,v778:mutbuf,v779:u64,v780:u64,v781:u64,v782:u64,v783:u64)
  v794:u64 = const() {"value":0}
  v795:bool = compare.eq(v781,v794)
  branch v795 b67(v776,v777,v778) b68(v776,v777,v778,v779,v780,v781,v782,v783)
block b67(v796:readbuf,v797:mutbuf,v798:mutbuf)
  v814:u64 = const() {"value":0}
  v815:u32 = int.cast(v814) {"mode":"wrap"}
  ret(v815)
block b68(v805:readbuf,v806:mutbuf,v807:mutbuf,v808:u64,v809:u64,v810:u64,v811:u64,v812:u64)
  v816:u64 = const() {"value":1}
  v817:u64 = int.sub.wrap(v810,v816)
  jump b70(v805,v806,v807,v808,v809,v817,v811,v812)
block b70(v827:readbuf,v828:mutbuf,v829:mutbuf,v830:u64,v831:u64,v832:u64,v833:u64,v834:u64)
  v836:u64 = const() {"value":1}
  v837:u64 = int.add.wrap(v831,v836)
  jump b26(v827,v828,v829,v830,v837,v832,v833,v834)
block b72(v849:readbuf,v850:mutbuf,v851:mutbuf)
  v865:u64 = const() {"value":0}
  v866:u32 = int.cast(v865) {"mode":"wrap"}
  ret(v866)
block b73(v857:readbuf,v858:mutbuf,v859:mutbuf,v860:u64,v863:u64,v864:u64)
  v867:u64 = const() {"value":2}
  v868:bool = compare.eq(v863,v867)
  branch v868 b74(v857,v858,v859,v860,v864) b75(v857,v858,v859,v863)
block b74(v869:readbuf,v870:mutbuf,v871:mutbuf,v872:u64,v876:u64)
  v885:u64 = const() {"value":131072}
  v886:bool = compare.gt(v872,v885)
  branch v886 b76(v869,v870,v871) b77(v869,v870,v871,v876)
block b75(v877:readbuf,v878:mutbuf,v879:mutbuf,v883:u64)
  v912:u64 = const() {"value":1}
  v913:bool = compare.eq(v883,v912)
  v914:u32 = int.cast(v912) {"mode":"wrap"}
  v915:u64 = const() {"value":0}
  v916:u32 = int.cast(v915) {"mode":"wrap"}
  v917:u32 = select(v913,v914,v916)
  ret(v917)
block b76(v887:readbuf,v888:mutbuf,v889:mutbuf)
  v903:u64 = const() {"value":0}
  v904:u32 = int.cast(v903) {"mode":"wrap"}
  ret(v904)
block b77(v895:readbuf,v896:mutbuf,v897:mutbuf,v902:u64)
  v905:u64 = const() {"value":1}
  v906:bool = compare.eq(v902,v905)
  v907:u64 = const() {"value":3}
  v908:u32 = int.cast(v907) {"mode":"wrap"}
  v909:u64 = const() {"value":2}
  v910:u32 = int.cast(v909) {"mode":"wrap"}
  v911:u32 = select(v906,v908,v910)
  ret(v911)
end
fn f1(v0:readbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf)
  v1:u64 = const() {"value":0}
  jump b1(v0,v1)
block b1(v2:readbuf,v3:u64)
  v4:usize = buffer.len(v2)
  v5:u64 = int.cast(v4) {"mode":"wrap"}
  v6:bool = compare.lt(v3,v5)
  branch v6 b2(v2,v3) b3(v2,v3,v6)
block b2(v7:readbuf,v8:u64)
  v13:usize = int.cast(v8) {"mode":"wrap"}
  v14:u8 = buffer.load(v7,v13)
  v15:u64 = int.cast(v14) {"mode":"wrap"}
  v16:u64 = const() {"value":10}
  v17:bool = compare.ne(v15,v16)
  jump b3(v7,v8,v17)
block b3(v10:readbuf,v11:u64,v12:bool)
  branch v12 b4(v10,v11) b5(v10,v11)
block b4(v18:readbuf,v19:u64)
  v22:u64 = const() {"value":1}
  v23:u64 = int.add.wrap(v19,v22)
  jump b1(v18,v23)
block b5(v20:readbuf,v21:u64)
  v24:u64 = const() {"value":8}
  v25:u64 = int.add.wrap(v21,v24)
  v26:usize = buffer.len(v20)
  v27:u64 = int.cast(v26) {"mode":"wrap"}
  v28:bool = compare.gt(v25,v27)
  branch v28 b7(v20,v21,v28) b6(v20,v21)
block b6(v29:readbuf,v30:u64)
  v35:usize = int.cast(v30) {"mode":"wrap"}
  v36:u64 = buffer.load.u64.le(v29,v35)
  v37:u64 = const() {"value":4294967295}
  v38:u64 = bit.and(v36,v37)
  v39:u64 = const() {"value":544105994}
  v40:bool = compare.ne(v38,v39)
  jump b7(v29,v30,v40)
block b7(v32:readbuf,v33:u64,v34:bool)
  branch v34 b8(v32) b9(v32,v33)
block b8(v41:readbuf)
  v45:u64 = const() {"value":0}
  ret(v45)
block b9(v43:readbuf,v44:u64)
  v46:u64 = const() {"value":4}
  v47:u64 = int.add.wrap(v44,v46)
  v48:u64 = const() {"value":0}
  jump b10(v43,v47,v48)
block b10(v49:readbuf,v50:u64,v51:u64)
  v52:u64 = const() {"value":8}
  v53:u64 = int.add.wrap(v50,v52)
  v54:usize = buffer.len(v49)
  v55:u64 = int.cast(v54) {"mode":"wrap"}
  v56:bool = compare.le(v53,v55)
  branch v56 b11(v49,v50,v51) b12(v49,v50,v51,v56)
block b11(v57:readbuf,v58:u64,v59:u64)
  v65:usize = int.cast(v58) {"mode":"wrap"}
  v66:u8 = buffer.load(v57,v65)
  v67:u64 = int.cast(v66) {"mode":"wrap"}
  v68:u64 = const() {"value":10}
  v69:bool = compare.ne(v67,v68)
  jump b12(v57,v58,v59,v69)
block b12(v61:readbuf,v62:u64,v63:u64,v64:bool)
  branch v64 b13(v61,v62,v63) b14(v61)
block b13(v70:readbuf,v71:u64,v72:u64)
  v76:usize = int.cast(v71) {"mode":"wrap"}
  v77:u64 = buffer.load.u64.le(v70,v76)
  v78:u64 = const() {"value":0}
  v79:bool = compare.eq(v72,v78)
  v80:u64 = const() {"value":7382915347414086202}
  v81:bool = compare.eq(v77,v80)
  v82:bool = bool.and(v79,v81)
  branch v82 b15(v70,v71) b16(v70,v71,v72,v77)
block b14(v73:readbuf)
  v130:u64 = const() {"value":0}
  ret(v130)
block b15(v83:readbuf,v84:u64)
  v91:u64 = const() {"value":1}
  jump b22(v83,v84,v91)
block b16(v87:readbuf,v88:u64,v89:u64,v90:u64)
  v92:u64 = const() {"value":1}
  v93:bool = compare.eq(v89,v92)
  v94:u64 = const() {"value":3199373651014413626}
  v95:bool = compare.eq(v90,v94)
  v96:bool = bool.and(v93,v95)
  branch v96 b17(v87,v88) b18(v87,v88,v89,v90)
block b17(v97:readbuf,v98:u64)
  v105:u64 = const() {"value":2}
  jump b22(v97,v98,v105)
block b18(v101:readbuf,v102:u64,v103:u64,v104:u64)
  v106:u64 = const() {"value":2}
  v107:bool = compare.eq(v103,v106)
  v108:u64 = const() {"value":2983200868900629818}
  v109:bool = compare.eq(v104,v108)
  v110:bool = bool.and(v107,v109)
  branch v110 b19(v101) b22(v101,v102,v103)
block b19(v111:readbuf)
  v119:u64 = const() {"value":1}
  ret(v119)
block b22(v124:readbuf,v125:u64,v126:u64)
  v128:u64 = const() {"value":1}
  v129:u64 = int.add.wrap(v125,v128)
  jump b10(v124,v129,v126)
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
  v14:u64 = const() {"value":32}
  v15:bool = compare.ne(v13,v14)
  v16:u64 = const() {"value":10}
  v17:bool = compare.ne(v13,v16)
  v18:bool = bool.and(v15,v17)
  v19:u64 = const() {"value":13}
  v20:bool = compare.ne(v13,v19)
  v21:bool = bool.and(v18,v20)
  v22:u64 = const() {"value":9}
  v23:bool = compare.ne(v13,v22)
  v24:bool = bool.and(v21,v23)
  branch v24 b4(v7,v8) b5(v7,v8)
block b3(v9:readbuf,v10:u64)
  ret(v10)
block b4(v25:readbuf,v26:u64)
  ret(v26)
block b5(v28:readbuf,v29:u64)
  v31:u64 = const() {"value":1}
  v32:u64 = int.add.wrap(v29,v31)
  jump b1(v28,v32)
end
fn f3(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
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
  v14:u64 = const() {"value":34}
  v15:bool = compare.eq(v13,v14)
  branch v15 b4(v7,v8) b5(v7,v8,v13)
block b3(v9:readbuf,v10:u64)
  ret(v10)
block b4(v16:readbuf,v17:u64)
  ret(v17)
block b5(v19:readbuf,v20:u64,v21:u64)
  v22:u64 = const() {"value":92}
  v23:bool = compare.eq(v21,v22)
  v24:u64 = const() {"value":32}
  v25:bool = compare.lt(v21,v24)
  v26:bool = bool.or(v23,v25)
  branch v26 b6(v19) b7(v19,v20)
block b6(v27:readbuf)
  v33:usize = buffer.len(v27)
  v34:u64 = int.cast(v33) {"mode":"wrap"}
  ret(v34)
block b7(v30:readbuf,v31:u64)
  v35:u64 = const() {"value":1}
  v36:u64 = int.add.wrap(v31,v35)
  jump b1(v30,v36)
end
fn f4(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:u64 = int.sub.wrap(v2,v1)
  v4:u64 = const() {"value":6}
  v5:bool = compare.ne(v3,v4)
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
  v18:u64 = const() {"value":115}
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
  v32:u64 = const() {"value":99}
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
  v46:u64 = const() {"value":104}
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
  v60:u64 = const() {"value":101}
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
  v74:u64 = const() {"value":109}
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
  v88:u64 = const() {"value":97}
  v89:bool = compare.ne(v87,v88)
  v90:u64 = const() {"value":0}
  v91:u64 = const() {"value":1}
  v92:u64 = select(v89,v90,v91)
  ret(v92)
end
fn f5(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:u64 = int.sub.wrap(v2,v1)
  v4:u64 = const() {"value":4}
  v5:bool = compare.ne(v3,v4)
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
  v18:u64 = const() {"value":107}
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
  v46:u64 = const() {"value":110}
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
  v60:u64 = const() {"value":100}
  v61:bool = compare.ne(v59,v60)
  v62:u64 = const() {"value":0}
  v63:u64 = const() {"value":1}
  v64:u64 = select(v61,v62,v63)
  ret(v64)
end
fn f6(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:u64 = int.sub.wrap(v2,v1)
  v4:u64 = const() {"value":4}
  v5:bool = compare.ne(v3,v4)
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
  v18:u64 = const() {"value":116}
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
  v32:u64 = const() {"value":97}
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
  v46:u64 = const() {"value":115}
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
  v60:u64 = const() {"value":107}
  v61:bool = compare.ne(v59,v60)
  v62:u64 = const() {"value":0}
  v63:u64 = const() {"value":1}
  v64:u64 = select(v61,v62,v63)
  ret(v64)
end
fn f7(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:u64 = int.sub.wrap(v2,v1)
  v4:u64 = const() {"value":10}
  v5:bool = compare.ne(v3,v4)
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
  v146:u64 = const() {"value":0}
  v147:u64 = const() {"value":1}
  v148:u64 = select(v145,v146,v147)
  ret(v148)
end
fn f8(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:u64 = int.sub.wrap(v2,v1)
  v4:u64 = const() {"value":10}
  v5:bool = compare.ne(v3,v4)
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
  v144:u64 = const() {"value":50}
  v145:bool = compare.ne(v143,v144)
  v146:u64 = const() {"value":0}
  v147:u64 = const() {"value":1}
  v148:u64 = select(v145,v146,v147)
  ret(v148)
end
fn f9(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:u64 = int.sub.wrap(v2,v1)
  v4:u64 = const() {"value":19}
  v5:bool = compare.ne(v3,v4)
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
  v32:u64 = const() {"value":101}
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
  v46:u64 = const() {"value":112}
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
  v60:u64 = const() {"value":116}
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
  v88:u64 = const() {"value":46}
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
  v102:u64 = const() {"value":104}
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
  v116:u64 = const() {"value":105}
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
  v130:u64 = const() {"value":97}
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
  v144:u64 = const() {"value":46}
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
  v158:u64 = const() {"value":112}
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
  v172:u64 = const() {"value":114}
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
  v186:u64 = const() {"value":111}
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
  v200:u64 = const() {"value":103}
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
  v214:u64 = const() {"value":114}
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
  v242:u64 = const() {"value":109}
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
  v256:u64 = const() {"value":46}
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
  v270:u64 = const() {"value":118}
  v271:bool = compare.ne(v269,v270)
  v272:u64 = const() {"value":0}
  v273:u64 = const() {"value":1}
  v274:u64 = select(v271,v272,v273)
  ret(v274)
end
fn f10(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:u64 = int.sub.wrap(v2,v1)
  v4:u64 = const() {"value":21}
  v5:bool = compare.ne(v3,v4)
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
  v32:u64 = const() {"value":101}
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
  v46:u64 = const() {"value":112}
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
  v60:u64 = const() {"value":116}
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
  v88:u64 = const() {"value":46}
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
  v102:u64 = const() {"value":104}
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
  v116:u64 = const() {"value":105}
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
  v130:u64 = const() {"value":97}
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
  v144:u64 = const() {"value":46}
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
  v158:u64 = const() {"value":99}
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
  v172:u64 = const() {"value":111}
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
  v186:u64 = const() {"value":109}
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
  v214:u64 = const() {"value":111}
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
  v228:u64 = const() {"value":115}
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
  v242:u64 = const() {"value":105}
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
  v256:u64 = const() {"value":116}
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
  v270:u64 = const() {"value":101}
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
  v284:u64 = const() {"value":46}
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
  v298:u64 = const() {"value":118}
  v299:bool = compare.ne(v297,v298)
  v300:u64 = const() {"value":0}
  v301:u64 = const() {"value":1}
  v302:u64 = select(v299,v300,v301)
  ret(v302)
end
