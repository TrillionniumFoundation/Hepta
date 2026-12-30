hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":2}
  v6:bool = compare.lt(v4,v5)
  branch v6 b2(v0,v1,v2,v4,v6) b1(v0,v1,v2,v4)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf,v10:u64)
  v17:u64 = const() {"value":4194304}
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
  v57:u64 = const() {"value":1048576}
  v58:bool = compare.gt(v54,v57)
  branch v58 b9(v51,v52,v53) b10(v51,v52,v53,v54)
block b9(v59:readbuf,v60:mutbuf,v61:mutbuf)
  v67:u64 = call(v59,v60) {"function":"f10"}
  v68:u64 = const() {"value":9}
  v69:bool = compare.eq(v67,v68)
  v70:u64 = const() {"value":6}
  v71:u32 = int.cast(v70) {"mode":"wrap"}
  v72:u64 = const() {"value":0}
  v73:u32 = int.cast(v72) {"mode":"wrap"}
  v74:u32 = select(v69,v71,v73)
  ret(v74)
block b10(v63:readbuf,v64:mutbuf,v65:mutbuf,v66:u64)
  v75:u64 = const() {"value":10}
  v76:bool = compare.gt(v66,v75)
  branch v76 b11(v63,v64,v65,v66) b21(v63,v64,v65,v66)
block b11(v77:readbuf,v78:mutbuf,v79:mutbuf,v80:u64)
  v85:u64 = const() {"value":0}
  v86:u64 = const() {"value":10}
  v87:u64 = call(v77,v85,v86) {"function":"f17"}
  v88:bool = compare.ne(v87,v85)
  branch v88 b13(v77,v78,v79,v80) b14(v77,v78,v79,v80,v88)
block b13(v89:readbuf,v90:mutbuf,v91:mutbuf,v92:u64)
  v99:u64 = call(v89) {"function":"f11"}
  v100:u64 = const() {"value":1}
  v101:bool = compare.eq(v99,v100)
  jump b14(v89,v90,v91,v92,v101)
block b14(v94:readbuf,v95:mutbuf,v96:mutbuf,v97:u64,v98:bool)
  branch v98 b15(v94,v95,v96) b16(v94,v95,v96,v97)
block b15(v102:readbuf,v103:mutbuf,v104:mutbuf)
  v110:u64 = call(v102,v104) {"function":"f9"}
  v111:u32 = int.cast(v110) {"mode":"wrap"}
  ret(v111)
block b16(v106:readbuf,v107:mutbuf,v108:mutbuf,v109:u64)
  v112:u64 = const() {"value":0}
  v113:u64 = const() {"value":10}
  v114:u64 = call(v106,v112,v113) {"function":"f17"}
  v115:bool = compare.ne(v114,v112)
  branch v115 b18(v106,v107,v108,v109,v115) b17(v106,v107,v108,v109)
block b17(v116:readbuf,v117:mutbuf,v118:mutbuf,v119:u64)
  v126:u64 = const() {"value":0}
  v127:u64 = const() {"value":10}
  v128:u64 = call(v116,v126,v127) {"function":"f18"}
  v129:bool = compare.ne(v128,v126)
  jump b18(v116,v117,v118,v119,v129)
block b18(v121:readbuf,v122:mutbuf,v123:mutbuf,v124:u64,v125:bool)
  branch v125 b19(v121,v122,v123) b21(v121,v122,v123,v124)
block b19(v130:readbuf,v131:mutbuf,v132:mutbuf)
  v138:u64 = const() {"value":4}
  v139:u32 = int.cast(v138) {"mode":"wrap"}
  ret(v139)
block b21(v140:readbuf,v141:mutbuf,v142:mutbuf,v143:u64)
  v144:u64 = const() {"value":262144}
  v145:bool = compare.gt(v143,v144)
  branch v145 b22(v140,v141,v142) b23(v140,v141,v142,v143)
block b22(v146:readbuf,v147:mutbuf,v148:mutbuf)
  v154:u64 = const() {"value":0}
  v155:u32 = int.cast(v154) {"mode":"wrap"}
  ret(v155)
block b23(v150:readbuf,v151:mutbuf,v152:mutbuf,v153:u64)
  v156:u64 = const() {"value":0}
  v157:u64 = call(v150,v156) {"function":"f12"}
  v158:bool = compare.eq(v157,v153)
  branch v158 b25(v150,v151,v152,v153,v157,v158) b24(v150,v151,v152,v153,v157)
block b24(v159:readbuf,v160:mutbuf,v161:mutbuf,v162:u64,v163:u64)
  v171:usize = int.cast(v163) {"mode":"wrap"}
  v172:u8 = buffer.load(v159,v171)
  v173:u64 = int.cast(v172) {"mode":"wrap"}
  v174:u64 = const() {"value":123}
  v175:bool = compare.ne(v173,v174)
  jump b25(v159,v160,v161,v162,v163,v175)
block b25(v165:readbuf,v166:mutbuf,v167:mutbuf,v168:u64,v169:u64,v170:bool)
  branch v170 b26(v165,v166,v167) b27(v165,v166,v167,v168,v169)
block b26(v176:readbuf,v177:mutbuf,v178:mutbuf)
  v186:u64 = const() {"value":0}
  v187:u32 = int.cast(v186) {"mode":"wrap"}
  ret(v187)
block b27(v181:readbuf,v182:mutbuf,v183:mutbuf,v184:u64,v185:u64)
  v188:u64 = const() {"value":0}
  jump b28(v181,v182,v183,v184,v185,v188,v188,v188)
block b28(v189:readbuf,v190:mutbuf,v191:mutbuf,v192:u64,v193:u64,v194:u64,v195:u64,v196:u64)
  v197:bool = compare.lt(v193,v192)
  branch v197 b29(v189,v190,v191,v192,v193,v194,v195,v196) b30(v189,v190,v191,v192,v194,v195,v196)
block b29(v198:readbuf,v199:mutbuf,v200:mutbuf,v201:u64,v202:u64,v203:u64,v204:u64,v205:u64)
  v214:usize = int.cast(v202) {"mode":"wrap"}
  v215:u8 = buffer.load(v198,v214)
  v216:u64 = int.cast(v215) {"mode":"wrap"}
  v217:u64 = const() {"value":34}
  v218:bool = compare.eq(v216,v217)
  branch v218 b31(v198,v199,v200,v201,v202,v203,v204,v205) b32(v198,v199,v200,v201,v202,v203,v204,v205,v216)
block b30(v206:readbuf,v207:mutbuf,v208:mutbuf,v209:u64,v211:u64,v212:u64,v213:u64)
  v865:u64 = const() {"value":0}
  v866:bool = compare.ne(v211,v865)
  branch v866 b74(v206,v207,v208) b75(v206,v207,v208,v209,v212,v213)
block b31(v219:readbuf,v220:mutbuf,v221:mutbuf,v222:u64,v223:u64,v224:u64,v225:u64,v226:u64)
  v237:u64 = const() {"value":1}
  v238:u64 = int.add.wrap(v223,v237)
  v239:u64 = call(v219,v238) {"function":"f13"}
  v240:bool = compare.eq(v239,v222)
  branch v240 b33(v219,v220,v221) b34(v219,v220,v221,v222,v224,v225,v226,v238,v239)
block b32(v228:readbuf,v229:mutbuf,v230:mutbuf,v231:u64,v232:u64,v233:u64,v234:u64,v235:u64,v236:u64)
  v764:u64 = const() {"value":123}
  v765:bool = compare.eq(v236,v764)
  v766:u64 = const() {"value":91}
  v767:bool = compare.eq(v236,v766)
  v768:bool = bool.or(v765,v767)
  branch v768 b65(v228,v229,v230,v231,v232,v233,v234,v235) b66(v228,v229,v230,v231,v232,v233,v234,v235,v236)
block b33(v241:readbuf,v242:mutbuf,v243:mutbuf)
  v263:u64 = const() {"value":0}
  v264:u32 = int.cast(v263) {"mode":"wrap"}
  ret(v264)
block b34(v252:readbuf,v253:mutbuf,v254:mutbuf,v255:u64,v257:u64,v258:u64,v259:u64,v261:u64,v262:u64)
  v265:u64 = const() {"value":1}
  v266:u64 = int.add.wrap(v262,v265)
  v267:u64 = call(v252,v266) {"function":"f12"}
  v268:bool = compare.lt(v267,v255)
  branch v268 b35(v252,v253,v254,v255,v267,v257,v258,v259,v261,v262) b36(v252,v253,v254,v255,v267,v257,v258,v259,v261,v262,v268)
block b35(v269:readbuf,v270:mutbuf,v271:mutbuf,v272:u64,v273:u64,v274:u64,v275:u64,v276:u64,v278:u64,v279:u64)
  v293:usize = int.cast(v273) {"mode":"wrap"}
  v294:u8 = buffer.load(v269,v293)
  v295:u64 = int.cast(v294) {"mode":"wrap"}
  v296:u64 = const() {"value":58}
  v297:bool = compare.eq(v295,v296)
  jump b36(v269,v270,v271,v272,v273,v274,v275,v276,v278,v279,v297)
block b36(v281:readbuf,v282:mutbuf,v283:mutbuf,v284:u64,v285:u64,v286:u64,v287:u64,v288:u64,v290:u64,v291:u64,v292:bool)
  branch v292 b37(v281,v282,v283,v284,v285,v286,v287,v288,v290,v291) b28(v281,v282,v283,v284,v285,v286,v287,v288)
block b37(v298:readbuf,v299:mutbuf,v300:mutbuf,v301:u64,v302:u64,v303:u64,v304:u64,v305:u64,v307:u64,v308:u64)
  v320:u64 = const() {"value":1}
  v321:bool = compare.eq(v303,v320)
  branch v321 b39(v298,v299,v300,v301,v302,v303,v304,v305,v307,v308) b40(v298,v299,v300,v301,v302,v303,v304,v305,v307,v308,v321)
block b39(v322:readbuf,v323:mutbuf,v324:mutbuf,v325:u64,v326:u64,v327:u64,v328:u64,v329:u64,v331:u64,v332:u64)
  v346:u64 = call(v322,v331,v332) {"function":"f14"}
  v347:u64 = const() {"value":0}
  v348:bool = compare.ne(v346,v347)
  jump b40(v322,v323,v324,v325,v326,v327,v328,v329,v331,v332,v348)
block b40(v334:readbuf,v335:mutbuf,v336:mutbuf,v337:u64,v338:u64,v339:u64,v340:u64,v341:u64,v343:u64,v344:u64,v345:bool)
  v349:u64 = const() {"value":1}
  v350:u64 = const() {"value":0}
  v351:u64 = select(v345,v349,v350)
  v352:u64 = call(v334,v343,v344) {"function":"f15"}
  v353:bool = compare.ne(v351,v350)
  v354:bool = compare.ne(v352,v350)
  v355:bool = bool.or(v353,v354)
  branch v355 b41(v334,v335,v336,v337,v338,v339,v340,v341,v351) b28(v334,v335,v336,v337,v338,v339,v340,v341)
block b41(v356:readbuf,v357:mutbuf,v358:mutbuf,v359:u64,v360:u64,v361:u64,v362:u64,v363:u64,v367:u64)
  v382:u64 = const() {"value":1}
  v383:u64 = int.add.wrap(v360,v382)
  v384:u64 = call(v356,v383) {"function":"f12"}
  v385:bool = compare.eq(v384,v359)
  branch v385 b44(v356,v357,v358,v359,v361,v362,v363,v367,v384,v385) b43(v356,v357,v358,v359,v361,v362,v363,v367,v384)
block b43(v386:readbuf,v387:mutbuf,v388:mutbuf,v389:u64,v391:u64,v392:u64,v393:u64,v397:u64,v399:u64)
  v416:usize = int.cast(v399) {"mode":"wrap"}
  v417:u8 = buffer.load(v386,v416)
  v418:u64 = int.cast(v417) {"mode":"wrap"}
  v419:u64 = const() {"value":34}
  v420:bool = compare.ne(v418,v419)
  jump b44(v386,v387,v388,v389,v391,v392,v393,v397,v399,v420)
block b44(v401:readbuf,v402:mutbuf,v403:mutbuf,v404:u64,v406:u64,v407:u64,v408:u64,v412:u64,v414:u64,v415:bool)
  branch v415 b45(v401,v402,v403) b46(v401,v402,v403,v404,v406,v407,v408,v412,v414)
block b45(v421:readbuf,v422:mutbuf,v423:mutbuf)
  v449:u64 = const() {"value":0}
  v450:u32 = int.cast(v449) {"mode":"wrap"}
  ret(v450)
block b46(v435:readbuf,v436:mutbuf,v437:mutbuf,v438:u64,v440:u64,v441:u64,v442:u64,v446:u64,v448:u64)
  v451:u64 = const() {"value":1}
  v452:u64 = int.add.wrap(v448,v451)
  v453:u64 = call(v435,v452) {"function":"f13"}
  v454:bool = compare.eq(v453,v438)
  branch v454 b47(v435,v436,v437) b48(v435,v436,v437,v438,v440,v441,v442,v453,v446,v448)
block b47(v455:readbuf,v456:mutbuf,v457:mutbuf)
  v483:u64 = const() {"value":0}
  v484:u32 = int.cast(v483) {"mode":"wrap"}
  ret(v484)
block b48(v469:readbuf,v470:mutbuf,v471:mutbuf,v472:u64,v474:u64,v475:u64,v476:u64,v479:u64,v480:u64,v482:u64)
  v485:u64 = const() {"value":0}
  v486:bool = compare.ne(v480,v485)
  branch v486 b49(v469,v470,v471,v472,v474,v475,v476,v479,v482) b50(v469,v470,v471,v472,v474,v475,v476,v479,v482)
block b49(v487:readbuf,v488:mutbuf,v489:mutbuf,v490:u64,v492:u64,v493:u64,v494:u64,v497:u64,v500:u64)
  v515:u64 = const() {"value":0}
  v516:bool = compare.ne(v493,v515)
  v517:u64 = const() {"value":1}
  v518:u64 = int.add.wrap(v500,v517)
  v519:bool = compare.le(v497,v518)
  v520:bool = bool.or(v516,v519)
  branch v520 b51(v487,v488,v489) b52(v487,v488,v489,v490,v492,v494,v497,v500)
block b50(v501:readbuf,v502:mutbuf,v503:mutbuf,v504:u64,v506:u64,v507:u64,v508:u64,v511:u64,v514:u64)
  v718:u64 = const() {"value":1}
  v719:u64 = int.add.wrap(v514,v718)
  v720:u64 = call(v501,v719,v511) {"function":"f16"}
  v721:u64 = const() {"value":0}
  v722:bool = compare.ne(v720,v721)
  v723:u64 = select(v722,v718,v508)
  jump b62(v501,v502,v503,v504,v506,v507,v723,v511)
block b51(v521:readbuf,v522:mutbuf,v523:mutbuf)
  v549:u64 = const() {"value":0}
  v550:u32 = int.cast(v549) {"mode":"wrap"}
  ret(v550)
block b52(v535:readbuf,v536:mutbuf,v537:mutbuf,v538:u64,v540:u64,v542:u64,v545:u64,v548:u64)
  v551:u64 = const() {"value":1}
  v552:u64 = int.sub.wrap(v545,v551)
  v553:usize = int.cast(v552) {"mode":"wrap"}
  v554:u8 = buffer.load(v535,v553)
  v555:u64 = int.cast(v554) {"mode":"wrap"}
  v556:u64 = const() {"value":49}
  v557:bool = compare.lt(v555,v556)
  v558:u64 = const() {"value":57}
  v559:bool = compare.gt(v555,v558)
  v560:bool = bool.or(v557,v559)
  branch v560 b53(v535,v536,v537) b54(v535,v536,v537,v538,v540,v542,v545,v548,v555)
block b53(v561:readbuf,v562:mutbuf,v563:mutbuf)
  v591:u64 = const() {"value":0}
  v592:u32 = int.cast(v591) {"mode":"wrap"}
  ret(v592)
block b54(v576:readbuf,v577:mutbuf,v578:mutbuf,v579:u64,v581:u64,v583:u64,v586:u64,v589:u64,v590:u64)
  v593:u64 = const() {"value":1}
  v594:u64 = int.add.wrap(v589,v593)
  v595:u64 = int.sub.wrap(v586,v593)
  v596:u64 = call(v576,v594,v595) {"function":"f19"}
  v597:u64 = const() {"value":0}
  v598:bool = compare.ne(v596,v597)
  branch v598 b55(v576,v577,v578,v579,v581,v583,v586) b56(v576,v577,v578,v579,v581,v583,v586,v589,v590)
block b55(v599:readbuf,v600:mutbuf,v601:mutbuf,v602:u64,v604:u64,v606:u64,v609:u64)
  v629:u64 = const() {"value":1}
  jump b62(v599,v600,v601,v602,v604,v629,v606,v609)
block b56(v614:readbuf,v615:mutbuf,v616:mutbuf,v617:u64,v619:u64,v621:u64,v624:u64,v627:u64,v628:u64)
  v630:u64 = const() {"value":1}
  v631:u64 = int.add.wrap(v627,v630)
  v632:u64 = int.sub.wrap(v624,v630)
  v633:u64 = call(v614,v631,v632) {"function":"f20"}
  v634:u64 = const() {"value":0}
  v635:bool = compare.ne(v633,v634)
  branch v635 b57(v614,v615,v616,v617,v619,v621,v624,v628) b58(v614,v615,v616,v617,v619,v621,v624,v635)
block b57(v636:readbuf,v637:mutbuf,v638:mutbuf,v639:u64,v641:u64,v643:u64,v646:u64,v650:u64)
  v668:u64 = const() {"value":51}
  v669:bool = compare.le(v650,v668)
  jump b58(v636,v637,v638,v639,v641,v643,v646,v669)
block b58(v652:readbuf,v653:mutbuf,v654:mutbuf,v655:u64,v657:u64,v659:u64,v662:u64,v667:bool)
  branch v667 b59(v652,v653,v654,v655,v657,v659,v662) b60(v652,v653,v654)
block b59(v670:readbuf,v671:mutbuf,v672:mutbuf,v673:u64,v675:u64,v677:u64,v680:u64)
  v700:u64 = const() {"value":2}
  jump b62(v670,v671,v672,v673,v675,v700,v677,v680)
block b60(v685:readbuf,v686:mutbuf,v687:mutbuf)
  v701:u64 = const() {"value":0}
  v702:u32 = int.cast(v701) {"mode":"wrap"}
  ret(v702)
block b62(v724:readbuf,v725:mutbuf,v726:mutbuf,v727:u64,v729:u64,v730:u64,v731:u64,v734:u64)
  v738:u64 = const() {"value":1}
  v739:u64 = int.add.wrap(v734,v738)
  jump b28(v724,v725,v726,v727,v739,v729,v730,v731)
block b65(v769:readbuf,v770:mutbuf,v771:mutbuf,v772:u64,v773:u64,v774:u64,v775:u64,v776:u64)
  v787:u64 = const() {"value":1}
  v788:u64 = int.add.wrap(v774,v787)
  jump b72(v769,v770,v771,v772,v773,v788,v775,v776)
block b66(v778:readbuf,v779:mutbuf,v780:mutbuf,v781:u64,v782:u64,v783:u64,v784:u64,v785:u64,v786:u64)
  v789:u64 = const() {"value":125}
  v790:bool = compare.eq(v786,v789)
  v791:u64 = const() {"value":93}
  v792:bool = compare.eq(v786,v791)
  v793:bool = bool.or(v790,v792)
  branch v793 b67(v778,v779,v780,v781,v782,v783,v784,v785) b72(v778,v779,v780,v781,v782,v783,v784,v785)
block b67(v794:readbuf,v795:mutbuf,v796:mutbuf,v797:u64,v798:u64,v799:u64,v800:u64,v801:u64)
  v812:u64 = const() {"value":0}
  v813:bool = compare.eq(v799,v812)
  branch v813 b69(v794,v795,v796) b70(v794,v795,v796,v797,v798,v799,v800,v801)
block b69(v814:readbuf,v815:mutbuf,v816:mutbuf)
  v832:u64 = const() {"value":0}
  v833:u32 = int.cast(v832) {"mode":"wrap"}
  ret(v833)
block b70(v823:readbuf,v824:mutbuf,v825:mutbuf,v826:u64,v827:u64,v828:u64,v829:u64,v830:u64)
  v834:u64 = const() {"value":1}
  v835:u64 = int.sub.wrap(v828,v834)
  jump b72(v823,v824,v825,v826,v827,v835,v829,v830)
block b72(v845:readbuf,v846:mutbuf,v847:mutbuf,v848:u64,v849:u64,v850:u64,v851:u64,v852:u64)
  v854:u64 = const() {"value":1}
  v855:u64 = int.add.wrap(v849,v854)
  jump b28(v845,v846,v847,v848,v855,v850,v851,v852)
block b74(v867:readbuf,v868:mutbuf,v869:mutbuf)
  v883:u64 = const() {"value":0}
  v884:u32 = int.cast(v883) {"mode":"wrap"}
  ret(v884)
block b75(v875:readbuf,v876:mutbuf,v877:mutbuf,v878:u64,v881:u64,v882:u64)
  v885:u64 = const() {"value":2}
  v886:bool = compare.eq(v881,v885)
  branch v886 b76(v875,v876,v877,v878,v882) b77(v875,v876,v877,v881)
block b76(v887:readbuf,v888:mutbuf,v889:mutbuf,v890:u64,v894:u64)
  v903:u64 = const() {"value":131072}
  v904:bool = compare.gt(v890,v903)
  branch v904 b78(v887,v888,v889) b79(v887,v888,v889,v894)
block b77(v895:readbuf,v896:mutbuf,v897:mutbuf,v901:u64)
  v930:u64 = const() {"value":1}
  v931:bool = compare.eq(v901,v930)
  v932:u32 = int.cast(v930) {"mode":"wrap"}
  v933:u64 = const() {"value":0}
  v934:u32 = int.cast(v933) {"mode":"wrap"}
  v935:u32 = select(v931,v932,v934)
  ret(v935)
block b78(v905:readbuf,v906:mutbuf,v907:mutbuf)
  v921:u64 = const() {"value":0}
  v922:u32 = int.cast(v921) {"mode":"wrap"}
  ret(v922)
block b79(v913:readbuf,v914:mutbuf,v915:mutbuf,v920:u64)
  v923:u64 = const() {"value":1}
  v924:bool = compare.eq(v920,v923)
  v925:u64 = const() {"value":3}
  v926:u32 = int.cast(v925) {"mode":"wrap"}
  v927:u64 = const() {"value":2}
  v928:u32 = int.cast(v927) {"mode":"wrap"}
  v929:u32 = select(v924,v926,v928)
  ret(v929)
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
  v5:u64 = const() {"value":2097152}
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
fn f5(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = const() {"value":100000000}
  v5:bool = compare.ge(v2,v4)
  branch v5 b1(v0) b2(v0,v1,v2,v3)
block b1(v6:mutbuf)
  v14:u64 = const() {"value":4096}
  ret(v14)
block b2(v10:mutbuf,v11:u64,v12:u64,v13:u64)
  v15:u64 = const() {"value":118}
  v16:bool = compare.eq(v11,v15)
  v17:u64 = const() {"value":3520}
  v18:bool = compare.ge(v12,v17)
  v19:bool = bool.and(v16,v18)
  branch v19 b3(v10,v11,v12,v13) b5(v10,v11,v12,v13)
block b3(v20:mutbuf,v21:u64,v22:u64,v23:u64)
  v28:u64 = const() {"value":2097168}
  v29:u64 = const() {"value":1}
  v30:usize = int.cast(v28) {"mode":"wrap"}
  _ = buffer.store.u64.le(v20,v30,v29)
  jump b5(v20,v21,v22,v23)
block b5(v31:mutbuf,v32:u64,v33:u64,v34:u64)
  v35:u64 = const() {"value":32}
  v36:u64 = int.shl.checked(v34,v35)
  v37:u64 = const() {"value":24}
  v38:u64 = int.shl.checked(v32,v37)
  v39:u64 = bit.or(v36,v38)
  v40:u64 = const() {"value":16777215}
  v41:u64 = bit.and(v33,v40)
  v42:u64 = bit.or(v39,v41)
  v43:bool = compare.gt(v33,v40)
  branch v43 b6(v31) b7(v31,v32,v33,v34,v42)
block b6(v44:mutbuf)
  v54:u64 = const() {"value":4096}
  ret(v54)
block b7(v49:mutbuf,v50:u64,v51:u64,v52:u64,v53:u64)
  v55:u64 = const() {"value":31}
  v56:u64 = int.mul.wrap(v51,v55)
  v57:u64 = const() {"value":61}
  v58:u64 = int.mul.wrap(v50,v57)
  v59:u64 = int.add.wrap(v56,v58)
  v60:u64 = const() {"value":8191}
  v61:u64 = bit.and(v59,v60)
  v62:u64 = const() {"value":0}
  jump b8(v49,v50,v52,v53,v61,v62)
block b8(v63:mutbuf,v64:u64,v66:u64,v67:u64,v68:u64,v69:u64)
  v70:u64 = const() {"value":8192}
  v71:bool = compare.lt(v69,v70)
  branch v71 b9(v63,v64,v66,v67,v68,v69) b10(v63)
block b9(v72:mutbuf,v73:u64,v75:u64,v76:u64,v77:u64,v78:u64)
  v86:u64 = const() {"value":2097216}
  v87:u64 = const() {"value":16}
  v88:u64 = int.mul.wrap(v87,v77)
  v89:u64 = int.add.wrap(v86,v88)
  v90:usize = int.cast(v89) {"mode":"wrap"}
  v91:u64 = buffer.load.u64.le(v72,v90)
  v92:u64 = const() {"value":32}
  v93:u64 = int.shr.checked(v91,v92)
  v94:bool = compare.ne(v93,v75)
  branch v94 b11(v72,v73,v76,v89) b12(v72,v73,v75,v76,v77,v78,v89,v91)
block b10(v79:mutbuf)
  v182:u64 = const() {"value":4096}
  ret(v182)
block b11(v95:mutbuf,v96:u64,v99:u64,v102:u64)
  v113:u64 = const() {"value":118}
  v114:bool = compare.eq(v96,v113)
  v115:u64 = const() {"value":2097152}
  v116:u64 = const() {"value":2097160}
  v117:u64 = select(v114,v115,v116)
  v118:usize = int.cast(v117) {"mode":"wrap"}
  v119:u64 = buffer.load.u64.le(v95,v118)
  v120:u64 = const() {"value":3520}
  v121:u64 = const() {"value":512}
  v122:u64 = select(v114,v120,v121)
  v123:bool = compare.ge(v119,v122)
  branch v123 b13(v95) b14(v95,v99,v102,v117,v119)
block b12(v104:mutbuf,v105:u64,v107:u64,v108:u64,v109:u64,v110:u64,v111:u64,v112:u64)
  v154:bool = compare.eq(v112,v108)
  branch v154 b15(v104,v111) b16(v104,v105,v107,v108,v109,v110)
block b13(v124:mutbuf)
  v146:u64 = const() {"value":4096}
  ret(v146)
block b14(v135:mutbuf,v139:u64,v142:u64,v144:u64,v145:u64)
  v147:u64 = const() {"value":1}
  v148:u64 = int.add.wrap(v145,v147)
  v149:usize = int.cast(v144) {"mode":"wrap"}
  _ = buffer.store.u64.le(v135,v149,v148)
  v150:usize = int.cast(v142) {"mode":"wrap"}
  _ = buffer.store.u64.le(v135,v150,v139)
  v151:u64 = const() {"value":8}
  v152:u64 = int.add.wrap(v142,v151)
  v153:usize = int.cast(v152) {"mode":"wrap"}
  _ = buffer.store.u64.le(v135,v153,v145)
  ret(v145)
block b15(v155:mutbuf,v162:u64)
  v173:u64 = const() {"value":8}
  v174:u64 = int.add.wrap(v162,v173)
  v175:usize = int.cast(v174) {"mode":"wrap"}
  v176:u64 = buffer.load.u64.le(v155,v175)
  ret(v176)
block b16(v164:mutbuf,v165:u64,v167:u64,v168:u64,v169:u64,v170:u64)
  v177:u64 = const() {"value":1}
  v178:u64 = int.add.wrap(v169,v177)
  v179:u64 = const() {"value":8191}
  v180:u64 = bit.and(v178,v179)
  v181:u64 = int.add.wrap(v170,v177)
  jump b8(v164,v165,v167,v168,v180,v181)
end
fn f6(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64)
  v7:u64 = const() {"value":0}
  v8:bool = compare.eq(v4,v7)
  branch v8 b1(v0,v1) b2(v0,v1,v2,v3,v4,v5,v6)
block b1(v9:readbuf,v10:mutbuf)
  v23:u64 = const() {"value":0}
  ret(v23)
block b2(v16:readbuf,v17:mutbuf,v18:u64,v19:u64,v20:u64,v21:u64,v22:u64)
  v24:u64 = const() {"value":0}
  jump b3(v16,v17,v18,v19,v20,v21,v22,v24)
block b3(v25:readbuf,v26:mutbuf,v27:u64,v28:u64,v29:u64,v30:u64,v31:u64,v32:u64)
  v33:bool = compare.lt(v27,v28)
  branch v33 b4(v25,v26,v27,v28,v29,v30,v31,v32) b5(v25,v26,v29,v32)
block b4(v34:readbuf,v35:mutbuf,v36:u64,v37:u64,v38:u64,v39:u64,v40:u64,v41:u64)
  v50:u64 = const() {"value":2097152}
  v51:bool = compare.ge(v38,v50)
  branch v51 b6(v34,v35) b7(v34,v35,v36,v37,v38,v39,v40,v41)
block b5(v42:readbuf,v43:mutbuf,v46:u64,v49:u64)
  v400:u64 = const() {"value":0}
  v401:bool = compare.ne(v49,v400)
  v402:u64 = select(v401,v400,v46)
  ret(v402)
block b6(v52:readbuf,v53:mutbuf)
  v68:u64 = const() {"value":0}
  ret(v68)
block b7(v60:readbuf,v61:mutbuf,v62:u64,v63:u64,v64:u64,v65:u64,v66:u64,v67:u64)
  v69:usize = int.cast(v62) {"mode":"wrap"}
  v70:u8 = buffer.load(v60,v69)
  v71:u64 = int.cast(v70) {"mode":"wrap"}
  v72:usize = int.cast(v64) {"mode":"wrap"}
  v73:u8 = int.cast(v71) {"mode":"wrap"}
  _ = buffer.store(v61,v72,v73)
  v74:u64 = const() {"value":1}
  v75:u64 = int.add.wrap(v64,v74)
  v76:u64 = const() {"value":34}
  v77:bool = compare.eq(v71,v76)
  v78:u64 = int.sub.wrap(v74,v67)
  v79:u64 = select(v77,v78,v67)
  v80:u64 = const() {"value":0}
  v81:bool = compare.ne(v79,v80)
  v82:u64 = const() {"value":92}
  v83:bool = compare.eq(v71,v82)
  v84:bool = bool.and(v81,v83)
  branch v84 b8(v60,v61) b9(v60,v61,v62,v63,v75,v65,v66,v79,v71)
block b8(v85:readbuf,v86:mutbuf)
  v103:u64 = const() {"value":0}
  ret(v103)
block b9(v94:readbuf,v95:mutbuf,v96:u64,v97:u64,v98:u64,v99:u64,v100:u64,v101:u64,v102:u64)
  v104:u64 = const() {"value":0}
  v105:bool = compare.eq(v101,v104)
  v106:u64 = const() {"value":118}
  v107:bool = compare.eq(v102,v106)
  v108:u64 = const() {"value":98}
  v109:bool = compare.eq(v102,v108)
  v110:bool = bool.or(v107,v109)
  v111:bool = bool.and(v105,v110)
  v112:bool = compare.gt(v96,v104)
  v113:bool = bool.and(v111,v112)
  v114:u64 = const() {"value":1}
  v115:u64 = int.add.wrap(v96,v114)
  v116:bool = compare.lt(v115,v97)
  v117:bool = bool.and(v113,v116)
  branch v117 b10(v94,v95,v96,v97,v98,v99,v100,v101,v102) b28(v94,v95,v96,v97,v98,v99,v100,v101)
block b10(v118:readbuf,v119:mutbuf,v120:u64,v121:u64,v122:u64,v123:u64,v124:u64,v125:u64,v126:u64)
  v136:u64 = const() {"value":1}
  v137:u64 = int.sub.wrap(v120,v136)
  v138:usize = int.cast(v137) {"mode":"wrap"}
  v139:u8 = buffer.load(v118,v138)
  v140:u64 = int.cast(v139) {"mode":"wrap"}
  v141:u64 = const() {"value":32}
  v142:bool = compare.eq(v140,v141)
  v143:u64 = const() {"value":40}
  v144:bool = compare.eq(v140,v143)
  v145:bool = bool.or(v142,v144)
  v146:u64 = const() {"value":44}
  v147:bool = compare.eq(v140,v146)
  v148:bool = bool.or(v145,v147)
  branch v148 b12(v118,v119,v120,v121,v122,v123,v124,v125,v126) b28(v118,v119,v120,v121,v122,v123,v124,v125)
block b12(v149:readbuf,v150:mutbuf,v151:u64,v152:u64,v153:u64,v154:u64,v155:u64,v156:u64,v157:u64)
  v169:u64 = const() {"value":1}
  v170:u64 = int.add.wrap(v151,v169)
  v171:u64 = call(v149,v170) {"function":"f2"}
  v172:bool = compare.gt(v171,v170)
  v173:bool = compare.lt(v171,v152)
  v174:bool = bool.and(v172,v173)
  branch v174 b14(v149,v150,v151,v152,v153,v154,v155,v156,v157,v171) b28(v149,v150,v151,v152,v153,v154,v155,v156)
block b14(v175:readbuf,v176:mutbuf,v177:u64,v178:u64,v179:u64,v180:u64,v181:u64,v182:u64,v183:u64,v185:u64)
  v197:usize = int.cast(v185) {"mode":"wrap"}
  v198:u8 = buffer.load(v175,v197)
  v199:u64 = int.cast(v198) {"mode":"wrap"}
  v200:u64 = const() {"value":58}
  v201:bool = compare.eq(v199,v200)
  v202:u64 = const() {"value":44}
  v203:bool = compare.eq(v199,v202)
  v204:bool = bool.or(v201,v203)
  v205:u64 = const() {"value":41}
  v206:bool = compare.eq(v199,v205)
  v207:bool = bool.or(v204,v206)
  v208:u64 = const() {"value":40}
  v209:bool = compare.eq(v199,v208)
  v210:bool = bool.or(v207,v209)
  v211:u64 = const() {"value":32}
  v212:bool = compare.eq(v199,v211)
  v213:bool = bool.or(v210,v212)
  branch v213 b16(v175,v176,v177,v178,v179,v180,v181,v182,v183,v185) b28(v175,v176,v177,v178,v179,v180,v181,v182)
block b16(v214:readbuf,v215:mutbuf,v216:u64,v217:u64,v218:u64,v219:u64,v220:u64,v221:u64,v222:u64,v224:u64)
  v238:u64 = const() {"value":1}
  v239:u64 = int.add.wrap(v216,v238)
  v240:u64 = call(v214,v239,v224) {"function":"f3"}
  v241:u64 = call(v215,v222,v240,v219) {"function":"f5"}
  v242:u64 = const() {"value":4096}
  v243:bool = compare.ge(v241,v242)
  branch v243 b18(v214,v215) b19(v214,v215,v217,v218,v219,v220,v221,v224,v240,v241)
block b18(v244:readbuf,v245:mutbuf)
  v272:u64 = const() {"value":0}
  ret(v272)
block b19(v258:readbuf,v259:mutbuf,v261:u64,v262:u64,v263:u64,v264:u64,v265:u64,v268:u64,v270:u64,v271:u64)
  v273:u64 = const() {"value":1}
  v274:bool = compare.eq(v264,v273)
  v275:bool = compare.ne(v271,v270)
  v276:bool = bool.and(v274,v275)
  branch v276 b20(v258,v259,v261,v262,v263,v264,v265,v268,v271) b22(v258,v259,v261,v262,v263,v264,v265,v268,v271)
block b20(v277:readbuf,v278:mutbuf,v280:u64,v281:u64,v282:u64,v283:u64,v284:u64,v287:u64,v290:u64)
  v305:u64 = const() {"value":2097168}
  v306:u64 = const() {"value":1}
  v307:usize = int.cast(v305) {"mode":"wrap"}
  _ = buffer.store.u64.le(v278,v307,v306)
  jump b22(v277,v278,v280,v281,v282,v283,v284,v287,v290)
block b22(v308:readbuf,v309:mutbuf,v311:u64,v312:u64,v313:u64,v314:u64,v315:u64,v318:u64,v321:u64)
  v322:u64 = call(v309,v312,v321) {"function":"f4"}
  v323:u64 = const() {"value":0}
  v324:bool = compare.eq(v322,v323)
  branch v324 b23(v308,v309) b24(v308,v309,v311,v322,v313,v314,v315,v318)
block b23(v325:readbuf,v326:mutbuf)
  v353:u64 = const() {"value":0}
  ret(v353)
block b24(v339:readbuf,v340:mutbuf,v342:u64,v343:u64,v344:u64,v345:u64,v346:u64,v349:u64)
  v354:u64 = const() {"value":1}
  v355:u64 = int.sub.wrap(v349,v354)
  jump b28(v339,v340,v355,v342,v343,v344,v345,v346)
block b28(v389:readbuf,v390:mutbuf,v391:u64,v392:u64,v393:u64,v394:u64,v395:u64,v396:u64)
  v398:u64 = const() {"value":1}
  v399:u64 = int.add.wrap(v391,v398)
  jump b3(v389,v390,v399,v392,v393,v394,v395,v396)
end
fn f7(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  jump b1(v0,v2,v1)
block b1(v3:readbuf,v5:u64,v6:u64)
  v7:u64 = const() {"value":8}
  v8:u64 = int.add.wrap(v6,v7)
  v9:bool = compare.le(v8,v5)
  branch v9 b2(v3,v5,v6) b3(v3)
block b2(v10:readbuf,v12:u64,v13:u64)
  v18:usize = int.cast(v13) {"mode":"wrap"}
  v19:u64 = buffer.load.u64.le(v10,v18)
  v20:u64 = const() {"value":72057594037927935}
  v21:u64 = bit.and(v19,v20)
  v22:u64 = const() {"value":27629049794031205}
  v23:bool = compare.eq(v21,v22)
  branch v23 b4(v10,v13) b5(v10,v12,v13)
block b3(v14:readbuf)
  v38:u64 = const() {"value":100000000}
  ret(v38)
block b4(v24:readbuf,v27:u64)
  v32:u64 = const() {"value":7}
  v33:u64 = int.add.wrap(v27,v32)
  v34:u64 = call(v24,v33) {"function":"f2"}
  v35:u64 = call(v24,v33,v34) {"function":"f3"}
  ret(v35)
block b5(v28:readbuf,v30:u64,v31:u64)
  v36:u64 = const() {"value":1}
  v37:u64 = int.add.wrap(v31,v36)
  jump b1(v28,v30,v37)
end
fn f8(v0:readbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = call(v0,v2) {"function":"f1"}
  v5:u64 = call(v0,v2,v4) {"function":"f7"}
  v6:u64 = const() {"value":100000000}
  v7:bool = compare.eq(v5,v6)
  branch v7 b1(v0,v1) b2(v0,v1,v2,v3,v4,v5)
block b1(v8:readbuf,v9:mutbuf)
  v20:u64 = const() {"value":0}
  ret(v20)
block b2(v14:readbuf,v15:mutbuf,v16:u64,v17:u64,v18:u64,v19:u64)
  v21:u64 = const() {"value":0}
  jump b3(v14,v15,v16,v17,v18,v19,v18,v21,v21)
block b3(v22:readbuf,v23:mutbuf,v24:u64,v25:u64,v26:u64,v27:u64,v28:u64,v29:u64,v30:u64)
  v31:usize = buffer.len(v22)
  v32:u64 = int.cast(v31) {"mode":"wrap"}
  v33:bool = compare.lt(v28,v32)
  branch v33 b4(v22,v23,v24,v25,v26,v27,v28,v29,v30) b5(v22,v23)
block b4(v34:readbuf,v35:mutbuf,v36:u64,v37:u64,v38:u64,v39:u64,v40:u64,v41:u64,v42:u64)
  v52:u64 = const() {"value":8}
  v53:u64 = int.add.wrap(v40,v52)
  v54:usize = buffer.len(v34)
  v55:u64 = int.cast(v54) {"mode":"wrap"}
  v56:bool = compare.le(v53,v55)
  branch v56 b6(v34,v35,v36,v37,v38,v39,v40,v41,v42) b7(v34,v35,v36,v37,v38,v39,v40,v41,v42,v56)
block b5(v43:readbuf,v44:mutbuf)
  v339:u64 = const() {"value":0}
  ret(v339)
block b6(v57:readbuf,v58:mutbuf,v59:u64,v60:u64,v61:u64,v62:u64,v63:u64,v64:u64,v65:u64)
  v77:usize = int.cast(v63) {"mode":"wrap"}
  v78:u64 = buffer.load.u64.le(v57,v77)
  v79:u64 = const() {"value":72057594037927935}
  v80:u64 = bit.and(v78,v79)
  v81:u64 = const() {"value":27620193319480418}
  v82:bool = compare.eq(v80,v81)
  jump b7(v57,v58,v59,v60,v61,v62,v63,v64,v65,v82)
block b7(v67:readbuf,v68:mutbuf,v69:u64,v70:u64,v71:u64,v72:u64,v73:u64,v74:u64,v75:u64,v76:bool)
  branch v76 b8(v67,v68,v69,v70,v71,v72,v73,v74,v75) b9(v67,v68,v69,v70,v71,v72,v73,v74,v75)
block b8(v83:readbuf,v84:mutbuf,v85:u64,v86:u64,v87:u64,v88:u64,v89:u64,v90:u64,v91:u64)
  v101:u64 = const() {"value":0}
  v102:bool = compare.ne(v90,v101)
  v103:bool = compare.eq(v91,v101)
  v104:bool = bool.and(v102,v103)
  v105:u64 = select(v104,v89,v91)
  v106:u64 = const() {"value":7}
  v107:u64 = int.add.wrap(v89,v106)
  v108:u64 = call(v83,v107) {"function":"f2"}
  v109:u64 = call(v83,v107,v108) {"function":"f3"}
  v110:bool = compare.eq(v109,v88)
  branch v110 b10(v83,v84,v85,v86,v87,v88,v89,v90,v105) b28(v83,v84,v85,v86,v87,v88,v89,v90,v105)
block b9(v92:readbuf,v93:mutbuf,v94:u64,v95:u64,v96:u64,v97:u64,v98:u64,v99:u64,v100:u64)
  v159:u64 = const() {"value":3}
  v160:u64 = int.add.wrap(v98,v159)
  v161:usize = buffer.len(v92)
  v162:u64 = int.cast(v161) {"mode":"wrap"}
  v163:bool = compare.le(v160,v162)
  branch v163 b15(v92,v93,v94,v95,v96,v97,v98,v99,v100) b16(v92,v93,v94,v95,v96,v97,v98,v99,v100,v163)
block b10(v111:readbuf,v112:mutbuf,v113:u64,v114:u64,v115:u64,v116:u64,v117:u64,v118:u64,v119:u64)
  v129:u64 = const() {"value":0}
  v130:bool = compare.ne(v118,v129)
  branch v130 b12(v111,v112) b28(v111,v112,v113,v114,v115,v116,v117,v117,v119)
block b12(v131:readbuf,v132:mutbuf)
  v149:u64 = const() {"value":0}
  ret(v149)
block b15(v164:readbuf,v165:mutbuf,v166:u64,v167:u64,v168:u64,v169:u64,v170:u64,v171:u64,v172:u64)
  v184:usize = int.cast(v170) {"mode":"wrap"}
  v185:u8 = buffer.load(v164,v184)
  v186:u64 = int.cast(v185) {"mode":"wrap"}
  v187:u64 = const() {"value":101}
  v188:bool = compare.eq(v186,v187)
  jump b16(v164,v165,v166,v167,v168,v169,v170,v171,v172,v188)
block b16(v174:readbuf,v175:mutbuf,v176:u64,v177:u64,v178:u64,v179:u64,v180:u64,v181:u64,v182:u64,v183:bool)
  branch v183 b17(v174,v175,v176,v177,v178,v179,v180,v181,v182) b18(v174,v175,v176,v177,v178,v179,v180,v181,v182,v183)
block b17(v189:readbuf,v190:mutbuf,v191:u64,v192:u64,v193:u64,v194:u64,v195:u64,v196:u64,v197:u64)
  v209:u64 = const() {"value":1}
  v210:u64 = int.add.wrap(v195,v209)
  v211:usize = int.cast(v210) {"mode":"wrap"}
  v212:u8 = buffer.load(v189,v211)
  v213:u64 = int.cast(v212) {"mode":"wrap"}
  v214:u64 = const() {"value":110}
  v215:bool = compare.eq(v213,v214)
  jump b18(v189,v190,v191,v192,v193,v194,v195,v196,v197,v215)
block b18(v199:readbuf,v200:mutbuf,v201:u64,v202:u64,v203:u64,v204:u64,v205:u64,v206:u64,v207:u64,v208:bool)
  branch v208 b19(v199,v200,v201,v202,v203,v204,v205,v206,v207) b20(v199,v200,v201,v202,v203,v204,v205,v206,v207,v208)
block b19(v216:readbuf,v217:mutbuf,v218:u64,v219:u64,v220:u64,v221:u64,v222:u64,v223:u64,v224:u64)
  v236:u64 = const() {"value":2}
  v237:u64 = int.add.wrap(v222,v236)
  v238:usize = int.cast(v237) {"mode":"wrap"}
  v239:u8 = buffer.load(v216,v238)
  v240:u64 = int.cast(v239) {"mode":"wrap"}
  v241:u64 = const() {"value":100}
  v242:bool = compare.eq(v240,v241)
  jump b20(v216,v217,v218,v219,v220,v221,v222,v223,v224,v242)
block b20(v226:readbuf,v227:mutbuf,v228:u64,v229:u64,v230:u64,v231:u64,v232:u64,v233:u64,v234:u64,v235:bool)
  branch v235 b21(v226,v227,v228,v229,v230,v232,v233,v234) b28(v226,v227,v228,v229,v230,v231,v232,v233,v234)
block b21(v243:readbuf,v244:mutbuf,v245:u64,v246:u64,v247:u64,v249:u64,v250:u64,v251:u64)
  v261:u64 = const() {"value":0}
  v262:bool = compare.eq(v250,v261)
  branch v262 b23(v243,v244) b24(v243,v244,v245,v246,v247,v249,v250,v251)
block b23(v263:readbuf,v264:mutbuf)
  v281:u64 = const() {"value":0}
  ret(v281)
block b24(v272:readbuf,v273:mutbuf,v274:u64,v275:u64,v276:u64,v278:u64,v279:u64,v280:u64)
  v282:u64 = const() {"value":0}
  v283:bool = compare.eq(v280,v282)
  v284:u64 = select(v283,v278,v280)
  v285:bool = compare.ne(v279,v276)
  branch v285 b25(v272,v273,v274,v275,v276,v278,v279,v284) b27(v272,v273,v274,v275,v276,v278,v279,v284)
block b25(v286:readbuf,v287:mutbuf,v288:u64,v289:u64,v290:u64,v292:u64,v293:u64,v294:u64)
  v304:u64 = const() {"value":2097168}
  v305:u64 = const() {"value":1}
  v306:usize = int.cast(v304) {"mode":"wrap"}
  _ = buffer.store.u64.le(v287,v306,v305)
  jump b27(v286,v287,v288,v289,v290,v292,v293,v294)
block b27(v307:readbuf,v308:mutbuf,v309:u64,v310:u64,v311:u64,v313:u64,v314:u64,v315:u64)
  v316:u64 = const() {"value":2097152}
  v317:u64 = const() {"value":0}
  v318:usize = int.cast(v316) {"mode":"wrap"}
  _ = buffer.store.u64.le(v308,v318,v317)
  v319:u64 = const() {"value":2097160}
  v320:usize = int.cast(v319) {"mode":"wrap"}
  _ = buffer.store.u64.le(v308,v320,v317)
  v321:u64 = const() {"value":1}
  v322:u64 = call(v307,v308,v309,v311,v310,v309,v321) {"function":"f6"}
  v323:u64 = call(v307,v308,v314,v315,v322,v309,v317) {"function":"f6"}
  v324:u64 = call(v307,v308,v311,v314,v323,v309,v317) {"function":"f6"}
  v325:u64 = call(v307,v313) {"function":"f1"}
  v326:u64 = call(v307,v308,v315,v325,v324,v309,v317) {"function":"f6"}
  v327:u64 = const() {"value":2097176}
  v328:usize = int.cast(v327) {"mode":"wrap"}
  _ = buffer.store.u64.le(v308,v328,v325)
  ret(v326)
block b28(v329:readbuf,v330:mutbuf,v331:u64,v332:u64,v333:u64,v334:u64,v335:u64,v336:u64,v337:u64)
  v338:u64 = call(v329,v335) {"function":"f1"}
  jump b3(v329,v330,v331,v332,v333,v334,v338,v336,v337)
end
fn f9(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  v3:u64 = call(v0,v2) {"function":"f1"}
  v4:u64 = const() {"value":8}
  v5:u64 = int.add.wrap(v3,v4)
  v6:usize = buffer.len(v0)
  v7:u64 = int.cast(v6) {"mode":"wrap"}
  v8:bool = compare.gt(v5,v7)
  branch v8 b2(v0,v1,v3,v8) b1(v0,v1,v3)
block b1(v9:readbuf,v10:mutbuf,v11:u64)
  v17:usize = int.cast(v11) {"mode":"wrap"}
  v18:u64 = buffer.load.u64.le(v9,v17)
  v19:u64 = const() {"value":4294967295}
  v20:u64 = bit.and(v18,v19)
  v21:u64 = const() {"value":1713401446}
  v22:bool = compare.ne(v20,v21)
  jump b2(v9,v10,v11,v22)
block b2(v13:readbuf,v14:mutbuf,v15:u64,v16:bool)
  branch v16 b3(v13,v14) b4(v13,v14,v15)
block b3(v23:readbuf,v24:mutbuf)
  v29:u64 = const() {"value":5}
  ret(v29)
block b4(v26:readbuf,v27:mutbuf,v28:u64)
  v30:u64 = const() {"value":2097168}
  v31:u64 = const() {"value":0}
  v32:usize = int.cast(v30) {"mode":"wrap"}
  _ = buffer.store.u64.le(v27,v32,v31)
  v33:u64 = const() {"value":1048576}
  jump b5(v26,v27,v28,v33,v31)
block b5(v34:readbuf,v35:mutbuf,v36:u64,v37:u64,v38:u64)
  v39:bool = compare.lt(v38,v36)
  branch v39 b6(v34,v35,v36,v37,v38) b8(v34,v35,v36,v37)
block b6(v40:readbuf,v41:mutbuf,v42:u64,v43:u64,v44:u64)
  v50:usize = int.cast(v44) {"mode":"wrap"}
  v51:u8 = buffer.load(v40,v50)
  v52:u64 = int.cast(v51) {"mode":"wrap"}
  v53:usize = int.cast(v43) {"mode":"wrap"}
  v54:u8 = int.cast(v52) {"mode":"wrap"}
  _ = buffer.store(v41,v53,v54)
  v55:u64 = const() {"value":1}
  v56:u64 = int.add.wrap(v43,v55)
  v57:u64 = int.add.wrap(v44,v55)
  jump b5(v40,v41,v42,v56,v57)
block b8(v58:readbuf,v59:mutbuf,v60:u64,v61:u64)
  v63:usize = buffer.len(v58)
  v64:u64 = int.cast(v63) {"mode":"wrap"}
  v65:bool = compare.lt(v60,v64)
  branch v65 b9(v58,v59,v60,v61) b10(v58,v59,v61)
block b9(v66:readbuf,v67:mutbuf,v68:u64,v69:u64)
  v76:u64 = const() {"value":8}
  v77:u64 = int.add.wrap(v68,v76)
  v78:usize = buffer.len(v66)
  v79:u64 = int.cast(v78) {"mode":"wrap"}
  v80:bool = compare.gt(v77,v79)
  branch v80 b12(v66,v67,v68,v69,v80) b11(v66,v67,v68,v69)
block b10(v71:readbuf,v72:mutbuf,v74:u64)
  v127:u64 = const() {"value":2097168}
  v128:usize = int.cast(v127) {"mode":"wrap"}
  v129:u64 = buffer.load.u64.le(v72,v128)
  v130:u64 = const() {"value":0}
  v131:bool = compare.eq(v129,v130)
  v132:u64 = const() {"value":5}
  v133:u64 = const() {"value":1048576}
  v134:u64 = int.sub.wrap(v74,v133)
  v135:u64 = select(v131,v132,v134)
  ret(v135)
block b11(v81:readbuf,v82:mutbuf,v83:u64,v84:u64)
  v93:usize = int.cast(v83) {"mode":"wrap"}
  v94:u64 = buffer.load.u64.le(v81,v93)
  v95:u64 = const() {"value":4294967295}
  v96:u64 = bit.and(v94,v95)
  v97:u64 = const() {"value":1713401446}
  v98:bool = compare.ne(v96,v97)
  jump b12(v81,v82,v83,v84,v98)
block b12(v87:readbuf,v88:mutbuf,v89:u64,v90:u64,v92:bool)
  branch v92 b13(v87,v88) b14(v87,v88,v89,v90)
block b13(v99:readbuf,v100:mutbuf)
  v109:u64 = const() {"value":5}
  ret(v109)
block b14(v104:readbuf,v105:mutbuf,v106:u64,v107:u64)
  v110:u64 = call(v104,v105,v106,v107) {"function":"f8"}
  v111:u64 = const() {"value":0}
  v112:bool = compare.eq(v110,v111)
  branch v112 b15(v104,v105) b16(v104,v105,v110)
block b15(v113:readbuf,v114:mutbuf)
  v123:u64 = const() {"value":5}
  ret(v123)
block b16(v118:readbuf,v119:mutbuf,v121:u64)
  v124:u64 = const() {"value":2097176}
  v125:usize = int.cast(v124) {"mode":"wrap"}
  v126:u64 = buffer.load.u64.le(v119,v125)
  jump b8(v118,v119,v126,v121)
end
fn f10(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:usize = buffer.len(v0)
  v3:u64 = int.cast(v2) {"mode":"wrap"}
  v4:u64 = const() {"value":1}
  v5:u64 = int.sub.wrap(v3,v4)
  v6:usize = int.cast(v5) {"mode":"wrap"}
  v7:u8 = buffer.load(v0,v6)
  v8:u64 = int.cast(v7) {"mode":"wrap"}
  v9:u64 = const() {"value":10}
  v10:bool = compare.ne(v8,v9)
  branch v10 b2(v0,v1,v3,v10) b1(v0,v1,v3)
block b1(v11:readbuf,v12:mutbuf,v13:u64)
  v19:u64 = const() {"value":0}
  v20:u64 = const() {"value":10}
  v21:u64 = call(v11,v19,v20) {"function":"f17"}
  v22:bool = compare.eq(v21,v19)
  jump b2(v11,v12,v13,v22)
block b2(v15:readbuf,v16:mutbuf,v17:u64,v18:bool)
  branch v18 b3(v15,v16) b4(v15,v16,v17)
block b3(v23:readbuf,v24:mutbuf)
  v29:u64 = const() {"value":0}
  ret(v29)
block b4(v26:readbuf,v27:mutbuf,v28:u64)
  v30:u64 = const() {"value":0}
  jump b5(v26,v27,v28,v30,v30,v30)
block b5(v31:readbuf,v32:mutbuf,v33:u64,v34:u64,v35:u64,v36:u64)
  v37:u64 = const() {"value":11}
  v38:u64 = int.add.wrap(v36,v37)
  v39:bool = compare.le(v38,v33)
  branch v39 b6(v31,v32,v33,v34,v35,v36) b7(v31,v32,v33,v34,v35)
block b6(v40:readbuf,v41:mutbuf,v42:u64,v43:u64,v44:u64,v45:u64)
  v52:usize = int.cast(v45) {"mode":"wrap"}
  v53:u8 = buffer.load(v40,v52)
  v54:u64 = int.cast(v53) {"mode":"wrap"}
  v55:u64 = const() {"value":10}
  v56:bool = compare.eq(v54,v55)
  branch v56 b8(v40,v41,v42,v43,v44,v45) b19(v40,v41,v42,v43,v44,v45)
block b7(v46:readbuf,v47:mutbuf,v48:u64,v49:u64,v50:u64)
  v171:u64 = const() {"value":8}
  v172:bool = compare.ne(v50,v171)
  v173:u64 = int.sub.wrap(v48,v49)
  v174:u64 = const() {"value":1048576}
  v175:bool = compare.gt(v173,v174)
  v176:bool = bool.or(v172,v175)
  branch v176 b20(v46,v47) b21(v46,v47,v48,v49)
block b8(v57:readbuf,v58:mutbuf,v59:u64,v60:u64,v61:u64,v62:u64)
  v69:u64 = const() {"value":1}
  v70:u64 = int.add.wrap(v62,v69)
  v71:usize = int.cast(v70) {"mode":"wrap"}
  v72:u64 = buffer.load.u64.le(v57,v71)
  v73:u64 = const() {"value":3345456959416527208}
  v74:bool = compare.eq(v72,v73)
  branch v74 b10(v57,v58,v59,v60,v61,v62) b19(v57,v58,v59,v60,v61,v62)
block b10(v75:readbuf,v76:mutbuf,v77:u64,v78:u64,v79:u64,v80:u64)
  v87:u64 = const() {"value":1}
  v88:u64 = int.add.wrap(v80,v87)
  v89:u64 = int.sub.wrap(v88,v78)
  v90:u64 = const() {"value":8}
  v91:bool = compare.ge(v79,v90)
  branch v91 b13(v75,v76,v77,v78,v79,v80,v89,v91) b12(v75,v76,v77,v78,v79,v80,v89)
block b12(v92:readbuf,v93:mutbuf,v94:u64,v95:u64,v96:u64,v97:u64,v98:u64)
  v108:u64 = const() {"value":1048576}
  v109:bool = compare.gt(v98,v108)
  jump b13(v92,v93,v94,v95,v96,v97,v98,v109)
block b13(v100:readbuf,v101:mutbuf,v102:u64,v103:u64,v104:u64,v105:u64,v106:u64,v107:bool)
  branch v107 b15(v100,v101,v102,v103,v104,v105,v106,v107) b14(v100,v101,v102,v103,v104,v105,v106)
block b14(v110:readbuf,v111:mutbuf,v112:u64,v113:u64,v114:u64,v115:u64,v116:u64)
  v126:u64 = const() {"value":1}
  v127:u64 = int.add.wrap(v115,v126)
  v128:u64 = const() {"value":11}
  v129:u64 = int.add.wrap(v115,v128)
  v130:u64 = call(v110,v127,v129) {"function":"f17"}
  v131:u64 = const() {"value":0}
  v132:bool = compare.eq(v130,v131)
  jump b15(v110,v111,v112,v113,v114,v115,v116,v132)
block b15(v118:readbuf,v119:mutbuf,v120:u64,v121:u64,v122:u64,v123:u64,v124:u64,v125:bool)
  branch v125 b16(v118,v119) b17(v118,v119,v120,v121,v122,v123,v124)
block b16(v133:readbuf,v134:mutbuf)
  v147:u64 = const() {"value":0}
  ret(v147)
block b17(v140:readbuf,v141:mutbuf,v142:u64,v143:u64,v144:u64,v145:u64,v146:u64)
  v148:u64 = const() {"value":16}
  v149:u64 = int.mul.wrap(v144,v148)
  v150:usize = int.cast(v149) {"mode":"wrap"}
  _ = buffer.store.u64.le(v141,v150,v143)
  v151:u64 = const() {"value":8}
  v152:u64 = int.add.wrap(v149,v151)
  v153:usize = int.cast(v152) {"mode":"wrap"}
  _ = buffer.store.u64.le(v141,v153,v146)
  v154:u64 = const() {"value":1}
  v155:u64 = int.add.wrap(v145,v154)
  v156:u64 = int.add.wrap(v144,v154)
  jump b19(v140,v141,v142,v155,v156,v145)
block b19(v163:readbuf,v164:mutbuf,v165:u64,v166:u64,v167:u64,v168:u64)
  v169:u64 = const() {"value":1}
  v170:u64 = int.add.wrap(v168,v169)
  jump b5(v163,v164,v165,v166,v167,v170)
block b20(v177:readbuf,v178:mutbuf)
  v189:u64 = const() {"value":0}
  ret(v189)
block b21(v183:readbuf,v184:mutbuf,v185:u64,v186:u64)
  v190:u64 = const() {"value":128}
  v191:usize = int.cast(v190) {"mode":"wrap"}
  _ = buffer.store.u64.le(v184,v191,v186)
  v192:u64 = const() {"value":136}
  v193:u64 = int.sub.wrap(v185,v186)
  v194:usize = int.cast(v192) {"mode":"wrap"}
  _ = buffer.store.u64.le(v184,v194,v193)
  v195:u64 = const() {"value":9}
  ret(v195)
end
fn f11(v0:readbuf) -> (u64) effects(read,write,trap) entry(b0)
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
fn f12(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f13(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f14(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f15(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f16(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f17(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f18(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f19(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f20(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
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
