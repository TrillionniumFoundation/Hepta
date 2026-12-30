hia-asm.v1 hepta.hia.program.v9 darwin_private
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":16}
  v6:bool = compare.lt(v4,v5)
  branch v6 b2(v0,v1,v2,v4,v6) b1(v0,v1,v2,v4)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf,v10:u64)
  v17:u64 = const() {"value":1048584}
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
  v57:u64 = const() {"value":0}
  v58:usize = int.cast(v57) {"mode":"wrap"}
  v59:u64 = buffer.load.u64.le(v51,v58)
  v60:u64 = const() {"value":734985536051306861}
  v61:bool = compare.ne(v59,v60)
  v62:u64 = const() {"value":734137549554151273}
  v63:bool = compare.ne(v59,v62)
  v64:bool = bool.and(v61,v63)
  branch v64 b9(v51,v52,v53) b10(v51,v52,v53,v54,v59)
block b9(v65:readbuf,v66:mutbuf,v67:mutbuf)
  v75:u64 = const() {"value":4294967295}
  v76:u32 = int.cast(v75) {"mode":"wrap"}
  ret(v76)
block b10(v70:readbuf,v71:mutbuf,v72:mutbuf,v73:u64,v74:u64)
  v77:u64 = const() {"value":734985536051306861}
  v78:bool = compare.eq(v74,v77)
  v79:u64 = const() {"value":1}
  v80:u64 = const() {"value":13}
  v81:u64 = const() {"value":48}
  v82:u64 = int.shl.checked(v80,v81)
  v83:u64 = bit.or(v79,v82)
  v84:u64 = const() {"value":2}
  v85:u64 = const() {"value":16}
  v86:u64 = int.shl.checked(v85,v81)
  v87:u64 = bit.or(v84,v86)
  v88:u64 = select(v78,v83,v87)
  v89:u64 = const() {"value":2097152}
  v90:u64 = const() {"value":8}
  v91:u64 = int.sub.wrap(v73,v90)
  v92:u64 = call(v70,v71,v72,v90,v91,v89) {"function":"f2"}
  v93:u64 = const() {"value":8192}
  v94:bool = compare.le(v92,v93)
  v95:u64 = const() {"value":1048576}
  v96:bool = compare.gt(v92,v95)
  v97:bool = bool.or(v94,v96)
  branch v97 b11(v70,v71,v72) b12(v70,v71,v72,v73,v88,v89,v92)
block b11(v98:readbuf,v99:mutbuf,v100:mutbuf)
  v114:u64 = const() {"value":4294967295}
  v115:u32 = int.cast(v114) {"mode":"wrap"}
  ret(v115)
block b12(v106:readbuf,v107:mutbuf,v108:mutbuf,v109:u64,v111:u64,v112:u64,v113:u64)
  v116:usize = int.cast(v112) {"mode":"wrap"}
  v117:u64 = buffer.load.u64.le(v108,v116)
  v118:u64 = const() {"value":282584257676671}
  v119:bool = compare.ne(v117,v118)
  branch v119 b14(v106,v107,v108,v109,v111,v112,v113,v119) b13(v106,v107,v108,v109,v111,v112,v113)
block b13(v120:readbuf,v121:mutbuf,v122:mutbuf,v123:u64,v125:u64,v126:u64,v127:u64)
  v138:u64 = const() {"value":24}
  v139:u64 = int.add.wrap(v126,v138)
  v140:usize = int.cast(v139) {"mode":"wrap"}
  v141:u64 = buffer.load.u64.le(v122,v140)
  v142:u64 = const() {"value":4194544}
  v143:bool = compare.ne(v141,v142)
  jump b14(v120,v121,v122,v123,v125,v126,v127,v143)
block b14(v129:readbuf,v130:mutbuf,v131:mutbuf,v132:u64,v134:u64,v135:u64,v136:u64,v137:bool)
  branch v137 b15(v129,v130,v131) b16(v129,v130,v131,v132,v134,v135,v136)
block b15(v144:readbuf,v145:mutbuf,v146:mutbuf)
  v160:u64 = const() {"value":4294967295}
  v161:u32 = int.cast(v160) {"mode":"wrap"}
  ret(v161)
block b16(v152:readbuf,v153:mutbuf,v154:mutbuf,v155:u64,v157:u64,v158:u64,v159:u64)
  v162:u64 = const() {"value":96}
  v163:u64 = int.add.wrap(v158,v162)
  v164:usize = int.cast(v163) {"mode":"wrap"}
  v165:u64 = buffer.load.u64.le(v154,v164)
  v166:u64 = const() {"value":8208}
  v167:bool = compare.lt(v165,v166)
  v168:bool = compare.gt(v165,v159)
  v169:bool = bool.or(v167,v168)
  v170:u64 = const() {"value":3}
  v171:u64 = bit.and(v165,v170)
  v172:u64 = const() {"value":0}
  v173:bool = compare.ne(v171,v172)
  v174:bool = bool.or(v169,v173)
  branch v174 b17(v152,v153,v154) b18(v152,v153,v154,v155,v157,v158,v159,v165)
block b17(v175:readbuf,v176:mutbuf,v177:mutbuf)
  v193:u64 = const() {"value":4294967295}
  v194:u32 = int.cast(v193) {"mode":"wrap"}
  ret(v194)
block b18(v184:readbuf,v185:mutbuf,v186:mutbuf,v187:u64,v189:u64,v190:u64,v191:u64,v192:u64)
  v195:u64 = const() {"value":104}
  v196:u64 = int.add.wrap(v190,v195)
  v197:usize = int.cast(v196) {"mode":"wrap"}
  v198:u64 = buffer.load.u64.le(v186,v197)
  v199:bool = compare.ne(v198,v192)
  branch v199 b20(v184,v185,v186,v187,v189,v190,v192,v199) b19(v184,v185,v186,v187,v189,v190,v191,v192)
block b19(v200:readbuf,v201:mutbuf,v202:mutbuf,v203:u64,v205:u64,v206:u64,v207:u64,v208:u64)
  v220:u64 = const() {"value":128}
  v221:u64 = int.add.wrap(v206,v220)
  v222:usize = int.cast(v221) {"mode":"wrap"}
  v223:u64 = buffer.load.u64.le(v202,v222)
  v224:bool = compare.ne(v223,v207)
  jump b20(v200,v201,v202,v203,v205,v206,v208,v224)
block b20(v210:readbuf,v211:mutbuf,v212:mutbuf,v213:u64,v215:u64,v216:u64,v218:u64,v219:bool)
  branch v219 b21(v210,v211,v212) b22(v210,v211,v212,v213,v215,v216,v218)
block b21(v225:readbuf,v226:mutbuf,v227:mutbuf)
  v243:u64 = const() {"value":4294967295}
  v244:u32 = int.cast(v243) {"mode":"wrap"}
  ret(v244)
block b22(v234:readbuf,v235:mutbuf,v236:mutbuf,v237:u64,v239:u64,v240:u64,v242:u64)
  v245:u64 = const() {"value":8192}
  v246:u64 = int.sub.wrap(v242,v245)
  v247:u64 = const() {"value":320}
  v248:u64 = int.add.wrap(v247,v246)
  v249:u64 = const() {"value":7}
  v250:u64 = int.add.wrap(v248,v249)
  v251:u64 = const() {"value":4294967288}
  v252:u64 = bit.and(v250,v251)
  v253:u64 = const() {"value":0}
  v254:u64 = int.add.wrap(v240,v245)
  jump b23(v234,v235,v236,v237,v239,v246,v252,v253,v253,v254)
block b23(v255:readbuf,v256:mutbuf,v257:mutbuf,v258:u64,v260:u64,v264:u64,v265:u64,v266:u64,v267:u64,v268:u64)
  v269:bool = compare.lt(v267,v264)
  branch v269 b24(v255,v256,v257,v258,v260,v264,v265,v266,v267,v268) b25(v255,v256,v257,v258,v260,v264,v265,v266)
block b24(v270:readbuf,v271:mutbuf,v272:mutbuf,v273:u64,v275:u64,v279:u64,v280:u64,v281:u64,v282:u64,v283:u64)
  v298:u64 = int.add.wrap(v283,v282)
  v299:usize = int.cast(v298) {"mode":"wrap"}
  v300:u64 = buffer.load.u64.le(v272,v299)
  v301:u64 = const() {"value":4292870175}
  v302:u64 = bit.and(v300,v301)
  v303:u64 = const() {"value":3556769793}
  v304:bool = compare.eq(v302,v303)
  branch v304 b26(v270,v271,v272) b27(v270,v271,v272,v273,v275,v279,v280,v281,v282,v283,v300)
block b25(v284:readbuf,v285:mutbuf,v286:mutbuf,v287:u64,v289:u64,v293:u64,v294:u64,v295:u64)
  v538:u64 = const() {"value":0}
  v539:bool = compare.eq(v295,v538)
  branch v539 b39(v284,v285,v286,v287,v289,v293,v294,v295,v539) b38(v284,v285,v286,v287,v289,v293,v294,v295)
block b26(v305:readbuf,v306:mutbuf,v307:mutbuf)
  v335:u64 = const() {"value":4294967295}
  v336:u32 = int.cast(v335) {"mode":"wrap"}
  ret(v336)
block b27(v320:readbuf,v321:mutbuf,v322:mutbuf,v323:u64,v325:u64,v329:u64,v330:u64,v331:u64,v332:u64,v333:u64,v334:u64)
  v337:u64 = const() {"value":10448355523509058557}
  v338:bool = compare.eq(v334,v337)
  branch v338 b28(v320,v321,v322,v323,v325,v329,v330,v331,v332,v333,v334) b34(v320,v321,v322,v323,v325,v329,v330,v331,v332,v333,v334)
block b28(v339:readbuf,v340:mutbuf,v341:mutbuf,v342:u64,v344:u64,v348:u64,v349:u64,v350:u64,v351:u64,v352:u64,v353:u64)
  v369:u64 = const() {"value":192}
  v370:bool = compare.ge(v350,v369)
  v371:u64 = const() {"value":12}
  v372:u64 = int.add.wrap(v351,v371)
  v373:bool = compare.gt(v372,v348)
  v374:bool = bool.or(v370,v373)
  branch v374 b30(v339,v340,v341) b31(v339,v340,v341,v342,v344,v348,v349,v350,v351,v352,v353)
block b30(v375:readbuf,v376:mutbuf,v377:mutbuf)
  v405:u64 = const() {"value":4294967295}
  v406:u32 = int.cast(v405) {"mode":"wrap"}
  ret(v406)
block b31(v390:readbuf,v391:mutbuf,v392:mutbuf,v393:u64,v395:u64,v399:u64,v400:u64,v401:u64,v402:u64,v403:u64,v404:u64)
  v407:u64 = int.add.wrap(v403,v402)
  v408:u64 = const() {"value":8}
  v409:u64 = int.add.wrap(v407,v408)
  v410:usize = int.cast(v409) {"mode":"wrap"}
  v411:u64 = buffer.load.u64.le(v392,v410)
  v412:u64 = const() {"value":4290774015}
  v413:u64 = bit.and(v411,v412)
  v414:u64 = const() {"value":3510633471}
  v415:bool = compare.ne(v413,v414)
  v416:u64 = const() {"value":4193280}
  v417:u64 = bit.and(v411,v416)
  v418:u64 = const() {"value":0}
  v419:bool = compare.eq(v417,v418)
  v420:bool = bool.or(v415,v419)
  branch v420 b32(v390,v391,v392) b33(v390,v391,v392,v393,v395,v399,v400,v401,v402,v403,v404)
block b32(v421:readbuf,v422:mutbuf,v423:mutbuf)
  v453:u64 = const() {"value":4294967295}
  v454:u32 = int.cast(v453) {"mode":"wrap"}
  ret(v454)
block b33(v437:readbuf,v438:mutbuf,v439:mutbuf,v440:u64,v442:u64,v446:u64,v447:u64,v448:u64,v449:u64,v450:u64,v451:u64)
  v455:u64 = const() {"value":16}
  v456:u64 = int.mul.wrap(v455,v448)
  v457:u64 = int.add.wrap(v447,v456)
  v458:u64 = const() {"value":8}
  v459:u64 = int.add.wrap(v457,v458)
  v460:usize = int.cast(v459) {"mode":"wrap"}
  _ = buffer.store.u64.le(v438,v460,v449)
  v461:u64 = const() {"value":1}
  v462:u64 = int.add.wrap(v448,v461)
  jump b34(v437,v438,v439,v440,v442,v446,v447,v462,v449,v450,v451)
block b34(v463:readbuf,v464:mutbuf,v465:mutbuf,v466:u64,v468:u64,v472:u64,v473:u64,v474:u64,v475:u64,v476:u64,v477:u64)
  v478:u64 = const() {"value":7}
  v479:u64 = bit.and(v475,v478)
  v480:u64 = const() {"value":0}
  v481:bool = compare.eq(v479,v480)
  branch v481 b35(v463,v464,v465,v466,v468,v472,v473,v474,v475,v476,v477) b37(v463,v464,v465,v466,v468,v472,v473,v474,v475,v476)
block b35(v482:readbuf,v483:mutbuf,v484:mutbuf,v485:u64,v487:u64,v491:u64,v492:u64,v493:u64,v494:u64,v495:u64,v496:u64)
  v512:u64 = const() {"value":8}
  v513:u64 = int.add.wrap(v494,v512)
  v514:bool = compare.gt(v513,v491)
  v515:u64 = const() {"value":4294967295}
  v516:u64 = bit.and(v496,v515)
  v517:u64 = select(v514,v516,v496)
  v518:u64 = const() {"value":320}
  v519:u64 = int.add.wrap(v518,v494)
  v520:usize = int.cast(v519) {"mode":"wrap"}
  _ = buffer.store.u64.le(v483,v520,v517)
  jump b37(v482,v483,v484,v485,v487,v491,v492,v493,v494,v495)
block b37(v521:readbuf,v522:mutbuf,v523:mutbuf,v524:u64,v526:u64,v530:u64,v531:u64,v532:u64,v533:u64,v534:u64)
  v536:u64 = const() {"value":4}
  v537:u64 = int.add.wrap(v533,v536)
  jump b23(v521,v522,v523,v524,v526,v530,v531,v532,v537,v534)
block b38(v540:readbuf,v541:mutbuf,v542:mutbuf,v543:u64,v545:u64,v549:u64,v550:u64,v551:u64)
  v570:u64 = const() {"value":8}
  v571:u64 = int.add.wrap(v550,v570)
  v572:usize = int.cast(v571) {"mode":"wrap"}
  v573:u64 = buffer.load.u64.le(v541,v572)
  v574:u64 = const() {"value":0}
  v575:bool = compare.ne(v573,v574)
  jump b39(v540,v541,v542,v543,v545,v549,v550,v551,v575)
block b39(v555:readbuf,v556:mutbuf,v557:mutbuf,v558:u64,v560:u64,v564:u64,v565:u64,v566:u64,v569:bool)
  branch v569 b40(v555,v556,v557) b41(v555,v556,v557,v558,v560,v564,v565,v566)
block b40(v576:readbuf,v577:mutbuf,v578:mutbuf)
  v604:u64 = const() {"value":4294967295}
  v605:u32 = int.cast(v604) {"mode":"wrap"}
  ret(v605)
block b41(v590:readbuf,v591:mutbuf,v592:mutbuf,v593:u64,v595:u64,v599:u64,v600:u64,v601:u64)
  v606:u64 = const() {"value":16}
  v607:u64 = int.mul.wrap(v606,v601)
  v608:u64 = int.add.wrap(v600,v607)
  v609:u64 = const() {"value":1}
  v610:u64 = int.add.wrap(v608,v609)
  v611:u64 = const() {"value":0}
  v612:u64 = const() {"value":8}
  jump b42(v590,v591,v592,v593,v595,v599,v600,v601,v612,v608,v610,v611)
block b42(v613:readbuf,v614:mutbuf,v615:mutbuf,v616:u64,v618:u64,v622:u64,v623:u64,v624:u64,v625:u64,v627:u64,v628:u64,v629:u64)
  v630:u64 = const() {"value":8}
  v631:u64 = int.add.wrap(v625,v630)
  v632:bool = compare.le(v631,v616)
  branch v632 b43(v613,v614,v615,v616,v618,v622,v623,v624,v625,v627,v628,v629) b44(v613,v614,v615,v618,v622,v623,v624,v627,v628,v629)
block b43(v633:readbuf,v634:mutbuf,v635:mutbuf,v636:u64,v638:u64,v642:u64,v643:u64,v644:u64,v645:u64,v647:u64,v648:u64,v649:u64)
  v667:usize = int.cast(v645) {"mode":"wrap"}
  v668:u64 = buffer.load.u64.le(v633,v667)
  v669:u64 = const() {"value":4294967295}
  v670:u64 = bit.and(v668,v669)
  v671:u64 = const() {"value":544105994}
  v672:bool = compare.eq(v670,v671)
  branch v672 b45(v633,v634,v635,v636,v638,v642,v643,v644,v645,v647,v648,v649) b60(v633,v634,v635,v636,v638,v642,v643,v644,v645,v647,v648,v649)
block b44(v650:readbuf,v651:mutbuf,v652:mutbuf,v655:u64,v659:u64,v660:u64,v661:u64,v664:u64,v665:u64,v666:u64)
  v1016:bool = compare.ne(v666,v661)
  branch v1016 b61(v650,v651,v652) b62(v650,v651,v652,v655,v659,v660,v661,v664,v665)
block b45(v673:readbuf,v674:mutbuf,v675:mutbuf,v676:u64,v678:u64,v682:u64,v683:u64,v684:u64,v685:u64,v687:u64,v688:u64,v689:u64)
  v707:bool = compare.ge(v689,v684)
  branch v707 b47(v673,v674,v675) b48(v673,v674,v675,v676,v678,v682,v683,v684,v685,v687,v688,v689)
block b47(v708:readbuf,v709:mutbuf,v710:mutbuf)
  v742:u64 = const() {"value":4294967295}
  v743:u32 = int.cast(v742) {"mode":"wrap"}
  ret(v743)
block b48(v725:readbuf,v726:mutbuf,v727:mutbuf,v728:u64,v730:u64,v734:u64,v735:u64,v736:u64,v737:u64,v739:u64,v740:u64,v741:u64)
  v744:u64 = const() {"value":16}
  v745:u64 = int.mul.wrap(v744,v741)
  v746:u64 = int.add.wrap(v735,v745)
  v747:u64 = int.sub.wrap(v740,v739)
  v748:u64 = const() {"value":14}
  v749:u64 = const() {"value":32}
  v750:u64 = int.shl.checked(v748,v749)
  v751:u64 = bit.or(v747,v750)
  v752:u64 = const() {"value":1}
  v753:u64 = const() {"value":40}
  v754:u64 = int.shl.checked(v752,v753)
  v755:u64 = bit.or(v751,v754)
  v756:usize = int.cast(v746) {"mode":"wrap"}
  _ = buffer.store.u64.le(v726,v756,v755)
  v757:u64 = const() {"value":95}
  v758:usize = int.cast(v740) {"mode":"wrap"}
  v759:u8 = int.cast(v757) {"mode":"wrap"}
  _ = buffer.store(v726,v758,v759)
  v760:u64 = int.add.wrap(v740,v752)
  v761:u64 = const() {"value":4}
  v762:u64 = int.add.wrap(v737,v761)
  jump b49(v725,v726,v727,v728,v730,v734,v735,v736,v762,v739,v760,v741,v762)
block b49(v763:readbuf,v764:mutbuf,v765:mutbuf,v766:u64,v768:u64,v772:u64,v773:u64,v774:u64,v775:u64,v777:u64,v778:u64,v779:u64,v780:u64)
  v781:bool = compare.lt(v775,v766)
  branch v781 b50(v763,v764,v765,v766,v768,v772,v773,v774,v775,v777,v778,v779,v780) b51(v763,v764,v765,v766,v768,v772,v773,v774,v775,v777,v778,v779,v780,v781)
block b50(v782:readbuf,v783:mutbuf,v784:mutbuf,v785:u64,v787:u64,v791:u64,v792:u64,v793:u64,v794:u64,v796:u64,v797:u64,v798:u64,v799:u64)
  v820:usize = int.cast(v794) {"mode":"wrap"}
  v821:u8 = buffer.load(v782,v820)
  v822:u64 = int.cast(v821) {"mode":"wrap"}
  v823:u64 = const() {"value":40}
  v824:bool = compare.ne(v822,v823)
  jump b51(v782,v783,v784,v785,v787,v791,v792,v793,v794,v796,v797,v798,v799,v824)
block b51(v801:readbuf,v802:mutbuf,v803:mutbuf,v804:u64,v806:u64,v810:u64,v811:u64,v812:u64,v813:u64,v815:u64,v816:u64,v817:u64,v818:u64,v819:bool)
  branch v819 b52(v801,v802,v803,v804,v806,v810,v811,v812,v813,v815,v816,v817,v818) b53(v801,v802,v803,v804,v806,v810,v811,v812,v813,v815,v816,v817,v818)
block b52(v825:readbuf,v826:mutbuf,v827:mutbuf,v828:u64,v830:u64,v834:u64,v835:u64,v836:u64,v837:u64,v839:u64,v840:u64,v841:u64,v842:u64)
  v861:u64 = int.sub.wrap(v837,v842)
  v862:u64 = const() {"value":64}
  v863:bool = compare.ge(v861,v862)
  branch v863 b55(v825,v826,v827,v828,v830,v834,v835,v836,v837,v839,v840,v841,v842,v863) b54(v825,v826,v827,v828,v830,v834,v835,v836,v837,v839,v840,v841,v842)
block b53(v843:readbuf,v844:mutbuf,v845:mutbuf,v846:u64,v848:u64,v852:u64,v853:u64,v854:u64,v855:u64,v857:u64,v858:u64,v859:u64,v860:u64)
  v953:bool = compare.eq(v860,v855)
  v954:bool = compare.eq(v855,v846)
  v955:bool = bool.or(v953,v954)
  branch v955 b58(v843,v844,v845) b59(v843,v844,v845,v846,v848,v852,v853,v854,v855,v857,v858,v859)
block b54(v864:readbuf,v865:mutbuf,v866:mutbuf,v867:u64,v869:u64,v873:u64,v874:u64,v875:u64,v876:u64,v878:u64,v879:u64,v880:u64,v881:u64)
  v902:usize = int.cast(v876) {"mode":"wrap"}
  v903:u8 = buffer.load(v864,v902)
  v904:u64 = int.cast(v903) {"mode":"wrap"}
  v905:u64 = const() {"value":32}
  v906:bool = compare.le(v904,v905)
  jump b55(v864,v865,v866,v867,v869,v873,v874,v875,v876,v878,v879,v880,v881,v906)
block b55(v883:readbuf,v884:mutbuf,v885:mutbuf,v886:u64,v888:u64,v892:u64,v893:u64,v894:u64,v895:u64,v897:u64,v898:u64,v899:u64,v900:u64,v901:bool)
  branch v901 b56(v883,v884,v885) b57(v883,v884,v885,v886,v888,v892,v893,v894,v895,v897,v898,v899,v900)
block b56(v907:readbuf,v908:mutbuf,v909:mutbuf)
  v943:u64 = const() {"value":4294967295}
  v944:u32 = int.cast(v943) {"mode":"wrap"}
  ret(v944)
block b57(v925:readbuf,v926:mutbuf,v927:mutbuf,v928:u64,v930:u64,v934:u64,v935:u64,v936:u64,v937:u64,v939:u64,v940:u64,v941:u64,v942:u64)
  v945:usize = int.cast(v937) {"mode":"wrap"}
  v946:u8 = buffer.load(v925,v945)
  v947:u64 = int.cast(v946) {"mode":"wrap"}
  v948:usize = int.cast(v940) {"mode":"wrap"}
  v949:u8 = int.cast(v947) {"mode":"wrap"}
  _ = buffer.store(v926,v948,v949)
  v950:u64 = const() {"value":1}
  v951:u64 = int.add.wrap(v940,v950)
  v952:u64 = int.add.wrap(v937,v950)
  jump b49(v925,v926,v927,v928,v930,v934,v935,v936,v952,v939,v951,v941,v942)
block b58(v956:readbuf,v957:mutbuf,v958:mutbuf)
  v992:u64 = const() {"value":4294967295}
  v993:u32 = int.cast(v992) {"mode":"wrap"}
  ret(v993)
block b59(v974:readbuf,v975:mutbuf,v976:mutbuf,v977:u64,v979:u64,v983:u64,v984:u64,v985:u64,v986:u64,v988:u64,v989:u64,v990:u64)
  v994:u64 = const() {"value":1}
  v995:u64 = int.add.wrap(v989,v994)
  v996:u64 = int.add.wrap(v990,v994)
  jump b60(v974,v975,v976,v977,v979,v983,v984,v985,v986,v988,v995,v996)
block b60(v997:readbuf,v998:mutbuf,v999:mutbuf,v1000:u64,v1002:u64,v1006:u64,v1007:u64,v1008:u64,v1009:u64,v1011:u64,v1012:u64,v1013:u64)
  v1014:u64 = const() {"value":1}
  v1015:u64 = int.add.wrap(v1009,v1014)
  jump b42(v997,v998,v999,v1000,v1002,v1006,v1007,v1008,v1015,v1011,v1012,v1013)
block b61(v1017:readbuf,v1018:mutbuf,v1019:mutbuf)
  v1051:u64 = const() {"value":4294967295}
  v1052:u32 = int.cast(v1051) {"mode":"wrap"}
  ret(v1052)
block b62(v1034:readbuf,v1035:mutbuf,v1036:mutbuf,v1039:u64,v1043:u64,v1044:u64,v1045:u64,v1048:u64,v1049:u64)
  v1053:u64 = const() {"value":7}
  v1054:u64 = int.add.wrap(v1049,v1053)
  v1055:u64 = const() {"value":4294967288}
  v1056:u64 = bit.and(v1054,v1055)
  v1057:u64 = const() {"value":0}
  v1058:u64 = const() {"value":72057649854544591}
  v1059:usize = int.cast(v1057) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1035,v1059,v1058)
  v1060:u64 = const() {"value":8}
  v1061:u64 = const() {"value":1}
  v1062:u64 = const() {"value":32}
  v1063:u64 = int.shl.checked(v1061,v1062)
  v1064:usize = int.cast(v1060) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1035,v1064,v1063)
  v1065:u64 = const() {"value":16}
  v1066:u64 = const() {"value":4}
  v1067:u64 = const() {"value":280}
  v1068:u64 = int.shl.checked(v1067,v1062)
  v1069:u64 = bit.or(v1066,v1068)
  v1070:usize = int.cast(v1065) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1035,v1070,v1069)
  v1071:u64 = const() {"value":25}
  v1072:u64 = const() {"value":152}
  v1073:u64 = int.shl.checked(v1072,v1062)
  v1074:u64 = bit.or(v1071,v1073)
  v1075:usize = int.cast(v1062) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1035,v1075,v1074)
  v1076:u64 = const() {"value":64}
  v1077:usize = int.cast(v1076) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1035,v1077,v1043)
  v1078:u64 = const() {"value":72}
  v1079:u64 = const() {"value":320}
  v1080:usize = int.cast(v1078) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1035,v1080,v1079)
  v1081:u64 = const() {"value":80}
  v1082:usize = int.cast(v1081) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1035,v1082,v1043)
  v1083:u64 = const() {"value":88}
  v1084:u64 = int.shl.checked(v1053,v1062)
  v1085:u64 = bit.or(v1053,v1084)
  v1086:usize = int.cast(v1083) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1035,v1086,v1085)
  v1087:u64 = const() {"value":96}
  v1088:usize = int.cast(v1087) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1035,v1088,v1061)
  v1089:u64 = const() {"value":104}
  v1090:u64 = const() {"value":128060447022943}
  v1091:usize = int.cast(v1089) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1035,v1091,v1090)
  v1092:u64 = const() {"value":120}
  v1093:u64 = const() {"value":92738097012575}
  v1094:usize = int.cast(v1092) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1035,v1094,v1093)
  v1095:u64 = const() {"value":144}
  v1096:usize = int.cast(v1095) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1035,v1096,v1043)
  v1097:u64 = int.shl.checked(v1066,v1062)
  v1098:u64 = bit.or(v1079,v1097)
  v1099:usize = int.cast(v1072) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1035,v1099,v1098)
  v1100:u64 = const() {"value":160}
  v1101:usize = int.cast(v1100) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1035,v1101,v1044)
  v1102:u64 = const() {"value":168}
  v1103:u64 = const() {"value":2147484672}
  v1104:usize = int.cast(v1102) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1035,v1104,v1103)
  v1105:u64 = const() {"value":184}
  v1106:u64 = const() {"value":50}
  v1107:u64 = const() {"value":24}
  v1108:u64 = int.shl.checked(v1107,v1062)
  v1109:u64 = bit.or(v1106,v1108)
  v1110:usize = int.cast(v1105) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1035,v1110,v1109)
  v1111:u64 = const() {"value":192}
  v1112:usize = int.cast(v1111) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1035,v1112,v1039)
  v1113:u64 = const() {"value":208}
  v1114:u64 = const() {"value":2}
  v1115:u64 = int.shl.checked(v1107,v1062)
  v1116:u64 = bit.or(v1114,v1115)
  v1117:usize = int.cast(v1113) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1035,v1117,v1116)
  v1118:u64 = const() {"value":216}
  v1119:u64 = int.shl.checked(v1045,v1062)
  v1120:u64 = bit.or(v1044,v1119)
  v1121:usize = int.cast(v1118) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1035,v1121,v1120)
  v1122:u64 = const() {"value":224}
  v1123:u64 = int.sub.wrap(v1056,v1048)
  v1124:u64 = int.shl.checked(v1123,v1062)
  v1125:u64 = bit.or(v1048,v1124)
  v1126:usize = int.cast(v1122) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1035,v1126,v1125)
  v1127:u64 = const() {"value":232}
  v1128:u64 = const() {"value":11}
  v1129:u64 = int.shl.checked(v1081,v1062)
  v1130:u64 = bit.or(v1128,v1129)
  v1131:usize = int.cast(v1127) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1035,v1131,v1130)
  v1132:u64 = const() {"value":240}
  v1133:u64 = int.shl.checked(v1045,v1062)
  v1134:usize = int.cast(v1132) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1035,v1134,v1133)
  v1135:u64 = const() {"value":248}
  v1136:usize = int.cast(v1135) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1035,v1136,v1045)
  v1137:u64 = const() {"value":256}
  v1138:usize = int.cast(v1137) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1035,v1138,v1045)
  v1139:u32 = int.cast(v1056) {"mode":"wrap"}
  ret(v1139)
end
fn f1(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45056}
  ret(v6)
end
fn f2(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45057}
  ret(v6)
end
fn f3(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45058}
  ret(v6)
end
fn f4(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45059}
  ret(v6)
end
fn f5(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45060}
  ret(v6)
end
