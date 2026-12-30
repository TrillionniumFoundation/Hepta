hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":8}
  v6:bool = compare.le(v4,v5)
  branch v6 b2(v0,v1,v2,v6) b1(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v15:usize = buffer.len(v7)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":65536}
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
  v42:u64 = const() {"value":749625271110744184}
  v43:bool = compare.ne(v41,v42)
  v44:u64 = const() {"value":735272530162379116}
  v45:bool = compare.ne(v41,v44)
  v46:bool = bool.and(v43,v45)
  v47:u64 = const() {"value":748839365431815777}
  v48:bool = compare.ne(v41,v47)
  v49:bool = bool.and(v46,v48)
  v50:u64 = const() {"value":734985536051306861}
  v51:bool = compare.ne(v41,v50)
  v52:bool = bool.and(v49,v51)
  v53:u64 = const() {"value":734137549554151273}
  v54:bool = compare.ne(v41,v53)
  v55:bool = bool.and(v52,v54)
  branch v55 b7(v34,v35,v36) b8(v34,v35,v36,v41)
block b7(v56:readbuf,v57:mutbuf,v58:mutbuf)
  v64:u64 = const() {"value":4294967295}
  v65:u32 = int.cast(v64) {"mode":"wrap"}
  ret(v65)
block b8(v60:readbuf,v61:mutbuf,v62:mutbuf,v63:u64)
  v66:u32 = call(v60,v61,v62) {"function":"f76"}
  v67:u64 = int.cast(v66) {"mode":"wrap"}
  v68:u64 = call(v67) {"function":"f28"}
  v69:u64 = const() {"value":0}
  v70:bool = compare.ne(v68,v69)
  branch v70 b9(v60,v61,v62) b10(v60,v61,v62,v63)
block b9(v71:readbuf,v72:mutbuf,v73:mutbuf)
  v79:u64 = const() {"value":4294967295}
  v80:u32 = int.cast(v79) {"mode":"wrap"}
  ret(v80)
block b10(v75:readbuf,v76:mutbuf,v77:mutbuf,v78:u64)
  v81:u64 = const() {"value":48}
  v82:u64 = call(v76,v81) {"function":"f40"}
  v83:u64 = const() {"value":8}
  v84:u64 = call(v77,v83) {"function":"f40"}
  v85:u64 = int.mul.wrap(v84,v83)
  v86:u64 = int.add.wrap(v82,v85)
  v87:u64 = const() {"value":983040}
  v88:bool = compare.gt(v86,v87)
  branch v88 b11(v75,v76,v77) b12(v75,v76,v77,v78)
block b11(v89:readbuf,v90:mutbuf,v91:mutbuf)
  v97:u64 = const() {"value":4294967295}
  v98:u32 = int.cast(v97) {"mode":"wrap"}
  ret(v98)
block b12(v93:readbuf,v94:mutbuf,v95:mutbuf,v96:u64)
  v99:u64 = const() {"value":0}
  v100:u64 = const() {"value":1}
  v101:u64 = call(v95,v99,v100) {"function":"f17"}
  v102:u64 = call(v95,v101) {"function":"f42"}
  v103:u64 = const() {"value":8}
  v104:bool = compare.ne(v102,v103)
  v105:u64 = const() {"value":9}
  v106:bool = compare.ne(v102,v105)
  v107:bool = bool.and(v104,v106)
  branch v107 b13(v93,v94,v95) b14(v93,v94,v95,v96)
block b13(v108:readbuf,v109:mutbuf,v110:mutbuf)
  v118:u64 = const() {"value":4294967295}
  v119:u32 = int.cast(v118) {"mode":"wrap"}
  ret(v119)
block b14(v113:readbuf,v114:mutbuf,v115:mutbuf,v116:u64)
  v120:u64 = const() {"value":0}
  v121:u64 = const() {"value":4}
  v122:u64 = call(v115,v120,v121) {"function":"f17"}
  v123:u64 = const() {"value":8}
  v124:u64 = call(v115,v120,v123) {"function":"f17"}
  v125:u64 = call(v115,v122) {"function":"f15"}
  v126:u64 = const() {"value":1}
  v127:bool = compare.ne(v125,v126)
  branch v127 b16(v113,v114,v115,v116,v122,v124,v127) b15(v113,v114,v115,v116,v122,v124)
block b15(v128:readbuf,v129:mutbuf,v130:mutbuf,v131:u64,v133:u64,v134:u64)
  v144:u64 = const() {"value":18446744073709551615}
  v145:bool = compare.eq(v134,v144)
  jump b16(v128,v129,v130,v131,v133,v134,v145)
block b16(v136:readbuf,v137:mutbuf,v138:mutbuf,v139:u64,v141:u64,v142:u64,v143:bool)
  branch v143 b18(v136,v137,v138,v139,v141,v142,v143) b17(v136,v137,v138,v139,v141,v142)
block b17(v146:readbuf,v147:mutbuf,v148:mutbuf,v149:u64,v151:u64,v152:u64)
  v162:u64 = call(v148,v152) {"function":"f15"}
  v163:u64 = const() {"value":1}
  v164:bool = compare.ne(v162,v163)
  jump b18(v146,v147,v148,v149,v151,v152,v164)
block b18(v154:readbuf,v155:mutbuf,v156:mutbuf,v157:u64,v159:u64,v160:u64,v161:bool)
  branch v161 b19(v154,v155,v156) b20(v154,v155,v156,v157,v159,v160)
block b19(v165:readbuf,v166:mutbuf,v167:mutbuf)
  v179:u64 = const() {"value":4294967295}
  v180:u32 = int.cast(v179) {"mode":"wrap"}
  ret(v180)
block b20(v172:readbuf,v173:mutbuf,v174:mutbuf,v175:u64,v177:u64,v178:u64)
  v181:u64 = call(v174,v177) {"function":"f16"}
  v182:u64 = const() {"value":16}
  v183:u64 = call(v174,v181,v182) {"function":"f17"}
  v184:u64 = call(v174,v183) {"function":"f15"}
  v185:u64 = const() {"value":63}
  v186:bool = compare.gt(v184,v185)
  branch v186 b22(v172,v173,v174,v175,v181,v183,v186) b21(v172,v173,v174,v175,v178,v181,v183)
block b21(v187:readbuf,v188:mutbuf,v189:mutbuf,v190:u64,v193:u64,v194:u64,v195:u64)
  v207:u64 = call(v189,v193) {"function":"f16"}
  v208:u64 = call(v189,v207,v195) {"function":"f12"}
  v209:u64 = const() {"value":0}
  v210:bool = compare.eq(v208,v209)
  jump b22(v187,v188,v189,v190,v194,v195,v210)
block b22(v197:readbuf,v198:mutbuf,v199:mutbuf,v200:u64,v204:u64,v205:u64,v206:bool)
  branch v206 b23(v197,v198,v199) b24(v197,v198,v199,v200,v204,v205)
block b23(v211:readbuf,v212:mutbuf,v213:mutbuf)
  v229:u64 = const() {"value":4294967295}
  v230:u32 = int.cast(v229) {"mode":"wrap"}
  ret(v230)
block b24(v220:readbuf,v221:mutbuf,v222:mutbuf,v223:u64,v227:u64,v228:u64)
  v231:u64 = const() {"value":64}
  v232:u64 = const() {"value":56}
  v233:u64 = int.mul.wrap(v228,v232)
  v234:u64 = int.add.wrap(v231,v233)
  v235:u64 = const() {"value":24}
  v236:u64 = int.add.wrap(v234,v235)
  v237:u64 = call(v222,v236) {"function":"f40"}
  v238:usize = int.cast(v237) {"mode":"wrap"}
  v239:u8 = buffer.load(v222,v238)
  v240:u64 = int.cast(v239) {"mode":"wrap"}
  v241:u64 = const() {"value":95}
  v242:bool = compare.eq(v240,v241)
  branch v242 b26(v220,v221,v222,v223,v227,v228,v242) b25(v220,v221,v222,v223,v227,v228)
block b25(v243:readbuf,v244:mutbuf,v245:mutbuf,v246:u64,v250:u64,v251:u64)
  v265:u64 = const() {"value":4}
  v266:u64 = const() {"value":1852399981}
  v267:u64 = const() {"value":0}
  v268:u64 = call(v245,v251,v265,v266,v267,v267) {"function":"f20"}
  v269:bool = compare.ne(v268,v267)
  jump b26(v243,v244,v245,v246,v250,v251,v269)
block b26(v254:readbuf,v255:mutbuf,v256:mutbuf,v257:u64,v261:u64,v262:u64,v264:bool)
  branch v264 b28(v254,v255,v256,v257,v261,v262,v264) b27(v254,v255,v256,v257,v261,v262)
block b27(v270:readbuf,v271:mutbuf,v272:mutbuf,v273:u64,v277:u64,v278:u64)
  v292:u64 = const() {"value":5}
  v293:u64 = const() {"value":500135195763}
  v294:u64 = const() {"value":0}
  v295:u64 = call(v272,v278,v292,v293,v294,v294) {"function":"f20"}
  v296:bool = compare.ne(v295,v294)
  jump b28(v270,v271,v272,v273,v277,v278,v296)
block b28(v281:readbuf,v282:mutbuf,v283:mutbuf,v284:u64,v288:u64,v289:u64,v291:bool)
  branch v291 b29(v281,v282,v283) b30(v281,v282,v283,v284,v288,v289)
block b29(v297:readbuf,v298:mutbuf,v299:mutbuf)
  v317:u64 = const() {"value":4294967295}
  v318:u32 = int.cast(v317) {"mode":"wrap"}
  ret(v318)
block b30(v307:readbuf,v308:mutbuf,v309:mutbuf,v310:u64,v314:u64,v315:u64)
  v319:u64 = const() {"value":128}
  v320:u64 = call(v309,v314,v319) {"function":"f17"}
  v321:u64 = call(v309,v320) {"function":"f15"}
  v322:u64 = const() {"value":0}
  v323:bool = compare.ne(v321,v322)
  branch v323 b32(v307,v308,v309,v310,v314,v315,v323) b31(v307,v308,v309,v310,v314,v315)
block b31(v324:readbuf,v325:mutbuf,v326:mutbuf,v327:u64,v331:u64,v332:u64)
  v346:u64 = const() {"value":1024}
  v347:u64 = call(v326,v331,v346) {"function":"f17"}
  v348:u64 = const() {"value":18446744073709551615}
  v349:bool = compare.ne(v347,v348)
  jump b32(v324,v325,v326,v327,v331,v332,v349)
block b32(v335:readbuf,v336:mutbuf,v337:mutbuf,v338:u64,v342:u64,v343:u64,v345:bool)
  branch v345 b33(v335,v336,v337) b34(v335,v336,v337,v338,v342,v343)
block b33(v350:readbuf,v351:mutbuf,v352:mutbuf)
  v370:u64 = const() {"value":4294967295}
  v371:u32 = int.cast(v370) {"mode":"wrap"}
  ret(v371)
block b34(v360:readbuf,v361:mutbuf,v362:mutbuf,v363:u64,v367:u64,v368:u64)
  v372:u64 = const() {"value":32}
  v373:u64 = call(v362,v367,v372) {"function":"f17"}
  v374:u64 = const() {"value":64}
  v375:u64 = call(v362,v367,v374) {"function":"f17"}
  v376:u64 = call(v362,v373) {"function":"f15"}
  v377:u64 = const() {"value":6}
  v378:bool = compare.gt(v376,v377)
  branch v378 b36(v360,v361,v362,v363,v367,v368,v373,v375,v378) b35(v360,v361,v362,v363,v367,v368,v373,v375)
block b35(v379:readbuf,v380:mutbuf,v381:mutbuf,v382:u64,v386:u64,v387:u64,v389:u64,v390:u64)
  v405:u64 = call(v381,v390) {"function":"f15"}
  v406:u64 = const() {"value":1}
  v407:bool = compare.ne(v405,v406)
  jump b36(v379,v380,v381,v382,v386,v387,v389,v390,v407)
block b36(v392:readbuf,v393:mutbuf,v394:mutbuf,v395:u64,v399:u64,v400:u64,v402:u64,v403:u64,v404:bool)
  branch v404 b38(v392,v393,v394,v395,v399,v400,v402,v404) b37(v392,v393,v394,v395,v399,v400,v402,v403)
block b37(v408:readbuf,v409:mutbuf,v410:mutbuf,v411:u64,v415:u64,v416:u64,v418:u64,v419:u64)
  v434:u64 = call(v410,v419) {"function":"f16"}
  v435:u64 = call(v410,v434) {"function":"f22"}
  v436:u64 = const() {"value":7}
  v437:bool = compare.ne(v435,v436)
  jump b38(v408,v409,v410,v411,v415,v416,v418,v437)
block b38(v421:readbuf,v422:mutbuf,v423:mutbuf,v424:u64,v428:u64,v429:u64,v431:u64,v433:bool)
  branch v433 b39(v421,v422,v423) b40(v421,v422,v423,v424,v428,v429,v431)
block b39(v438:readbuf,v439:mutbuf,v440:mutbuf)
  v462:u64 = const() {"value":4294967295}
  v463:u32 = int.cast(v462) {"mode":"wrap"}
  ret(v463)
block b40(v450:readbuf,v451:mutbuf,v452:mutbuf,v453:u64,v457:u64,v458:u64,v460:u64)
  v464:u64 = call(v452,v460) {"function":"f16"}
  jump b41(v450,v451,v452,v453,v457,v458,v464)
block b41(v465:readbuf,v466:mutbuf,v467:mutbuf,v468:u64,v472:u64,v473:u64,v477:u64)
  v478:u64 = const() {"value":18446744073709551615}
  v479:bool = compare.ne(v477,v478)
  branch v479 b42(v465,v466,v467,v468,v472,v473,v477) b43(v465,v466,v467,v468,v472,v473)
block b42(v480:readbuf,v481:mutbuf,v482:mutbuf,v483:u64,v487:u64,v488:u64,v492:u64)
  v506:u64 = call(v482,v492) {"function":"f46"}
  v507:u64 = const() {"value":7}
  v508:bool = compare.ne(v506,v507)
  branch v508 b44(v480,v481,v482) b45(v480,v481,v482,v483,v487,v488,v492)
block b43(v493:readbuf,v494:mutbuf,v495:mutbuf,v496:u64,v500:u64,v501:u64)
  v538:u64 = const() {"value":512}
  v539:u64 = call(v495,v500,v538) {"function":"f17"}
  v540:u64 = call(v495,v539) {"function":"f15"}
  v541:u64 = const() {"value":16}
  v542:bool = compare.gt(v540,v541)
  branch v542 b47(v493,v494,v495,v496,v500,v501,v539,v542) b46(v493,v494,v495,v496,v500,v501,v539)
block b44(v509:readbuf,v510:mutbuf,v511:mutbuf)
  v535:u64 = const() {"value":4294967295}
  v536:u32 = int.cast(v535) {"mode":"wrap"}
  ret(v536)
block b45(v522:readbuf,v523:mutbuf,v524:mutbuf,v525:u64,v529:u64,v530:u64,v534:u64)
  v537:u64 = call(v524,v534) {"function":"f26"}
  jump b41(v522,v523,v524,v525,v529,v530,v537)
block b46(v543:readbuf,v544:mutbuf,v545:mutbuf,v546:u64,v550:u64,v551:u64,v556:u64)
  v573:u64 = call(v545,v544,v556) {"function":"f77"}
  v574:u64 = const() {"value":0}
  v575:bool = compare.eq(v573,v574)
  jump b47(v543,v544,v545,v546,v550,v551,v556,v575)
block b47(v558:readbuf,v559:mutbuf,v560:mutbuf,v561:u64,v565:u64,v566:u64,v571:u64,v572:bool)
  branch v572 b48(v558,v559,v560) b49(v558,v559,v560,v561,v565,v566,v571)
block b48(v576:readbuf,v577:mutbuf,v578:mutbuf)
  v604:u64 = const() {"value":4294967295}
  v605:u32 = int.cast(v604) {"mode":"wrap"}
  ret(v605)
block b49(v590:readbuf,v591:mutbuf,v592:mutbuf,v593:u64,v597:u64,v598:u64,v603:u64)
  v606:u64 = const() {"value":983040}
  v607:u64 = const() {"value":65536}
  v608:u64 = const() {"value":0}
  v609:usize = int.cast(v606) {"mode":"wrap"}
  v610:usize = int.cast(v607) {"mode":"wrap"}
  v611:u8 = int.cast(v608) {"mode":"wrap"}
  _ = buffer.fill_range(v591,v609,v610,v611)
  v612:u64 = const() {"value":985088}
  v613:u64 = call(v591,v606,v612) {"function":"f41"}
  v614:u64 = const() {"value":983048}
  v615:u64 = const() {"value":749625271110744184}
  v616:bool = compare.eq(v593,v615)
  v617:u64 = const() {"value":1}
  v618:u64 = select(v616,v617,v608)
  v619:u64 = call(v591,v614,v618) {"function":"f41"}
  v620:u64 = const() {"value":256}
  v621:u64 = call(v592,v597,v620) {"function":"f17"}
  v622:u64 = const() {"value":2}
  v623:u64 = call(v592,v591,v621,v622,v608,v608) {"function":"f13"}
  v624:u64 = const() {"value":32}
  v625:u64 = call(v591,v624) {"function":"f40"}
  v626:u64 = int.mul.wrap(v623,v624)
  v627:u64 = int.add.wrap(v625,v626)
  v628:u64 = call(v591,v627) {"function":"f40"}
  v629:u64 = call(v592,v591,v628) {"function":"f82"}
  v630:bool = compare.ne(v623,v608)
  branch v630 b50(v590,v591,v592,v593,v598,v603,v623) b52(v590,v591,v592,v593,v598,v603)
block b50(v631:readbuf,v632:mutbuf,v633:mutbuf,v634:u64,v639:u64,v644:u64,v645:u64)
  v661:u64 = call(v632,v645) {"function":"f84"}
  jump b52(v631,v632,v633,v634,v639,v644)
block b52(v662:readbuf,v663:mutbuf,v664:mutbuf,v665:u64,v670:u64,v675:u64)
  v677:u64 = call(v664,v675) {"function":"f16"}
  v678:u64 = const() {"value":0}
  jump b53(v662,v663,v664,v665,v670,v675,v677,v678)
block b53(v679:readbuf,v680:mutbuf,v681:mutbuf,v682:u64,v687:u64,v692:u64,v694:u64,v695:u64)
  v696:u64 = const() {"value":18446744073709551615}
  v697:bool = compare.ne(v694,v696)
  branch v697 b54(v679,v680,v681,v682,v687,v692,v694,v695) b55(v679,v680,v681,v682,v687,v692)
block b54(v698:readbuf,v699:mutbuf,v700:mutbuf,v701:u64,v706:u64,v711:u64,v713:u64,v714:u64)
  v732:u64 = const() {"value":983168}
  v733:u64 = const() {"value":8}
  v734:u64 = int.mul.wrap(v714,v733)
  v735:u64 = int.add.wrap(v732,v734)
  v736:u64 = const() {"value":983040}
  v737:u64 = call(v699,v736) {"function":"f40"}
  v738:u64 = call(v699,v735,v737) {"function":"f41"}
  v739:u64 = const() {"value":4096}
  v740:u64 = call(v700,v713,v739) {"function":"f17"}
  v741:u64 = call(v700,v740) {"function":"f16"}
  jump b56(v698,v699,v700,v701,v706,v711,v713,v714,v741)
block b55(v715:readbuf,v716:mutbuf,v717:mutbuf,v718:u64,v723:u64,v728:u64)
  v886:u64 = const() {"value":983040}
  v887:u64 = call(v716,v886) {"function":"f40"}
  v888:u64 = const() {"value":983064}
  v889:u64 = call(v716,v888) {"function":"f40"}
  v890:u64 = const() {"value":0}
  v891:bool = compare.ne(v889,v890)
  branch v891 b64(v715,v716,v717,v718,v723,v728,v887,v891) b63(v715,v716,v717,v718,v723,v728,v887)
block b56(v742:readbuf,v743:mutbuf,v744:mutbuf,v745:u64,v750:u64,v755:u64,v757:u64,v758:u64,v759:u64)
  v760:u64 = const() {"value":18446744073709551615}
  v761:bool = compare.ne(v759,v760)
  branch v761 b57(v742,v743,v744,v745,v750,v755,v757,v758,v759) b58(v742,v743,v744,v745,v750,v755,v757,v758)
block b57(v762:readbuf,v763:mutbuf,v764:mutbuf,v765:u64,v770:u64,v775:u64,v777:u64,v778:u64,v779:u64)
  v798:u64 = call(v762,v764,v763,v779) {"function":"f83"}
  v799:u64 = const() {"value":0}
  v800:bool = compare.eq(v798,v799)
  branch v800 b59(v762,v763,v764) b60(v762,v763,v764,v765,v770,v775,v777,v778,v779)
block b58(v780:readbuf,v781:mutbuf,v782:mutbuf,v783:u64,v788:u64,v793:u64,v795:u64,v796:u64)
  v840:u64 = const() {"value":8192}
  v841:u64 = call(v782,v795,v840) {"function":"f17"}
  v842:u64 = call(v782,v781,v841) {"function":"f87"}
  v843:u64 = const() {"value":0}
  v844:bool = compare.eq(v842,v843)
  branch v844 b61(v780,v781,v782) b62(v780,v781,v782,v783,v788,v793,v795,v796)
block b59(v801:readbuf,v802:mutbuf,v803:mutbuf)
  v837:u64 = const() {"value":4294967295}
  v838:u32 = int.cast(v837) {"mode":"wrap"}
  ret(v838)
block b60(v819:readbuf,v820:mutbuf,v821:mutbuf,v822:u64,v827:u64,v832:u64,v834:u64,v835:u64,v836:u64)
  v839:u64 = call(v821,v836) {"function":"f26"}
  jump b56(v819,v820,v821,v822,v827,v832,v834,v835,v839)
block b61(v845:readbuf,v846:mutbuf,v847:mutbuf)
  v881:u64 = const() {"value":4294967295}
  v882:u32 = int.cast(v881) {"mode":"wrap"}
  ret(v882)
block b62(v863:readbuf,v864:mutbuf,v865:mutbuf,v866:u64,v871:u64,v876:u64,v878:u64,v879:u64)
  v883:u64 = const() {"value":1}
  v884:u64 = int.add.wrap(v879,v883)
  v885:u64 = call(v865,v878) {"function":"f26"}
  jump b53(v863,v864,v865,v866,v871,v876,v885,v884)
block b63(v892:readbuf,v893:mutbuf,v894:mutbuf,v895:u64,v900:u64,v905:u64,v909:u64)
  v930:u64 = const() {"value":985088}
  v931:bool = compare.le(v909,v930)
  jump b64(v892,v893,v894,v895,v900,v905,v909,v931)
block b64(v911:readbuf,v912:mutbuf,v913:mutbuf,v914:u64,v919:u64,v924:u64,v928:u64,v929:bool)
  branch v929 b66(v911,v912,v913,v914,v919,v924,v928,v929) b65(v911,v912,v913,v914,v919,v924,v928)
block b65(v932:readbuf,v933:mutbuf,v934:mutbuf,v935:u64,v940:u64,v945:u64,v949:u64)
  v970:u64 = const() {"value":985088}
  v971:u64 = const() {"value":8192}
  v972:u64 = int.add.wrap(v970,v971)
  v973:bool = compare.gt(v949,v972)
  jump b66(v932,v933,v934,v935,v940,v945,v949,v973)
block b66(v951:readbuf,v952:mutbuf,v953:mutbuf,v954:u64,v959:u64,v964:u64,v968:u64,v969:bool)
  branch v969 b67(v951,v952,v953) b68(v951,v952,v953,v954,v959,v964,v968)
block b67(v974:readbuf,v975:mutbuf,v976:mutbuf)
  v1010:u64 = const() {"value":4294967295}
  v1011:u32 = int.cast(v1010) {"mode":"wrap"}
  ret(v1011)
block b68(v992:readbuf,v993:mutbuf,v994:mutbuf,v995:u64,v1000:u64,v1005:u64,v1009:u64)
  v1012:u64 = const() {"value":749625271110744184}
  v1013:bool = compare.ne(v995,v1012)
  v1014:u64 = const() {"value":985088}
  v1015:u64 = const() {"value":4096}
  v1016:u64 = int.add.wrap(v1014,v1015)
  v1017:bool = compare.gt(v1009,v1016)
  v1018:bool = bool.and(v1013,v1017)
  branch v1018 b69(v992,v993,v994) b70(v992,v993,v994,v995,v1000,v1005,v1009)
block b69(v1019:readbuf,v1020:mutbuf,v1021:mutbuf)
  v1055:u64 = const() {"value":4294967295}
  v1056:u32 = int.cast(v1055) {"mode":"wrap"}
  ret(v1056)
block b70(v1037:readbuf,v1038:mutbuf,v1039:mutbuf,v1040:u64,v1045:u64,v1050:u64,v1054:u64)
  v1057:u64 = call(v1039,v1050) {"function":"f15"}
  v1058:u64 = call(v1038,v1057) {"function":"f85"}
  v1059:u64 = const() {"value":0}
  v1060:bool = compare.eq(v1058,v1059)
  branch v1060 b71(v1037,v1038,v1039) b72(v1037,v1038,v1039,v1040,v1045,v1054)
block b71(v1061:readbuf,v1062:mutbuf,v1063:mutbuf)
  v1097:u64 = const() {"value":4294967295}
  v1098:u32 = int.cast(v1097) {"mode":"wrap"}
  ret(v1098)
block b72(v1079:readbuf,v1080:mutbuf,v1081:mutbuf,v1082:u64,v1087:u64,v1096:u64)
  v1099:u64 = const() {"value":0}
  v1100:u64 = const() {"value":16384}
  v1101:usize = int.cast(v1099) {"mode":"wrap"}
  v1102:usize = int.cast(v1100) {"mode":"wrap"}
  v1103:u8 = int.cast(v1099) {"mode":"wrap"}
  _ = buffer.fill_range(v1080,v1101,v1102,v1103)
  v1104:u64 = const() {"value":734985536051306861}
  v1105:bool = compare.eq(v1082,v1104)
  v1106:u64 = const() {"value":734137549554151273}
  v1107:bool = compare.eq(v1082,v1106)
  v1108:bool = bool.or(v1105,v1107)
  v1109:u64 = const() {"value":320}
  v1110:u64 = const() {"value":64}
  v1111:u64 = select(v1108,v1109,v1110)
  jump b73(v1079,v1080,v1081,v1082,v1087,v1096,v1108,v1111,v1099)
block b73(v1112:readbuf,v1113:mutbuf,v1114:mutbuf,v1115:u64,v1120:u64,v1129:u64,v1130:bool,v1131:u64,v1132:u64)
  v1133:u64 = const() {"value":985088}
  v1134:u64 = int.sub.wrap(v1129,v1133)
  v1135:bool = compare.lt(v1132,v1134)
  branch v1135 b74(v1112,v1113,v1114,v1115,v1120,v1129,v1130,v1131,v1132) b75(v1112,v1113,v1114,v1115,v1120,v1130,v1131,v1132)
block b74(v1136:readbuf,v1137:mutbuf,v1138:mutbuf,v1139:u64,v1144:u64,v1153:u64,v1154:bool,v1155:u64,v1156:u64)
  v1178:u64 = int.add.wrap(v1155,v1156)
  v1179:u64 = const() {"value":985088}
  v1180:u64 = int.add.wrap(v1179,v1156)
  v1181:usize = int.cast(v1180) {"mode":"wrap"}
  v1182:u8 = buffer.load(v1137,v1181)
  v1183:u64 = int.cast(v1182) {"mode":"wrap"}
  v1184:usize = int.cast(v1178) {"mode":"wrap"}
  v1185:u8 = int.cast(v1183) {"mode":"wrap"}
  _ = buffer.store(v1137,v1184,v1185)
  v1186:u64 = const() {"value":1}
  v1187:u64 = int.add.wrap(v1156,v1186)
  jump b73(v1136,v1137,v1138,v1139,v1144,v1153,v1154,v1155,v1187)
block b75(v1157:readbuf,v1158:mutbuf,v1159:mutbuf,v1160:u64,v1165:u64,v1175:bool,v1176:u64,v1177:u64)
  branch v1175 b76(v1157,v1158,v1159,v1160,v1165,v1176,v1177) b77(v1157,v1158,v1159,v1160,v1165,v1176,v1177)
block b76(v1188:readbuf,v1189:mutbuf,v1190:mutbuf,v1191:u64,v1196:u64,v1207:u64,v1208:u64)
  v1230:u64 = int.add.wrap(v1207,v1208)
  v1231:u64 = const() {"value":734985536051306861}
  v1232:bool = compare.eq(v1191,v1231)
  v1233:u64 = const() {"value":1}
  v1234:u64 = const() {"value":2}
  v1235:u64 = select(v1232,v1233,v1234)
  v1236:u64 = const() {"value":13}
  v1237:u64 = const() {"value":16}
  v1238:u64 = select(v1232,v1236,v1237)
  v1239:u32 = call(v1189,v1190,v1196,v1230,v1235,v1238) {"function":"f94"}
  ret(v1239)
block b77(v1209:readbuf,v1210:mutbuf,v1211:mutbuf,v1212:u64,v1217:u64,v1228:u64,v1229:u64)
  v1240:u64 = int.add.wrap(v1228,v1229)
  v1241:u64 = const() {"value":749625271110744184}
  v1242:bool = compare.eq(v1212,v1241)
  v1243:u64 = const() {"value":62}
  v1244:u64 = const() {"value":183}
  v1245:u64 = select(v1242,v1243,v1244)
  v1246:u32 = call(v1210,v1211,v1217,v1240,v1245) {"function":"f92"}
  ret(v1246)
end
fn f77(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":16}
  v4:u64 = const() {"value":0}
  v5:u64 = call(v0,v2) {"function":"f16"}
  jump b1(v0,v1,v3,v4,v5)
block b1(v6:mutbuf,v7:mutbuf,v9:u64,v10:u64,v11:u64)
  v12:u64 = const() {"value":18446744073709551615}
  v13:bool = compare.ne(v11,v12)
  branch v13 b2(v6,v7,v9,v10,v11) b3(v6,v7)
block b2(v14:mutbuf,v15:mutbuf,v17:u64,v18:u64,v19:u64)
  v26:u64 = const() {"value":32}
  v27:u64 = call(v14,v19,v26) {"function":"f17"}
  v28:u64 = call(v14,v27) {"function":"f15"}
  v29:u64 = const() {"value":12}
  v30:bool = compare.gt(v28,v29)
  branch v30 b4(v14,v15) b5(v14,v15,v17,v18,v19,v27)
block b3(v20:mutbuf,v21:mutbuf)
  v354:u64 = const() {"value":1}
  ret(v354)
block b4(v31:mutbuf,v32:mutbuf)
  v45:u64 = const() {"value":0}
  ret(v45)
block b5(v38:mutbuf,v39:mutbuf,v41:u64,v42:u64,v43:u64,v44:u64)
  v46:u64 = call(v38,v44) {"function":"f16"}
  jump b6(v38,v39,v41,v42,v43,v46)
block b6(v47:mutbuf,v48:mutbuf,v50:u64,v51:u64,v52:u64,v54:u64)
  v55:u64 = const() {"value":18446744073709551615}
  v56:bool = compare.ne(v54,v55)
  branch v56 b7(v47,v48,v50,v51,v52,v54) b8(v47,v48,v50,v51,v52)
block b7(v57:mutbuf,v58:mutbuf,v60:u64,v61:u64,v62:u64,v64:u64)
  v73:u64 = call(v57,v64) {"function":"f46"}
  v74:u64 = const() {"value":7}
  v75:bool = compare.ne(v73,v74)
  v76:u64 = const() {"value":11}
  v77:bool = compare.ne(v73,v76)
  v78:bool = bool.and(v75,v77)
  branch v78 b9(v57,v58) b10(v57,v58,v60,v61,v62,v64)
block b8(v65:mutbuf,v66:mutbuf,v68:u64,v69:u64,v70:u64)
  v105:u64 = const() {"value":4096}
  v106:u64 = call(v65,v70,v105) {"function":"f17"}
  v107:u64 = call(v65,v106) {"function":"f16"}
  jump b11(v65,v66,v68,v69,v70,v107)
block b9(v79:mutbuf,v80:mutbuf)
  v97:u64 = const() {"value":0}
  ret(v97)
block b10(v88:mutbuf,v89:mutbuf,v91:u64,v92:u64,v93:u64,v95:u64)
  v98:u64 = call(v89,v95) {"function":"f43"}
  v99:u64 = const() {"value":96}
  v100:u64 = int.add.wrap(v98,v99)
  v101:u64 = call(v89,v100,v91) {"function":"f41"}
  v102:u64 = const() {"value":1}
  v103:u64 = int.add.wrap(v91,v102)
  v104:u64 = call(v88,v95) {"function":"f26"}
  jump b6(v88,v89,v103,v92,v93,v104)
block b11(v108:mutbuf,v109:mutbuf,v111:u64,v112:u64,v113:u64,v116:u64)
  v117:u64 = const() {"value":18446744073709551615}
  v118:bool = compare.ne(v116,v117)
  branch v118 b12(v108,v109,v111,v112,v113,v116) b13(v108,v109,v111,v112,v113)
block b12(v119:mutbuf,v120:mutbuf,v122:u64,v123:u64,v124:u64,v127:u64)
  v137:u64 = const() {"value":65536}
  v138:u64 = call(v119,v127,v137) {"function":"f17"}
  v139:u64 = call(v119,v138) {"function":"f15"}
  v140:u64 = const() {"value":1}
  v141:bool = compare.ne(v139,v140)
  branch v141 b14(v119,v120) b15(v119,v120,v122,v123,v124,v127,v138)
block b13(v128:mutbuf,v129:mutbuf,v131:u64,v132:u64,v133:u64)
  v202:u64 = const() {"value":8192}
  v203:u64 = call(v128,v133,v202) {"function":"f17"}
  v204:u64 = const() {"value":16384}
  v205:u64 = call(v128,v203,v204) {"function":"f17"}
  v206:u64 = const() {"value":4}
  v207:u64 = const() {"value":1886221674}
  v208:u64 = const() {"value":0}
  v209:u64 = call(v128,v205,v206,v207,v208,v208) {"function":"f20"}
  v210:bool = compare.ne(v209,v208)
  branch v210 b18(v128,v129,v131,v132,v133,v203) b19(v128,v129,v131,v132,v133,v203,v205)
block b14(v142:mutbuf,v143:mutbuf)
  v162:u64 = const() {"value":0}
  ret(v162)
block b15(v152:mutbuf,v153:mutbuf,v155:u64,v156:u64,v157:u64,v160:u64,v161:u64)
  v163:u64 = call(v152,v161) {"function":"f16"}
  v164:u64 = call(v152,v163) {"function":"f46"}
  v165:u64 = const() {"value":7}
  v166:bool = compare.ne(v164,v165)
  v167:u64 = const() {"value":11}
  v168:bool = compare.ne(v164,v167)
  v169:bool = bool.and(v166,v168)
  branch v169 b16(v152,v153) b17(v152,v153,v155,v156,v157,v160,v163)
block b16(v170:mutbuf,v171:mutbuf)
  v194:u64 = const() {"value":0}
  ret(v194)
block b17(v182:mutbuf,v183:mutbuf,v185:u64,v186:u64,v187:u64,v190:u64,v192:u64)
  v195:u64 = call(v183,v192) {"function":"f43"}
  v196:u64 = const() {"value":96}
  v197:u64 = int.add.wrap(v195,v196)
  v198:u64 = call(v183,v197,v185) {"function":"f41"}
  v199:u64 = const() {"value":1}
  v200:u64 = int.add.wrap(v185,v199)
  v201:u64 = call(v182,v190) {"function":"f26"}
  jump b11(v182,v183,v200,v186,v187,v201)
block b18(v211:mutbuf,v212:mutbuf,v214:u64,v215:u64,v216:u64,v220:u64)
  v233:u64 = const() {"value":32768}
  v234:u64 = call(v211,v220,v233) {"function":"f17"}
  v235:u64 = call(v211,v234) {"function":"f15"}
  v236:u64 = int.add.wrap(v215,v235)
  jump b25(v211,v212,v214,v236,v216)
block b19(v222:mutbuf,v223:mutbuf,v225:u64,v226:u64,v227:u64,v231:u64,v232:u64)
  v237:u64 = const() {"value":6}
  v238:u64 = const() {"value":114776262931042}
  v239:u64 = const() {"value":0}
  v240:u64 = call(v222,v232,v237,v238,v239,v239) {"function":"f20"}
  v241:bool = compare.ne(v240,v239)
  branch v241 b20(v222,v223,v225,v226,v227,v231) b21(v222,v223,v225,v226,v227,v232)
block b20(v242:mutbuf,v243:mutbuf,v245:u64,v246:u64,v247:u64,v251:u64)
  v264:u64 = const() {"value":2097152}
  v265:u64 = call(v242,v251,v264) {"function":"f17"}
  v266:u64 = const() {"value":32768}
  v267:u64 = call(v242,v265,v266) {"function":"f17"}
  v268:u64 = call(v242,v267) {"function":"f15"}
  v269:u64 = int.add.wrap(v246,v268)
  v270:u64 = const() {"value":4194304}
  v271:u64 = call(v242,v251,v270) {"function":"f17"}
  v272:u64 = call(v242,v271,v266) {"function":"f17"}
  v273:u64 = call(v242,v272) {"function":"f15"}
  v274:u64 = int.add.wrap(v269,v273)
  jump b25(v242,v243,v245,v274,v247)
block b21(v253:mutbuf,v254:mutbuf,v256:u64,v257:u64,v258:u64,v263:u64)
  v275:u64 = const() {"value":3}
  v276:u64 = const() {"value":7628146}
  v277:u64 = const() {"value":0}
  v278:u64 = call(v253,v263,v275,v276,v277,v277) {"function":"f20"}
  v279:bool = compare.eq(v278,v277)
  branch v279 b22(v253,v254) b25(v253,v254,v256,v257,v258)
block b22(v280:mutbuf,v281:mutbuf)
  v302:u64 = const() {"value":0}
  ret(v302)
block b25(v314:mutbuf,v315:mutbuf,v317:u64,v318:u64,v319:u64)
  v325:u64 = const() {"value":144}
  v326:bool = compare.gt(v317,v325)
  v327:u64 = const() {"value":40}
  v328:bool = compare.gt(v318,v327)
  v329:bool = bool.or(v326,v328)
  branch v329 b26(v314,v315) b27(v314,v315,v317,v318,v319)
block b26(v330:mutbuf,v331:mutbuf)
  v352:u64 = const() {"value":0}
  ret(v352)
block b27(v341:mutbuf,v342:mutbuf,v344:u64,v345:u64,v346:u64)
  v353:u64 = call(v341,v346) {"function":"f26"}
  jump b1(v341,v342,v344,v345,v353)
end
fn f78(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":18446744073709551615}
  v3:bool = compare.eq(v1,v2)
  branch v3 b1(v0) b2(v0,v1)
block b1(v4:mutbuf)
  v8:u64 = const() {"value":983064}
  v9:u64 = const() {"value":1}
  v10:u64 = call(v4,v8,v9) {"function":"f41"}
  v11:u64 = const() {"value":16}
  ret(v11)
block b2(v6:mutbuf,v7:u64)
  v12:u64 = call(v6,v7) {"function":"f43"}
  v13:u64 = const() {"value":96}
  v14:u64 = int.add.wrap(v12,v13)
  v15:u64 = call(v6,v14) {"function":"f40"}
  v16:u64 = const() {"value":16}
  v17:bool = compare.lt(v15,v16)
  v18:u64 = const() {"value":144}
  v19:bool = compare.ge(v15,v18)
  v20:bool = bool.or(v17,v19)
  branch v20 b3(v6) b4(v6,v15)
block b3(v21:mutbuf)
  v27:u64 = const() {"value":983064}
  v28:u64 = const() {"value":1}
  v29:u64 = call(v21,v27,v28) {"function":"f41"}
  v30:u64 = const() {"value":16}
  ret(v30)
block b4(v24:mutbuf,v26:u64)
  ret(v26)
end
fn f79(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = const() {"value":985088}
  v5:bool = compare.lt(v1,v4)
  v6:u64 = int.add.wrap(v1,v2)
  v7:u64 = const() {"value":8192}
  v8:u64 = int.add.wrap(v4,v7)
  v9:bool = compare.gt(v6,v8)
  v10:bool = bool.or(v5,v9)
  branch v10 b1(v0) b2(v0,v1,v2,v3)
block b1(v11:mutbuf)
  v19:u64 = const() {"value":983064}
  v20:u64 = const() {"value":1}
  v21:u64 = call(v11,v19,v20) {"function":"f41"}
  v22:u64 = const() {"value":0}
  ret(v22)
block b2(v15:mutbuf,v16:u64,v17:u64,v18:u64)
  v23:u64 = const() {"value":0}
  jump b3(v15,v16,v17,v18,v23)
block b3(v24:mutbuf,v25:u64,v26:u64,v27:u64,v28:u64)
  v29:bool = compare.lt(v28,v26)
  branch v29 b4(v24,v25,v26,v27,v28) b5(v24)
block b4(v30:mutbuf,v31:u64,v32:u64,v33:u64,v34:u64)
  v40:u64 = int.add.wrap(v31,v34)
  v41:u64 = const() {"value":8}
  v42:u64 = int.mul.wrap(v41,v34)
  v43:u64 = int.shr.checked(v33,v42)
  v44:u64 = const() {"value":255}
  v45:u64 = bit.and(v43,v44)
  v46:usize = int.cast(v40) {"mode":"wrap"}
  v47:u8 = int.cast(v45) {"mode":"wrap"}
  _ = buffer.store(v30,v46,v47)
  v48:u64 = const() {"value":1}
  v49:u64 = int.add.wrap(v34,v48)
  jump b3(v30,v31,v32,v33,v49)
block b5(v35:mutbuf)
  v50:u64 = const() {"value":0}
  ret(v50)
end
fn f80(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":983040}
  v4:u64 = call(v0,v3) {"function":"f40"}
  v5:u64 = call(v0,v4,v1,v2) {"function":"f79"}
  v6:u64 = int.add.wrap(v4,v1)
  v7:u64 = call(v0,v3,v6) {"function":"f41"}
  v8:u64 = const() {"value":0}
  ret(v8)
end
fn f81(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = const() {"value":144}
  v5:bool = compare.ge(v3,v4)
  branch v5 b1(v0) b2(v0,v1,v2,v3)
block b1(v6:mutbuf)
  v14:u64 = const() {"value":983064}
  v15:u64 = const() {"value":1}
  v16:u64 = call(v6,v14,v15) {"function":"f41"}
  v17:u64 = const() {"value":0}
  ret(v17)
block b2(v10:mutbuf,v11:u64,v12:u64,v13:u64)
  v18:u64 = const() {"value":983048}
  v19:u64 = call(v10,v18) {"function":"f40"}
  v20:u64 = const() {"value":0}
  v21:bool = compare.ne(v19,v20)
  branch v21 b3(v10,v11,v12,v13) b4(v10,v11,v12,v13)
block b3(v22:mutbuf,v23:u64,v24:u64,v25:u64)
  v30:u64 = const() {"value":8}
  v31:bool = compare.ge(v24,v30)
  branch v31 b5(v22,v23,v24,v25) b7(v22,v23,v24,v25)
block b4(v26:mutbuf,v27:u64,v28:u64,v29:u64)
  v62:u64 = const() {"value":4}
  v63:u64 = const() {"value":1}
  v64:bool = compare.eq(v27,v63)
  v65:u64 = const() {"value":3103785952}
  v66:u64 = const() {"value":3107980256}
  v67:u64 = select(v64,v65,v66)
  v68:u64 = bit.or(v67,v28)
  v69:u64 = const() {"value":10}
  v70:u64 = int.shl.checked(v29,v69)
  v71:u64 = bit.or(v68,v70)
  v72:u64 = call(v26,v62,v71) {"function":"f80"}
  jump b8(v26)
block b5(v32:mutbuf,v33:u64,v34:u64,v35:u64)
  v40:u64 = const() {"value":1}
  v41:u64 = const() {"value":68}
  v42:u64 = call(v32,v40,v41) {"function":"f80"}
  jump b7(v32,v33,v34,v35)
block b7(v43:mutbuf,v44:u64,v45:u64,v46:u64)
  v47:u64 = const() {"value":3}
  v48:u64 = const() {"value":1}
  v49:bool = compare.eq(v44,v48)
  v50:u64 = const() {"value":2393225}
  v51:u64 = const() {"value":2393227}
  v52:u64 = select(v49,v50,v51)
  v53:u64 = const() {"value":7}
  v54:u64 = bit.and(v45,v53)
  v55:u64 = const() {"value":11}
  v56:u64 = int.shl.checked(v54,v55)
  v57:u64 = bit.or(v52,v56)
  v58:u64 = call(v43,v47,v57) {"function":"f80"}
  v59:u64 = const() {"value":4}
  v60:u64 = int.mul.wrap(v46,v59)
  v61:u64 = call(v43,v59,v60) {"function":"f80"}
  jump b8(v43)
block b8(v73:mutbuf)
  v77:u64 = const() {"value":0}
  ret(v77)
end
fn f82(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":983048}
  v4:u64 = call(v1,v3) {"function":"f40"}
  v5:u64 = const() {"value":0}
  v6:bool = compare.ne(v4,v5)
  branch v6 b1(v0,v1,v2,v4) b2(v0,v1,v2,v4)
block b1(v7:mutbuf,v8:mutbuf,v9:u64,v10:u64)
  v15:u64 = const() {"value":3}
  v16:u64 = const() {"value":15499592}
  v17:u64 = call(v8,v15,v16) {"function":"f80"}
  v18:u64 = const() {"value":4}
  v19:u64 = const() {"value":576}
  v20:u64 = call(v8,v18,v19) {"function":"f80"}
  jump b3(v7,v8,v9,v10)
block b2(v11:mutbuf,v12:mutbuf,v13:u64,v14:u64)
  v21:u64 = const() {"value":4}
  v22:u64 = const() {"value":3506439167}
  v23:u64 = const() {"value":576}
  v24:u64 = const() {"value":10}
  v25:u64 = int.shl.checked(v23,v24)
  v26:u64 = bit.or(v22,v25)
  v27:u64 = call(v12,v21,v26) {"function":"f80"}
  jump b3(v11,v12,v13,v14)
block b3(v28:mutbuf,v29:mutbuf,v30:u64,v31:u64)
  v32:u64 = const() {"value":32}
  v33:u64 = call(v28,v30,v32) {"function":"f17"}
  v34:u64 = call(v28,v33) {"function":"f16"}
  v35:u64 = const() {"value":0}
  jump b4(v28,v29,v31,v34,v35)
block b4(v36:mutbuf,v37:mutbuf,v39:u64,v40:u64,v41:u64)
  v42:u64 = const() {"value":18446744073709551615}
  v43:bool = compare.ne(v40,v42)
  branch v43 b5(v36,v37,v39,v40,v41) b6(v36,v37)
block b5(v44:mutbuf,v45:mutbuf,v47:u64,v48:u64,v49:u64)
  v56:u64 = const() {"value":0}
  v57:bool = compare.ne(v47,v56)
  v58:u64 = const() {"value":9929981298183}
  v59:u64 = const() {"value":8}
  v60:u64 = int.mul.wrap(v59,v49)
  v61:u64 = int.shr.checked(v58,v60)
  v62:u64 = const() {"value":255}
  v63:u64 = bit.and(v61,v62)
  v64:u64 = select(v57,v63,v49)
  v65:u64 = const() {"value":1}
  v66:u64 = call(v45,v48) {"function":"f78"}
  v67:u64 = call(v45,v65,v64,v66) {"function":"f81"}
  v68:u64 = int.add.wrap(v49,v65)
  v69:u64 = call(v44,v48) {"function":"f26"}
  jump b4(v44,v45,v47,v69,v68)
block b6(v50:mutbuf,v51:mutbuf)
  v70:u64 = const() {"value":0}
  ret(v70)
end
fn f83(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":16384}
  v5:u64 = call(v1,v3,v4) {"function":"f17"}
  v6:u64 = call(v1,v5) {"function":"f88"}
  v7:u64 = const() {"value":0}
  v8:bool = compare.eq(v6,v7)
  branch v8 b1(v0,v1,v2) b2(v0,v1,v2,v3,v6)
block b1(v9:readbuf,v10:mutbuf,v11:mutbuf)
  v19:u64 = const() {"value":0}
  ret(v19)
block b2(v14:readbuf,v15:mutbuf,v16:mutbuf,v17:u64,v18:u64)
  v20:u64 = const() {"value":65536}
  v21:u64 = call(v15,v17,v20) {"function":"f17"}
  v22:u64 = call(v15,v21) {"function":"f16"}
  v23:u64 = const() {"value":983048}
  v24:u64 = call(v16,v23) {"function":"f40"}
  v25:u64 = const() {"value":0}
  v26:bool = compare.ne(v24,v25)
  v27:u64 = const() {"value":9}
  v28:u64 = select(v26,v25,v27)
  v29:u64 = const() {"value":1}
  v30:bool = compare.eq(v18,v29)
  branch v30 b3(v14,v15,v16,v17,v22,v24,v28) b4(v14,v15,v16,v17,v18,v22,v24,v28)
block b3(v31:readbuf,v32:mutbuf,v33:mutbuf,v34:u64,v36:u64,v37:u64,v38:u64)
  v47:u64 = const() {"value":131072}
  v48:u64 = call(v32,v34,v47) {"function":"f17"}
  v49:u64 = call(v32,v48) {"function":"f16"}
  v50:u64 = call(v32,v36) {"function":"f46"}
  v51:u64 = const() {"value":7}
  v52:bool = compare.ne(v50,v51)
  branch v52 b6(v31,v32,v33,v36,v37,v38,v49,v52) b5(v31,v32,v33,v36,v37,v38,v49)
block b4(v39:readbuf,v40:mutbuf,v41:mutbuf,v42:u64,v43:u64,v44:u64,v45:u64,v46:u64)
  v238:u64 = const() {"value":32768}
  v239:u64 = call(v40,v42,v238) {"function":"f17"}
  v240:u64 = call(v40,v239) {"function":"f16"}
  v241:u64 = const() {"value":0}
  jump b17(v39,v40,v41,v43,v44,v45,v46,v240,v241)
block b5(v53:readbuf,v54:mutbuf,v55:mutbuf,v58:u64,v59:u64,v60:u64,v61:u64)
  v73:u64 = call(v54,v61) {"function":"f14"}
  v74:u64 = const() {"value":3}
  v75:bool = compare.ne(v73,v74)
  jump b6(v53,v54,v55,v58,v59,v60,v61,v75)
block b6(v63:readbuf,v64:mutbuf,v65:mutbuf,v68:u64,v69:u64,v70:u64,v71:u64,v72:bool)
  branch v72 b7(v63,v64,v65) b8(v63,v64,v65,v68,v69,v70,v71)
block b7(v76:readbuf,v77:mutbuf,v78:mutbuf)
  v94:u64 = const() {"value":0}
  ret(v94)
block b8(v85:readbuf,v86:mutbuf,v87:mutbuf,v90:u64,v91:u64,v92:u64,v93:u64)
  v95:u64 = const() {"value":64}
  v96:u64 = const() {"value":56}
  v97:u64 = int.mul.wrap(v93,v96)
  v98:u64 = int.add.wrap(v95,v97)
  v99:u64 = const() {"value":24}
  v100:u64 = int.add.wrap(v98,v99)
  v101:u64 = call(v86,v100) {"function":"f40"}
  v102:u64 = call(v86,v93) {"function":"f15"}
  v103:u64 = int.add.wrap(v101,v102)
  v104:u64 = const() {"value":0}
  jump b9(v85,v86,v87,v90,v91,v92,v101,v103,v104)
block b9(v105:readbuf,v106:mutbuf,v107:mutbuf,v110:u64,v111:u64,v112:u64,v114:u64,v115:u64,v116:u64)
  v117:bool = compare.lt(v114,v115)
  branch v117 b10(v105,v106,v107,v110,v111,v112,v114,v115,v116) b11(v105,v106,v107,v110,v111,v112,v116)
block b10(v118:readbuf,v119:mutbuf,v120:mutbuf,v123:u64,v124:u64,v125:u64,v127:u64,v128:u64,v129:u64)
  v142:usize = int.cast(v127) {"mode":"wrap"}
  v143:u8 = buffer.load(v118,v142)
  v144:u64 = int.cast(v143) {"mode":"wrap"}
  v145:u64 = const() {"value":48}
  v146:u64 = int.sub.wrap(v144,v145)
  v147:u64 = const() {"value":9}
  v148:bool = compare.gt(v146,v147)
  branch v148 b12(v118,v119,v120) b13(v118,v119,v120,v123,v124,v125,v127,v128,v129,v146)
block b11(v130:readbuf,v131:mutbuf,v132:mutbuf,v135:u64,v136:u64,v137:u64,v141:u64)
  v181:u64 = const() {"value":0}
  v182:bool = compare.ne(v136,v181)
  branch v182 b14(v130,v131,v132,v135,v137,v141) b15(v130,v131,v132,v135,v137,v141)
block b12(v149:readbuf,v150:mutbuf,v151:mutbuf)
  v175:u64 = const() {"value":0}
  ret(v175)
block b13(v162:readbuf,v163:mutbuf,v164:mutbuf,v167:u64,v168:u64,v169:u64,v171:u64,v172:u64,v173:u64,v174:u64)
  v176:u64 = const() {"value":10}
  v177:u64 = int.mul.wrap(v173,v176)
  v178:u64 = int.add.wrap(v177,v174)
  v179:u64 = const() {"value":1}
  v180:u64 = int.add.wrap(v171,v179)
  jump b9(v162,v163,v164,v167,v168,v169,v180,v172,v178)
block b14(v183:readbuf,v184:mutbuf,v185:mutbuf,v188:u64,v190:u64,v194:u64)
  v207:u64 = const() {"value":1}
  v208:u64 = const() {"value":184}
  v209:u64 = call(v185,v207,v208) {"function":"f80"}
  v210:u64 = const() {"value":4}
  v211:u64 = call(v185,v210,v194) {"function":"f80"}
  jump b25(v183,v184,v185,v188,v190)
block b15(v195:readbuf,v196:mutbuf,v197:mutbuf,v200:u64,v202:u64,v206:u64)
  v212:u64 = const() {"value":4}
  v213:u64 = const() {"value":1384120329}
  v214:u64 = const() {"value":65535}
  v215:u64 = bit.and(v206,v214)
  v216:u64 = const() {"value":5}
  v217:u64 = int.shl.checked(v215,v216)
  v218:u64 = bit.or(v213,v217)
  v219:u64 = call(v197,v212,v218) {"function":"f80"}
  v220:u64 = const() {"value":1923088393}
  v221:u64 = const() {"value":16}
  v222:u64 = int.shr.checked(v206,v221)
  v223:u64 = int.shl.checked(v222,v216)
  v224:u64 = bit.or(v220,v223)
  v225:u64 = call(v197,v212,v224) {"function":"f80"}
  jump b25(v195,v196,v197,v200,v202)
block b17(v242:readbuf,v243:mutbuf,v244:mutbuf,v246:u64,v247:u64,v248:u64,v249:u64,v251:u64,v252:u64)
  v253:u64 = const() {"value":18446744073709551615}
  v254:bool = compare.ne(v251,v253)
  branch v254 b18(v242,v243,v244,v246,v247,v248,v249,v251,v252) b19(v242,v243,v244,v246,v247,v248,v249)
block b18(v255:readbuf,v256:mutbuf,v257:mutbuf,v259:u64,v260:u64,v261:u64,v262:u64,v264:u64,v265:u64)
  v277:u64 = const() {"value":3}
  v278:bool = compare.ge(v265,v277)
  branch v278 b20(v255,v256,v257) b21(v255,v256,v257,v259,v260,v261,v262,v264,v265)
block b19(v266:readbuf,v267:mutbuf,v268:mutbuf,v270:u64,v271:u64,v272:u64,v273:u64)
  v310:u64 = const() {"value":0}
  v311:bool = compare.ne(v272,v310)
  branch v311 b22(v266,v267,v268,v270,v271,v273) b23(v266,v267,v268,v270,v271,v273)
block b20(v279:readbuf,v280:mutbuf,v281:mutbuf)
  v301:u64 = const() {"value":0}
  ret(v301)
block b21(v290:readbuf,v291:mutbuf,v292:mutbuf,v294:u64,v295:u64,v296:u64,v297:u64,v299:u64,v300:u64)
  v302:u64 = const() {"value":0}
  v303:u64 = int.add.wrap(v297,v300)
  v304:u64 = call(v291,v292,v299) {"function":"f44"}
  v305:u64 = call(v292,v304) {"function":"f78"}
  v306:u64 = call(v292,v302,v303,v305) {"function":"f81"}
  v307:u64 = const() {"value":1}
  v308:u64 = int.add.wrap(v300,v307)
  v309:u64 = call(v291,v299) {"function":"f26"}
  jump b17(v290,v291,v292,v294,v295,v296,v297,v309,v308)
block b22(v312:readbuf,v313:mutbuf,v314:mutbuf,v316:u64,v317:u64,v319:u64)
  v334:u64 = call(v314,v316) {"function":"f90"}
  jump b25(v312,v313,v314,v317,v319)
block b23(v323:readbuf,v324:mutbuf,v325:mutbuf,v327:u64,v328:u64,v330:u64)
  v335:u64 = call(v325,v327) {"function":"f89"}
  jump b25(v323,v324,v325,v328,v330)
block b25(v347:readbuf,v348:mutbuf,v349:mutbuf,v352:u64,v354:u64)
  v355:u64 = const() {"value":1}
  v356:u64 = call(v349,v352) {"function":"f78"}
  v357:u64 = call(v349,v355,v354,v356) {"function":"f81"}
  ret(v355)
end
fn f84(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":983056}
  v3:u64 = call(v0,v2) {"function":"f40"}
  v4:u64 = const() {"value":33}
  v5:bool = compare.ge(v3,v4)
  v6:u64 = const() {"value":16}
  v7:bool = compare.ge(v1,v6)
  v8:bool = bool.or(v5,v7)
  branch v8 b1(v0) b2(v0,v1,v3)
block b1(v9:mutbuf)
  v15:u64 = const() {"value":983064}
  v16:u64 = const() {"value":1}
  v17:u64 = call(v9,v15,v16) {"function":"f41"}
  v18:u64 = const() {"value":0}
  ret(v18)
block b2(v12:mutbuf,v13:u64,v14:u64)
  v19:u64 = const() {"value":983048}
  v20:u64 = call(v12,v19) {"function":"f40"}
  v21:u64 = const() {"value":0}
  v22:bool = compare.ne(v20,v21)
  branch v22 b3(v12,v13,v14) b5(v12,v13,v14)
block b3(v23:mutbuf,v24:u64,v25:u64)
  v29:u64 = const() {"value":1}
  v30:u64 = const() {"value":233}
  v31:u64 = call(v23,v29,v30) {"function":"f80"}
  jump b5(v23,v24,v25)
block b5(v32:mutbuf,v33:u64,v34:u64)
  v35:u64 = const() {"value":983552}
  v36:u64 = const() {"value":16}
  v37:u64 = int.mul.wrap(v34,v36)
  v38:u64 = int.add.wrap(v35,v37)
  v39:u64 = const() {"value":983040}
  v40:u64 = call(v32,v39) {"function":"f40"}
  v41:u64 = call(v32,v38,v40) {"function":"f41"}
  v42:u64 = const() {"value":8}
  v43:u64 = int.add.wrap(v38,v42)
  v44:u64 = call(v32,v43,v33) {"function":"f41"}
  v45:u64 = const() {"value":983056}
  v46:u64 = const() {"value":1}
  v47:u64 = int.add.wrap(v34,v46)
  v48:u64 = call(v32,v45,v47) {"function":"f41"}
  v49:u64 = const() {"value":4}
  v50:u64 = const() {"value":0}
  v51:u64 = call(v32,v49,v50) {"function":"f80"}
  ret(v50)
end
fn f85(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  jump b1(v0,v1,v2)
block b1(v3:mutbuf,v4:u64,v5:u64)
  v6:u64 = const() {"value":983056}
  v7:u64 = call(v3,v6) {"function":"f40"}
  v8:bool = compare.lt(v5,v7)
  branch v8 b2(v3,v4,v5) b3(v3)
block b2(v9:mutbuf,v10:u64,v11:u64)
  v15:u64 = const() {"value":983552}
  v16:u64 = const() {"value":16}
  v17:u64 = int.mul.wrap(v11,v16)
  v18:u64 = int.add.wrap(v15,v17)
  v19:u64 = call(v9,v18) {"function":"f40"}
  v20:u64 = const() {"value":8}
  v21:u64 = int.add.wrap(v18,v20)
  v22:u64 = call(v9,v21) {"function":"f40"}
  v23:bool = compare.ge(v22,v10)
  branch v23 b4(v9) b5(v9,v10,v11,v19,v22)
block b3(v12:mutbuf)
  v148:u64 = const() {"value":983064}
  v149:u64 = call(v12,v148) {"function":"f40"}
  v150:u64 = const() {"value":0}
  v151:bool = compare.eq(v149,v150)
  v152:u64 = const() {"value":1}
  v153:u64 = select(v151,v152,v150)
  ret(v153)
block b4(v24:mutbuf)
  v34:u64 = const() {"value":0}
  ret(v34)
block b5(v29:mutbuf,v30:u64,v31:u64,v32:u64,v33:u64)
  v35:u64 = const() {"value":983168}
  v36:u64 = const() {"value":8}
  v37:u64 = int.mul.wrap(v33,v36)
  v38:u64 = int.add.wrap(v35,v37)
  v39:u64 = call(v29,v38) {"function":"f40"}
  v40:u64 = const() {"value":985088}
  v41:bool = compare.lt(v39,v40)
  branch v41 b7(v29,v30,v31,v32,v39,v41) b6(v29,v30,v31,v32,v39)
block b6(v42:mutbuf,v43:u64,v44:u64,v45:u64,v47:u64)
  v56:u64 = const() {"value":983040}
  v57:u64 = call(v42,v56) {"function":"f40"}
  v58:bool = compare.ge(v47,v57)
  jump b7(v42,v43,v44,v45,v47,v58)
block b7(v49:mutbuf,v50:u64,v51:u64,v52:u64,v54:u64,v55:bool)
  branch v55 b9(v49,v50,v51,v52,v54,v55) b8(v49,v50,v51,v52,v54)
block b8(v59:mutbuf,v60:u64,v61:u64,v62:u64,v64:u64)
  v73:u64 = const() {"value":985088}
  v74:bool = compare.lt(v62,v73)
  jump b9(v59,v60,v61,v62,v64,v74)
block b9(v66:mutbuf,v67:u64,v68:u64,v69:u64,v71:u64,v72:bool)
  branch v72 b11(v66,v67,v68,v69,v71,v72) b10(v66,v67,v68,v69,v71)
block b10(v75:mutbuf,v76:u64,v77:u64,v78:u64,v80:u64)
  v89:u64 = const() {"value":4}
  v90:u64 = int.add.wrap(v78,v89)
  v91:u64 = const() {"value":983040}
  v92:u64 = call(v75,v91) {"function":"f40"}
  v93:bool = compare.gt(v90,v92)
  jump b11(v75,v76,v77,v78,v80,v93)
block b11(v82:mutbuf,v83:u64,v84:u64,v85:u64,v87:u64,v88:bool)
  branch v88 b12(v82) b13(v82,v83,v84,v85,v87)
block b12(v94:mutbuf)
  v106:u64 = const() {"value":0}
  ret(v106)
block b13(v100:mutbuf,v101:u64,v102:u64,v103:u64,v105:u64)
  v107:u64 = const() {"value":983048}
  v108:u64 = call(v100,v107) {"function":"f40"}
  v109:u64 = const() {"value":0}
  v110:bool = compare.ne(v108,v109)
  branch v110 b14(v100,v101,v102,v103,v105) b15(v100,v101,v102,v103,v105)
block b14(v111:mutbuf,v112:u64,v113:u64,v114:u64,v116:u64)
  v123:u64 = const() {"value":4}
  v124:u64 = const() {"value":4294967296}
  v125:u64 = int.add.wrap(v124,v116)
  v126:u64 = int.sub.wrap(v125,v114)
  v127:u64 = int.sub.wrap(v126,v123)
  v128:u64 = call(v111,v114,v123,v127) {"function":"f79"}
  jump b16(v111,v112,v113)
block b15(v117:mutbuf,v118:u64,v119:u64,v120:u64,v122:u64)
  v129:u64 = const() {"value":4}
  v130:u64 = const() {"value":335544320}
  v131:u64 = const() {"value":268435456}
  v132:u64 = int.add.wrap(v131,v122)
  v133:u64 = int.sub.wrap(v132,v120)
  v134:u64 = const() {"value":2}
  v135:u64 = int.shr.checked(v133,v134)
  v136:u64 = const() {"value":67108863}
  v137:u64 = bit.and(v135,v136)
  v138:u64 = bit.or(v130,v137)
  v139:u64 = call(v117,v120,v129,v138) {"function":"f79"}
  jump b16(v117,v118,v119)
block b16(v140:mutbuf,v141:u64,v142:u64)
  v146:u64 = const() {"value":1}
  v147:u64 = int.add.wrap(v142,v146)
  jump b1(v140,v141,v147)
end
fn f86(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":524288}
  v4:u64 = call(v0,v2,v3) {"function":"f17"}
  v5:u64 = const() {"value":2}
  v6:u64 = const() {"value":0}
  v7:u64 = call(v0,v1,v4,v5,v6,v6) {"function":"f13"}
  v8:u64 = const() {"value":16}
  v9:bool = compare.ge(v7,v8)
  branch v9 b1(v0,v1) b2(v0,v1,v2,v7)
block b1(v10:mutbuf,v11:mutbuf)
  v18:u64 = const() {"value":983064}
  v19:u64 = const() {"value":1}
  v20:u64 = call(v11,v18,v19) {"function":"f41"}
  v21:u64 = const() {"value":0}
  ret(v21)
block b2(v14:mutbuf,v15:mutbuf,v16:u64,v17:u64)
  v22:u64 = const() {"value":32}
  v23:u64 = call(v15,v22) {"function":"f40"}
  v24:u64 = int.mul.wrap(v17,v22)
  v25:u64 = int.add.wrap(v23,v24)
  v26:u64 = call(v15,v25) {"function":"f40"}
  v27:u64 = const() {"value":983048}
  v28:u64 = call(v15,v27) {"function":"f40"}
  v29:u64 = const() {"value":0}
  v30:bool = compare.ne(v28,v29)
  v31:u64 = const() {"value":9}
  v32:u64 = select(v30,v29,v31)
  v33:u64 = const() {"value":32768}
  v34:u64 = call(v14,v16,v33) {"function":"f17"}
  v35:u64 = call(v14,v34) {"function":"f16"}
  jump b3(v14,v15,v17,v26,v32,v35,v29)
block b3(v36:mutbuf,v37:mutbuf,v39:u64,v40:u64,v41:u64,v42:u64,v43:u64)
  v44:u64 = const() {"value":18446744073709551615}
  v45:bool = compare.ne(v42,v44)
  branch v45 b4(v36,v37,v39,v40,v41,v42,v43) b5(v36,v37,v39,v40,v41)
block b4(v46:mutbuf,v47:mutbuf,v49:u64,v50:u64,v51:u64,v52:u64,v53:u64)
  v62:u64 = const() {"value":0}
  v63:u64 = call(v46,v47,v52) {"function":"f44"}
  v64:u64 = call(v47,v63) {"function":"f78"}
  v65:u64 = call(v47,v62,v51,v64) {"function":"f81"}
  v66:u64 = const() {"value":1}
  v67:u64 = call(v47,v66,v51,v53) {"function":"f81"}
  v68:u64 = int.add.wrap(v53,v66)
  v69:u64 = call(v46,v52) {"function":"f26"}
  jump b3(v46,v47,v49,v50,v51,v69,v68)
block b5(v54:mutbuf,v55:mutbuf,v57:u64,v58:u64,v59:u64)
  v70:u64 = const() {"value":32}
  v71:u64 = call(v54,v58,v70) {"function":"f17"}
  v72:u64 = call(v54,v71) {"function":"f16"}
  v73:u64 = const() {"value":0}
  jump b6(v54,v55,v57,v59,v73,v72)
block b6(v74:mutbuf,v75:mutbuf,v77:u64,v79:u64,v81:u64,v82:u64)
  v83:u64 = const() {"value":18446744073709551615}
  v84:bool = compare.ne(v82,v83)
  branch v84 b7(v74,v75,v77,v79,v81,v82) b8(v74,v75,v77)
block b7(v85:mutbuf,v86:mutbuf,v88:u64,v90:u64,v92:u64,v93:u64)
  v103:u64 = const() {"value":0}
  v104:u64 = call(v86,v103,v90,v92) {"function":"f81"}
  v105:u64 = const() {"value":1}
  v106:u64 = call(v86,v93) {"function":"f78"}
  v107:u64 = call(v86,v105,v90,v106) {"function":"f81"}
  v108:u64 = int.add.wrap(v92,v105)
  v109:u64 = call(v85,v93) {"function":"f26"}
  jump b6(v85,v86,v88,v90,v108,v109)
block b8(v94:mutbuf,v95:mutbuf,v97:u64)
  v110:u64 = call(v95,v97) {"function":"f84"}
  v111:u64 = const() {"value":0}
  ret(v111)
end
fn f87(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":16384}
  v4:u64 = call(v0,v2,v3) {"function":"f17"}
  v5:u64 = const() {"value":983048}
  v6:u64 = call(v1,v5) {"function":"f40"}
  v7:u64 = const() {"value":3}
  v8:u64 = const() {"value":7628146}
  v9:u64 = const() {"value":0}
  v10:u64 = call(v0,v4,v7,v8,v9,v9) {"function":"f20"}
  v11:bool = compare.ne(v10,v9)
  branch v11 b1(v0,v1,v2,v6) b2(v0,v1,v2,v4,v6)
block b1(v12:mutbuf,v13:mutbuf,v14:u64,v16:u64)
  v22:u64 = const() {"value":262144}
  v23:u64 = call(v12,v14,v22) {"function":"f17"}
  v24:u64 = call(v12,v23) {"function":"f16"}
  v25:u64 = const() {"value":0}
  v26:u64 = call(v12,v13,v24) {"function":"f44"}
  v27:u64 = call(v13,v26) {"function":"f78"}
  v28:u64 = call(v13,v25,v25,v27) {"function":"f81"}
  v29:bool = compare.ne(v16,v25)
  branch v29 b3(v12,v13) b4(v12,v13)
block b2(v17:mutbuf,v18:mutbuf,v19:u64,v20:u64,v21:u64)
  v66:u64 = const() {"value":4}
  v67:u64 = const() {"value":1886221674}
  v68:u64 = const() {"value":0}
  v69:u64 = call(v17,v20,v66,v67,v68,v68) {"function":"f20"}
  v70:bool = compare.ne(v69,v68)
  branch v70 b6(v17,v18,v19) b7(v17,v18,v19,v20,v21)
block b3(v30:mutbuf,v31:mutbuf)
  v42:u64 = const() {"value":3}
  v43:u64 = const() {"value":12878152}
  v44:u64 = call(v31,v42,v43) {"function":"f80"}
  v45:u64 = const() {"value":4}
  v46:u64 = const() {"value":576}
  v47:u64 = call(v31,v45,v46) {"function":"f80"}
  v48:u64 = const() {"value":1}
  v49:u64 = const() {"value":195}
  v50:u64 = call(v31,v48,v49) {"function":"f80"}
  jump b17(v30,v31)
block b4(v36:mutbuf,v37:mutbuf)
  v51:u64 = const() {"value":4}
  v52:u64 = const() {"value":2432697343}
  v53:u64 = const() {"value":576}
  v54:u64 = const() {"value":10}
  v55:u64 = int.shl.checked(v53,v54)
  v56:u64 = bit.or(v52,v55)
  v57:u64 = call(v37,v51,v56) {"function":"f80"}
  v58:u64 = const() {"value":3596551104}
  v59:u64 = call(v37,v51,v58) {"function":"f80"}
  jump b17(v36,v37)
block b6(v71:mutbuf,v72:mutbuf,v73:u64)
  v81:u64 = call(v71,v72,v73) {"function":"f86"}
  jump b17(v71,v72)
block b7(v76:mutbuf,v77:mutbuf,v78:u64,v79:u64,v80:u64)
  v82:u64 = const() {"value":6}
  v83:u64 = const() {"value":114776262931042}
  v84:u64 = const() {"value":0}
  v85:u64 = call(v76,v79,v82,v83,v84,v84) {"function":"f20"}
  v86:bool = compare.ne(v85,v84)
  branch v86 b8(v76,v77,v78,v80) b9(v76,v77)
block b8(v87:mutbuf,v88:mutbuf,v89:u64,v91:u64)
  v97:u64 = const() {"value":1048576}
  v98:u64 = call(v87,v89,v97) {"function":"f17"}
  v99:u64 = const() {"value":0}
  v100:bool = compare.ne(v91,v99)
  v101:u64 = const() {"value":9}
  v102:u64 = select(v100,v99,v101)
  v103:u64 = call(v87,v88,v98) {"function":"f44"}
  v104:u64 = call(v88,v103) {"function":"f78"}
  v105:u64 = call(v88,v99,v102,v104) {"function":"f81"}
  branch v100 b10(v87,v88,v89,v91) b12(v87,v88,v89,v91)
block b9(v92:mutbuf,v93:mutbuf)
  v177:u64 = const() {"value":0}
  ret(v177)
block b10(v106:mutbuf,v107:mutbuf,v108:u64,v110:u64)
  v118:u64 = const() {"value":4}
  v119:u64 = const() {"value":2215624837}
  v120:u64 = call(v107,v118,v119) {"function":"f80"}
  jump b12(v106,v107,v108,v110)
block b12(v121:mutbuf,v122:mutbuf,v123:u64,v125:u64)
  v127:u64 = const() {"value":983040}
  v128:u64 = call(v122,v127) {"function":"f40"}
  v129:u64 = const() {"value":4}
  v130:u64 = const() {"value":0}
  v131:u64 = call(v122,v129,v130) {"function":"f80"}
  v132:u64 = const() {"value":2097152}
  v133:u64 = call(v121,v123,v132) {"function":"f17"}
  v134:u64 = call(v121,v122,v133) {"function":"f86"}
  v135:bool = compare.ne(v125,v130)
  branch v135 b13(v121,v122,v123,v128) b14(v121,v122,v123,v128)
block b13(v136:mutbuf,v137:mutbuf,v138:u64,v142:u64)
  v150:u64 = const() {"value":4}
  v151:u64 = const() {"value":983040}
  v152:u64 = call(v137,v151) {"function":"f40"}
  v153:u64 = int.sub.wrap(v152,v142)
  v154:u64 = int.sub.wrap(v153,v150)
  v155:u64 = call(v137,v142,v150,v154) {"function":"f79"}
  jump b15(v136,v137,v138)
block b14(v143:mutbuf,v144:mutbuf,v145:u64,v149:u64)
  v156:u64 = const() {"value":4}
  v157:u64 = const() {"value":872415241}
  v158:u64 = const() {"value":983040}
  v159:u64 = call(v144,v158) {"function":"f40"}
  v160:u64 = int.sub.wrap(v159,v149)
  v161:u64 = const() {"value":2}
  v162:u64 = int.shr.checked(v160,v161)
  v163:u64 = const() {"value":5}
  v164:u64 = int.shl.checked(v162,v163)
  v165:u64 = bit.or(v157,v164)
  v166:u64 = call(v144,v149,v156,v165) {"function":"f79"}
  jump b15(v143,v144,v145)
block b15(v167:mutbuf,v168:mutbuf,v169:u64)
  v174:u64 = const() {"value":4194304}
  v175:u64 = call(v167,v169,v174) {"function":"f17"}
  v176:u64 = call(v167,v168,v175) {"function":"f86"}
  jump b17(v167,v168)
block b17(v183:mutbuf,v184:mutbuf)
  v188:u64 = const() {"value":1}
  ret(v188)
end
fn f88(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":5}
  v3:u64 = const() {"value":500152823651}
  v4:u64 = const() {"value":0}
  v5:u64 = call(v0,v1,v2,v3,v4,v4) {"function":"f20"}
  v6:bool = compare.ne(v5,v4)
  branch v6 b1(v0) b2(v0,v1)
block b1(v7:mutbuf)
  v11:u64 = const() {"value":1}
  ret(v11)
block b2(v9:mutbuf,v10:u64)
  v12:u64 = const() {"value":12}
  v13:u64 = const() {"value":3342907191969738345}
  v14:u64 = const() {"value":1885434487}
  v15:u64 = const() {"value":0}
  v16:u64 = call(v9,v10,v12,v13,v14,v15) {"function":"f20"}
  v17:bool = compare.ne(v16,v15)
  branch v17 b3(v9) b4(v9,v10)
block b3(v18:mutbuf)
  v22:u64 = const() {"value":2}
  ret(v22)
block b4(v20:mutbuf,v21:u64)
  v23:u64 = const() {"value":12}
  v24:u64 = const() {"value":3342363011023400553}
  v25:u64 = const() {"value":1885434487}
  v26:u64 = const() {"value":0}
  v27:u64 = call(v20,v21,v23,v24,v25,v26) {"function":"f20"}
  v28:bool = compare.ne(v27,v26)
  branch v28 b5(v20) b6(v20,v21)
block b5(v29:mutbuf)
  v33:u64 = const() {"value":3}
  ret(v33)
block b6(v31:mutbuf,v32:u64)
  v34:u64 = const() {"value":12}
  v35:u64 = const() {"value":3345177735020703337}
  v36:u64 = const() {"value":1885434487}
  v37:u64 = const() {"value":0}
  v38:u64 = call(v31,v32,v34,v35,v36,v37) {"function":"f20"}
  v39:bool = compare.ne(v38,v37)
  branch v39 b7(v31) b8(v31,v32)
block b7(v40:mutbuf)
  v44:u64 = const() {"value":4}
  ret(v44)
block b8(v42:mutbuf,v43:u64)
  v45:u64 = const() {"value":7}
  v46:u64 = const() {"value":28268861341329762}
  v47:u64 = const() {"value":0}
  v48:u64 = call(v42,v43,v45,v46,v47,v47) {"function":"f20"}
  v49:bool = compare.ne(v48,v47)
  branch v49 b9(v42) b10(v42,v43)
block b9(v50:mutbuf)
  v54:u64 = const() {"value":5}
  ret(v54)
block b10(v52:mutbuf,v53:u64)
  v55:u64 = const() {"value":6}
  v56:u64 = const() {"value":125821846317410}
  v57:u64 = const() {"value":0}
  v58:u64 = call(v52,v53,v55,v56,v57,v57) {"function":"f20"}
  v59:bool = compare.ne(v58,v57)
  branch v59 b11(v52) b12(v52,v53)
block b11(v60:mutbuf)
  v64:u64 = const() {"value":6}
  ret(v64)
block b12(v62:mutbuf,v63:u64)
  v65:u64 = const() {"value":7}
  v66:u64 = const() {"value":32210709311154530}
  v67:u64 = const() {"value":0}
  v68:u64 = call(v62,v63,v65,v66,v67,v67) {"function":"f20"}
  v69:bool = compare.ne(v68,v67)
  branch v69 b13(v62) b14(v62,v63)
block b13(v70:mutbuf)
  v74:u64 = const() {"value":7}
  ret(v74)
block b14(v72:mutbuf,v73:u64)
  v75:u64 = const() {"value":7}
  v76:u64 = const() {"value":32773616314902882}
  v77:u64 = const() {"value":0}
  v78:u64 = call(v72,v73,v75,v76,v77,v77) {"function":"f20"}
  v79:bool = compare.ne(v78,v77)
  branch v79 b15(v72) b16(v72,v73)
block b15(v80:mutbuf)
  v84:u64 = const() {"value":8}
  ret(v84)
block b16(v82:mutbuf,v83:u64)
  v85:u64 = const() {"value":8}
  v86:u64 = const() {"value":7236828503246597986}
  v87:u64 = const() {"value":0}
  v88:u64 = call(v82,v83,v85,v86,v87,v87) {"function":"f20"}
  v89:bool = compare.ne(v88,v87)
  branch v89 b17(v82) b18(v82,v83)
block b17(v90:mutbuf)
  v94:u64 = const() {"value":9}
  ret(v94)
block b18(v92:mutbuf,v93:u64)
  v95:u64 = const() {"value":7}
  v96:u64 = const() {"value":32210392523435874}
  v97:u64 = const() {"value":0}
  v98:u64 = call(v92,v93,v95,v96,v97,v97) {"function":"f20"}
  v99:bool = compare.ne(v98,v97)
  branch v99 b19(v92) b20(v92,v93)
block b19(v100:mutbuf)
  v104:u64 = const() {"value":10}
  ret(v104)
block b20(v102:mutbuf,v103:u64)
  v105:u64 = const() {"value":8}
  v106:u64 = const() {"value":8390045776481316706}
  v107:u64 = const() {"value":0}
  v108:u64 = call(v102,v103,v105,v106,v107,v107) {"function":"f20"}
  v109:bool = compare.ne(v108,v107)
  branch v109 b21(v102) b22(v102,v103)
block b21(v110:mutbuf)
  v114:u64 = const() {"value":11}
  ret(v114)
block b22(v112:mutbuf,v113:u64)
  v115:u64 = const() {"value":10}
  v116:u64 = const() {"value":3343204061216075619}
  v117:u64 = const() {"value":29029}
  v118:u64 = const() {"value":0}
  v119:u64 = call(v112,v113,v115,v116,v117,v118) {"function":"f20"}
  v120:bool = compare.ne(v119,v118)
  branch v120 b23(v112) b24(v112,v113)
block b23(v121:mutbuf)
  v125:u64 = const() {"value":12}
  ret(v125)
block b24(v123:mutbuf,v124:u64)
  v126:u64 = const() {"value":10}
  v127:u64 = const() {"value":3343204061216075619}
  v128:u64 = const() {"value":25966}
  v129:u64 = const() {"value":0}
  v130:u64 = call(v123,v124,v126,v127,v128,v129) {"function":"f20"}
  v131:bool = compare.ne(v130,v129)
  branch v131 b25(v123) b26(v123,v124)
block b25(v132:mutbuf)
  v136:u64 = const() {"value":13}
  ret(v136)
block b26(v134:mutbuf,v135:u64)
  v137:u64 = const() {"value":10}
  v138:u64 = const() {"value":3343204061216075619}
  v139:u64 = const() {"value":29804}
  v140:u64 = const() {"value":0}
  v141:u64 = call(v134,v135,v137,v138,v139,v140) {"function":"f20"}
  v142:bool = compare.ne(v141,v140)
  branch v142 b27(v134) b28(v134,v135)
block b27(v143:mutbuf)
  v147:u64 = const() {"value":14}
  ret(v147)
block b28(v145:mutbuf,v146:u64)
  v148:u64 = const() {"value":10}
  v149:u64 = const() {"value":3343204061216075619}
  v150:u64 = const() {"value":25964}
  v151:u64 = const() {"value":0}
  v152:u64 = call(v145,v146,v148,v149,v150,v151) {"function":"f20"}
  v153:bool = compare.ne(v152,v151)
  branch v153 b29(v145) b30(v145,v146)
block b29(v154:mutbuf)
  v158:u64 = const() {"value":15}
  ret(v158)
block b30(v156:mutbuf,v157:u64)
  v159:u64 = const() {"value":10}
  v160:u64 = const() {"value":3343204061216075619}
  v161:u64 = const() {"value":29799}
  v162:u64 = const() {"value":0}
  v163:u64 = call(v156,v157,v159,v160,v161,v162) {"function":"f20"}
  v164:bool = compare.ne(v163,v162)
  branch v164 b31(v156) b32(v156,v157)
block b31(v165:mutbuf)
  v169:u64 = const() {"value":16}
  ret(v169)
block b32(v167:mutbuf,v168:u64)
  v170:u64 = const() {"value":10}
  v171:u64 = const() {"value":3343204061216075619}
  v172:u64 = const() {"value":25959}
  v173:u64 = const() {"value":0}
  v174:u64 = call(v167,v168,v170,v171,v172,v173) {"function":"f20"}
  v175:bool = compare.ne(v174,v173)
  branch v175 b33(v167) b34(v167,v168)
block b33(v176:mutbuf)
  v180:u64 = const() {"value":17}
  ret(v180)
block b34(v178:mutbuf,v179:u64)
  v181:u64 = const() {"value":6}
  v182:u64 = const() {"value":127970252186995}
  v183:u64 = const() {"value":0}
  v184:u64 = call(v178,v179,v181,v182,v183,v183) {"function":"f20"}
  v185:bool = compare.ne(v184,v183)
  v186:u64 = const() {"value":18}
  v187:u64 = select(v185,v186,v183)
  ret(v187)
end
fn f89(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":2}
  v3:bool = compare.eq(v1,v2)
  branch v3 b1(v0) b2(v0,v1)
block b1(v4:mutbuf)
  v8:u64 = const() {"value":4}
  v9:u64 = const() {"value":185205033}
  v10:u64 = call(v4,v8,v9) {"function":"f80"}
  ret(v10)
block b2(v6:mutbuf,v7:u64)
  v11:u64 = const() {"value":3}
  v12:bool = compare.eq(v7,v11)
  branch v12 b3(v6) b4(v6,v7)
block b3(v13:mutbuf)
  v17:u64 = const() {"value":4}
  v18:u64 = const() {"value":1258946857}
  v19:u64 = call(v13,v17,v18) {"function":"f80"}
  ret(v19)
block b4(v15:mutbuf,v16:u64)
  v20:u64 = const() {"value":4}
  v21:bool = compare.eq(v16,v20)
  branch v21 b5(v15) b6(v15,v16)
block b5(v22:mutbuf)
  v26:u64 = const() {"value":4}
  v27:u64 = const() {"value":453672233}
  v28:u64 = call(v22,v26,v27) {"function":"f80"}
  ret(v28)
block b6(v24:mutbuf,v25:u64)
  v29:u64 = const() {"value":5}
  v30:bool = compare.eq(v25,v29)
  branch v30 b7(v24) b8(v24,v25)
block b7(v31:mutbuf)
  v35:u64 = const() {"value":4}
  v36:u64 = const() {"value":168427817}
  v37:u64 = call(v31,v35,v36) {"function":"f80"}
  ret(v37)
block b8(v33:mutbuf,v34:u64)
  v38:u64 = const() {"value":6}
  v39:bool = compare.eq(v34,v38)
  branch v39 b9(v33) b10(v33,v34)
block b9(v40:mutbuf)
  v44:u64 = const() {"value":4}
  v45:u64 = const() {"value":705298729}
  v46:u64 = call(v40,v44,v45) {"function":"f80"}
  ret(v46)
block b10(v42:mutbuf,v43:u64)
  v47:u64 = const() {"value":7}
  v48:bool = compare.eq(v43,v47)
  branch v48 b11(v42) b12(v42,v43)
block b11(v49:mutbuf)
  v53:u64 = const() {"value":4}
  v54:u64 = const() {"value":1242169641}
  v55:u64 = call(v49,v53,v54) {"function":"f80"}
  ret(v55)
block b12(v51:mutbuf,v52:u64)
  v56:u64 = const() {"value":8}
  v57:bool = compare.eq(v52,v56)
  branch v57 b13(v51) b14(v51,v52)
block b13(v58:mutbuf)
  v62:u64 = const() {"value":4}
  v63:u64 = const() {"value":707331049}
  v64:u64 = call(v58,v62,v63) {"function":"f80"}
  ret(v64)
block b14(v60:mutbuf,v61:u64)
  v65:u64 = const() {"value":9}
  v66:bool = compare.eq(v61,v65)
  branch v66 b15(v60) b16(v60,v61)
block b15(v67:mutbuf)
  v71:u64 = const() {"value":4}
  v72:u64 = const() {"value":168427817}
  v73:u64 = call(v67,v71,v72) {"function":"f80"}
  ret(v73)
block b16(v69:mutbuf,v70:u64)
  v74:u64 = const() {"value":10}
  v75:bool = compare.eq(v70,v74)
  branch v75 b17(v69) b18(v69,v70)
block b17(v76:mutbuf)
  v80:u64 = const() {"value":4}
  v81:u64 = const() {"value":705298729}
  v82:u64 = call(v76,v80,v81) {"function":"f80"}
  ret(v82)
block b18(v78:mutbuf,v79:u64)
  v83:u64 = const() {"value":11}
  v84:bool = compare.eq(v79,v83)
  branch v84 b19(v78) b20(v78,v79)
block b19(v85:mutbuf)
  v89:u64 = const() {"value":4}
  v90:u64 = const() {"value":1375732009}
  v91:u64 = call(v85,v89,v90) {"function":"f80"}
  ret(v91)
block b20(v87:mutbuf,v88:u64)
  v92:u64 = const() {"value":12}
  v93:bool = compare.eq(v88,v92)
  branch v93 b21(v87) b22(v87,v88)
block b21(v94:mutbuf)
  v98:u64 = const() {"value":4}
  v99:u64 = const() {"value":1795817791}
  v100:u64 = call(v94,v98,v99) {"function":"f80"}
  v101:u64 = const() {"value":446633961}
  v102:u64 = call(v94,v98,v101) {"function":"f80"}
  ret(v102)
block b22(v96:mutbuf,v97:u64)
  v103:u64 = const() {"value":13}
  v104:bool = compare.eq(v97,v103)
  branch v104 b23(v96) b24(v96,v97)
block b23(v105:mutbuf)
  v109:u64 = const() {"value":4}
  v110:u64 = const() {"value":1795817791}
  v111:u64 = call(v105,v109,v110) {"function":"f80"}
  v112:u64 = const() {"value":446629865}
  v113:u64 = call(v105,v109,v112) {"function":"f80"}
  ret(v113)
block b24(v107:mutbuf,v108:u64)
  v114:u64 = const() {"value":14}
  v115:bool = compare.eq(v108,v114)
  branch v115 b25(v107) b26(v107,v108)
block b25(v116:mutbuf)
  v120:u64 = const() {"value":4}
  v121:u64 = const() {"value":1795817791}
  v122:u64 = call(v116,v120,v121) {"function":"f80"}
  v123:u64 = const() {"value":446638057}
  v124:u64 = call(v116,v120,v123) {"function":"f80"}
  ret(v124)
block b26(v118:mutbuf,v119:u64)
  v125:u64 = const() {"value":15}
  v126:bool = compare.eq(v119,v125)
  branch v126 b27(v118) b28(v118,v119)
block b27(v127:mutbuf)
  v131:u64 = const() {"value":4}
  v132:u64 = const() {"value":1795817791}
  v133:u64 = call(v127,v131,v132) {"function":"f80"}
  v134:u64 = const() {"value":446662633}
  v135:u64 = call(v127,v131,v134) {"function":"f80"}
  ret(v135)
block b28(v129:mutbuf,v130:u64)
  v136:u64 = const() {"value":16}
  v137:bool = compare.eq(v130,v136)
  branch v137 b29(v129) b30(v129,v130)
block b29(v138:mutbuf)
  v142:u64 = const() {"value":4}
  v143:u64 = const() {"value":1795817791}
  v144:u64 = call(v138,v142,v143) {"function":"f80"}
  v145:u64 = const() {"value":446666729}
  v146:u64 = call(v138,v142,v145) {"function":"f80"}
  ret(v146)
block b30(v140:mutbuf,v141:u64)
  v147:u64 = const() {"value":17}
  v148:bool = compare.eq(v141,v147)
  branch v148 b31(v140) b32(v140)
block b31(v149:mutbuf)
  v153:u64 = const() {"value":4}
  v154:u64 = const() {"value":1795817791}
  v155:u64 = call(v149,v153,v154) {"function":"f80"}
  v156:u64 = const() {"value":446642153}
  v157:u64 = call(v149,v153,v156) {"function":"f80"}
  ret(v157)
block b32(v151:mutbuf)
  v158:u64 = const() {"value":4}
  v159:u64 = const() {"value":1895825727}
  v160:u64 = call(v151,v158,v159) {"function":"f80"}
  v161:u64 = const() {"value":445321545}
  v162:u64 = call(v151,v158,v161) {"function":"f80"}
  ret(v162)
end
fn f90(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":2}
  v3:bool = compare.eq(v1,v2)
  branch v3 b1(v0) b2(v0,v1)
block b1(v4:mutbuf)
  v8:u64 = const() {"value":2}
  v9:u64 = const() {"value":51201}
  v10:u64 = call(v4,v8,v9) {"function":"f80"}
  ret(v10)
block b2(v6:mutbuf,v7:u64)
  v11:u64 = const() {"value":3}
  v12:bool = compare.eq(v7,v11)
  branch v12 b3(v6) b4(v6,v7)
block b3(v13:mutbuf)
  v17:u64 = const() {"value":2}
  v18:u64 = const() {"value":51241}
  v19:u64 = call(v13,v17,v18) {"function":"f80"}
  ret(v19)
block b4(v15:mutbuf,v16:u64)
  v20:u64 = const() {"value":4}
  v21:bool = compare.eq(v16,v20)
  branch v21 b5(v15) b6(v15,v16)
block b5(v22:mutbuf)
  v26:u64 = const() {"value":3}
  v27:u64 = const() {"value":12693263}
  v28:u64 = call(v22,v26,v27) {"function":"f80"}
  ret(v28)
block b6(v24:mutbuf,v25:u64)
  v29:u64 = const() {"value":5}
  v30:bool = compare.eq(v25,v29)
  branch v30 b7(v24) b8(v24,v25)
block b7(v31:mutbuf)
  v35:u64 = const() {"value":2}
  v36:u64 = const() {"value":51233}
  v37:u64 = call(v31,v35,v36) {"function":"f80"}
  ret(v37)
block b8(v33:mutbuf,v34:u64)
  v38:u64 = const() {"value":6}
  v39:bool = compare.eq(v34,v38)
  branch v39 b9(v33) b10(v33,v34)
block b9(v40:mutbuf)
  v44:u64 = const() {"value":2}
  v45:u64 = const() {"value":51209}
  v46:u64 = call(v40,v44,v45) {"function":"f80"}
  ret(v46)
block b10(v42:mutbuf,v43:u64)
  v47:u64 = const() {"value":7}
  v48:bool = compare.eq(v43,v47)
  branch v48 b11(v42) b12(v42,v43)
block b11(v49:mutbuf)
  v53:u64 = const() {"value":2}
  v54:u64 = const() {"value":51249}
  v55:u64 = call(v49,v53,v54) {"function":"f80"}
  ret(v55)
block b12(v51:mutbuf,v52:u64)
  v56:u64 = const() {"value":8}
  v57:bool = compare.eq(v52,v56)
  branch v57 b13(v51) b14(v51,v52)
block b13(v58:mutbuf)
  v62:u64 = const() {"value":2}
  v63:u64 = const() {"value":53495}
  v64:u64 = call(v58,v62,v63) {"function":"f80"}
  ret(v64)
block b14(v60:mutbuf,v61:u64)
  v65:u64 = const() {"value":9}
  v66:bool = compare.eq(v61,v65)
  branch v66 b15(v60) b16(v60,v61)
block b15(v67:mutbuf)
  v71:u64 = const() {"value":2}
  v72:u64 = const() {"value":51233}
  v73:u64 = call(v67,v71,v72) {"function":"f80"}
  ret(v73)
block b16(v69:mutbuf,v70:u64)
  v74:u64 = const() {"value":10}
  v75:bool = compare.eq(v70,v74)
  branch v75 b17(v69) b18(v69,v70)
block b17(v76:mutbuf)
  v80:u64 = const() {"value":2}
  v81:u64 = const() {"value":51209}
  v82:u64 = call(v76,v80,v81) {"function":"f80"}
  ret(v82)
block b18(v78:mutbuf,v79:u64)
  v83:u64 = const() {"value":11}
  v84:bool = compare.eq(v79,v83)
  branch v84 b19(v78) b20(v78,v79)
block b19(v85:mutbuf)
  v89:u64 = const() {"value":3}
  v90:u64 = const() {"value":127107}
  v91:u64 = call(v85,v89,v90) {"function":"f80"}
  ret(v91)
block b20(v87:mutbuf,v88:u64)
  v92:u64 = const() {"value":12}
  v93:bool = compare.eq(v88,v92)
  branch v93 b21(v87) b22(v87,v88)
block b21(v94:mutbuf)
  v98:u64 = const() {"value":8}
  v99:u64 = const() {"value":13886303820835702841}
  v100:u64 = call(v94,v98,v99) {"function":"f80"}
  ret(v100)
block b22(v96:mutbuf,v97:u64)
  v101:u64 = const() {"value":13}
  v102:bool = compare.eq(v97,v101)
  branch v102 b23(v96) b24(v96,v97)
block b23(v103:mutbuf)
  v107:u64 = const() {"value":8}
  v108:u64 = const() {"value":13886303820852480057}
  v109:u64 = call(v103,v107,v108) {"function":"f80"}
  ret(v109)
block b24(v105:mutbuf,v106:u64)
  v110:u64 = const() {"value":14}
  v111:bool = compare.eq(v106,v110)
  branch v111 b25(v105) b26(v105,v106)
block b25(v112:mutbuf)
  v116:u64 = const() {"value":8}
  v117:u64 = const() {"value":13886303820802148409}
  v118:u64 = call(v112,v116,v117) {"function":"f80"}
  ret(v118)
block b26(v114:mutbuf,v115:u64)
  v119:u64 = const() {"value":15}
  v120:bool = compare.eq(v115,v119)
  branch v120 b27(v114) b28(v114,v115)
block b27(v121:mutbuf)
  v125:u64 = const() {"value":8}
  v126:u64 = const() {"value":13886303820869257273}
  v127:u64 = call(v121,v125,v126) {"function":"f80"}
  ret(v127)
block b28(v123:mutbuf,v124:u64)
  v128:u64 = const() {"value":16}
  v129:bool = compare.eq(v124,v128)
  branch v129 b29(v123) b30(v123,v124)
block b29(v130:mutbuf)
  v134:u64 = const() {"value":8}
  v135:u64 = const() {"value":13886303820886034489}
  v136:u64 = call(v130,v134,v135) {"function":"f80"}
  ret(v136)
block b30(v132:mutbuf,v133:u64)
  v137:u64 = const() {"value":17}
  v138:bool = compare.eq(v133,v137)
  branch v138 b31(v132) b32(v132)
block b31(v139:mutbuf)
  v143:u64 = const() {"value":8}
  v144:u64 = const() {"value":13886303820818925625}
  v145:u64 = call(v139,v143,v144) {"function":"f80"}
  ret(v145)
block b32(v141:mutbuf)
  v146:u64 = const() {"value":7}
  v147:u64 = const() {"value":58698327055646853}
  v148:u64 = call(v141,v146,v147) {"function":"f80"}
  ret(v148)
end
fn f91(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":0}
  v5:u64 = const() {"value":64}
  v6:u64 = const() {"value":56}
  v7:u64 = int.mul.wrap(v2,v6)
  v8:u64 = int.add.wrap(v5,v7)
  v9:u64 = const() {"value":24}
  v10:u64 = int.add.wrap(v8,v9)
  v11:u64 = call(v1,v10) {"function":"f40"}
  jump b1(v0,v1,v2,v3,v4,v11)
block b1(v12:mutbuf,v13:mutbuf,v14:u64,v15:u64,v16:u64,v17:u64)
  v18:u64 = call(v13,v14) {"function":"f15"}
  v19:bool = compare.lt(v16,v18)
  branch v19 b2(v12,v13,v14,v15,v16,v17) b3(v12,v13)
block b2(v20:mutbuf,v21:mutbuf,v22:u64,v23:u64,v24:u64,v25:u64)
  v32:u64 = int.add.wrap(v23,v24)
  v33:u64 = int.add.wrap(v25,v24)
  v34:usize = int.cast(v33) {"mode":"wrap"}
  v35:u8 = buffer.load(v21,v34)
  v36:u64 = int.cast(v35) {"mode":"wrap"}
  v37:usize = int.cast(v32) {"mode":"wrap"}
  v38:u8 = int.cast(v36) {"mode":"wrap"}
  _ = buffer.store(v20,v37,v38)
  v39:u64 = const() {"value":1}
  v40:u64 = int.add.wrap(v24,v39)
  jump b1(v20,v21,v22,v23,v40,v25)
block b3(v26:mutbuf,v27:mutbuf)
  v41:u64 = const() {"value":0}
  ret(v41)
end
fn f92(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":64}
  v6:u64 = int.sub.wrap(v3,v5)
  v7:u64 = const() {"value":7}
  v8:u64 = int.add.wrap(v3,v7)
  v9:u64 = const() {"value":18446744073709551608}
  v10:u64 = bit.and(v8,v9)
  v11:u64 = const() {"value":96}
  v12:u64 = int.add.wrap(v10,v11)
  v13:u64 = const() {"value":5}
  v14:u64 = int.add.wrap(v12,v13)
  v15:u64 = call(v1,v2) {"function":"f15"}
  v16:u64 = int.add.wrap(v14,v15)
  v17:u64 = call(v0,v16) {"function":"f95"}
  v18:u64 = const() {"value":60}
  v19:u64 = int.add.wrap(v16,v18)
  v20:u64 = int.add.wrap(v19,v7)
  v21:u64 = bit.and(v20,v9)
  v22:u64 = const() {"value":0}
  v23:u64 = const() {"value":282584257676671}
  v24:usize = int.cast(v22) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v24,v23)
  v25:u64 = const() {"value":16}
  v26:u64 = const() {"value":1}
  v27:u64 = int.shl.checked(v4,v25)
  v28:u64 = bit.or(v26,v27)
  v29:u64 = const() {"value":32}
  v30:u64 = int.shl.checked(v26,v29)
  v31:u64 = bit.or(v28,v30)
  v32:usize = int.cast(v25) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v32,v31)
  v33:u64 = const() {"value":40}
  v34:usize = int.cast(v33) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v34,v21)
  v35:u64 = const() {"value":48}
  v36:u64 = int.shl.checked(v5,v29)
  v37:usize = int.cast(v35) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v37,v36)
  v38:u64 = const() {"value":56}
  v39:u64 = int.shl.checked(v5,v25)
  v40:u64 = int.shl.checked(v7,v29)
  v41:u64 = bit.or(v39,v40)
  v42:u64 = int.shl.checked(v13,v35)
  v43:u64 = bit.or(v41,v42)
  v44:usize = int.cast(v38) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v44,v43)
  v45:u64 = const() {"value":24}
  v46:u64 = int.add.wrap(v10,v45)
  v47:u64 = const() {"value":3}
  v48:u64 = int.shl.checked(v47,v29)
  v49:u64 = int.shl.checked(v26,v35)
  v50:u64 = bit.or(v48,v49)
  v51:usize = int.cast(v46) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v51,v50)
  v52:u64 = int.add.wrap(v10,v35)
  v53:u64 = int.shl.checked(v26,v35)
  v54:u64 = bit.or(v26,v53)
  v55:usize = int.cast(v52) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v55,v54)
  v56:u64 = const() {"value":72}
  v57:u64 = int.add.wrap(v10,v56)
  v58:u64 = const() {"value":4}
  v59:u64 = const() {"value":18}
  v60:u64 = int.shl.checked(v59,v29)
  v61:u64 = bit.or(v58,v60)
  v62:u64 = int.shl.checked(v26,v35)
  v63:u64 = bit.or(v61,v62)
  v64:usize = int.cast(v57) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v64,v63)
  v65:u64 = const() {"value":88}
  v66:u64 = int.add.wrap(v10,v65)
  v67:usize = int.cast(v66) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v67,v6)
  v68:u64 = const() {"value":183}
  v69:bool = compare.eq(v4,v68)
  branch v69 b1(v0,v1,v2,v6,v10,v12,v16,v21) b2(v0,v1,v2,v6,v10,v12,v16,v21)
block b1(v70:mutbuf,v71:mutbuf,v72:u64,v75:u64,v76:u64,v77:u64,v78:u64,v79:u64)
  v90:u64 = const() {"value":7873536}
  v91:usize = int.cast(v77) {"mode":"wrap"}
  _ = buffer.store.u64.le(v70,v91,v90)
  jump b3(v70,v71,v72,v75,v76,v77,v78,v79)
block b2(v80:mutbuf,v81:mutbuf,v82:u64,v85:u64,v86:u64,v87:u64,v88:u64,v89:u64)
  v92:u64 = const() {"value":4992512}
  v93:usize = int.cast(v87) {"mode":"wrap"}
  _ = buffer.store.u64.le(v80,v93,v92)
  jump b3(v80,v81,v82,v85,v86,v87,v88,v89)
block b3(v94:mutbuf,v95:mutbuf,v96:u64,v99:u64,v100:u64,v101:u64,v102:u64,v103:u64)
  v104:u64 = const() {"value":4}
  v105:u64 = int.add.wrap(v101,v104)
  v106:u64 = call(v94,v95,v96,v105) {"function":"f91"}
  v107:u64 = const() {"value":1}
  v108:u64 = const() {"value":6}
  v109:u64 = const() {"value":64}
  v110:u64 = const() {"value":0}
  v111:u64 = const() {"value":16}
  v112:u64 = call(v94,v103,v107,v107,v107,v108,v109,v99,v110,v111,v110) {"function":"f93"}
  v113:u64 = const() {"value":2}
  v114:u64 = const() {"value":7}
  v115:u64 = const() {"value":3}
  v116:u64 = const() {"value":32}
  v117:u64 = int.shl.checked(v107,v116)
  v118:u64 = bit.or(v115,v117)
  v119:u64 = const() {"value":8}
  v120:u64 = const() {"value":24}
  v121:u64 = call(v94,v103,v113,v114,v104,v110,v100,v110,v118,v119,v120) {"function":"f93"}
  v122:u64 = const() {"value":18}
  v123:u64 = const() {"value":96}
  v124:u64 = int.shl.checked(v115,v116)
  v125:u64 = bit.or(v104,v124)
  v126:u64 = call(v94,v103,v115,v122,v113,v110,v100,v123,v125,v119,v120) {"function":"f93"}
  v127:u64 = const() {"value":26}
  v128:u64 = const() {"value":5}
  v129:u64 = call(v95,v96) {"function":"f15"}
  v130:u64 = int.add.wrap(v128,v129)
  v131:u64 = call(v94,v103,v104,v127,v115,v110,v101,v130,v110,v107,v110) {"function":"f93"}
  v132:u64 = const() {"value":34}
  v133:u64 = const() {"value":60}
  v134:u64 = call(v94,v103,v128,v132,v115,v110,v102,v133,v110,v107,v110) {"function":"f93"}
  v135:u64 = const() {"value":44}
  v136:u64 = int.add.wrap(v102,v133)
  v137:u64 = call(v94,v103,v108,v135,v107,v110,v136,v110,v110,v107,v110) {"function":"f93"}
  v138:u64 = const() {"value":448}
  v139:u64 = int.add.wrap(v103,v138)
  v140:u32 = int.cast(v139) {"mode":"wrap"}
  ret(v140)
end
fn f93(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64,v8:u64,v9:u64,v10:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f94(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":320}
  v7:u64 = int.sub.wrap(v3,v6)
  v8:u64 = const() {"value":7}
  v9:u64 = int.add.wrap(v3,v8)
  v10:u64 = const() {"value":18446744073709551608}
  v11:u64 = bit.and(v9,v10)
  v12:u64 = const() {"value":16}
  v13:u64 = int.add.wrap(v11,v12)
  v14:u64 = const() {"value":0}
  v15:u64 = const() {"value":72057649854544591}
  v16:usize = int.cast(v14) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v16,v15)
  v17:u64 = const() {"value":8}
  v18:u64 = const() {"value":1}
  v19:u64 = const() {"value":32}
  v20:u64 = int.shl.checked(v18,v19)
  v21:usize = int.cast(v17) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v21,v20)
  v22:u64 = const() {"value":4}
  v23:u64 = const() {"value":280}
  v24:u64 = int.shl.checked(v23,v19)
  v25:u64 = bit.or(v22,v24)
  v26:usize = int.cast(v12) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v26,v25)
  v27:u64 = const() {"value":25}
  v28:u64 = const() {"value":152}
  v29:u64 = int.shl.checked(v28,v19)
  v30:u64 = bit.or(v27,v29)
  v31:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v31,v30)
  v32:u64 = const() {"value":64}
  v33:usize = int.cast(v32) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v33,v7)
  v34:u64 = const() {"value":72}
  v35:usize = int.cast(v34) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v35,v6)
  v36:u64 = const() {"value":80}
  v37:usize = int.cast(v36) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v37,v7)
  v38:u64 = const() {"value":88}
  v39:u64 = int.shl.checked(v8,v19)
  v40:u64 = bit.or(v8,v39)
  v41:usize = int.cast(v38) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v41,v40)
  v42:u64 = const() {"value":96}
  v43:usize = int.cast(v42) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v43,v18)
  v44:u64 = const() {"value":104}
  v45:u64 = const() {"value":128060447022943}
  v46:usize = int.cast(v44) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v46,v45)
  v47:u64 = const() {"value":120}
  v48:u64 = const() {"value":92738097012575}
  v49:usize = int.cast(v47) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v49,v48)
  v50:u64 = const() {"value":144}
  v51:usize = int.cast(v50) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v51,v7)
  v52:u64 = int.shl.checked(v22,v19)
  v53:u64 = bit.or(v6,v52)
  v54:usize = int.cast(v28) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v54,v53)
  v55:u64 = const() {"value":160}
  v56:usize = int.cast(v55) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v56,v11)
  v57:u64 = const() {"value":168}
  v58:u64 = const() {"value":2147484672}
  v59:usize = int.cast(v57) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v59,v58)
  v60:u64 = const() {"value":184}
  v61:u64 = const() {"value":50}
  v62:u64 = const() {"value":24}
  v63:u64 = int.shl.checked(v62,v19)
  v64:u64 = bit.or(v61,v63)
  v65:usize = int.cast(v60) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v65,v64)
  v66:u64 = const() {"value":192}
  v67:u64 = const() {"value":48}
  v68:u64 = int.shl.checked(v5,v67)
  v69:u64 = bit.or(v4,v68)
  v70:usize = int.cast(v66) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v70,v69)
  v71:u64 = const() {"value":208}
  v72:u64 = const() {"value":2}
  v73:u64 = int.shl.checked(v62,v19)
  v74:u64 = bit.or(v72,v73)
  v75:usize = int.cast(v71) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v75,v74)
  v76:u64 = const() {"value":216}
  v77:u64 = int.shl.checked(v18,v19)
  v78:u64 = bit.or(v11,v77)
  v79:usize = int.cast(v76) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v79,v78)
  v80:u64 = const() {"value":224}
  v81:u64 = call(v1,v2) {"function":"f15"}
  v82:u64 = const() {"value":3}
  v83:u64 = int.add.wrap(v81,v82)
  v84:u64 = int.shl.checked(v83,v19)
  v85:u64 = bit.or(v13,v84)
  v86:usize = int.cast(v80) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v86,v85)
  v87:u64 = const() {"value":232}
  v88:u64 = const() {"value":11}
  v89:u64 = int.shl.checked(v36,v19)
  v90:u64 = bit.or(v88,v89)
  v91:usize = int.cast(v87) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v91,v90)
  v92:u64 = const() {"value":248}
  v93:u64 = int.shl.checked(v18,v19)
  v94:usize = int.cast(v92) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v94,v93)
  v95:u64 = const() {"value":256}
  v96:usize = int.cast(v95) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v96,v18)
  v97:u64 = const() {"value":15}
  v98:u64 = int.shl.checked(v97,v19)
  v99:u64 = bit.or(v18,v98)
  v100:u64 = const() {"value":40}
  v101:u64 = int.shl.checked(v18,v100)
  v102:u64 = bit.or(v99,v101)
  v103:usize = int.cast(v11) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v103,v102)
  v104:u64 = int.add.wrap(v13,v18)
  v105:u64 = const() {"value":95}
  v106:usize = int.cast(v104) {"mode":"wrap"}
  v107:u8 = int.cast(v105) {"mode":"wrap"}
  _ = buffer.store(v0,v106,v107)
  v108:u64 = int.add.wrap(v13,v72)
  v109:u64 = call(v0,v1,v2,v108) {"function":"f91"}
  v110:u64 = call(v1,v2) {"function":"f15"}
  v111:u64 = int.add.wrap(v13,v110)
  v112:u64 = int.add.wrap(v111,v82)
  v113:u32 = int.cast(v112) {"mode":"wrap"}
  ret(v113)
end
fn f95(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = const() {"value":3314777386191695360}
  v5:usize = int.cast(v3) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v5,v4)
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v1,v6)
  v8:u64 = const() {"value":8675467999750940018}
  v9:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v9,v8)
  v10:u64 = const() {"value":16}
  v11:u64 = int.add.wrap(v1,v10)
  v12:u64 = const() {"value":7022358087368310900}
  v13:usize = int.cast(v11) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v13,v12)
  v14:u64 = const() {"value":24}
  v15:u64 = int.add.wrap(v1,v14)
  v16:u64 = const() {"value":7022363563451613282}
  v17:usize = int.cast(v15) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v17,v16)
  v18:u64 = const() {"value":32}
  v19:u64 = int.add.wrap(v1,v18)
  v20:u64 = const() {"value":8247343710068408418}
  v21:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v21,v20)
  v22:u64 = const() {"value":40}
  v23:u64 = int.add.wrap(v1,v22)
  v24:u64 = const() {"value":8390045774668521844}
  v25:usize = int.cast(v23) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v25,v24)
  v26:u64 = const() {"value":48}
  v27:u64 = int.add.wrap(v1,v26)
  v28:u64 = const() {"value":8391100375130123877}
  v29:usize = int.cast(v27) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v29,v28)
  v30:u64 = const() {"value":56}
  v31:u64 = int.add.wrap(v1,v30)
  v32:u64 = const() {"value":7037793}
  v33:usize = int.cast(v31) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v33,v32)
  ret(v2)
end
