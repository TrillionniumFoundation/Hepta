hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":0}
  v6:bool = compare.eq(v4,v5)
  branch v6 b2(v0,v1,v2,v6) b1(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v15:usize = buffer.len(v7)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":65528}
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
  v39:u32 = call(v34,v35,v36) {"function":"f76"}
  v40:u64 = int.cast(v39) {"mode":"wrap"}
  v41:u64 = call(v40) {"function":"f28"}
  v42:u64 = const() {"value":0}
  v43:bool = compare.ne(v41,v42)
  branch v43 b7(v34,v35,v36) b8(v34,v35,v36)
block b7(v44:readbuf,v45:mutbuf,v46:mutbuf)
  v50:u64 = const() {"value":4294967295}
  v51:u32 = int.cast(v50) {"mode":"wrap"}
  ret(v51)
block b8(v47:readbuf,v48:mutbuf,v49:mutbuf)
  v52:u64 = const() {"value":48}
  v53:u64 = call(v48,v52) {"function":"f40"}
  v54:u64 = const() {"value":8}
  v55:u64 = call(v49,v54) {"function":"f40"}
  v56:u64 = int.mul.wrap(v55,v54)
  v57:u64 = int.add.wrap(v53,v56)
  v58:u64 = const() {"value":983040}
  v59:bool = compare.gt(v57,v58)
  branch v59 b9(v47,v48,v49) b10(v47,v48,v49)
block b9(v60:readbuf,v61:mutbuf,v62:mutbuf)
  v66:u64 = const() {"value":4294967295}
  v67:u32 = int.cast(v66) {"mode":"wrap"}
  ret(v67)
block b10(v63:readbuf,v64:mutbuf,v65:mutbuf)
  v68:u64 = const() {"value":0}
  v69:u64 = const() {"value":1}
  v70:u64 = call(v65,v68,v69) {"function":"f17"}
  v71:u64 = call(v65,v70) {"function":"f42"}
  v72:u64 = const() {"value":8}
  v73:bool = compare.ne(v71,v72)
  v74:u64 = const() {"value":9}
  v75:bool = compare.ne(v71,v74)
  v76:bool = bool.and(v73,v75)
  branch v76 b11(v63,v64,v65) b12(v63,v64,v65)
block b11(v77:readbuf,v78:mutbuf,v79:mutbuf)
  v85:u64 = const() {"value":4294967295}
  v86:u32 = int.cast(v85) {"mode":"wrap"}
  ret(v86)
block b12(v81:readbuf,v82:mutbuf,v83:mutbuf)
  v87:u64 = const() {"value":0}
  v88:u64 = const() {"value":4}
  v89:u64 = call(v83,v87,v88) {"function":"f17"}
  v90:u64 = const() {"value":8}
  v91:u64 = call(v83,v87,v90) {"function":"f17"}
  v92:u64 = call(v83,v89) {"function":"f15"}
  v93:u64 = const() {"value":1}
  v94:bool = compare.ne(v92,v93)
  branch v94 b14(v81,v82,v83,v89,v94) b13(v81,v82,v83,v89,v91)
block b13(v95:readbuf,v96:mutbuf,v97:mutbuf,v99:u64,v100:u64)
  v109:u64 = const() {"value":18446744073709551615}
  v110:bool = compare.ne(v100,v109)
  jump b14(v95,v96,v97,v99,v110)
block b14(v102:readbuf,v103:mutbuf,v104:mutbuf,v106:u64,v108:bool)
  branch v108 b15(v102,v103,v104) b16(v102,v103,v104,v106)
block b15(v111:readbuf,v112:mutbuf,v113:mutbuf)
  v123:u64 = const() {"value":4294967295}
  v124:u32 = int.cast(v123) {"mode":"wrap"}
  ret(v124)
block b16(v117:readbuf,v118:mutbuf,v119:mutbuf,v121:u64)
  v125:u64 = call(v119,v121) {"function":"f16"}
  v126:u64 = const() {"value":16}
  v127:u64 = call(v119,v125,v126) {"function":"f17"}
  v128:u64 = call(v119,v127) {"function":"f15"}
  v129:u64 = const() {"value":63}
  v130:bool = compare.gt(v128,v129)
  branch v130 b17(v117,v118,v119) b18(v117,v118,v119,v125,v127)
block b17(v131:readbuf,v132:mutbuf,v133:mutbuf)
  v147:u64 = const() {"value":4294967295}
  v148:u32 = int.cast(v147) {"mode":"wrap"}
  ret(v148)
block b18(v139:readbuf,v140:mutbuf,v141:mutbuf,v145:u64,v146:u64)
  v149:u64 = const() {"value":64}
  v150:u64 = const() {"value":56}
  v151:u64 = int.mul.wrap(v146,v150)
  v152:u64 = int.add.wrap(v149,v151)
  v153:u64 = const() {"value":24}
  v154:u64 = int.add.wrap(v152,v153)
  v155:u64 = call(v141,v154) {"function":"f40"}
  v156:usize = int.cast(v155) {"mode":"wrap"}
  v157:u8 = buffer.load(v141,v156)
  v158:u64 = int.cast(v157) {"mode":"wrap"}
  v159:u64 = const() {"value":95}
  v160:bool = compare.eq(v158,v159)
  branch v160 b20(v139,v140,v141,v145,v146,v160) b19(v139,v140,v141,v145,v146)
block b19(v161:readbuf,v162:mutbuf,v163:mutbuf,v167:u64,v168:u64)
  v181:u64 = const() {"value":4}
  v182:u64 = const() {"value":1852399981}
  v183:u64 = const() {"value":0}
  v184:u64 = call(v163,v168,v181,v182,v183,v183) {"function":"f20"}
  v185:bool = compare.ne(v184,v183)
  jump b20(v161,v162,v163,v167,v168,v185)
block b20(v171:readbuf,v172:mutbuf,v173:mutbuf,v177:u64,v178:u64,v180:bool)
  branch v180 b22(v171,v172,v173,v177,v178,v180) b21(v171,v172,v173,v177,v178)
block b21(v186:readbuf,v187:mutbuf,v188:mutbuf,v192:u64,v193:u64)
  v206:u64 = const() {"value":5}
  v207:u64 = const() {"value":500135195763}
  v208:u64 = const() {"value":0}
  v209:u64 = call(v188,v193,v206,v207,v208,v208) {"function":"f20"}
  v210:bool = compare.ne(v209,v208)
  jump b22(v186,v187,v188,v192,v193,v210)
block b22(v196:readbuf,v197:mutbuf,v198:mutbuf,v202:u64,v203:u64,v205:bool)
  branch v205 b23(v196,v197,v198) b24(v196,v197,v198,v202,v203)
block b23(v211:readbuf,v212:mutbuf,v213:mutbuf)
  v229:u64 = const() {"value":4294967295}
  v230:u32 = int.cast(v229) {"mode":"wrap"}
  ret(v230)
block b24(v220:readbuf,v221:mutbuf,v222:mutbuf,v226:u64,v227:u64)
  v231:u64 = const() {"value":5}
  v232:u64 = const() {"value":500136108641}
  v233:u64 = const() {"value":0}
  v234:u64 = call(v222,v227,v231,v232,v233,v233) {"function":"f20"}
  v235:bool = compare.ne(v234,v233)
  branch v235 b26(v220,v221,v222,v226,v227,v235) b25(v220,v221,v222,v226,v227)
block b25(v236:readbuf,v237:mutbuf,v238:mutbuf,v242:u64,v243:u64)
  v256:u64 = const() {"value":6}
  v257:u64 = const() {"value":109330211561827}
  v258:u64 = const() {"value":0}
  v259:u64 = call(v238,v243,v256,v257,v258,v258) {"function":"f20"}
  v260:bool = compare.ne(v259,v258)
  jump b26(v236,v237,v238,v242,v243,v260)
block b26(v246:readbuf,v247:mutbuf,v248:mutbuf,v252:u64,v253:u64,v255:bool)
  branch v255 b28(v246,v247,v248,v252,v253,v255) b27(v246,v247,v248,v252,v253)
block b27(v261:readbuf,v262:mutbuf,v263:mutbuf,v267:u64,v268:u64)
  v281:u64 = const() {"value":6}
  v282:u64 = const() {"value":109330211561837}
  v283:u64 = const() {"value":0}
  v284:u64 = call(v263,v268,v281,v282,v283,v283) {"function":"f20"}
  v285:bool = compare.ne(v284,v283)
  jump b28(v261,v262,v263,v267,v268,v285)
block b28(v271:readbuf,v272:mutbuf,v273:mutbuf,v277:u64,v278:u64,v280:bool)
  branch v280 b29(v271,v272,v273) b30(v271,v272,v273,v277,v278)
block b29(v286:readbuf,v287:mutbuf,v288:mutbuf)
  v304:u64 = const() {"value":4294967295}
  v305:u32 = int.cast(v304) {"mode":"wrap"}
  ret(v305)
block b30(v295:readbuf,v296:mutbuf,v297:mutbuf,v301:u64,v302:u64)
  v306:u64 = const() {"value":4}
  v307:u64 = const() {"value":1701147238}
  v308:u64 = const() {"value":0}
  v309:u64 = call(v297,v302,v306,v307,v308,v308) {"function":"f20"}
  v310:bool = compare.ne(v309,v308)
  branch v310 b32(v295,v296,v297,v301,v302,v310) b31(v295,v296,v297,v301,v302)
block b31(v311:readbuf,v312:mutbuf,v313:mutbuf,v317:u64,v318:u64)
  v331:u64 = const() {"value":6}
  v332:u64 = const() {"value":127979077068141}
  v333:u64 = const() {"value":0}
  v334:u64 = call(v313,v318,v331,v332,v333,v333) {"function":"f20"}
  v335:bool = compare.ne(v334,v333)
  jump b32(v311,v312,v313,v317,v318,v335)
block b32(v321:readbuf,v322:mutbuf,v323:mutbuf,v327:u64,v328:u64,v330:bool)
  branch v330 b33(v321,v322,v323) b34(v321,v322,v323,v327,v328)
block b33(v336:readbuf,v337:mutbuf,v338:mutbuf)
  v354:u64 = const() {"value":4294967295}
  v355:u32 = int.cast(v354) {"mode":"wrap"}
  ret(v355)
block b34(v345:readbuf,v346:mutbuf,v347:mutbuf,v351:u64,v352:u64)
  v356:u64 = const() {"value":6}
  v357:u64 = const() {"value":133523611411821}
  v358:u64 = const() {"value":0}
  v359:u64 = call(v347,v352,v356,v357,v358,v358) {"function":"f20"}
  v360:bool = compare.ne(v359,v358)
  branch v360 b36(v345,v346,v347,v351,v352,v360) b35(v345,v346,v347,v351,v352)
block b35(v361:readbuf,v362:mutbuf,v363:mutbuf,v367:u64,v368:u64)
  v381:u64 = const() {"value":7}
  v382:u64 = const() {"value":28559193597109613}
  v383:u64 = const() {"value":0}
  v384:u64 = call(v363,v368,v381,v382,v383,v383) {"function":"f20"}
  v385:bool = compare.ne(v384,v383)
  jump b36(v361,v362,v363,v367,v368,v385)
block b36(v371:readbuf,v372:mutbuf,v373:mutbuf,v377:u64,v378:u64,v380:bool)
  branch v380 b37(v371,v372,v373) b38(v371,v372,v373,v377,v378)
block b37(v386:readbuf,v387:mutbuf,v388:mutbuf)
  v404:u64 = const() {"value":4294967295}
  v405:u32 = int.cast(v404) {"mode":"wrap"}
  ret(v405)
block b38(v395:readbuf,v396:mutbuf,v397:mutbuf,v401:u64,v402:u64)
  v406:u64 = const() {"value":128}
  v407:u64 = call(v397,v401,v406) {"function":"f17"}
  v408:u64 = call(v397,v407) {"function":"f15"}
  v409:u64 = const() {"value":3}
  v410:bool = compare.ne(v408,v409)
  branch v410 b40(v395,v396,v397,v401,v402,v407,v410) b39(v395,v396,v397,v401,v402,v407)
block b39(v411:readbuf,v412:mutbuf,v413:mutbuf,v417:u64,v418:u64,v420:u64)
  v433:u64 = const() {"value":1024}
  v434:u64 = call(v413,v417,v433) {"function":"f17"}
  v435:u64 = const() {"value":18446744073709551615}
  v436:bool = compare.ne(v434,v435)
  jump b40(v411,v412,v413,v417,v418,v420,v436)
block b40(v422:readbuf,v423:mutbuf,v424:mutbuf,v428:u64,v429:u64,v431:u64,v432:bool)
  branch v432 b41(v422,v423,v424) b42(v422,v423,v424,v428,v429,v431)
block b41(v437:readbuf,v438:mutbuf,v439:mutbuf)
  v457:u64 = const() {"value":4294967295}
  v458:u32 = int.cast(v457) {"mode":"wrap"}
  ret(v458)
block b42(v447:readbuf,v448:mutbuf,v449:mutbuf,v453:u64,v454:u64,v456:u64)
  v459:u64 = call(v449,v456) {"function":"f16"}
  v460:u64 = call(v449,v459) {"function":"f23"}
  v461:u64 = const() {"value":1}
  v462:u64 = call(v449,v456,v461) {"function":"f56"}
  v463:u64 = call(v449,v462) {"function":"f23"}
  v464:u64 = bit.or(v460,v463)
  v465:u64 = const() {"value":2}
  v466:u64 = call(v449,v456,v465) {"function":"f56"}
  v467:u64 = call(v449,v466) {"function":"f23"}
  v468:u64 = bit.or(v464,v467)
  v469:u64 = const() {"value":14}
  v470:bool = compare.ne(v468,v469)
  branch v470 b43(v447,v448,v449) b44(v447,v448,v449,v453,v454)
block b43(v471:readbuf,v472:mutbuf,v473:mutbuf)
  v491:u64 = const() {"value":4294967295}
  v492:u32 = int.cast(v491) {"mode":"wrap"}
  ret(v492)
block b44(v481:readbuf,v482:mutbuf,v483:mutbuf,v487:u64,v488:u64)
  v493:u64 = const() {"value":32}
  v494:u64 = call(v483,v487,v493) {"function":"f17"}
  v495:u64 = const() {"value":64}
  v496:u64 = call(v483,v487,v495) {"function":"f17"}
  v497:u64 = call(v483,v494) {"function":"f15"}
  v498:u64 = const() {"value":2}
  v499:bool = compare.lt(v497,v498)
  branch v499 b46(v481,v482,v483,v487,v488,v494,v496,v499) b45(v481,v482,v483,v487,v488,v494,v496)
block b45(v500:readbuf,v501:mutbuf,v502:mutbuf,v506:u64,v507:u64,v510:u64,v511:u64)
  v526:u64 = call(v502,v510) {"function":"f15"}
  v527:u64 = const() {"value":4}
  v528:bool = compare.gt(v526,v527)
  jump b46(v500,v501,v502,v506,v507,v510,v511,v528)
block b46(v513:readbuf,v514:mutbuf,v515:mutbuf,v519:u64,v520:u64,v523:u64,v524:u64,v525:bool)
  branch v525 b48(v513,v514,v515,v519,v520,v523,v524,v525) b47(v513,v514,v515,v519,v520,v523,v524)
block b47(v529:readbuf,v530:mutbuf,v531:mutbuf,v535:u64,v536:u64,v539:u64,v540:u64)
  v555:u64 = call(v531,v540) {"function":"f15"}
  v556:u64 = const() {"value":1}
  v557:bool = compare.ne(v555,v556)
  jump b48(v529,v530,v531,v535,v536,v539,v540,v557)
block b48(v542:readbuf,v543:mutbuf,v544:mutbuf,v548:u64,v549:u64,v552:u64,v553:u64,v554:bool)
  branch v554 b50(v542,v543,v544,v548,v549,v552,v554) b49(v542,v543,v544,v548,v549,v552,v553)
block b49(v558:readbuf,v559:mutbuf,v560:mutbuf,v564:u64,v565:u64,v568:u64,v569:u64)
  v584:u64 = call(v560,v569) {"function":"f16"}
  v585:u64 = call(v560,v584) {"function":"f22"}
  v586:u64 = const() {"value":7}
  v587:bool = compare.ne(v585,v586)
  jump b50(v558,v559,v560,v564,v565,v568,v587)
block b50(v571:readbuf,v572:mutbuf,v573:mutbuf,v577:u64,v578:u64,v581:u64,v583:bool)
  branch v583 b51(v571,v572,v573) b52(v571,v572,v573,v577,v578,v581)
block b51(v588:readbuf,v589:mutbuf,v590:mutbuf)
  v612:u64 = const() {"value":4294967295}
  v613:u32 = int.cast(v612) {"mode":"wrap"}
  ret(v613)
block b52(v600:readbuf,v601:mutbuf,v602:mutbuf,v606:u64,v607:u64,v610:u64)
  v614:u64 = call(v602,v610) {"function":"f16"}
  v615:u64 = call(v602,v614) {"function":"f46"}
  v616:u64 = const() {"value":15}
  v617:bool = compare.ne(v615,v616)
  branch v617 b53(v600,v601,v602) b54(v600,v601,v602,v606,v607,v610)
block b53(v618:readbuf,v619:mutbuf,v620:mutbuf)
  v642:u64 = const() {"value":4294967295}
  v643:u32 = int.cast(v642) {"mode":"wrap"}
  ret(v643)
block b54(v630:readbuf,v631:mutbuf,v632:mutbuf,v636:u64,v637:u64,v640:u64)
  v644:u64 = const() {"value":1}
  v645:u64 = call(v632,v640,v644) {"function":"f56"}
  v646:u64 = call(v632,v645) {"function":"f46"}
  v647:u64 = const() {"value":16}
  v648:bool = compare.ne(v646,v647)
  branch v648 b55(v630,v631,v632) b56(v630,v631,v632,v636,v637,v640)
block b55(v649:readbuf,v650:mutbuf,v651:mutbuf)
  v673:u64 = const() {"value":4294967295}
  v674:u32 = int.cast(v673) {"mode":"wrap"}
  ret(v674)
block b56(v661:readbuf,v662:mutbuf,v663:mutbuf,v667:u64,v668:u64,v671:u64)
  v675:u64 = const() {"value":1}
  v676:u64 = call(v663,v671,v675) {"function":"f56"}
  v677:u64 = call(v663,v676) {"function":"f26"}
  jump b57(v661,v662,v663,v667,v668,v677)
block b57(v678:readbuf,v679:mutbuf,v680:mutbuf,v684:u64,v685:u64,v690:u64)
  v691:u64 = const() {"value":18446744073709551615}
  v692:bool = compare.ne(v690,v691)
  branch v692 b58(v678,v679,v680,v684,v685,v690) b59(v678,v679,v680,v684,v685)
block b58(v693:readbuf,v694:mutbuf,v695:mutbuf,v699:u64,v700:u64,v705:u64)
  v719:u64 = call(v695,v705) {"function":"f46"}
  v720:u64 = const() {"value":7}
  v721:bool = compare.ne(v719,v720)
  branch v721 b60(v693,v694,v695) b61(v693,v694,v695,v699,v700,v705)
block b59(v706:readbuf,v707:mutbuf,v708:mutbuf,v712:u64,v713:u64)
  v751:u64 = const() {"value":512}
  v752:u64 = call(v708,v712,v751) {"function":"f17"}
  v753:u64 = call(v708,v752) {"function":"f15"}
  v754:u64 = const() {"value":16}
  v755:bool = compare.gt(v753,v754)
  branch v755 b63(v706,v707,v708,v712,v713,v752,v755) b62(v706,v707,v708,v712,v713,v752)
block b60(v722:readbuf,v723:mutbuf,v724:mutbuf)
  v748:u64 = const() {"value":4294967295}
  v749:u32 = int.cast(v748) {"mode":"wrap"}
  ret(v749)
block b61(v735:readbuf,v736:mutbuf,v737:mutbuf,v741:u64,v742:u64,v747:u64)
  v750:u64 = call(v737,v747) {"function":"f26"}
  jump b57(v735,v736,v737,v741,v742,v750)
block b62(v756:readbuf,v757:mutbuf,v758:mutbuf,v762:u64,v763:u64,v769:u64)
  v786:u64 = call(v758,v757,v769) {"function":"f77"}
  v787:u64 = const() {"value":0}
  v788:bool = compare.eq(v786,v787)
  jump b63(v756,v757,v758,v762,v763,v769,v788)
block b63(v771:readbuf,v772:mutbuf,v773:mutbuf,v777:u64,v778:u64,v784:u64,v785:bool)
  branch v785 b64(v771,v772,v773) b65(v771,v772,v773,v777,v778,v784)
block b64(v789:readbuf,v790:mutbuf,v791:mutbuf)
  v817:u64 = const() {"value":4294967295}
  v818:u32 = int.cast(v817) {"mode":"wrap"}
  ret(v818)
block b65(v803:readbuf,v804:mutbuf,v805:mutbuf,v809:u64,v810:u64,v816:u64)
  v819:u64 = const() {"value":983040}
  v820:u64 = const() {"value":65536}
  v821:u64 = const() {"value":0}
  v822:usize = int.cast(v819) {"mode":"wrap"}
  v823:usize = int.cast(v820) {"mode":"wrap"}
  v824:u8 = int.cast(v821) {"mode":"wrap"}
  _ = buffer.fill_range(v804,v822,v823,v824)
  v825:u64 = const() {"value":985088}
  v826:u64 = call(v804,v819,v825) {"function":"f41"}
  v827:u64 = const() {"value":983072}
  v828:u64 = call(v804,v827,v821) {"function":"f41"}
  v829:u64 = const() {"value":983080}
  v830:u64 = call(v804,v829,v821) {"function":"f41"}
  v831:u64 = const() {"value":256}
  v832:u64 = call(v805,v809,v831) {"function":"f17"}
  v833:u64 = const() {"value":2}
  v834:u64 = call(v805,v804,v832,v833,v821,v821) {"function":"f13"}
  v835:u64 = const() {"value":32}
  v836:u64 = call(v804,v835) {"function":"f40"}
  v837:u64 = int.mul.wrap(v834,v835)
  v838:u64 = int.add.wrap(v836,v837)
  v839:u64 = call(v804,v838) {"function":"f40"}
  v840:u64 = call(v805,v804,v839) {"function":"f83"}
  v841:bool = compare.ne(v834,v821)
  branch v841 b66(v803,v804,v805,v810,v816,v834) b68(v803,v804,v805,v810,v816)
block b66(v842:readbuf,v843:mutbuf,v844:mutbuf,v849:u64,v855:u64,v856:u64)
  v872:u64 = call(v843,v856) {"function":"f89"}
  jump b68(v842,v843,v844,v849,v855)
block b68(v873:readbuf,v874:mutbuf,v875:mutbuf,v880:u64,v886:u64)
  v888:u64 = call(v875,v886) {"function":"f16"}
  v889:u64 = const() {"value":0}
  jump b69(v873,v874,v875,v880,v886,v888,v889)
block b69(v890:readbuf,v891:mutbuf,v892:mutbuf,v897:u64,v903:u64,v905:u64,v906:u64)
  v907:u64 = const() {"value":18446744073709551615}
  v908:bool = compare.ne(v905,v907)
  branch v908 b70(v890,v891,v892,v897,v903,v905,v906) b71(v890,v891,v892,v897,v903)
block b70(v909:readbuf,v910:mutbuf,v911:mutbuf,v916:u64,v922:u64,v924:u64,v925:u64)
  v943:u64 = const() {"value":983168}
  v944:u64 = const() {"value":8}
  v945:u64 = int.mul.wrap(v925,v944)
  v946:u64 = int.add.wrap(v943,v945)
  v947:u64 = const() {"value":983040}
  v948:u64 = call(v910,v947) {"function":"f40"}
  v949:u64 = call(v910,v946,v948) {"function":"f41"}
  v950:u64 = const() {"value":4096}
  v951:u64 = call(v911,v924,v950) {"function":"f17"}
  v952:u64 = call(v911,v951) {"function":"f16"}
  jump b72(v909,v910,v911,v916,v922,v924,v925,v952)
block b71(v926:readbuf,v927:mutbuf,v928:mutbuf,v933:u64,v939:u64)
  v1097:u64 = const() {"value":983040}
  v1098:u64 = call(v927,v1097) {"function":"f40"}
  v1099:u64 = const() {"value":983072}
  v1100:u64 = call(v927,v1099) {"function":"f40"}
  v1101:u64 = const() {"value":0}
  v1102:bool = compare.eq(v1100,v1101)
  branch v1102 b80(v926,v927,v928,v933,v939,v1098,v1102) b79(v926,v927,v928,v933,v939,v1098)
block b72(v953:readbuf,v954:mutbuf,v955:mutbuf,v960:u64,v966:u64,v968:u64,v969:u64,v970:u64)
  v971:u64 = const() {"value":18446744073709551615}
  v972:bool = compare.ne(v970,v971)
  branch v972 b73(v953,v954,v955,v960,v966,v968,v969,v970) b74(v953,v954,v955,v960,v966,v968,v969)
block b73(v973:readbuf,v974:mutbuf,v975:mutbuf,v980:u64,v986:u64,v988:u64,v989:u64,v990:u64)
  v1009:u64 = call(v973,v975,v974,v990) {"function":"f88"}
  v1010:u64 = const() {"value":0}
  v1011:bool = compare.eq(v1009,v1010)
  branch v1011 b75(v973,v974,v975) b76(v973,v974,v975,v980,v986,v988,v989,v990)
block b74(v991:readbuf,v992:mutbuf,v993:mutbuf,v998:u64,v1004:u64,v1006:u64,v1007:u64)
  v1051:u64 = const() {"value":8192}
  v1052:u64 = call(v993,v1006,v1051) {"function":"f17"}
  v1053:u64 = call(v993,v992,v1052) {"function":"f92"}
  v1054:u64 = const() {"value":0}
  v1055:bool = compare.eq(v1053,v1054)
  branch v1055 b77(v991,v992,v993) b78(v991,v992,v993,v998,v1004,v1006,v1007)
block b75(v1012:readbuf,v1013:mutbuf,v1014:mutbuf)
  v1048:u64 = const() {"value":4294967295}
  v1049:u32 = int.cast(v1048) {"mode":"wrap"}
  ret(v1049)
block b76(v1030:readbuf,v1031:mutbuf,v1032:mutbuf,v1037:u64,v1043:u64,v1045:u64,v1046:u64,v1047:u64)
  v1050:u64 = call(v1032,v1047) {"function":"f26"}
  jump b72(v1030,v1031,v1032,v1037,v1043,v1045,v1046,v1050)
block b77(v1056:readbuf,v1057:mutbuf,v1058:mutbuf)
  v1092:u64 = const() {"value":4294967295}
  v1093:u32 = int.cast(v1092) {"mode":"wrap"}
  ret(v1093)
block b78(v1074:readbuf,v1075:mutbuf,v1076:mutbuf,v1081:u64,v1087:u64,v1089:u64,v1090:u64)
  v1094:u64 = const() {"value":1}
  v1095:u64 = int.add.wrap(v1090,v1094)
  v1096:u64 = call(v1076,v1089) {"function":"f26"}
  jump b69(v1074,v1075,v1076,v1081,v1087,v1096,v1095)
block b79(v1103:readbuf,v1104:mutbuf,v1105:mutbuf,v1110:u64,v1116:u64,v1120:u64)
  v1141:u64 = const() {"value":983080}
  v1142:u64 = call(v1104,v1141) {"function":"f40"}
  v1143:u64 = const() {"value":0}
  v1144:bool = compare.eq(v1142,v1143)
  jump b80(v1103,v1104,v1105,v1110,v1116,v1120,v1144)
block b80(v1122:readbuf,v1123:mutbuf,v1124:mutbuf,v1129:u64,v1135:u64,v1139:u64,v1140:bool)
  branch v1140 b82(v1122,v1123,v1124,v1129,v1135,v1139,v1140) b81(v1122,v1123,v1124,v1129,v1135,v1139)
block b81(v1145:readbuf,v1146:mutbuf,v1147:mutbuf,v1152:u64,v1158:u64,v1162:u64)
  v1183:u64 = const() {"value":983064}
  v1184:u64 = call(v1146,v1183) {"function":"f40"}
  v1185:u64 = const() {"value":0}
  v1186:bool = compare.ne(v1184,v1185)
  jump b82(v1145,v1146,v1147,v1152,v1158,v1162,v1186)
block b82(v1164:readbuf,v1165:mutbuf,v1166:mutbuf,v1171:u64,v1177:u64,v1181:u64,v1182:bool)
  branch v1182 b84(v1164,v1165,v1166,v1171,v1177,v1181,v1182) b83(v1164,v1165,v1166,v1171,v1177,v1181)
block b83(v1187:readbuf,v1188:mutbuf,v1189:mutbuf,v1194:u64,v1200:u64,v1204:u64)
  v1225:u64 = const() {"value":985088}
  v1226:bool = compare.le(v1204,v1225)
  jump b84(v1187,v1188,v1189,v1194,v1200,v1204,v1226)
block b84(v1206:readbuf,v1207:mutbuf,v1208:mutbuf,v1213:u64,v1219:u64,v1223:u64,v1224:bool)
  branch v1224 b86(v1206,v1207,v1208,v1213,v1219,v1223,v1224) b85(v1206,v1207,v1208,v1213,v1219,v1223)
block b85(v1227:readbuf,v1228:mutbuf,v1229:mutbuf,v1234:u64,v1240:u64,v1244:u64)
  v1265:u64 = const() {"value":985088}
  v1266:u64 = const() {"value":8192}
  v1267:u64 = int.add.wrap(v1265,v1266)
  v1268:bool = compare.gt(v1244,v1267)
  jump b86(v1227,v1228,v1229,v1234,v1240,v1244,v1268)
block b86(v1246:readbuf,v1247:mutbuf,v1248:mutbuf,v1253:u64,v1259:u64,v1263:u64,v1264:bool)
  branch v1264 b87(v1246,v1247,v1248) b88(v1246,v1247,v1248,v1253,v1259,v1263)
block b87(v1269:readbuf,v1270:mutbuf,v1271:mutbuf)
  v1305:u64 = const() {"value":4294967295}
  v1306:u32 = int.cast(v1305) {"mode":"wrap"}
  ret(v1306)
block b88(v1287:readbuf,v1288:mutbuf,v1289:mutbuf,v1294:u64,v1300:u64,v1304:u64)
  v1307:u64 = call(v1289,v1300) {"function":"f15"}
  v1308:u64 = call(v1288,v1307) {"function":"f90"}
  v1309:u64 = const() {"value":0}
  v1310:bool = compare.eq(v1308,v1309)
  branch v1310 b89(v1287,v1288,v1289) b90(v1287,v1288,v1289,v1294,v1304)
block b89(v1311:readbuf,v1312:mutbuf,v1313:mutbuf)
  v1347:u64 = const() {"value":4294967295}
  v1348:u32 = int.cast(v1347) {"mode":"wrap"}
  ret(v1348)
block b90(v1329:readbuf,v1330:mutbuf,v1331:mutbuf,v1336:u64,v1346:u64)
  v1349:u64 = const() {"value":0}
  v1350:u64 = const() {"value":16384}
  v1351:usize = int.cast(v1349) {"mode":"wrap"}
  v1352:usize = int.cast(v1350) {"mode":"wrap"}
  v1353:u8 = int.cast(v1349) {"mode":"wrap"}
  _ = buffer.fill_range(v1330,v1351,v1352,v1353)
  jump b91(v1329,v1330,v1331,v1336,v1346,v1349)
block b91(v1354:readbuf,v1355:mutbuf,v1356:mutbuf,v1361:u64,v1371:u64,v1372:u64)
  v1373:u64 = const() {"value":985088}
  v1374:u64 = int.sub.wrap(v1371,v1373)
  v1375:bool = compare.lt(v1372,v1374)
  branch v1375 b92(v1354,v1355,v1356,v1361,v1371,v1372) b93(v1354,v1355,v1356,v1361,v1372)
block b92(v1376:readbuf,v1377:mutbuf,v1378:mutbuf,v1383:u64,v1393:u64,v1394:u64)
  v1414:u64 = const() {"value":144}
  v1415:u64 = int.add.wrap(v1414,v1394)
  v1416:u64 = const() {"value":985088}
  v1417:u64 = int.add.wrap(v1416,v1394)
  v1418:usize = int.cast(v1417) {"mode":"wrap"}
  v1419:u8 = buffer.load(v1377,v1418)
  v1420:u64 = int.cast(v1419) {"mode":"wrap"}
  v1421:usize = int.cast(v1415) {"mode":"wrap"}
  v1422:u8 = int.cast(v1420) {"mode":"wrap"}
  _ = buffer.store(v1377,v1421,v1422)
  v1423:u64 = const() {"value":1}
  v1424:u64 = int.add.wrap(v1394,v1423)
  jump b91(v1376,v1377,v1378,v1383,v1393,v1424)
block b93(v1395:readbuf,v1396:mutbuf,v1397:mutbuf,v1402:u64,v1413:u64)
  v1425:u32 = call(v1396,v1397,v1402,v1413) {"function":"f115"}
  ret(v1425)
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
  v586:u64 = const() {"value":1}
  ret(v586)
block b4(v31:mutbuf,v32:mutbuf)
  v45:u64 = const() {"value":0}
  ret(v45)
block b5(v38:mutbuf,v39:mutbuf,v41:u64,v42:u64,v43:u64,v44:u64)
  v46:u64 = call(v38,v44) {"function":"f16"}
  v47:u64 = const() {"value":0}
  jump b6(v38,v39,v41,v42,v43,v46,v47,v47)
block b6(v48:mutbuf,v49:mutbuf,v51:u64,v52:u64,v53:u64,v55:u64,v56:u64,v57:u64)
  v58:u64 = const() {"value":18446744073709551615}
  v59:bool = compare.ne(v55,v58)
  branch v59 b7(v48,v49,v51,v52,v53,v55,v56,v57) b8(v48,v49,v51,v52,v53)
block b7(v60:mutbuf,v61:mutbuf,v63:u64,v64:u64,v65:u64,v67:u64,v68:u64,v69:u64)
  v80:u64 = call(v60,v67) {"function":"f46"}
  v81:u64 = const() {"value":15}
  v82:bool = compare.eq(v80,v81)
  branch v82 b9(v60,v61,v63,v64,v65,v67,v68,v69) b10(v60,v61,v63,v64,v65,v67,v68,v69,v80)
block b8(v70:mutbuf,v71:mutbuf,v73:u64,v74:u64,v75:u64)
  v236:u64 = const() {"value":4096}
  v237:u64 = call(v70,v75,v236) {"function":"f17"}
  v238:u64 = call(v70,v237) {"function":"f16"}
  jump b21(v70,v71,v73,v74,v75,v238)
block b9(v83:mutbuf,v84:mutbuf,v86:u64,v87:u64,v88:u64,v90:u64,v91:u64,v92:u64)
  v105:u64 = const() {"value":1}
  v106:u64 = int.add.wrap(v91,v105)
  v107:bool = compare.gt(v106,v105)
  branch v107 b11(v83,v84) b20(v83,v84,v86,v87,v88,v90,v106,v92)
block b10(v94:mutbuf,v95:mutbuf,v97:u64,v98:u64,v99:u64,v101:u64,v102:u64,v103:u64,v104:u64)
  v131:u64 = const() {"value":16}
  v132:bool = compare.eq(v104,v131)
  branch v132 b13(v94,v95,v97,v98,v99,v101,v102,v103) b14(v94,v95,v97,v98,v99,v101,v102,v103,v104)
block b11(v108:mutbuf,v109:mutbuf)
  v130:u64 = const() {"value":0}
  ret(v130)
block b13(v133:mutbuf,v134:mutbuf,v136:u64,v137:u64,v138:u64,v140:u64,v141:u64,v142:u64)
  v155:u64 = const() {"value":1}
  v156:u64 = int.add.wrap(v142,v155)
  v157:bool = compare.gt(v156,v155)
  branch v157 b15(v133,v134) b20(v133,v134,v136,v137,v138,v140,v141,v156)
block b14(v144:mutbuf,v145:mutbuf,v147:u64,v148:u64,v149:u64,v151:u64,v152:u64,v153:u64,v154:u64)
  v181:u64 = call(v154) {"function":"f78"}
  v182:u64 = const() {"value":0}
  v183:bool = compare.eq(v181,v182)
  branch v183 b17(v144,v145) b20(v144,v145,v147,v148,v149,v151,v152,v153)
block b15(v158:mutbuf,v159:mutbuf)
  v180:u64 = const() {"value":0}
  ret(v180)
block b17(v184:mutbuf,v185:mutbuf)
  v206:u64 = const() {"value":0}
  ret(v206)
block b20(v218:mutbuf,v219:mutbuf,v221:u64,v222:u64,v223:u64,v225:u64,v226:u64,v227:u64)
  v229:u64 = call(v219,v225) {"function":"f43"}
  v230:u64 = const() {"value":96}
  v231:u64 = int.add.wrap(v229,v230)
  v232:u64 = call(v219,v231,v221) {"function":"f41"}
  v233:u64 = const() {"value":1}
  v234:u64 = int.add.wrap(v221,v233)
  v235:u64 = call(v218,v225) {"function":"f26"}
  jump b6(v218,v219,v234,v222,v223,v235,v226,v227)
block b21(v239:mutbuf,v240:mutbuf,v242:u64,v243:u64,v244:u64,v249:u64)
  v250:u64 = const() {"value":18446744073709551615}
  v251:bool = compare.ne(v249,v250)
  branch v251 b22(v239,v240,v242,v243,v244,v249) b23(v239,v240,v242,v243,v244)
block b22(v252:mutbuf,v253:mutbuf,v255:u64,v256:u64,v257:u64,v262:u64)
  v274:u64 = const() {"value":65536}
  v275:u64 = call(v252,v262,v274) {"function":"f17"}
  v276:u64 = call(v252,v275) {"function":"f15"}
  v277:u64 = const() {"value":0}
  v278:bool = compare.eq(v276,v277)
  branch v278 b24(v252,v253,v255,v256,v257,v262) b25(v252,v253,v255,v256,v257,v262,v275)
block b23(v263:mutbuf,v264:mutbuf,v266:u64,v267:u64,v268:u64)
  v414:u64 = const() {"value":8192}
  v415:u64 = call(v263,v268,v414) {"function":"f17"}
  v416:u64 = const() {"value":16384}
  v417:u64 = call(v263,v415,v416) {"function":"f17"}
  v418:u64 = const() {"value":4}
  v419:u64 = const() {"value":1886221674}
  v420:u64 = const() {"value":0}
  v421:u64 = call(v263,v417,v418,v419,v420,v420) {"function":"f20"}
  v422:bool = compare.ne(v421,v420)
  branch v422 b33(v263,v264,v266,v267,v268,v415) b34(v263,v264,v266,v267,v268,v415,v417)
block b24(v279:mutbuf,v280:mutbuf,v282:u64,v283:u64,v284:u64,v289:u64)
  v303:u64 = const() {"value":16384}
  v304:u64 = call(v279,v289,v303) {"function":"f17"}
  v305:u64 = call(v279,v304) {"function":"f112"}
  v306:u64 = const() {"value":26}
  v307:bool = compare.lt(v305,v306)
  branch v307 b26(v279,v280) b32(v279,v280,v282,v283,v284,v289)
block b25(v291:mutbuf,v292:mutbuf,v294:u64,v295:u64,v296:u64,v301:u64,v302:u64)
  v333:u64 = call(v291,v302) {"function":"f15"}
  v334:u64 = const() {"value":1}
  v335:bool = compare.eq(v333,v334)
  branch v335 b28(v291,v292,v294,v295,v296,v301,v302) b29(v291,v292)
block b26(v308:mutbuf,v309:mutbuf)
  v332:u64 = const() {"value":0}
  ret(v332)
block b28(v336:mutbuf,v337:mutbuf,v339:u64,v340:u64,v341:u64,v346:u64,v347:u64)
  v360:u64 = call(v336,v347) {"function":"f16"}
  v361:u64 = call(v336,v360) {"function":"f46"}
  v362:u64 = call(v361) {"function":"f78"}
  v363:u64 = const() {"value":0}
  v364:bool = compare.eq(v362,v363)
  branch v364 b30(v336,v337) b31(v336,v337,v339,v340,v341,v346,v360)
block b29(v348:mutbuf,v349:mutbuf)
  v400:u64 = const() {"value":0}
  ret(v400)
block b30(v365:mutbuf,v366:mutbuf)
  v393:u64 = const() {"value":0}
  ret(v393)
block b31(v379:mutbuf,v380:mutbuf,v382:u64,v383:u64,v384:u64,v389:u64,v391:u64)
  v394:u64 = call(v380,v391) {"function":"f43"}
  v395:u64 = const() {"value":96}
  v396:u64 = int.add.wrap(v394,v395)
  v397:u64 = call(v380,v396,v382) {"function":"f41"}
  v398:u64 = const() {"value":1}
  v399:u64 = int.add.wrap(v382,v398)
  jump b32(v379,v380,v399,v383,v384,v389)
block b32(v401:mutbuf,v402:mutbuf,v404:u64,v405:u64,v406:u64,v411:u64)
  v413:u64 = call(v401,v411) {"function":"f26"}
  jump b21(v401,v402,v404,v405,v406,v413)
block b33(v423:mutbuf,v424:mutbuf,v426:u64,v427:u64,v428:u64,v434:u64)
  v449:u64 = const() {"value":32768}
  v450:u64 = call(v423,v434,v449) {"function":"f17"}
  v451:u64 = call(v423,v450) {"function":"f15"}
  v452:u64 = int.add.wrap(v427,v451)
  jump b40(v423,v424,v426,v452,v428)
block b34(v436:mutbuf,v437:mutbuf,v439:u64,v440:u64,v441:u64,v447:u64,v448:u64)
  v453:u64 = const() {"value":6}
  v454:u64 = const() {"value":114776262931042}
  v455:u64 = const() {"value":0}
  v456:u64 = call(v436,v448,v453,v454,v455,v455) {"function":"f20"}
  v457:bool = compare.ne(v456,v455)
  branch v457 b35(v436,v437,v439,v440,v441,v447) b36(v436,v437,v439,v440,v441,v448)
block b35(v458:mutbuf,v459:mutbuf,v461:u64,v462:u64,v463:u64,v469:u64)
  v484:u64 = const() {"value":2097152}
  v485:u64 = call(v458,v469,v484) {"function":"f17"}
  v486:u64 = const() {"value":32768}
  v487:u64 = call(v458,v485,v486) {"function":"f17"}
  v488:u64 = call(v458,v487) {"function":"f15"}
  v489:u64 = int.add.wrap(v462,v488)
  v490:u64 = const() {"value":4194304}
  v491:u64 = call(v458,v469,v490) {"function":"f17"}
  v492:u64 = call(v458,v491,v486) {"function":"f17"}
  v493:u64 = call(v458,v492) {"function":"f15"}
  v494:u64 = int.add.wrap(v489,v493)
  jump b40(v458,v459,v461,v494,v463)
block b36(v471:mutbuf,v472:mutbuf,v474:u64,v475:u64,v476:u64,v483:u64)
  v495:u64 = const() {"value":3}
  v496:u64 = const() {"value":7628146}
  v497:u64 = const() {"value":0}
  v498:u64 = call(v471,v483,v495,v496,v497,v497) {"function":"f20"}
  v499:bool = compare.eq(v498,v497)
  branch v499 b37(v471,v472) b40(v471,v472,v474,v475,v476)
block b37(v500:mutbuf,v501:mutbuf)
  v526:u64 = const() {"value":0}
  ret(v526)
block b40(v540:mutbuf,v541:mutbuf,v543:u64,v544:u64,v545:u64)
  v553:u64 = const() {"value":144}
  v554:bool = compare.gt(v543,v553)
  v555:u64 = const() {"value":40}
  v556:bool = compare.gt(v544,v555)
  v557:bool = bool.or(v554,v556)
  branch v557 b41(v540,v541) b42(v540,v541,v543,v544,v545)
block b41(v558:mutbuf,v559:mutbuf)
  v584:u64 = const() {"value":0}
  ret(v584)
block b42(v571:mutbuf,v572:mutbuf,v574:u64,v575:u64,v576:u64)
  v585:u64 = call(v571,v576) {"function":"f26"}
  jump b1(v571,v572,v574,v575,v585)
end
fn f78(v0:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  v1:u64 = const() {"value":5}
  v2:bool = compare.eq(v0,v1)
  v3:u64 = const() {"value":7}
  v4:bool = compare.eq(v0,v3)
  v5:bool = bool.or(v2,v4)
  v6:u64 = const() {"value":8}
  v7:bool = compare.eq(v0,v6)
  v8:bool = bool.or(v5,v7)
  v9:u64 = const() {"value":10}
  v10:bool = compare.eq(v0,v9)
  v11:bool = bool.or(v8,v10)
  v12:u64 = const() {"value":11}
  v13:bool = compare.eq(v0,v12)
  v14:bool = bool.or(v11,v13)
  v15:u64 = const() {"value":1}
  v16:u64 = const() {"value":0}
  v17:u64 = select(v14,v15,v16)
  ret(v17)
end
fn f79(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f80(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f81(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":983040}
  v4:u64 = call(v0,v3) {"function":"f40"}
  v5:u64 = call(v0,v4,v1,v2) {"function":"f80"}
  v6:u64 = int.add.wrap(v4,v1)
  v7:u64 = call(v0,v3,v6) {"function":"f41"}
  v8:u64 = const() {"value":0}
  ret(v8)
end
fn f82(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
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
  v18:u64 = const() {"value":4}
  v19:u64 = const() {"value":1}
  v20:bool = compare.eq(v11,v19)
  v21:u64 = const() {"value":612665672}
  v22:u64 = const() {"value":612666184}
  v23:u64 = select(v20,v21,v22)
  v24:u64 = const() {"value":19}
  v25:u64 = int.shl.checked(v12,v24)
  v26:u64 = bit.or(v23,v25)
  v27:u64 = call(v10,v18,v26) {"function":"f81"}
  v28:u64 = const() {"value":8}
  v29:u64 = int.mul.wrap(v13,v28)
  v30:u64 = call(v10,v18,v29) {"function":"f81"}
  v31:u64 = const() {"value":0}
  ret(v31)
end
fn f83(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = call(v1) {"function":"f93"}
  v4:u64 = const() {"value":32}
  v5:u64 = call(v0,v2,v4) {"function":"f17"}
  v6:u64 = const() {"value":1}
  v7:u64 = call(v0,v5,v6) {"function":"f56"}
  v8:u64 = call(v0,v7) {"function":"f26"}
  v9:u64 = const() {"value":0}
  jump b1(v0,v1,v8,v9)
block b1(v10:mutbuf,v11:mutbuf,v13:u64,v14:u64)
  v15:u64 = const() {"value":18446744073709551615}
  v16:bool = compare.ne(v13,v15)
  branch v16 b2(v10,v11,v13,v14) b3(v10,v11)
block b2(v17:mutbuf,v18:mutbuf,v20:u64,v21:u64)
  v27:u64 = const() {"value":2}
  v28:bool = compare.ge(v21,v27)
  branch v28 b4(v17,v18) b5(v17,v18,v20,v21)
block b3(v22:mutbuf,v23:mutbuf)
  v60:u64 = const() {"value":0}
  ret(v60)
block b4(v29:mutbuf,v30:mutbuf)
  v39:u64 = const() {"value":983064}
  v40:u64 = const() {"value":1}
  v41:u64 = call(v30,v39,v40) {"function":"f41"}
  v42:u64 = const() {"value":0}
  ret(v42)
block b5(v34:mutbuf,v35:mutbuf,v37:u64,v38:u64)
  v43:u64 = const() {"value":3}
  v44:u64 = const() {"value":2393227}
  v45:u64 = call(v35,v43,v44) {"function":"f81"}
  v46:u64 = const() {"value":4}
  v47:u64 = const() {"value":1160}
  v48:u64 = const() {"value":56}
  v49:u64 = int.add.wrap(v47,v48)
  v50:u64 = const() {"value":8}
  v51:u64 = int.mul.wrap(v38,v50)
  v52:u64 = int.add.wrap(v49,v51)
  v53:u64 = call(v35,v46,v52) {"function":"f81"}
  v54:u64 = const() {"value":1}
  v55:u64 = const() {"value":0}
  v56:u64 = call(v35,v37) {"function":"f79"}
  v57:u64 = call(v35,v54,v55,v56) {"function":"f82"}
  v58:u64 = int.add.wrap(v38,v54)
  v59:u64 = call(v34,v37) {"function":"f26"}
  jump b1(v34,v35,v59,v58)
end
fn f84(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":0}
  v6:u64 = int.add.wrap(v5,v4)
  v7:u64 = call(v0,v1,v2,v3) {"function":"f58"}
  v8:u64 = call(v1,v7) {"function":"f79"}
  v9:u64 = call(v1,v5,v6,v8) {"function":"f82"}
  ret(v5)
end
fn f85(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":0}
  v5:u64 = call(v0,v1,v2,v4) {"function":"f58"}
  v6:u64 = call(v0,v5) {"function":"f46"}
  v7:u64 = const() {"value":19}
  v8:bool = compare.eq(v3,v7)
  branch v8 b1(v0,v1,v6) b2(v0,v1,v2,v3,v6)
block b1(v9:mutbuf,v10:mutbuf,v13:u64)
  v19:u64 = const() {"value":15}
  v20:bool = compare.eq(v13,v19)
  branch v20 b3(v9,v10) b4(v9,v10)
block b2(v14:mutbuf,v15:mutbuf,v16:u64,v17:u64,v18:u64)
  v33:u64 = const() {"value":1}
  v34:u64 = const() {"value":0}
  v35:u64 = call(v14,v15,v16,v33,v34) {"function":"f84"}
  v36:u64 = const() {"value":15}
  v37:bool = compare.eq(v18,v36)
  branch v37 b5(v14,v15,v17) b6(v14,v15,v17)
block b3(v21:mutbuf,v22:mutbuf)
  v31:u64 = call(v22) {"function":"f99"}
  ret(v31)
block b4(v26:mutbuf,v27:mutbuf)
  v32:u64 = call(v27) {"function":"f105"}
  ret(v32)
block b5(v38:mutbuf,v39:mutbuf,v41:u64)
  v48:u64 = const() {"value":983072}
  v49:u64 = const() {"value":1}
  v50:u64 = call(v39,v48,v49) {"function":"f41"}
  v51:u64 = const() {"value":20}
  v52:bool = compare.eq(v41,v51)
  branch v52 b7(v38,v39) b8(v38,v39)
block b6(v43:mutbuf,v44:mutbuf,v46:u64)
  v67:u64 = const() {"value":20}
  v68:bool = compare.eq(v46,v67)
  branch v68 b9(v43,v44) b10(v43,v44)
block b7(v53:mutbuf,v54:mutbuf)
  v63:u64 = call(v54) {"function":"f100"}
  v64:u64 = call(v54) {"function":"f101"}
  ret(v64)
block b8(v58:mutbuf,v59:mutbuf)
  v65:u64 = call(v59) {"function":"f102"}
  v66:u64 = call(v59) {"function":"f103"}
  ret(v66)
block b9(v69:mutbuf,v70:mutbuf)
  v79:u64 = call(v70) {"function":"f106"}
  v80:u64 = call(v70) {"function":"f107"}
  ret(v80)
block b10(v74:mutbuf,v75:mutbuf)
  v81:u64 = call(v75) {"function":"f109"}
  v82:u64 = call(v75) {"function":"f110"}
  ret(v82)
end
fn f86(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":0}
  v5:u64 = call(v0,v1,v2,v4) {"function":"f58"}
  v6:u64 = call(v0,v5) {"function":"f46"}
  v7:u64 = const() {"value":16}
  v8:bool = compare.ne(v6,v7)
  branch v8 b1(v0,v1) b2(v0,v1,v2,v3)
block b1(v9:mutbuf,v10:mutbuf)
  v17:u64 = const() {"value":0}
  ret(v17)
block b2(v13:mutbuf,v14:mutbuf,v15:u64,v16:u64)
  v18:u64 = const() {"value":983080}
  v19:u64 = const() {"value":1}
  v20:u64 = call(v14,v18,v19) {"function":"f41"}
  v21:u64 = const() {"value":26}
  v22:bool = compare.eq(v16,v21)
  v23:u64 = const() {"value":27}
  v24:bool = compare.eq(v16,v23)
  v25:bool = bool.or(v22,v24)
  branch v25 b3(v13,v14,v15,v16) b4(v13,v14,v15,v16)
block b3(v26:mutbuf,v27:mutbuf,v28:u64,v29:u64)
  v34:u64 = const() {"value":1}
  v35:u64 = const() {"value":0}
  v36:u64 = call(v26,v27,v28,v34,v35) {"function":"f84"}
  v37:u64 = const() {"value":2}
  v38:u64 = call(v26,v27,v28,v37,v37) {"function":"f84"}
  v39:u64 = const() {"value":26}
  v40:bool = compare.eq(v29,v39)
  branch v40 b5(v26,v27) b6(v26,v27)
block b4(v30:mutbuf,v31:mutbuf,v32:u64,v33:u64)
  v57:u64 = const() {"value":28}
  v58:bool = compare.eq(v33,v57)
  v59:u64 = const() {"value":29}
  v60:bool = compare.eq(v33,v59)
  v61:bool = bool.or(v58,v60)
  branch v61 b8(v30,v31,v32,v33) b9(v30,v31,v32,v33)
block b5(v41:mutbuf,v42:mutbuf)
  v49:u64 = call(v42) {"function":"f106"}
  v50:u64 = call(v42) {"function":"f108"}
  jump b21(v41,v42)
block b6(v45:mutbuf,v46:mutbuf)
  v51:u64 = call(v46) {"function":"f109"}
  v52:u64 = call(v46) {"function":"f111"}
  jump b21(v45,v46)
block b8(v62:mutbuf,v63:mutbuf,v64:u64,v65:u64)
  v70:u64 = const() {"value":1}
  v71:u64 = call(v62,v63,v64,v70) {"function":"f58"}
  v72:u64 = call(v62,v71) {"function":"f46"}
  v73:u64 = const() {"value":15}
  v74:bool = compare.ne(v72,v73)
  branch v74 b10(v62,v63) b11(v62,v63,v64,v65)
block b9(v66:mutbuf,v67:mutbuf,v68:u64,v69:u64)
  v115:u64 = const() {"value":30}
  v116:bool = compare.eq(v69,v115)
  v117:u64 = const() {"value":31}
  v118:bool = compare.eq(v69,v117)
  v119:bool = bool.or(v116,v118)
  branch v119 b15(v66,v67,v68,v69) b16(v66,v67)
block b10(v75:mutbuf,v76:mutbuf)
  v83:u64 = const() {"value":0}
  ret(v83)
block b11(v79:mutbuf,v80:mutbuf,v81:u64,v82:u64)
  v84:u64 = const() {"value":983072}
  v85:u64 = const() {"value":1}
  v86:u64 = call(v80,v84,v85) {"function":"f41"}
  v87:u64 = const() {"value":28}
  v88:bool = compare.eq(v82,v87)
  branch v88 b12(v79,v80,v81) b13(v79,v80,v81)
block b12(v89:mutbuf,v90:mutbuf,v91:u64)
  v97:u64 = call(v90) {"function":"f96"}
  v98:u64 = const() {"value":2}
  v99:u64 = call(v89,v90,v91,v98,v98) {"function":"f84"}
  jump b14(v89,v90)
block b13(v93:mutbuf,v94:mutbuf,v95:u64)
  v100:u64 = const() {"value":2}
  v101:u64 = const() {"value":0}
  v102:u64 = call(v93,v94,v95,v100,v101) {"function":"f84"}
  v103:u64 = const() {"value":3}
  v104:u64 = const() {"value":1}
  v105:u64 = call(v93,v94,v95,v103,v104) {"function":"f84"}
  v106:u64 = const() {"value":4}
  v107:u64 = call(v93,v94,v95,v106,v100) {"function":"f84"}
  jump b14(v93,v94)
block b14(v108:mutbuf,v109:mutbuf)
  v112:u64 = call(v109) {"function":"f104"}
  v113:u64 = call(v109) {"function":"f98"}
  v114:u64 = call(v109) {"function":"f94"}
  jump b21(v108,v109)
block b15(v120:mutbuf,v121:mutbuf,v122:u64,v123:u64)
  v128:u64 = const() {"value":30}
  v129:bool = compare.eq(v123,v128)
  branch v129 b17(v120,v121,v122) b18(v120,v121,v122)
block b16(v124:mutbuf,v125:mutbuf)
  v154:u64 = const() {"value":0}
  ret(v154)
block b17(v130:mutbuf,v131:mutbuf,v132:u64)
  v138:u64 = call(v131) {"function":"f97"}
  v139:u64 = const() {"value":1}
  v140:u64 = call(v130,v131,v132,v139,v139) {"function":"f84"}
  jump b19(v130,v131)
block b18(v134:mutbuf,v135:mutbuf,v136:u64)
  v141:u64 = const() {"value":1}
  v142:u64 = const() {"value":0}
  v143:u64 = call(v134,v135,v136,v141,v142) {"function":"f84"}
  v144:u64 = const() {"value":2}
  v145:u64 = call(v134,v135,v136,v144,v144) {"function":"f84"}
  v146:u64 = const() {"value":3}
  v147:u64 = call(v134,v135,v136,v146,v141) {"function":"f84"}
  v148:u64 = call(v135) {"function":"f104"}
  jump b19(v134,v135)
block b19(v149:mutbuf,v150:mutbuf)
  v153:u64 = call(v150) {"function":"f95"}
  jump b21(v149,v150)
block b21(v159:mutbuf,v160:mutbuf)
  v163:u64 = const() {"value":1}
  ret(v163)
end
fn f87(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":23}
  v3:bool = compare.eq(v1,v2)
  branch v3 b1(v0) b2(v0,v1)
block b1(v4:mutbuf)
  v8:u64 = const() {"value":7}
  v9:u64 = const() {"value":3112727950655816}
  v10:u64 = call(v4,v8,v9) {"function":"f81"}
  jump b6(v4)
block b2(v6:mutbuf,v7:u64)
  v11:u64 = const() {"value":24}
  v12:bool = compare.eq(v7,v11)
  branch v12 b3(v6) b4(v6)
block b3(v13:mutbuf)
  v17:u64 = const() {"value":7}
  v18:u64 = const() {"value":3112727950666056}
  v19:u64 = call(v13,v17,v18) {"function":"f81"}
  jump b6(v13)
block b4(v15:mutbuf)
  v20:u64 = const() {"value":8}
  v21:u64 = const() {"value":796858348807488328}
  v22:u64 = call(v15,v20,v21) {"function":"f81"}
  v23:u64 = const() {"value":3}
  v24:u64 = const() {"value":15258440}
  v25:u64 = call(v15,v23,v24) {"function":"f81"}
  jump b6(v15)
block b6(v28:mutbuf)
  v30:u64 = const() {"value":0}
  ret(v30)
end
fn f88(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":16384}
  v5:u64 = call(v1,v3,v4) {"function":"f17"}
  v6:u64 = call(v1,v5) {"function":"f112"}
  v7:u64 = const() {"value":0}
  v8:bool = compare.eq(v6,v7)
  branch v8 b1(v0,v1,v2) b2(v0,v1,v2,v3,v6)
block b1(v9:readbuf,v10:mutbuf,v11:mutbuf)
  v19:u64 = const() {"value":0}
  ret(v19)
block b2(v14:readbuf,v15:mutbuf,v16:mutbuf,v17:u64,v18:u64)
  v20:u64 = const() {"value":26}
  v21:bool = compare.ge(v18,v20)
  branch v21 b3(v14,v15,v16,v17,v18) b4(v14,v15,v16,v17,v18)
block b3(v22:readbuf,v23:mutbuf,v24:mutbuf,v25:u64,v26:u64)
  v32:u64 = call(v23,v24,v25,v26) {"function":"f86"}
  ret(v32)
block b4(v27:readbuf,v28:mutbuf,v29:mutbuf,v30:u64,v31:u64)
  v33:u64 = const() {"value":65536}
  v34:u64 = call(v28,v30,v33) {"function":"f17"}
  v35:u64 = call(v28,v34) {"function":"f16"}
  v36:u64 = const() {"value":0}
  v37:u64 = call(v28,v35) {"function":"f46"}
  v38:u64 = const() {"value":1}
  v39:bool = compare.eq(v31,v38)
  branch v39 b5(v27,v28,v29,v30,v35,v36,v37) b6(v27,v28,v29,v30,v31,v35,v36,v37)
block b5(v40:readbuf,v41:mutbuf,v42:mutbuf,v43:u64,v45:u64,v46:u64,v47:u64)
  v56:u64 = const() {"value":131072}
  v57:u64 = call(v41,v43,v56) {"function":"f17"}
  v58:u64 = call(v41,v57) {"function":"f16"}
  v59:u64 = const() {"value":11}
  v60:bool = compare.eq(v47,v59)
  branch v60 b8(v40,v41,v42,v45,v46,v47,v58,v60) b7(v40,v41,v42,v45,v46,v47,v58)
block b6(v48:readbuf,v49:mutbuf,v50:mutbuf,v51:u64,v52:u64,v53:u64,v54:u64,v55:u64)
  v194:u64 = const() {"value":19}
  v195:bool = compare.ge(v52,v194)
  v196:u64 = const() {"value":21}
  v197:bool = compare.le(v52,v196)
  v198:bool = bool.and(v195,v197)
  branch v198 b16(v48,v49,v50,v51,v52,v53,v54,v55) b17(v48,v49,v50,v51,v52,v53,v54,v55)
block b7(v61:readbuf,v62:mutbuf,v63:mutbuf,v66:u64,v67:u64,v68:u64,v69:u64)
  v81:u64 = call(v62,v69) {"function":"f14"}
  v82:u64 = const() {"value":3}
  v83:bool = compare.ne(v81,v82)
  jump b8(v61,v62,v63,v66,v67,v68,v69,v83)
block b8(v71:readbuf,v72:mutbuf,v73:mutbuf,v76:u64,v77:u64,v78:u64,v79:u64,v80:bool)
  branch v80 b9(v71,v72,v73) b10(v71,v72,v73,v76,v77,v78,v79)
block b9(v84:readbuf,v85:mutbuf,v86:mutbuf)
  v102:u64 = const() {"value":0}
  ret(v102)
block b10(v93:readbuf,v94:mutbuf,v95:mutbuf,v98:u64,v99:u64,v100:u64,v101:u64)
  v103:u64 = const() {"value":64}
  v104:u64 = const() {"value":56}
  v105:u64 = int.mul.wrap(v101,v104)
  v106:u64 = int.add.wrap(v103,v105)
  v107:u64 = const() {"value":24}
  v108:u64 = int.add.wrap(v106,v107)
  v109:u64 = call(v94,v108) {"function":"f40"}
  v110:u64 = call(v94,v101) {"function":"f15"}
  v111:u64 = int.add.wrap(v109,v110)
  v112:u64 = const() {"value":0}
  jump b11(v93,v94,v95,v98,v99,v100,v109,v111,v112)
block b11(v113:readbuf,v114:mutbuf,v115:mutbuf,v118:u64,v119:u64,v120:u64,v122:u64,v123:u64,v124:u64)
  v125:bool = compare.lt(v122,v123)
  branch v125 b12(v113,v114,v115,v118,v119,v120,v122,v123,v124) b13(v113,v114,v115,v118,v119,v120,v124)
block b12(v126:readbuf,v127:mutbuf,v128:mutbuf,v131:u64,v132:u64,v133:u64,v135:u64,v136:u64,v137:u64)
  v150:usize = int.cast(v135) {"mode":"wrap"}
  v151:u8 = buffer.load(v126,v150)
  v152:u64 = int.cast(v151) {"mode":"wrap"}
  v153:u64 = const() {"value":48}
  v154:u64 = int.sub.wrap(v152,v153)
  v155:u64 = const() {"value":9}
  v156:bool = compare.gt(v154,v155)
  branch v156 b14(v126,v127,v128) b15(v126,v127,v128,v131,v132,v133,v135,v136,v137,v154)
block b13(v138:readbuf,v139:mutbuf,v140:mutbuf,v143:u64,v144:u64,v145:u64,v149:u64)
  v189:u64 = const() {"value":2}
  v190:u64 = const() {"value":47176}
  v191:u64 = call(v140,v189,v190) {"function":"f81"}
  v192:u64 = const() {"value":8}
  v193:u64 = call(v140,v192,v149) {"function":"f81"}
  jump b34(v138,v139,v140,v143,v144,v145)
block b14(v157:readbuf,v158:mutbuf,v159:mutbuf)
  v183:u64 = const() {"value":0}
  ret(v183)
block b15(v170:readbuf,v171:mutbuf,v172:mutbuf,v175:u64,v176:u64,v177:u64,v179:u64,v180:u64,v181:u64,v182:u64)
  v184:u64 = const() {"value":10}
  v185:u64 = int.mul.wrap(v181,v184)
  v186:u64 = int.add.wrap(v185,v182)
  v187:u64 = const() {"value":1}
  v188:u64 = int.add.wrap(v179,v187)
  jump b11(v170,v171,v172,v175,v176,v177,v188,v180,v186)
block b16(v199:readbuf,v200:mutbuf,v201:mutbuf,v202:u64,v203:u64,v204:u64,v205:u64,v206:u64)
  v215:u64 = call(v200,v201,v202,v203) {"function":"f85"}
  jump b34(v199,v200,v201,v204,v205,v206)
block b17(v207:readbuf,v208:mutbuf,v209:mutbuf,v210:u64,v211:u64,v212:u64,v213:u64,v214:u64)
  v216:u64 = const() {"value":32768}
  v217:u64 = call(v208,v210,v216) {"function":"f17"}
  v218:u64 = call(v208,v217) {"function":"f16"}
  v219:u64 = const() {"value":0}
  jump b18(v207,v208,v209,v210,v211,v212,v213,v214,v218,v219)
block b18(v220:readbuf,v221:mutbuf,v222:mutbuf,v223:u64,v224:u64,v225:u64,v226:u64,v227:u64,v229:u64,v230:u64)
  v231:u64 = const() {"value":18446744073709551615}
  v232:bool = compare.ne(v229,v231)
  branch v232 b19(v220,v221,v222,v223,v224,v225,v226,v227,v229,v230) b20(v220,v221,v222,v223,v224,v225,v226,v227)
block b19(v233:readbuf,v234:mutbuf,v235:mutbuf,v236:u64,v237:u64,v238:u64,v239:u64,v240:u64,v242:u64,v243:u64)
  v255:u64 = const() {"value":3}
  v256:bool = compare.ge(v243,v255)
  branch v256 b21(v233,v234,v235) b22(v233,v234,v235,v236,v237,v238,v239,v240,v242,v243)
block b20(v244:readbuf,v245:mutbuf,v246:mutbuf,v247:u64,v248:u64,v249:u64,v250:u64,v251:u64)
  v288:u64 = const() {"value":22}
  v289:bool = compare.eq(v248,v288)
  branch v289 b23(v244,v245,v246,v247,v249,v250,v251) b24(v244,v245,v246,v248,v249,v250,v251)
block b21(v257:readbuf,v258:mutbuf,v259:mutbuf)
  v279:u64 = const() {"value":0}
  ret(v279)
block b22(v268:readbuf,v269:mutbuf,v270:mutbuf,v271:u64,v272:u64,v273:u64,v274:u64,v275:u64,v277:u64,v278:u64)
  v280:u64 = const() {"value":0}
  v281:u64 = int.add.wrap(v274,v278)
  v282:u64 = call(v269,v270,v277) {"function":"f44"}
  v283:u64 = call(v270,v282) {"function":"f79"}
  v284:u64 = call(v270,v280,v281,v283) {"function":"f82"}
  v285:u64 = const() {"value":1}
  v286:u64 = int.add.wrap(v278,v285)
  v287:u64 = call(v269,v277) {"function":"f26"}
  jump b18(v268,v269,v270,v271,v272,v273,v274,v275,v287,v286)
block b23(v290:readbuf,v291:mutbuf,v292:mutbuf,v293:u64,v295:u64,v296:u64,v297:u64)
  v312:u64 = const() {"value":131072}
  v313:u64 = call(v291,v293,v312) {"function":"f17"}
  v314:u64 = call(v291,v313) {"function":"f16"}
  v315:u64 = call(v291,v314) {"function":"f73"}
  v316:u64 = const() {"value":2}
  v317:bool = compare.ne(v315,v316)
  branch v317 b25(v290,v291,v292) b34(v290,v291,v292,v295,v296,v297)
block b24(v301:readbuf,v302:mutbuf,v303:mutbuf,v305:u64,v306:u64,v307:u64,v308:u64)
  v341:u64 = const() {"value":23}
  v342:bool = compare.ge(v305,v341)
  branch v342 b27(v301,v302,v303,v305,v306,v307,v308) b28(v301,v302,v303,v305,v306,v307,v308)
block b25(v318:readbuf,v319:mutbuf,v320:mutbuf)
  v340:u64 = const() {"value":0}
  ret(v340)
block b27(v343:readbuf,v344:mutbuf,v345:mutbuf,v347:u64,v348:u64,v349:u64,v350:u64)
  v365:u64 = const() {"value":8}
  v366:bool = compare.ne(v350,v365)
  v367:u64 = const() {"value":10}
  v368:bool = compare.ne(v350,v367)
  v369:bool = bool.and(v366,v368)
  branch v369 b29(v343,v344,v345) b30(v343,v344,v345,v347,v348,v349,v350)
block b28(v354:readbuf,v355:mutbuf,v356:mutbuf,v358:u64,v359:u64,v360:u64,v361:u64)
  v394:u64 = call(v356,v358) {"function":"f113"}
  jump b34(v354,v355,v356,v359,v360,v361)
block b29(v370:readbuf,v371:mutbuf,v372:mutbuf)
  v392:u64 = const() {"value":0}
  ret(v392)
block b30(v381:readbuf,v382:mutbuf,v383:mutbuf,v385:u64,v386:u64,v387:u64,v388:u64)
  v393:u64 = call(v383,v385) {"function":"f87"}
  jump b34(v381,v382,v383,v386,v387,v388)
block b34(v425:readbuf,v426:mutbuf,v427:mutbuf,v430:u64,v431:u64,v432:u64)
  v433:u64 = const() {"value":5}
  v434:bool = compare.eq(v432,v433)
  branch v434 b35(v425,v426,v427,v430,v431,v432) b37(v425,v426,v427,v430,v431,v432)
block b35(v435:readbuf,v436:mutbuf,v437:mutbuf,v440:u64,v441:u64,v442:u64)
  v451:u64 = const() {"value":3}
  v452:u64 = const() {"value":12629519}
  v453:u64 = call(v437,v451,v452) {"function":"f81"}
  jump b37(v435,v436,v437,v440,v441,v442)
block b37(v454:readbuf,v455:mutbuf,v456:mutbuf,v459:u64,v460:u64,v461:u64)
  v462:u64 = const() {"value":7}
  v463:bool = compare.eq(v461,v462)
  branch v463 b38(v454,v455,v456,v459,v460) b40(v454,v455,v456,v459,v460)
block b38(v464:readbuf,v465:mutbuf,v466:mutbuf,v469:u64,v470:u64)
  v480:u64 = const() {"value":2}
  v481:u64 = const() {"value":49289}
  v482:u64 = call(v466,v480,v481) {"function":"f81"}
  jump b40(v464,v465,v466,v469,v470)
block b40(v483:readbuf,v484:mutbuf,v485:mutbuf,v488:u64,v489:u64)
  v491:u64 = const() {"value":1}
  v492:u64 = call(v485,v488) {"function":"f79"}
  v493:u64 = call(v485,v491,v489,v492) {"function":"f82"}
  ret(v491)
end
fn f89(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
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
  v19:u64 = const() {"value":1}
  v20:u64 = const() {"value":233}
  v21:u64 = call(v12,v19,v20) {"function":"f81"}
  v22:u64 = const() {"value":983552}
  v23:u64 = const() {"value":16}
  v24:u64 = int.mul.wrap(v14,v23)
  v25:u64 = int.add.wrap(v22,v24)
  v26:u64 = const() {"value":983040}
  v27:u64 = call(v12,v26) {"function":"f40"}
  v28:u64 = call(v12,v25,v27) {"function":"f41"}
  v29:u64 = const() {"value":8}
  v30:u64 = int.add.wrap(v25,v29)
  v31:u64 = call(v12,v30,v13) {"function":"f41"}
  v32:u64 = const() {"value":983056}
  v33:u64 = int.add.wrap(v14,v19)
  v34:u64 = call(v12,v32,v33) {"function":"f41"}
  v35:u64 = const() {"value":4}
  v36:u64 = const() {"value":0}
  v37:u64 = call(v12,v35,v36) {"function":"f81"}
  ret(v36)
end
fn f90(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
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
  v115:u64 = const() {"value":983064}
  v116:u64 = call(v12,v115) {"function":"f40"}
  v117:u64 = const() {"value":0}
  v118:bool = compare.eq(v116,v117)
  v119:u64 = const() {"value":1}
  v120:u64 = select(v118,v119,v117)
  ret(v120)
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
  v107:u64 = const() {"value":4}
  v108:u64 = const() {"value":4294967296}
  v109:u64 = int.add.wrap(v108,v105)
  v110:u64 = int.sub.wrap(v109,v103)
  v111:u64 = int.sub.wrap(v110,v107)
  v112:u64 = call(v100,v103,v107,v111) {"function":"f80"}
  v113:u64 = const() {"value":1}
  v114:u64 = int.add.wrap(v102,v113)
  jump b1(v100,v101,v114)
end
fn f91(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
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
  v27:u64 = const() {"value":0}
  v28:u64 = const() {"value":32768}
  v29:u64 = call(v14,v16,v28) {"function":"f17"}
  v30:u64 = call(v14,v29) {"function":"f16"}
  jump b3(v14,v15,v17,v26,v27,v30,v27)
block b3(v31:mutbuf,v32:mutbuf,v34:u64,v35:u64,v36:u64,v37:u64,v38:u64)
  v39:u64 = const() {"value":18446744073709551615}
  v40:bool = compare.ne(v37,v39)
  branch v40 b4(v31,v32,v34,v35,v36,v37,v38) b5(v31,v32,v34,v35,v36)
block b4(v41:mutbuf,v42:mutbuf,v44:u64,v45:u64,v46:u64,v47:u64,v48:u64)
  v57:u64 = call(v41,v42,v47) {"function":"f44"}
  v58:u64 = call(v41,v57) {"function":"f46"}
  v59:u64 = const() {"value":15}
  v60:bool = compare.lt(v58,v59)
  branch v60 b6(v41,v42,v44,v45,v46,v47,v48,v57) b8(v41,v42,v44,v45,v46,v47,v48)
block b5(v49:mutbuf,v50:mutbuf,v52:u64,v53:u64,v54:u64)
  v96:u64 = const() {"value":32}
  v97:u64 = call(v49,v53,v96) {"function":"f17"}
  v98:u64 = call(v49,v97) {"function":"f16"}
  v99:u64 = const() {"value":0}
  jump b9(v49,v50,v52,v54,v99,v98)
block b6(v61:mutbuf,v62:mutbuf,v64:u64,v65:u64,v66:u64,v67:u64,v68:u64,v69:u64)
  v79:u64 = const() {"value":0}
  v80:u64 = call(v62,v69) {"function":"f79"}
  v81:u64 = call(v62,v79,v66,v80) {"function":"f82"}
  v82:u64 = const() {"value":1}
  v83:u64 = call(v62,v82,v66,v68) {"function":"f82"}
  jump b8(v61,v62,v64,v65,v66,v67,v68)
block b8(v84:mutbuf,v85:mutbuf,v87:u64,v88:u64,v89:u64,v90:u64,v91:u64)
  v93:u64 = const() {"value":1}
  v94:u64 = int.add.wrap(v91,v93)
  v95:u64 = call(v84,v90) {"function":"f26"}
  jump b3(v84,v85,v87,v88,v89,v95,v94)
block b9(v100:mutbuf,v101:mutbuf,v103:u64,v105:u64,v107:u64,v108:u64)
  v109:u64 = const() {"value":18446744073709551615}
  v110:bool = compare.ne(v108,v109)
  branch v110 b10(v100,v101,v103,v105,v107,v108) b11(v100,v101,v103)
block b10(v111:mutbuf,v112:mutbuf,v114:u64,v116:u64,v118:u64,v119:u64)
  v129:u64 = call(v111,v119) {"function":"f46"}
  v130:u64 = const() {"value":15}
  v131:bool = compare.lt(v129,v130)
  branch v131 b12(v111,v112,v114,v116,v118,v119) b14(v111,v112,v114,v116,v118,v119)
block b11(v120:mutbuf,v121:mutbuf,v123:u64)
  v167:u64 = call(v121,v123) {"function":"f89"}
  v168:u64 = const() {"value":0}
  ret(v168)
block b12(v132:mutbuf,v133:mutbuf,v135:u64,v137:u64,v139:u64,v140:u64)
  v150:u64 = const() {"value":0}
  v151:u64 = call(v133,v150,v137,v139) {"function":"f82"}
  v152:u64 = const() {"value":1}
  v153:u64 = call(v133,v140) {"function":"f79"}
  v154:u64 = call(v133,v152,v137,v153) {"function":"f82"}
  jump b14(v132,v133,v135,v137,v139,v140)
block b14(v155:mutbuf,v156:mutbuf,v158:u64,v160:u64,v162:u64,v163:u64)
  v164:u64 = const() {"value":1}
  v165:u64 = int.add.wrap(v162,v164)
  v166:u64 = call(v155,v163) {"function":"f26"}
  jump b9(v155,v156,v158,v160,v165,v166)
end
fn f92(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":16384}
  v4:u64 = call(v0,v2,v3) {"function":"f17"}
  v5:u64 = const() {"value":3}
  v6:u64 = const() {"value":7628146}
  v7:u64 = const() {"value":0}
  v8:u64 = call(v0,v4,v5,v6,v7,v7) {"function":"f20"}
  v9:bool = compare.ne(v8,v7)
  branch v9 b1(v0,v1,v2) b2(v0,v1,v2,v4)
block b1(v10:mutbuf,v11:mutbuf,v12:u64)
  v18:u64 = const() {"value":262144}
  v19:u64 = call(v10,v12,v18) {"function":"f17"}
  v20:u64 = call(v10,v19) {"function":"f16"}
  v21:u64 = const() {"value":0}
  v22:u64 = call(v10,v11,v20) {"function":"f44"}
  v23:u64 = call(v11,v22) {"function":"f79"}
  v24:u64 = call(v11,v21,v21,v23) {"function":"f82"}
  v25:u64 = const() {"value":8}
  v26:u64 = const() {"value":6773413859039674696}
  v27:u64 = call(v11,v25,v26) {"function":"f81"}
  v28:u64 = const() {"value":2}
  v29:u64 = const() {"value":50015}
  v30:u64 = call(v11,v28,v29) {"function":"f81"}
  jump b8(v10,v11)
block b2(v14:mutbuf,v15:mutbuf,v16:u64,v17:u64)
  v31:u64 = const() {"value":4}
  v32:u64 = const() {"value":1886221674}
  v33:u64 = const() {"value":0}
  v34:u64 = call(v14,v17,v31,v32,v33,v33) {"function":"f20"}
  v35:bool = compare.ne(v34,v33)
  branch v35 b3(v14,v15,v16) b4(v14,v15,v16,v17)
block b3(v36:mutbuf,v37:mutbuf,v38:u64)
  v44:u64 = call(v36,v37,v38) {"function":"f91"}
  jump b8(v36,v37)
block b4(v40:mutbuf,v41:mutbuf,v42:u64,v43:u64)
  v45:u64 = const() {"value":6}
  v46:u64 = const() {"value":114776262931042}
  v47:u64 = const() {"value":0}
  v48:u64 = call(v40,v43,v45,v46,v47,v47) {"function":"f20"}
  v49:bool = compare.ne(v48,v47)
  branch v49 b5(v40,v41,v42) b6(v40,v41)
block b5(v50:mutbuf,v51:mutbuf,v52:u64)
  v58:u64 = const() {"value":1048576}
  v59:u64 = call(v50,v52,v58) {"function":"f17"}
  v60:u64 = const() {"value":0}
  v61:u64 = call(v50,v51,v59) {"function":"f44"}
  v62:u64 = call(v51,v61) {"function":"f79"}
  v63:u64 = call(v51,v60,v60,v62) {"function":"f82"}
  v64:u64 = const() {"value":4}
  v65:u64 = const() {"value":2215624837}
  v66:u64 = call(v51,v64,v65) {"function":"f81"}
  v67:u64 = const() {"value":983040}
  v68:u64 = call(v51,v67) {"function":"f40"}
  v69:u64 = call(v51,v64,v60) {"function":"f81"}
  v70:u64 = const() {"value":2097152}
  v71:u64 = call(v50,v52,v70) {"function":"f17"}
  v72:u64 = call(v50,v51,v71) {"function":"f91"}
  v73:u64 = call(v51,v67) {"function":"f40"}
  v74:u64 = int.sub.wrap(v73,v68)
  v75:u64 = int.sub.wrap(v74,v64)
  v76:u64 = call(v51,v68,v64,v75) {"function":"f80"}
  v77:u64 = const() {"value":4194304}
  v78:u64 = call(v50,v52,v77) {"function":"f17"}
  v79:u64 = call(v50,v51,v78) {"function":"f91"}
  jump b8(v50,v51)
block b6(v54:mutbuf,v55:mutbuf)
  v80:u64 = const() {"value":0}
  ret(v80)
block b8(v85:mutbuf,v86:mutbuf)
  v89:u64 = const() {"value":1}
  ret(v89)
end
fn f93(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":8}
  v2:u64 = const() {"value":1276449269503575}
  v3:u64 = call(v0,v1,v2) {"function":"f81"}
  v4:u64 = const() {"value":5608821331749062656}
  v5:u64 = call(v0,v1,v4) {"function":"f81"}
  v6:u64 = const() {"value":18339019196648505993}
  v7:u64 = call(v0,v1,v6) {"function":"f81"}
  v8:u64 = const() {"value":123870387279822847}
  v9:u64 = call(v0,v1,v8) {"function":"f81"}
  v10:u64 = const() {"value":5197401090726821888}
  v11:u64 = call(v0,v1,v10) {"function":"f81"}
  v12:u64 = const() {"value":6871930081490027649}
  v13:u64 = call(v0,v1,v12) {"function":"f81"}
  v14:u64 = const() {"value":9603982782812735683}
  v15:u64 = call(v0,v1,v14) {"function":"f81"}
  v16:u64 = const() {"value":11678217727}
  v17:u64 = call(v0,v1,v16) {"function":"f81"}
  v18:u64 = const() {"value":9855144031382716744}
  v19:u64 = call(v0,v1,v18) {"function":"f81"}
  v20:u64 = const() {"value":9892371395885662212}
  v21:u64 = call(v0,v1,v20) {"function":"f81"}
  v22:u64 = const() {"value":267985566497327352}
  v23:u64 = call(v0,v1,v22) {"function":"f81"}
  v24:u64 = call(v0,v1,v10) {"function":"f81"}
  v25:u64 = call(v0,v1,v12) {"function":"f81"}
  v26:u64 = const() {"value":281474901297603}
  v27:u64 = call(v0,v1,v26) {"function":"f81"}
  v28:u64 = const() {"value":5188146770759652214}
  v29:u64 = call(v0,v1,v28) {"function":"f81"}
  v30:u64 = const() {"value":326727032524300481}
  v31:u64 = call(v0,v1,v30) {"function":"f81"}
  v32:u64 = const() {"value":15818134767722692608}
  v33:u64 = call(v0,v1,v32) {"function":"f81"}
  v34:u64 = const() {"value":13264074874576264052}
  v35:u64 = call(v0,v1,v34) {"function":"f81"}
  v36:u64 = const() {"value":2369105918978686978}
  v37:u64 = call(v0,v1,v36) {"function":"f81"}
  v38:u64 = const() {"value":6773413859039674696}
  v39:u64 = call(v0,v1,v38) {"function":"f81"}
  v40:u64 = const() {"value":15564806245709562719}
  v41:u64 = call(v0,v1,v40) {"function":"f81"}
  v42:u64 = const() {"value":5188146770793206643}
  v43:u64 = call(v0,v1,v42) {"function":"f81"}
  v44:u64 = call(v0,v1,v30) {"function":"f81"}
  v45:u64 = const() {"value":17763684309188608000}
  v46:u64 = call(v0,v1,v45) {"function":"f81"}
  v47:u64 = const() {"value":5196721828517127028}
  v48:u64 = call(v0,v1,v47) {"function":"f81"}
  v49:u64 = const() {"value":15004108227258939529}
  v50:u64 = call(v0,v1,v49) {"function":"f81"}
  v51:u64 = const() {"value":5188146770809983862}
  v52:u64 = call(v0,v1,v51) {"function":"f81"}
  v53:u64 = call(v0,v1,v30) {"function":"f81"}
  v54:u64 = const() {"value":5}
  v55:u64 = const() {"value":839118618624}
  v56:u64 = call(v0,v54,v55) {"function":"f81"}
  v57:u64 = const() {"value":0}
  ret(v57)
end
fn f94(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":8}
  v2:u64 = const() {"value":327148773292803400}
  v3:u64 = call(v0,v1,v2) {"function":"f81"}
  v4:u64 = const() {"value":13978970941884482831}
  v5:u64 = call(v0,v1,v4) {"function":"f81"}
  v6:u64 = const() {"value":17110805557050146632}
  v7:u64 = call(v0,v1,v6) {"function":"f81"}
  v8:u64 = const() {"value":0}
  ret(v8)
end
fn f95(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":8}
  v2:u64 = const() {"value":903043247043151176}
  v3:u64 = call(v0,v1,v2) {"function":"f81"}
  v4:u64 = const() {"value":8487877135673804802}
  v5:u64 = call(v0,v1,v4) {"function":"f81"}
  v6:u64 = const() {"value":1}
  v7:u64 = const() {"value":244}
  v8:u64 = call(v0,v6,v7) {"function":"f81"}
  v9:u64 = const() {"value":0}
  ret(v9)
end
fn f96(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":4}
  v2:u64 = const() {"value":3375480881}
  v3:u64 = call(v0,v1,v2) {"function":"f81"}
  v4:u64 = const() {"value":0}
  ret(v4)
end
fn f97(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":5}
  v2:u64 = const() {"value":938606379057}
  v3:u64 = call(v0,v1,v2) {"function":"f81"}
  v4:u64 = const() {"value":0}
  ret(v4)
end
fn f98(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":8}
  v2:u64 = const() {"value":5263317092772428104}
  v3:u64 = call(v0,v1,v2) {"function":"f81"}
  v4:u64 = const() {"value":13995301739600408713}
  v5:u64 = call(v0,v1,v4) {"function":"f81"}
  v6:u64 = const() {"value":4}
  v7:u64 = const() {"value":185533046}
  v8:u64 = call(v0,v6,v7) {"function":"f81"}
  v9:u64 = const() {"value":0}
  ret(v9)
end
fn f99(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":3}
  v2:u64 = const() {"value":15763784}
  v3:u64 = call(v0,v1,v2) {"function":"f81"}
  v4:u64 = const() {"value":0}
  ret(v4)
end
fn f100(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":7}
  v2:u64 = const() {"value":3112727936514376}
  v3:u64 = call(v0,v1,v2) {"function":"f81"}
  v4:u64 = const() {"value":0}
  ret(v4)
end
fn f101(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":4}
  v2:u64 = const() {"value":117749263}
  v3:u64 = call(v0,v1,v2) {"function":"f81"}
  v4:u64 = const() {"value":0}
  ret(v4)
end
fn f102(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":8}
  v2:u64 = const() {"value":796858352163259208}
  v3:u64 = call(v0,v1,v2) {"function":"f81"}
  v4:u64 = const() {"value":5190655320618273096}
  v5:u64 = call(v0,v1,v4) {"function":"f81"}
  v6:u64 = const() {"value":6}
  v7:u64 = const() {"value":12159093753913}
  v8:u64 = call(v0,v6,v7) {"function":"f81"}
  v9:u64 = const() {"value":0}
  ret(v9)
end
fn f103(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":4}
  v2:u64 = const() {"value":117738312}
  v3:u64 = call(v0,v1,v2) {"function":"f81"}
  v4:u64 = const() {"value":0}
  ret(v4)
end
fn f104(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":8}
  v2:u64 = const() {"value":5551547468922501452}
  v3:u64 = call(v0,v1,v2) {"function":"f81"}
  v4:u64 = const() {"value":13995301705240664201}
  v5:u64 = call(v0,v1,v4) {"function":"f81"}
  v6:u64 = const() {"value":4}
  v7:u64 = const() {"value":185533046}
  v8:u64 = call(v0,v6,v7) {"function":"f81"}
  v9:u64 = const() {"value":0}
  ret(v9)
end
fn f105(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":3}
  v2:u64 = const() {"value":14190924}
  v3:u64 = call(v0,v1,v2) {"function":"f81"}
  v4:u64 = const() {"value":0}
  ret(v4)
end
fn f106(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":7}
  v2:u64 = const() {"value":3112727934941516}
  v3:u64 = call(v0,v1,v2) {"function":"f81"}
  v4:u64 = const() {"value":0}
  ret(v4)
end
fn f107(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":5}
  v2:u64 = const() {"value":8668974913}
  v3:u64 = call(v0,v1,v2) {"function":"f81"}
  v4:u64 = const() {"value":0}
  ret(v4)
end
fn f108(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":4}
  v2:u64 = const() {"value":34900033}
  v3:u64 = call(v0,v1,v2) {"function":"f81"}
  v4:u64 = const() {"value":0}
  ret(v4)
end
fn f109(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":8}
  v2:u64 = const() {"value":796858352163062601}
  v3:u64 = call(v0,v1,v2) {"function":"f81"}
  v4:u64 = const() {"value":5190655320616700236}
  v5:u64 = call(v0,v1,v4) {"function":"f81"}
  v6:u64 = const() {"value":6}
  v7:u64 = const() {"value":12159093753913}
  v8:u64 = call(v0,v6,v7) {"function":"f81"}
  v9:u64 = const() {"value":0}
  ret(v9)
end
fn f110(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":4}
  v2:u64 = const() {"value":33852233}
  v3:u64 = call(v0,v1,v2) {"function":"f81"}
  v4:u64 = const() {"value":0}
  ret(v4)
end
fn f111(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":4}
  v2:u64 = const() {"value":34900297}
  v3:u64 = call(v0,v1,v2) {"function":"f81"}
  v4:u64 = const() {"value":0}
  ret(v4)
end
fn f112(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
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
  branch v185 b35(v178) b36(v178,v179)
block b35(v186:mutbuf)
  v190:u64 = const() {"value":18}
  ret(v190)
block b36(v188:mutbuf,v189:u64)
  v191:u64 = const() {"value":10}
  v192:u64 = const() {"value":7795293784860161378}
  v193:u64 = const() {"value":28261}
  v194:u64 = const() {"value":0}
  v195:u64 = call(v188,v189,v191,v192,v193,v194) {"function":"f20"}
  v196:bool = compare.ne(v195,v194)
  branch v196 b37(v188) b38(v188,v189)
block b37(v197:mutbuf)
  v201:u64 = const() {"value":19}
  ret(v201)
block b38(v199:mutbuf,v200:u64)
  v202:u64 = const() {"value":11}
  v203:u64 = const() {"value":7795293784860161378}
  v204:u64 = const() {"value":6578543}
  v205:u64 = const() {"value":0}
  v206:u64 = call(v199,v200,v202,v203,v204,v205) {"function":"f20"}
  v207:bool = compare.ne(v206,v205)
  branch v207 b39(v199) b40(v199,v200)
block b39(v208:mutbuf)
  v212:u64 = const() {"value":20}
  ret(v212)
block b40(v210:mutbuf,v211:u64)
  v213:u64 = const() {"value":18}
  v214:u64 = const() {"value":7795293784860161378}
  v215:u64 = const() {"value":3329345901451043183}
  v216:u64 = const() {"value":25964}
  v217:u64 = call(v210,v211,v213,v214,v215,v216) {"function":"f20"}
  v218:u64 = const() {"value":0}
  v219:bool = compare.ne(v217,v218)
  branch v219 b41(v210) b42(v210,v211)
block b41(v220:mutbuf)
  v224:u64 = const() {"value":21}
  ret(v224)
block b42(v222:mutbuf,v223:u64)
  v225:u64 = const() {"value":8}
  v226:u64 = const() {"value":8391157609330404969}
  v227:u64 = const() {"value":0}
  v228:u64 = call(v222,v223,v225,v226,v227,v227) {"function":"f20"}
  v229:bool = compare.ne(v228,v227)
  branch v229 b43(v222) b44(v222,v223)
block b43(v230:mutbuf)
  v234:u64 = const() {"value":22}
  ret(v234)
block b44(v232:mutbuf,v233:u64)
  v235:u64 = const() {"value":15}
  v236:u64 = const() {"value":3342907191969738345}
  v237:u64 = const() {"value":28259009574561891}
  v238:u64 = const() {"value":0}
  v239:u64 = call(v232,v233,v235,v236,v237,v238) {"function":"f20"}
  v240:bool = compare.ne(v239,v238)
  branch v240 b45(v232) b46(v232,v233)
block b45(v241:mutbuf)
  v245:u64 = const() {"value":23}
  ret(v245)
block b46(v243:mutbuf,v244:u64)
  v246:u64 = const() {"value":15}
  v247:u64 = const() {"value":3342363011023400553}
  v248:u64 = const() {"value":28259009574561891}
  v249:u64 = const() {"value":0}
  v250:u64 = call(v243,v244,v246,v247,v248,v249) {"function":"f20"}
  v251:bool = compare.ne(v250,v249)
  branch v251 b47(v243) b48(v243,v244)
block b47(v252:mutbuf)
  v256:u64 = const() {"value":24}
  ret(v256)
block b48(v254:mutbuf,v255:u64)
  v257:u64 = const() {"value":15}
  v258:u64 = const() {"value":3346852316999609961}
  v259:u64 = const() {"value":28259009574561891}
  v260:u64 = const() {"value":0}
  v261:u64 = call(v254,v255,v257,v258,v259,v260) {"function":"f20"}
  v262:bool = compare.ne(v261,v260)
  branch v262 b49(v254) b50(v254,v255)
block b49(v263:mutbuf)
  v267:u64 = const() {"value":25}
  ret(v267)
block b50(v265:mutbuf,v266:u64)
  v268:u64 = const() {"value":12}
  v269:u64 = const() {"value":8299696943125656930}
  v270:u64 = const() {"value":1701998452}
  v271:u64 = const() {"value":0}
  v272:u64 = call(v265,v266,v268,v269,v270,v271) {"function":"f20"}
  v273:bool = compare.ne(v272,v271)
  branch v273 b51(v265) b52(v265,v266)
block b51(v274:mutbuf)
  v278:u64 = const() {"value":26}
  ret(v278)
block b52(v276:mutbuf,v277:u64)
  v279:u64 = const() {"value":19}
  v280:u64 = const() {"value":8299696943125656930}
  v281:u64 = const() {"value":3762323380845571956}
  v282:u64 = const() {"value":6646830}
  v283:u64 = call(v276,v277,v279,v280,v281,v282) {"function":"f20"}
  v284:u64 = const() {"value":0}
  v285:bool = compare.ne(v283,v284)
  branch v285 b53(v276) b54(v276,v277)
block b53(v286:mutbuf)
  v290:u64 = const() {"value":27}
  ret(v290)
block b54(v288:mutbuf,v289:u64)
  v291:u64 = const() {"value":11}
  v292:u64 = const() {"value":7146775438518809954}
  v293:u64 = const() {"value":7958639}
  v294:u64 = const() {"value":0}
  v295:u64 = call(v288,v289,v291,v292,v293,v294) {"function":"f20"}
  v296:bool = compare.ne(v295,v294)
  branch v296 b55(v288) b56(v288,v289)
block b55(v297:mutbuf)
  v301:u64 = const() {"value":28}
  ret(v301)
block b56(v299:mutbuf,v300:u64)
  v302:u64 = const() {"value":17}
  v303:u64 = const() {"value":7146775438518809954}
  v304:u64 = const() {"value":7453001577200709743}
  v305:u64 = const() {"value":101}
  v306:u64 = call(v299,v300,v302,v303,v304,v305) {"function":"f20"}
  v307:u64 = const() {"value":0}
  v308:bool = compare.ne(v306,v307)
  branch v308 b57(v299) b58(v299,v300)
block b57(v309:mutbuf)
  v313:u64 = const() {"value":29}
  ret(v313)
block b58(v311:mutbuf,v312:u64)
  v314:u64 = const() {"value":11}
  v315:u64 = const() {"value":7362948220632593762}
  v316:u64 = const() {"value":7105641}
  v317:u64 = const() {"value":0}
  v318:u64 = call(v311,v312,v314,v315,v316,v317) {"function":"f20"}
  v319:bool = compare.ne(v318,v317)
  branch v319 b59(v311) b60(v311,v312)
block b59(v320:mutbuf)
  v324:u64 = const() {"value":30}
  ret(v324)
block b60(v322:mutbuf,v323:u64)
  v325:u64 = const() {"value":17}
  v326:u64 = const() {"value":7362948220632593762}
  v327:u64 = const() {"value":7453001577199856745}
  v328:u64 = const() {"value":101}
  v329:u64 = call(v322,v323,v325,v326,v327,v328) {"function":"f20"}
  v330:u64 = const() {"value":0}
  v331:bool = compare.ne(v329,v330)
  v332:u64 = const() {"value":31}
  v333:u64 = select(v331,v332,v330)
  ret(v333)
end
fn f113(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":2}
  v3:bool = compare.eq(v1,v2)
  branch v3 b1(v0) b2(v0,v1)
block b1(v4:mutbuf)
  v8:u64 = const() {"value":1}
  v9:u64 = const() {"value":72}
  v10:u64 = call(v4,v8,v9) {"function":"f81"}
  v11:u64 = const() {"value":2}
  v12:u64 = const() {"value":51201}
  v13:u64 = call(v4,v11,v12) {"function":"f81"}
  ret(v13)
block b2(v6:mutbuf,v7:u64)
  v14:u64 = const() {"value":3}
  v15:bool = compare.eq(v7,v14)
  branch v15 b3(v6) b4(v6,v7)
block b3(v16:mutbuf)
  v20:u64 = const() {"value":1}
  v21:u64 = const() {"value":72}
  v22:u64 = call(v16,v20,v21) {"function":"f81"}
  v23:u64 = const() {"value":2}
  v24:u64 = const() {"value":51241}
  v25:u64 = call(v16,v23,v24) {"function":"f81"}
  ret(v25)
block b4(v18:mutbuf,v19:u64)
  v26:u64 = const() {"value":4}
  v27:bool = compare.eq(v19,v26)
  branch v27 b5(v18) b6(v18,v19)
block b5(v28:mutbuf)
  v32:u64 = const() {"value":1}
  v33:u64 = const() {"value":72}
  v34:u64 = call(v28,v32,v33) {"function":"f81"}
  v35:u64 = const() {"value":3}
  v36:u64 = const() {"value":12693263}
  v37:u64 = call(v28,v35,v36) {"function":"f81"}
  ret(v37)
block b6(v30:mutbuf,v31:u64)
  v38:u64 = const() {"value":5}
  v39:bool = compare.eq(v31,v38)
  branch v39 b7(v30) b8(v30,v31)
block b7(v40:mutbuf)
  v44:u64 = const() {"value":1}
  v45:u64 = const() {"value":72}
  v46:u64 = call(v40,v44,v45) {"function":"f81"}
  v47:u64 = const() {"value":2}
  v48:u64 = const() {"value":51233}
  v49:u64 = call(v40,v47,v48) {"function":"f81"}
  ret(v49)
block b8(v42:mutbuf,v43:u64)
  v50:u64 = const() {"value":6}
  v51:bool = compare.eq(v43,v50)
  branch v51 b9(v42) b10(v42,v43)
block b9(v52:mutbuf)
  v56:u64 = const() {"value":1}
  v57:u64 = const() {"value":72}
  v58:u64 = call(v52,v56,v57) {"function":"f81"}
  v59:u64 = const() {"value":2}
  v60:u64 = const() {"value":51209}
  v61:u64 = call(v52,v59,v60) {"function":"f81"}
  ret(v61)
block b10(v54:mutbuf,v55:u64)
  v62:u64 = const() {"value":7}
  v63:bool = compare.eq(v55,v62)
  branch v63 b11(v54) b12(v54,v55)
block b11(v64:mutbuf)
  v68:u64 = const() {"value":1}
  v69:u64 = const() {"value":72}
  v70:u64 = call(v64,v68,v69) {"function":"f81"}
  v71:u64 = const() {"value":2}
  v72:u64 = const() {"value":51249}
  v73:u64 = call(v64,v71,v72) {"function":"f81"}
  ret(v73)
block b12(v66:mutbuf,v67:u64)
  v74:u64 = const() {"value":8}
  v75:bool = compare.eq(v67,v74)
  branch v75 b13(v66) b14(v66,v67)
block b13(v76:mutbuf)
  v80:u64 = const() {"value":1}
  v81:u64 = const() {"value":72}
  v82:u64 = call(v76,v80,v81) {"function":"f81"}
  v83:u64 = const() {"value":2}
  v84:u64 = const() {"value":53495}
  v85:u64 = call(v76,v83,v84) {"function":"f81"}
  ret(v85)
block b14(v78:mutbuf,v79:u64)
  v86:u64 = const() {"value":9}
  v87:bool = compare.eq(v79,v86)
  branch v87 b15(v78) b16(v78,v79)
block b15(v88:mutbuf)
  v92:u64 = const() {"value":1}
  v93:u64 = const() {"value":72}
  v94:u64 = call(v88,v92,v93) {"function":"f81"}
  v95:u64 = const() {"value":2}
  v96:u64 = const() {"value":51233}
  v97:u64 = call(v88,v95,v96) {"function":"f81"}
  ret(v97)
block b16(v90:mutbuf,v91:u64)
  v98:u64 = const() {"value":10}
  v99:bool = compare.eq(v91,v98)
  branch v99 b17(v90) b18(v90,v91)
block b17(v100:mutbuf)
  v104:u64 = const() {"value":1}
  v105:u64 = const() {"value":72}
  v106:u64 = call(v100,v104,v105) {"function":"f81"}
  v107:u64 = const() {"value":2}
  v108:u64 = const() {"value":51209}
  v109:u64 = call(v100,v107,v108) {"function":"f81"}
  ret(v109)
block b18(v102:mutbuf,v103:u64)
  v110:u64 = const() {"value":11}
  v111:bool = compare.eq(v103,v110)
  branch v111 b19(v102) b20(v102,v103)
block b19(v112:mutbuf)
  v116:u64 = const() {"value":1}
  v117:u64 = const() {"value":72}
  v118:u64 = call(v112,v116,v117) {"function":"f81"}
  v119:u64 = const() {"value":3}
  v120:u64 = const() {"value":127107}
  v121:u64 = call(v112,v119,v120) {"function":"f81"}
  ret(v121)
block b20(v114:mutbuf,v115:u64)
  v122:u64 = const() {"value":12}
  v123:bool = compare.eq(v115,v122)
  branch v123 b21(v114) b22(v114,v115)
block b21(v124:mutbuf)
  v128:u64 = const() {"value":1}
  v129:u64 = const() {"value":72}
  v130:u64 = call(v124,v128,v129) {"function":"f81"}
  v131:u64 = const() {"value":8}
  v132:u64 = const() {"value":13886303820835702841}
  v133:u64 = call(v124,v131,v132) {"function":"f81"}
  ret(v133)
block b22(v126:mutbuf,v127:u64)
  v134:u64 = const() {"value":13}
  v135:bool = compare.eq(v127,v134)
  branch v135 b23(v126) b24(v126,v127)
block b23(v136:mutbuf)
  v140:u64 = const() {"value":1}
  v141:u64 = const() {"value":72}
  v142:u64 = call(v136,v140,v141) {"function":"f81"}
  v143:u64 = const() {"value":8}
  v144:u64 = const() {"value":13886303820852480057}
  v145:u64 = call(v136,v143,v144) {"function":"f81"}
  ret(v145)
block b24(v138:mutbuf,v139:u64)
  v146:u64 = const() {"value":14}
  v147:bool = compare.eq(v139,v146)
  branch v147 b25(v138) b26(v138,v139)
block b25(v148:mutbuf)
  v152:u64 = const() {"value":1}
  v153:u64 = const() {"value":72}
  v154:u64 = call(v148,v152,v153) {"function":"f81"}
  v155:u64 = const() {"value":8}
  v156:u64 = const() {"value":13886303820802148409}
  v157:u64 = call(v148,v155,v156) {"function":"f81"}
  ret(v157)
block b26(v150:mutbuf,v151:u64)
  v158:u64 = const() {"value":15}
  v159:bool = compare.eq(v151,v158)
  branch v159 b27(v150) b28(v150,v151)
block b27(v160:mutbuf)
  v164:u64 = const() {"value":1}
  v165:u64 = const() {"value":72}
  v166:u64 = call(v160,v164,v165) {"function":"f81"}
  v167:u64 = const() {"value":8}
  v168:u64 = const() {"value":13886303820869257273}
  v169:u64 = call(v160,v167,v168) {"function":"f81"}
  ret(v169)
block b28(v162:mutbuf,v163:u64)
  v170:u64 = const() {"value":16}
  v171:bool = compare.eq(v163,v170)
  branch v171 b29(v162) b30(v162,v163)
block b29(v172:mutbuf)
  v176:u64 = const() {"value":1}
  v177:u64 = const() {"value":72}
  v178:u64 = call(v172,v176,v177) {"function":"f81"}
  v179:u64 = const() {"value":8}
  v180:u64 = const() {"value":13886303820886034489}
  v181:u64 = call(v172,v179,v180) {"function":"f81"}
  ret(v181)
block b30(v174:mutbuf,v175:u64)
  v182:u64 = const() {"value":17}
  v183:bool = compare.eq(v175,v182)
  branch v183 b31(v174) b32(v174)
block b31(v184:mutbuf)
  v188:u64 = const() {"value":1}
  v189:u64 = const() {"value":72}
  v190:u64 = call(v184,v188,v189) {"function":"f81"}
  v191:u64 = const() {"value":8}
  v192:u64 = const() {"value":13886303820818925625}
  v193:u64 = call(v184,v191,v192) {"function":"f81"}
  ret(v193)
block b32(v186:mutbuf)
  v194:u64 = const() {"value":7}
  v195:u64 = const() {"value":58904202079929672}
  v196:u64 = call(v186,v194,v195) {"function":"f81"}
  v197:u64 = const() {"value":3}
  v198:u64 = const() {"value":13666632}
  v199:u64 = call(v186,v197,v198) {"function":"f81"}
  ret(v199)
end
fn f114(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f115(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":144}
  v5:u64 = int.add.wrap(v4,v3)
  v6:u64 = const() {"value":3}
  v7:u64 = int.add.wrap(v5,v6)
  v8:u64 = const() {"value":18446744073709551612}
  v9:u64 = bit.and(v7,v8)
  v10:u64 = const() {"value":12}
  v11:u64 = int.add.wrap(v9,v10)
  v12:u64 = int.add.wrap(v11,v10)
  v13:u64 = const() {"value":30}
  v14:u64 = int.add.wrap(v12,v13)
  v15:u64 = const() {"value":36}
  v16:u64 = int.add.wrap(v14,v15)
  v17:u64 = const() {"value":20}
  v18:u64 = const() {"value":500236121134}
  v19:u64 = const() {"value":0}
  v20:u64 = const() {"value":1615855648}
  v21:u64 = call(v0,v17,v18,v4,v3,v19,v19,v20) {"function":"f116"}
  v22:u64 = const() {"value":60}
  v23:u64 = const() {"value":107152478074926}
  v24:u64 = const() {"value":1076887616}
  v25:u64 = call(v0,v22,v23,v9,v10,v19,v19,v24) {"function":"f116"}
  v26:u64 = const() {"value":100}
  v27:u64 = const() {"value":107152478072878}
  v28:u64 = call(v0,v26,v27,v11,v10,v12,v6,v24) {"function":"f116"}
  v29:u64 = int.add.wrap(v9,v19)
  v30:u64 = const() {"value":40815009789643009}
  v31:usize = int.cast(v29) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v31,v30)
  v32:u64 = const() {"value":8}
  v33:u64 = int.add.wrap(v9,v32)
  v34:u64 = const() {"value":1879138306}
  v35:usize = int.cast(v33) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v35,v34)
  v36:u64 = const() {"value":4}
  v37:u64 = int.add.wrap(v11,v36)
  v38:usize = int.cast(v37) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v38,v3)
  v39:u64 = call(v0,v12,v19,v19) {"function":"f117"}
  v40:u64 = const() {"value":10}
  v41:u64 = int.add.wrap(v12,v40)
  v42:u64 = call(v0,v41,v36,v19) {"function":"f117"}
  v43:u64 = int.add.wrap(v12,v17)
  v44:u64 = const() {"value":1}
  v45:u64 = call(v0,v43,v32,v44) {"function":"f117"}
  v46:u64 = const() {"value":231012}
  v47:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v47,v46)
  v48:u64 = const() {"value":2}
  v49:u64 = const() {"value":32}
  v50:u64 = int.shl.checked(v48,v49)
  v51:u64 = bit.or(v14,v50)
  v52:usize = int.cast(v32) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v52,v51)
  v53:u64 = call(v1,v2) {"function":"f15"}
  v54:bool = compare.gt(v53,v32)
  branch v54 b1(v0,v1,v2,v14,v16,v53) b3(v0,v1,v2,v14,v16,v14,v36)
block b1(v55:mutbuf,v56:mutbuf,v57:u64,v62:u64,v63:u64,v66:u64)
  v79:u64 = const() {"value":4}
  v80:u64 = const() {"value":32}
  v81:u64 = int.shl.checked(v79,v80)
  v82:usize = int.cast(v62) {"mode":"wrap"}
  _ = buffer.store.u64.le(v55,v82,v81)
  v83:u64 = int.add.wrap(v63,v79)
  v84:u64 = const() {"value":5}
  v85:u64 = int.add.wrap(v66,v84)
  jump b3(v55,v56,v57,v62,v63,v83,v85)
block b3(v86:mutbuf,v87:mutbuf,v88:u64,v93:u64,v94:u64,v95:u64,v96:u64)
  v98:usize = int.cast(v94) {"mode":"wrap"}
  _ = buffer.store.u64.le(v86,v98,v96)
  v99:u64 = call(v86,v87,v88,v95) {"function":"f114"}
  v100:u64 = const() {"value":8}
  v101:u64 = int.add.wrap(v93,v100)
  v102:u64 = const() {"value":1}
  v103:u64 = const() {"value":32}
  v104:u64 = int.shl.checked(v102,v103)
  v105:u64 = const() {"value":48}
  v106:u64 = int.shl.checked(v103,v105)
  v107:u64 = bit.or(v104,v106)
  v108:usize = int.cast(v101) {"mode":"wrap"}
  _ = buffer.store.u64.le(v86,v108,v107)
  v109:u64 = const() {"value":16}
  v110:u64 = int.add.wrap(v93,v109)
  v111:u64 = const() {"value":2}
  v112:usize = int.cast(v110) {"mode":"wrap"}
  v113:u8 = int.cast(v111) {"mode":"wrap"}
  _ = buffer.store(v86,v112,v113)
  v114:u64 = const() {"value":18}
  v115:u64 = int.add.wrap(v93,v114)
  v116:u64 = const() {"value":71830128056149}
  v117:usize = int.cast(v115) {"mode":"wrap"}
  _ = buffer.store.u64.le(v86,v117,v116)
  v118:u64 = const() {"value":26}
  v119:u64 = int.add.wrap(v93,v118)
  v120:u64 = int.shl.checked(v111,v103)
  v121:usize = int.cast(v119) {"mode":"wrap"}
  _ = buffer.store.u64.le(v86,v121,v120)
  v122:u64 = const() {"value":34}
  v123:u64 = int.add.wrap(v93,v122)
  v124:u64 = const() {"value":3}
  v125:usize = int.cast(v123) {"mode":"wrap"}
  v126:u8 = int.cast(v124) {"mode":"wrap"}
  _ = buffer.store(v86,v125,v126)
  v127:u64 = int.add.wrap(v94,v96)
  v128:u32 = int.cast(v127) {"mode":"wrap"}
  ret(v128)
end
fn f116(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64)
  v8:usize = int.cast(v1) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v8,v2)
  v9:u64 = const() {"value":16}
  v10:u64 = int.add.wrap(v1,v9)
  v11:u64 = const() {"value":32}
  v12:u64 = int.shl.checked(v3,v11)
  v13:u64 = bit.or(v4,v12)
  v14:usize = int.cast(v10) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v14,v13)
  v15:u64 = const() {"value":24}
  v16:u64 = int.add.wrap(v1,v15)
  v17:usize = int.cast(v16) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v17,v5)
  v18:u64 = int.add.wrap(v1,v11)
  v19:u64 = int.shl.checked(v7,v11)
  v20:u64 = bit.or(v6,v19)
  v21:usize = int.cast(v18) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v21,v20)
  v22:u64 = const() {"value":0}
  ret(v22)
end
fn f117(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = const() {"value":32}
  v5:u64 = int.shl.checked(v3,v4)
  v6:u64 = bit.or(v2,v5)
  v7:usize = int.cast(v1) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v7,v6)
  v8:u64 = const() {"value":8}
  v9:u64 = int.add.wrap(v1,v8)
  v10:u64 = const() {"value":3}
  v11:usize = int.cast(v9) {"mode":"wrap"}
  v12:u8 = int.cast(v10) {"mode":"wrap"}
  _ = buffer.store(v0,v11,v12)
  v13:u64 = const() {"value":0}
  ret(v13)
end
