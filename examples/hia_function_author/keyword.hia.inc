hia-asm.v1 hepta.hia.program.v9 selfhost_keyword_core
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:u64 = const() {"value":0}
  v4:usize = buffer.len(v2)
  v5:u64 = int.cast(v4) {"mode":"wrap"}
  v6:u64 = const() {"value":1048576}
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
  v52:u64 = const() {"value":0}
  v53:u64 = const() {"value":1016592}
  v54:u64 = call(v47,v53) {"function":"f37"}
  v55:u64 = const() {"value":3544425640642038088}
  v56:bool = compare.ne(v54,v55)
  v57:u64 = const() {"value":1}
  v58:u64 = select(v56,v57,v52)
  v59:u64 = bit.or(v52,v58)
  v60:u64 = const() {"value":1016600}
  v61:u64 = call(v47,v60) {"function":"f37"}
  v62:bool = compare.ne(v61,v57)
  v63:u64 = select(v62,v57,v52)
  v64:u64 = bit.or(v59,v63)
  v65:u64 = const() {"value":1016608}
  v66:u64 = call(v47,v65) {"function":"f37"}
  v67:bool = compare.ne(v66,v53)
  v68:u64 = select(v67,v57,v52)
  v69:u64 = bit.or(v64,v68)
  v70:u64 = const() {"value":1016616}
  v71:u64 = call(v47,v70) {"function":"f37"}
  v72:u64 = const() {"value":1022128}
  v73:bool = compare.ne(v71,v72)
  v74:u64 = select(v73,v57,v52)
  v75:u64 = bit.or(v69,v74)
  v76:u64 = const() {"value":1016624}
  v77:u64 = call(v47,v76) {"function":"f37"}
  v78:u64 = const() {"value":33}
  v79:bool = compare.ne(v77,v78)
  v80:u64 = select(v79,v57,v52)
  v81:u64 = bit.or(v75,v80)
  v82:u64 = const() {"value":1016632}
  v83:u64 = call(v47,v82) {"function":"f37"}
  v84:u64 = const() {"value":103}
  v85:bool = compare.ne(v83,v84)
  v86:u64 = select(v85,v57,v52)
  v87:u64 = bit.or(v81,v86)
  v88:u64 = const() {"value":1016640}
  v89:u64 = call(v47,v88) {"function":"f37"}
  v90:u64 = const() {"value":48}
  v91:bool = compare.ne(v89,v90)
  v92:u64 = select(v91,v57,v52)
  v93:u64 = bit.or(v87,v92)
  v94:u64 = const() {"value":1016648}
  v95:u64 = call(v47,v94) {"function":"f37"}
  v96:u64 = const() {"value":32}
  v97:bool = compare.ne(v95,v96)
  v98:u64 = select(v97,v57,v52)
  v99:u64 = bit.or(v93,v98)
  v100:bool = compare.ne(v99,v52)
  branch v100 b7(v45,v46,v47) b8(v45,v46,v47,v48)
block b7(v101:readbuf,v102:mutbuf,v103:mutbuf)
  v114:u32 = const() {"value":4294967295}
  ret(v114)
block b8(v107:readbuf,v108:mutbuf,v109:mutbuf,v110:u64)
  v115:u64 = const() {"value":0}
  v116:u64 = const() {"value":1017184}
  jump b9(v107,v108,v109,v110,v115,v116)
block b9(v117:readbuf,v118:mutbuf,v119:mutbuf,v120:u64,v123:u64,v124:u64)
  v127:u64 = const() {"value":33}
  v128:bool = compare.lt(v123,v127)
  branch v128 b10(v117,v118,v119,v120,v123,v124) b11(v117,v118,v119,v120,v124)
block b10(v129:readbuf,v130:mutbuf,v131:mutbuf,v132:u64,v135:u64,v136:u64)
  v149:u64 = const() {"value":1016656}
  v150:u64 = const() {"value":16}
  v151:u64 = int.mul.wrap(v135,v150)
  v152:u64 = int.add.wrap(v149,v151)
  v153:u64 = call(v131,v152) {"function":"f37"}
  v154:bool = compare.ne(v153,v136)
  branch v154 b12(v129,v130,v131) b13(v129,v130,v131,v132,v135,v136)
block b11(v139:readbuf,v140:mutbuf,v141:mutbuf,v142:u64,v146:u64)
  v311:u64 = const() {"value":1022128}
  v312:bool = compare.ne(v146,v311)
  branch v312 b23(v139,v140,v141) b24(v139,v140,v141,v142)
block b12(v155:readbuf,v156:mutbuf,v157:mutbuf)
  v176:u32 = const() {"value":4294967295}
  ret(v176)
block b13(v165:readbuf,v166:mutbuf,v167:mutbuf,v168:u64,v171:u64,v172:u64)
  v177:u64 = const() {"value":1016664}
  v178:u64 = const() {"value":16}
  v179:u64 = int.mul.wrap(v171,v178)
  v180:u64 = int.add.wrap(v177,v179)
  v181:u64 = call(v167,v180) {"function":"f37"}
  v182:u64 = const() {"value":103}
  v183:bool = compare.gt(v181,v182)
  branch v183 b14(v165,v166,v167) b15(v165,v166,v167,v168,v171,v172,v181)
block b14(v184:readbuf,v185:mutbuf,v186:mutbuf)
  v205:u32 = const() {"value":4294967295}
  ret(v205)
block b15(v194:readbuf,v195:mutbuf,v196:mutbuf,v197:u64,v200:u64,v201:u64,v202:u64)
  v206:u64 = const() {"value":48}
  v207:u64 = int.mul.wrap(v202,v206)
  v208:u64 = int.add.wrap(v201,v207)
  v209:u64 = const() {"value":1022128}
  v210:bool = compare.gt(v208,v209)
  branch v210 b16(v194,v195,v196) b17(v194,v195,v196,v197,v200,v201,v202)
block b16(v211:readbuf,v212:mutbuf,v213:mutbuf)
  v232:u32 = const() {"value":4294967295}
  ret(v232)
block b17(v221:readbuf,v222:mutbuf,v223:mutbuf,v224:u64,v227:u64,v228:u64,v229:u64)
  v233:u64 = const() {"value":0}
  jump b18(v221,v222,v223,v224,v227,v228,v229,v233)
block b18(v234:readbuf,v235:mutbuf,v236:mutbuf,v237:u64,v240:u64,v241:u64,v242:u64,v243:u64)
  v244:bool = compare.lt(v243,v242)
  branch v244 b19(v234,v235,v236,v237,v240,v241,v242,v243) b20(v234,v235,v236,v237,v240,v241)
block b19(v245:readbuf,v246:mutbuf,v247:mutbuf,v248:u64,v251:u64,v252:u64,v253:u64,v254:u64)
  v265:u64 = call(v247,v252) {"function":"f37"}
  v266:bool = compare.ne(v265,v251)
  v267:u64 = const() {"value":1}
  v268:u64 = const() {"value":0}
  v269:u64 = select(v266,v267,v268)
  v270:u64 = const() {"value":8}
  v271:u64 = int.add.wrap(v252,v270)
  v272:u64 = call(v247,v271) {"function":"f37"}
  v273:u64 = const() {"value":300}
  v274:bool = compare.lt(v272,v273)
  v275:u64 = select(v274,v267,v268)
  v276:u64 = bit.or(v269,v275)
  v277:u64 = call(v247,v271) {"function":"f37"}
  v278:u64 = const() {"value":402}
  v279:bool = compare.gt(v277,v278)
  v280:u64 = select(v279,v267,v268)
  v281:u64 = bit.or(v276,v280)
  v282:bool = compare.ne(v281,v268)
  branch v282 b21(v245,v246,v247) b22(v245,v246,v247,v248,v251,v252,v253,v254)
block b20(v255:readbuf,v256:mutbuf,v257:mutbuf,v258:u64,v261:u64,v262:u64)
  v309:u64 = const() {"value":1}
  v310:u64 = int.add.wrap(v261,v309)
  jump b9(v255,v256,v257,v258,v310,v262)
block b21(v283:readbuf,v284:mutbuf,v285:mutbuf)
  v304:u32 = const() {"value":4294967295}
  ret(v304)
block b22(v293:readbuf,v294:mutbuf,v295:mutbuf,v296:u64,v299:u64,v300:u64,v301:u64,v302:u64)
  v305:u64 = const() {"value":48}
  v306:u64 = int.add.wrap(v300,v305)
  v307:u64 = const() {"value":1}
  v308:u64 = int.add.wrap(v302,v307)
  jump b18(v293,v294,v295,v296,v299,v306,v301,v308)
block b23(v313:readbuf,v314:mutbuf,v315:mutbuf)
  v334:u32 = const() {"value":4294967295}
  ret(v334)
block b24(v323:readbuf,v324:mutbuf,v325:mutbuf,v326:u64)
  v338:usize = const() {"value":858368}
  v339:usize = const() {"value":17408}
  v340:u8 = const() {"value":0}
  _ = buffer.fill_range(v325,v338,v339,v340)
  v343:usize = const() {"value":924928}
  v344:usize = const() {"value":1536}
  _ = buffer.fill_range(v325,v343,v344,v340)
  v345:u64 = const() {"value":432}
  v346:u64 = const() {"value":1}
  v347:u64 = call(v325,v345,v346) {"function":"f36"}
  jump b25(v323,v324,v325,v326)
block b25(v348:readbuf,v349:mutbuf,v350:mutbuf,v351:u64)
  v358:u64 = const() {"value":3}
  v359:bool = compare.lt(v351,v358)
  branch v359 b26(v348,v349,v350,v351) b27(v348,v349,v350)
block b26(v360:readbuf,v361:mutbuf,v362:mutbuf,v363:u64)
  v380:u64 = const() {"value":0}
  v382:usize = const() {"value":0}
  v383:usize = const() {"value":256}
  v384:u8 = const() {"value":0}
  _ = buffer.fill_range(v362,v382,v383,v384)
  v385:u64 = const() {"value":248}
  v386:u64 = const() {"value":4}
  v387:u64 = call(v362,v385,v386) {"function":"f38"}
  v388:u64 = const() {"value":264}
  v389:u64 = call(v362,v388,v380) {"function":"f36"}
  v390:u64 = const() {"value":272}
  v391:u64 = call(v362,v390,v380) {"function":"f36"}
  v392:u64 = const() {"value":344}
  v393:u64 = call(v362,v392,v380) {"function":"f36"}
  v394:u64 = const() {"value":360}
  v395:u64 = call(v362,v394,v380) {"function":"f36"}
  v396:u64 = const() {"value":368}
  v397:u64 = call(v362,v396,v380) {"function":"f36"}
  v399:usize = const() {"value":48}
  v400:u8 = int.cast(v363) {"mode":"wrap"}
  _ = buffer.store(v362,v399,v400)
  v401:u64 = call(v360,v362) {"function":"f30"}
  v402:u64 = const() {"value":300}
  v403:u64 = call(v360,v362,v402) {"function":"f27"}
  v404:u64 = const() {"value":8}
  v405:u64 = call(v362,v404) {"function":"f39"}
  v406:u64 = const() {"value":402}
  v407:bool = compare.eq(v405,v406)
  branch v407 b28(v360,v361,v362,v363) b29(v360,v361,v362,v363)
block b27(v370:readbuf,v371:mutbuf,v372:mutbuf)
  v1111:u64 = call(v371,v372) {"function":"f22"}
  v1112:u64 = const() {"value":40}
  v1113:u64 = call(v372,v1112) {"function":"f39"}
  v1114:u64 = const() {"value":0}
  v1115:bool = compare.ne(v1113,v1114)
  branch v1115 b82(v370,v371,v372) b83(v370,v371,v372)
block b28(v408:readbuf,v409:mutbuf,v410:mutbuf,v411:u64)
  v428:u64 = const() {"value":1048568}
  v429:u64 = const() {"value":9}
  v430:u64 = call(v410,v428,v429) {"function":"f36"}
  v431:u64 = const() {"value":402}
  v432:u64 = call(v408,v410,v431) {"function":"f27"}
  jump b30(v408,v409,v410,v411)
block b29(v418:readbuf,v419:mutbuf,v420:mutbuf,v421:u64)
  v433:u64 = const() {"value":1048568}
  v434:u64 = const() {"value":8}
  v435:u64 = call(v420,v433,v434) {"function":"f36"}
  v436:u64 = const() {"value":301}
  v437:u64 = call(v418,v420,v436) {"function":"f27"}
  jump b30(v418,v419,v420,v421)
block b30(v438:readbuf,v439:mutbuf,v440:mutbuf,v441:u64)
  v449:usize = const() {"value":32}
  v450:u8 = buffer.load(v440,v449)
  v451:u64 = int.cast(v450) {"mode":"wrap"}
  v452:u64 = const() {"value":0}
  v453:bool = compare.ne(v451,v452)
  v454:u64 = const() {"value":67}
  v455:u64 = call(v453,v440,v454) {"function":"f110"}
  v456:u64 = call(v438,v440) {"function":"f111"}
  v457:u64 = const() {"value":8}
  v458:u64 = call(v440,v457) {"function":"f39"}
  v459:u64 = const() {"value":359}
  v460:bool = compare.eq(v458,v459)
  branch v460 b31(v438,v439,v440,v441) b32(v438,v439,v440,v441)
block b31(v461:readbuf,v462:mutbuf,v463:mutbuf,v464:u64)
  v483:usize = const() {"value":232}
  v484:u8 = const() {"value":1}
  _ = buffer.store(v463,v483,v484)
  v485:u64 = const() {"value":359}
  v486:u64 = call(v461,v463,v485) {"function":"f27"}
  jump b36(v461,v462,v463,v464)
block b32(v471:readbuf,v472:mutbuf,v473:mutbuf,v474:u64)
  v487:u64 = const() {"value":8}
  v488:u64 = call(v473,v487) {"function":"f39"}
  v489:u64 = const() {"value":396}
  v490:bool = compare.eq(v488,v489)
  branch v490 b33(v471,v472,v473,v474) b34(v471,v472,v473,v474)
block b33(v491:readbuf,v492:mutbuf,v493:mutbuf,v494:u64)
  v513:usize = const() {"value":232}
  v514:u8 = const() {"value":2}
  _ = buffer.store(v493,v513,v514)
  v515:u64 = const() {"value":396}
  v516:u64 = call(v491,v493,v515) {"function":"f27"}
  jump b36(v491,v492,v493,v494)
block b34(v501:readbuf,v502:mutbuf,v503:mutbuf,v504:u64)
  v517:u64 = call(v501,v503) {"function":"f30"}
  jump b36(v501,v502,v503,v504)
block b36(v528:readbuf,v529:mutbuf,v530:mutbuf,v531:u64)
  v538:u64 = const() {"value":10}
  v539:u64 = call(v528,v530,v538) {"function":"f27"}
  v540:u64 = call(v528,v530) {"function":"f120"}
  v542:usize = const() {"value":232}
  v543:u8 = buffer.load(v530,v542)
  v544:u64 = int.cast(v543) {"mode":"wrap"}
  v545:u64 = const() {"value":1}
  v546:bool = compare.eq(v544,v545)
  branch v546 b37(v528,v529,v530,v531) b39(v528,v529,v530,v531)
block b37(v547:readbuf,v548:mutbuf,v549:mutbuf,v550:u64)
  v567:u64 = call(v548,v549) {"function":"f40"}
  jump b39(v547,v548,v549,v550)
block b39(v568:readbuf,v569:mutbuf,v570:mutbuf,v571:u64)
  v579:usize = const() {"value":232}
  v580:u8 = buffer.load(v570,v579)
  v581:u64 = int.cast(v580) {"mode":"wrap"}
  v582:u64 = const() {"value":2}
  v583:bool = compare.eq(v581,v582)
  branch v583 b40(v568,v569,v570,v571) b42(v568,v569,v570,v571)
block b40(v584:readbuf,v585:mutbuf,v586:mutbuf,v587:u64)
  v604:u64 = call(v585,v586) {"function":"f107"}
  jump b42(v584,v585,v586,v587)
block b42(v605:readbuf,v606:mutbuf,v607:mutbuf,v608:u64)
  v615:u64 = const() {"value":640}
  v616:u64 = call(v607,v615) {"function":"f37"}
  v617:u64 = const() {"value":0}
  v618:bool = compare.eq(v616,v617)
  branch v618 b43(v605,v606,v607,v608) b45(v605,v606,v607,v608)
block b43(v619:readbuf,v620:mutbuf,v621:mutbuf,v622:u64)
  v639:u64 = call(v620,v621) {"function":"f13"}
  jump b45(v619,v620,v621,v622)
block b45(v640:readbuf,v641:mutbuf,v642:mutbuf,v643:u64)
  v650:u64 = const() {"value":240}
  v651:u64 = const() {"value":56}
  v652:u64 = call(v642,v651) {"function":"f39"}
  v653:u64 = call(v642,v650,v652) {"function":"f38"}
  jump b46(v640,v641,v642,v643)
block b46(v654:readbuf,v655:mutbuf,v656:mutbuf,v657:u64)
  v664:u64 = const() {"value":8}
  v665:u64 = call(v656,v664) {"function":"f39"}
  v666:u64 = const() {"value":303}
  v667:bool = compare.eq(v665,v666)
  branch v667 b47(v654,v655,v656,v657) b48(v654,v655,v656,v657,v667)
block b47(v668:readbuf,v669:mutbuf,v670:mutbuf,v671:u64)
  v690:u64 = const() {"value":40}
  v691:u64 = call(v670,v690) {"function":"f39"}
  v692:u64 = const() {"value":0}
  v693:bool = compare.eq(v691,v692)
  jump b48(v668,v669,v670,v671,v693)
block b48(v679:readbuf,v680:mutbuf,v681:mutbuf,v682:u64,v689:bool)
  branch v689 b49(v679,v680,v681,v682) b50(v679,v680,v681,v682)
block b49(v694:readbuf,v695:mutbuf,v696:mutbuf,v697:u64)
  v714:u64 = call(v694,v695,v696) {"function":"f1"}
  jump b46(v694,v695,v696,v697)
block b50(v704:readbuf,v705:mutbuf,v706:mutbuf,v707:u64)
  v715:u64 = const() {"value":0}
  v716:u64 = call(v704,v706,v715) {"function":"f27"}
  v718:usize = const() {"value":64}
  v719:u8 = buffer.load(v706,v718)
  v720:u64 = int.cast(v719) {"mode":"wrap"}
  v721:bool = compare.eq(v720,v715)
  v722:u64 = const() {"value":1}
  v723:u64 = call(v721,v706,v722) {"function":"f110"}
  v724:u64 = const() {"value":40}
  v725:u64 = call(v706,v724) {"function":"f39"}
  v726:bool = compare.ne(v725,v715)
  branch v726 b51(v704,v705,v706) b52(v704,v705,v706,v707)
block b51(v727:readbuf,v728:mutbuf,v729:mutbuf)
  v748:u32 = const() {"value":4294967295}
  ret(v748)
block b52(v737:readbuf,v738:mutbuf,v739:mutbuf,v740:u64)
  v749:u64 = const() {"value":0}
  v750:bool = compare.eq(v740,v749)
  branch v750 b53(v737,v738,v739,v740) b60(v737,v738,v739,v740)
block b53(v751:readbuf,v752:mutbuf,v753:mutbuf,v754:u64)
  v771:u64 = const() {"value":1024}
  v773:usize = const() {"value":64}
  v774:u8 = buffer.load(v753,v773)
  v775:u64 = int.cast(v774) {"mode":"wrap"}
  v776:u64 = call(v753,v771,v775) {"function":"f36"}
  v778:usize = const() {"value":432}
  v779:u8 = buffer.load(v753,v778)
  v780:u64 = int.cast(v779) {"mode":"wrap"}
  v781:u64 = const() {"value":0}
  v782:bool = compare.eq(v780,v781)
  branch v782 b55(v751,v752,v753,v754) b60(v751,v752,v753,v754)
block b55(v783:readbuf,v784:mutbuf,v785:mutbuf,v786:u64)
  v803:u64 = call(v785) {"function":"f12"}
  v804:u64 = const() {"value":40}
  v805:u64 = call(v785,v804) {"function":"f39"}
  v806:u64 = const() {"value":0}
  v807:bool = compare.ne(v805,v806)
  branch v807 b57(v783,v784,v785) b60(v783,v784,v785,v786)
block b57(v808:readbuf,v809:mutbuf,v810:mutbuf)
  v829:u32 = const() {"value":4294967295}
  ret(v829)
block b60(v840:readbuf,v841:mutbuf,v842:mutbuf,v843:u64)
  v850:u64 = call(v840,v842) {"function":"f121"}
  v851:u64 = const() {"value":40}
  v852:u64 = call(v842,v851) {"function":"f39"}
  v853:u64 = const() {"value":0}
  v854:bool = compare.ne(v852,v853)
  branch v854 b61(v840,v841,v842) b62(v840,v841,v842,v843)
block b61(v855:readbuf,v856:mutbuf,v857:mutbuf)
  v876:u32 = const() {"value":4294967295}
  ret(v876)
block b62(v865:readbuf,v866:mutbuf,v867:mutbuf,v868:u64)
  v878:usize = const() {"value":232}
  v879:u8 = buffer.load(v867,v878)
  v880:u64 = int.cast(v879) {"mode":"wrap"}
  v881:u64 = const() {"value":1}
  v882:bool = compare.eq(v880,v881)
  branch v882 b63(v865,v866,v867,v868) b68(v865,v866,v867,v868)
block b63(v883:readbuf,v884:mutbuf,v885:mutbuf,v886:u64)
  v903:u64 = call(v884,v885) {"function":"f81"}
  v904:u64 = const() {"value":640}
  v905:u64 = call(v885,v904) {"function":"f37"}
  v906:u64 = const() {"value":1}
  v907:bool = compare.eq(v905,v906)
  branch v907 b65(v883,v884,v885,v886) b66(v883,v884,v885,v886)
block b65(v908:readbuf,v909:mutbuf,v910:mutbuf,v911:u64)
  v928:u64 = call(v908,v909,v910) {"function":"f123"}
  jump b68(v908,v909,v910,v911)
block b66(v918:readbuf,v919:mutbuf,v920:mutbuf,v921:u64)
  v929:u64 = call(v919,v920) {"function":"f41"}
  jump b68(v918,v919,v920,v921)
block b68(v940:readbuf,v941:mutbuf,v942:mutbuf,v943:u64)
  v951:usize = const() {"value":232}
  v952:u8 = buffer.load(v942,v951)
  v953:u64 = int.cast(v952) {"mode":"wrap"}
  v954:u64 = const() {"value":2}
  v955:bool = compare.eq(v953,v954)
  branch v955 b69(v940,v941,v942,v943) b71(v940,v941,v942,v943)
block b69(v956:readbuf,v957:mutbuf,v958:mutbuf,v959:u64)
  v976:u64 = call(v957,v958) {"function":"f109"}
  jump b71(v956,v957,v958,v959)
block b71(v977:readbuf,v978:mutbuf,v979:mutbuf,v980:u64)
  v987:u64 = const() {"value":1}
  v988:bool = compare.eq(v980,v987)
  branch v988 b72(v977,v978,v979,v980) b76(v977,v978,v979,v980)
block b72(v989:readbuf,v990:mutbuf,v991:mutbuf,v992:u64)
  v1009:u64 = const() {"value":56}
  v1010:u64 = call(v991,v1009) {"function":"f39"}
  v1011:usize = buffer.len(v990)
  v1012:u64 = int.cast(v1011) {"mode":"wrap"}
  v1013:bool = compare.gt(v1010,v1012)
  branch v1013 b74(v989,v990,v991) b76(v989,v990,v991,v992)
block b74(v1014:readbuf,v1015:mutbuf,v1016:mutbuf)
  v1035:u32 = const() {"value":4294967294}
  ret(v1035)
block b76(v1036:readbuf,v1037:mutbuf,v1038:mutbuf,v1039:u64)
  v1046:u64 = const() {"value":0}
  v1047:bool = compare.eq(v1039,v1046)
  branch v1047 b77(v1036,v1037,v1038,v1039) b78(v1036,v1037,v1038,v1039,v1047)
block b77(v1048:readbuf,v1049:mutbuf,v1050:mutbuf,v1051:u64)
  v1071:usize = const() {"value":432}
  v1072:u8 = buffer.load(v1050,v1071)
  v1073:u64 = int.cast(v1072) {"mode":"wrap"}
  v1074:u64 = const() {"value":1}
  v1075:bool = compare.eq(v1073,v1074)
  jump b78(v1048,v1049,v1050,v1051,v1075)
block b78(v1059:readbuf,v1060:mutbuf,v1061:mutbuf,v1062:u64,v1069:bool)
  branch v1069 b79(v1059,v1060,v1061,v1062) b80(v1059,v1060,v1061,v1062)
block b79(v1076:readbuf,v1077:mutbuf,v1078:mutbuf,v1079:u64)
  v1096:u64 = const() {"value":432}
  v1097:u64 = const() {"value":0}
  v1098:u64 = call(v1078,v1096,v1097) {"function":"f36"}
  jump b25(v1076,v1077,v1078,v1079)
block b80(v1086:readbuf,v1087:mutbuf,v1088:mutbuf,v1089:u64)
  v1099:u64 = const() {"value":1}
  v1100:u64 = int.add.wrap(v1089,v1099)
  jump b25(v1086,v1087,v1088,v1100)
block b82(v1116:readbuf,v1117:mutbuf,v1118:mutbuf)
  v1137:u32 = const() {"value":4294967295}
  ret(v1137)
block b83(v1126:readbuf,v1127:mutbuf,v1128:mutbuf)
  v1138:u64 = const() {"value":56}
  v1139:u64 = call(v1128,v1138) {"function":"f39"}
  v1140:u32 = int.cast(v1139) {"mode":"wrap"}
  ret(v1140)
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
  v541:u64 = call(v522,v523,v527,v540) {"function":"f33"}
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
fn f33(v0:readbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":32}
  v5:bool = compare.gt(v3,v4)
  branch v5 b1(v0,v1) b2(v0,v1,v2,v3)
block b1(v6:readbuf,v7:mutbuf)
  v14:u64 = const() {"value":0}
  ret(v14)
block b2(v10:readbuf,v11:mutbuf,v12:u64,v13:u64)
  v15:u64 = const() {"value":0}
  jump b3(v10,v11,v12,v13,v15,v15,v15,v15,v15)
block b3(v16:readbuf,v17:mutbuf,v18:u64,v19:u64,v20:u64,v21:u64,v22:u64,v23:u64,v24:u64)
  v26:bool = compare.lt(v24,v19)
  branch v26 b4(v16,v17,v18,v19,v20,v21,v22,v23,v24) b5(v16,v17,v19,v20,v21,v22,v23)
block b4(v27:readbuf,v28:mutbuf,v29:u64,v30:u64,v31:u64,v32:u64,v33:u64,v34:u64,v35:u64)
  v47:u64 = int.add.wrap(v29,v35)
  v48:usize = int.cast(v47) {"mode":"wrap"}
  v49:u8 = buffer.load(v27,v48)
  v50:u64 = int.cast(v49) {"mode":"wrap"}
  v51:u64 = const() {"value":8}
  v52:bool = compare.lt(v35,v51)
  branch v52 b6(v27,v28,v29,v30,v31,v32,v33,v34,v35,v50) b7(v27,v28,v29,v30,v31,v32,v33,v34,v35,v50)
block b5(v37:readbuf,v38:mutbuf,v40:u64,v41:u64,v42:u64,v43:u64,v44:u64)
  v170:u64 = const() {"value":1016656}
  v171:u64 = const() {"value":16}
  v172:u64 = int.mul.wrap(v40,v171)
  v173:u64 = int.add.wrap(v170,v172)
  v174:u64 = call(v38,v173) {"function":"f37"}
  v175:u64 = const() {"value":8}
  v176:u64 = int.add.wrap(v173,v175)
  v177:u64 = call(v38,v176) {"function":"f37"}
  v178:u64 = const() {"value":0}
  jump b15(v37,v38,v40,v41,v42,v43,v44,v178,v174,v177)
block b6(v53:readbuf,v54:mutbuf,v55:u64,v56:u64,v57:u64,v58:u64,v59:u64,v60:u64,v61:u64,v62:u64)
  v73:u64 = const() {"value":8}
  v74:u64 = int.mul.wrap(v61,v73)
  v75:u64 = int.shl.checked(v62,v74)
  v76:u64 = bit.or(v57,v75)
  jump b14(v53,v54,v55,v56,v76,v58,v59,v60,v61)
block b7(v63:readbuf,v64:mutbuf,v65:u64,v66:u64,v67:u64,v68:u64,v69:u64,v70:u64,v71:u64,v72:u64)
  v77:u64 = const() {"value":16}
  v78:bool = compare.lt(v71,v77)
  branch v78 b8(v63,v64,v65,v66,v67,v68,v69,v70,v71,v72) b9(v63,v64,v65,v66,v67,v68,v69,v70,v71,v72)
block b8(v79:readbuf,v80:mutbuf,v81:u64,v82:u64,v83:u64,v84:u64,v85:u64,v86:u64,v87:u64,v88:u64)
  v99:u64 = const() {"value":8}
  v100:u64 = int.sub.wrap(v87,v99)
  v101:u64 = int.mul.wrap(v100,v99)
  v102:u64 = int.shl.checked(v88,v101)
  v103:u64 = bit.or(v84,v102)
  jump b14(v79,v80,v81,v82,v83,v103,v85,v86,v87)
block b9(v89:readbuf,v90:mutbuf,v91:u64,v92:u64,v93:u64,v94:u64,v95:u64,v96:u64,v97:u64,v98:u64)
  v104:u64 = const() {"value":24}
  v105:bool = compare.lt(v97,v104)
  branch v105 b10(v89,v90,v91,v92,v93,v94,v95,v96,v97,v98) b11(v89,v90,v91,v92,v93,v94,v95,v96,v97,v98)
block b10(v106:readbuf,v107:mutbuf,v108:u64,v109:u64,v110:u64,v111:u64,v112:u64,v113:u64,v114:u64,v115:u64)
  v126:u64 = const() {"value":16}
  v127:u64 = int.sub.wrap(v114,v126)
  v128:u64 = const() {"value":8}
  v129:u64 = int.mul.wrap(v127,v128)
  v130:u64 = int.shl.checked(v115,v129)
  v131:u64 = bit.or(v112,v130)
  jump b14(v106,v107,v108,v109,v110,v111,v131,v113,v114)
block b11(v116:readbuf,v117:mutbuf,v118:u64,v119:u64,v120:u64,v121:u64,v122:u64,v123:u64,v124:u64,v125:u64)
  v132:u64 = const() {"value":24}
  v133:u64 = int.sub.wrap(v124,v132)
  v134:u64 = const() {"value":8}
  v135:u64 = int.mul.wrap(v133,v134)
  v136:u64 = int.shl.checked(v125,v135)
  v137:u64 = bit.or(v123,v136)
  jump b14(v116,v117,v118,v119,v120,v121,v122,v137,v124)
block b14(v158:readbuf,v159:mutbuf,v160:u64,v161:u64,v162:u64,v163:u64,v164:u64,v165:u64,v166:u64)
  v168:u64 = const() {"value":1}
  v169:u64 = int.add.wrap(v166,v168)
  jump b3(v158,v159,v160,v161,v162,v163,v164,v165,v169)
block b15(v179:readbuf,v180:mutbuf,v182:u64,v183:u64,v184:u64,v185:u64,v186:u64,v187:u64,v190:u64,v191:u64)
  v192:bool = compare.lt(v187,v191)
  branch v192 b16(v179,v180,v182,v183,v184,v185,v186,v187,v190,v191) b17(v179,v180)
block b16(v193:readbuf,v194:mutbuf,v196:u64,v197:u64,v198:u64,v199:u64,v200:u64,v201:u64,v204:u64,v205:u64)
  v219:u64 = call(v194,v204) {"function":"f37"}
  v220:bool = compare.eq(v219,v196)
  branch v220 b18(v193,v194,v196,v197,v198,v199,v200,v201,v204,v205) b31(v193,v194,v196,v197,v198,v199,v200,v201,v204,v205)
block b17(v206:readbuf,v207:mutbuf)
  v426:u64 = const() {"value":0}
  ret(v426)
block b18(v221:readbuf,v222:mutbuf,v224:u64,v225:u64,v226:u64,v227:u64,v228:u64,v229:u64,v232:u64,v233:u64)
  v247:u64 = const() {"value":16}
  v248:u64 = int.add.wrap(v232,v247)
  v249:u64 = call(v222,v248) {"function":"f37"}
  v250:bool = compare.eq(v249,v225)
  branch v250 b20(v221,v222,v224,v225,v226,v227,v228,v229,v232,v233) b31(v221,v222,v224,v225,v226,v227,v228,v229,v232,v233)
block b20(v251:readbuf,v252:mutbuf,v254:u64,v255:u64,v256:u64,v257:u64,v258:u64,v259:u64,v262:u64,v263:u64)
  v277:u64 = const() {"value":24}
  v278:u64 = int.add.wrap(v262,v277)
  v279:u64 = call(v252,v278) {"function":"f37"}
  v280:bool = compare.eq(v279,v256)
  branch v280 b22(v251,v252,v254,v255,v256,v257,v258,v259,v262,v263) b31(v251,v252,v254,v255,v256,v257,v258,v259,v262,v263)
block b22(v281:readbuf,v282:mutbuf,v284:u64,v285:u64,v286:u64,v287:u64,v288:u64,v289:u64,v292:u64,v293:u64)
  v307:u64 = const() {"value":32}
  v308:u64 = int.add.wrap(v292,v307)
  v309:u64 = call(v282,v308) {"function":"f37"}
  v310:bool = compare.eq(v309,v287)
  branch v310 b24(v281,v282,v284,v285,v286,v287,v288,v289,v292,v293) b31(v281,v282,v284,v285,v286,v287,v288,v289,v292,v293)
block b24(v311:readbuf,v312:mutbuf,v314:u64,v315:u64,v316:u64,v317:u64,v318:u64,v319:u64,v322:u64,v323:u64)
  v337:u64 = const() {"value":40}
  v338:u64 = int.add.wrap(v322,v337)
  v339:u64 = call(v312,v338) {"function":"f37"}
  v340:bool = compare.eq(v339,v318)
  branch v340 b26(v311,v312,v322) b31(v311,v312,v314,v315,v316,v317,v318,v319,v322,v323)
block b26(v341:readbuf,v342:mutbuf,v352:u64)
  v367:u64 = const() {"value":8}
  v368:u64 = int.add.wrap(v352,v367)
  v369:u64 = call(v342,v368) {"function":"f37"}
  ret(v369)
block b31(v409:readbuf,v410:mutbuf,v412:u64,v413:u64,v414:u64,v415:u64,v416:u64,v417:u64,v420:u64,v421:u64)
  v422:u64 = const() {"value":48}
  v423:u64 = int.add.wrap(v420,v422)
  v424:u64 = const() {"value":1}
  v425:u64 = int.add.wrap(v417,v424)
  jump b15(v409,v410,v412,v413,v414,v415,v416,v425,v423,v421)
end
