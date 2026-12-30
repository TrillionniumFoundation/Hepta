hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":2}
  v6:bool = compare.lt(v4,v5)
  branch v6 b2(v0,v1,v2,v4,v6) b1(v0,v1,v2,v4)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf,v10:u64)
  v17:u64 = const() {"value":262144}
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
  v57:u64 = const() {"value":0}
  v58:u64 = call(v51,v57) {"function":"f1"}
  v59:bool = compare.eq(v58,v54)
  branch v59 b10(v51,v52,v53,v54,v58,v59) b9(v51,v52,v53,v54,v58)
block b9(v60:readbuf,v61:mutbuf,v62:mutbuf,v63:u64,v64:u64)
  v72:usize = int.cast(v64) {"mode":"wrap"}
  v73:u8 = buffer.load(v60,v72)
  v74:u64 = int.cast(v73) {"mode":"wrap"}
  v75:u64 = const() {"value":123}
  v76:bool = compare.ne(v74,v75)
  jump b10(v60,v61,v62,v63,v64,v76)
block b10(v66:readbuf,v67:mutbuf,v68:mutbuf,v69:u64,v70:u64,v71:bool)
  branch v71 b11(v66,v67,v68) b12(v66,v67,v68,v69,v70)
block b11(v77:readbuf,v78:mutbuf,v79:mutbuf)
  v87:u64 = const() {"value":0}
  v88:u32 = int.cast(v87) {"mode":"wrap"}
  ret(v88)
block b12(v82:readbuf,v83:mutbuf,v84:mutbuf,v85:u64,v86:u64)
  v89:u64 = const() {"value":0}
  jump b13(v82,v83,v84,v85,v86,v89,v89,v89)
block b13(v90:readbuf,v91:mutbuf,v92:mutbuf,v93:u64,v94:u64,v95:u64,v96:u64,v97:u64)
  v98:bool = compare.lt(v94,v93)
  branch v98 b14(v90,v91,v92,v93,v94,v95,v96,v97) b15(v90,v91,v92,v93,v95,v96,v97)
block b14(v99:readbuf,v100:mutbuf,v101:mutbuf,v102:u64,v103:u64,v104:u64,v105:u64,v106:u64)
  v115:usize = int.cast(v103) {"mode":"wrap"}
  v116:u8 = buffer.load(v99,v115)
  v117:u64 = int.cast(v116) {"mode":"wrap"}
  v118:u64 = const() {"value":34}
  v119:bool = compare.eq(v117,v118)
  branch v119 b16(v99,v100,v101,v102,v103,v104,v105,v106) b17(v99,v100,v101,v102,v103,v104,v105,v106,v117)
block b15(v107:readbuf,v108:mutbuf,v109:mutbuf,v110:u64,v112:u64,v113:u64,v114:u64)
  v766:u64 = const() {"value":0}
  v767:bool = compare.ne(v112,v766)
  branch v767 b59(v107,v108,v109) b60(v107,v108,v109,v110,v113,v114)
block b16(v120:readbuf,v121:mutbuf,v122:mutbuf,v123:u64,v124:u64,v125:u64,v126:u64,v127:u64)
  v138:u64 = const() {"value":1}
  v139:u64 = int.add.wrap(v124,v138)
  v140:u64 = call(v120,v139) {"function":"f2"}
  v141:bool = compare.eq(v140,v123)
  branch v141 b18(v120,v121,v122) b19(v120,v121,v122,v123,v125,v126,v127,v139,v140)
block b17(v129:readbuf,v130:mutbuf,v131:mutbuf,v132:u64,v133:u64,v134:u64,v135:u64,v136:u64,v137:u64)
  v665:u64 = const() {"value":123}
  v666:bool = compare.eq(v137,v665)
  v667:u64 = const() {"value":91}
  v668:bool = compare.eq(v137,v667)
  v669:bool = bool.or(v666,v668)
  branch v669 b50(v129,v130,v131,v132,v133,v134,v135,v136) b51(v129,v130,v131,v132,v133,v134,v135,v136,v137)
block b18(v142:readbuf,v143:mutbuf,v144:mutbuf)
  v164:u64 = const() {"value":0}
  v165:u32 = int.cast(v164) {"mode":"wrap"}
  ret(v165)
block b19(v153:readbuf,v154:mutbuf,v155:mutbuf,v156:u64,v158:u64,v159:u64,v160:u64,v162:u64,v163:u64)
  v166:u64 = const() {"value":1}
  v167:u64 = int.add.wrap(v163,v166)
  v168:u64 = call(v153,v167) {"function":"f1"}
  v169:bool = compare.lt(v168,v156)
  branch v169 b20(v153,v154,v155,v156,v168,v158,v159,v160,v162,v163) b21(v153,v154,v155,v156,v168,v158,v159,v160,v162,v163,v169)
block b20(v170:readbuf,v171:mutbuf,v172:mutbuf,v173:u64,v174:u64,v175:u64,v176:u64,v177:u64,v179:u64,v180:u64)
  v194:usize = int.cast(v174) {"mode":"wrap"}
  v195:u8 = buffer.load(v170,v194)
  v196:u64 = int.cast(v195) {"mode":"wrap"}
  v197:u64 = const() {"value":58}
  v198:bool = compare.eq(v196,v197)
  jump b21(v170,v171,v172,v173,v174,v175,v176,v177,v179,v180,v198)
block b21(v182:readbuf,v183:mutbuf,v184:mutbuf,v185:u64,v186:u64,v187:u64,v188:u64,v189:u64,v191:u64,v192:u64,v193:bool)
  branch v193 b22(v182,v183,v184,v185,v186,v187,v188,v189,v191,v192) b13(v182,v183,v184,v185,v186,v187,v188,v189)
block b22(v199:readbuf,v200:mutbuf,v201:mutbuf,v202:u64,v203:u64,v204:u64,v205:u64,v206:u64,v208:u64,v209:u64)
  v221:u64 = const() {"value":1}
  v222:bool = compare.eq(v204,v221)
  branch v222 b24(v199,v200,v201,v202,v203,v204,v205,v206,v208,v209) b25(v199,v200,v201,v202,v203,v204,v205,v206,v208,v209,v222)
block b24(v223:readbuf,v224:mutbuf,v225:mutbuf,v226:u64,v227:u64,v228:u64,v229:u64,v230:u64,v232:u64,v233:u64)
  v247:u64 = call(v223,v232,v233) {"function":"f3"}
  v248:u64 = const() {"value":0}
  v249:bool = compare.ne(v247,v248)
  jump b25(v223,v224,v225,v226,v227,v228,v229,v230,v232,v233,v249)
block b25(v235:readbuf,v236:mutbuf,v237:mutbuf,v238:u64,v239:u64,v240:u64,v241:u64,v242:u64,v244:u64,v245:u64,v246:bool)
  v250:u64 = const() {"value":1}
  v251:u64 = const() {"value":0}
  v252:u64 = select(v246,v250,v251)
  v253:u64 = call(v235,v244,v245) {"function":"f4"}
  v254:bool = compare.ne(v252,v251)
  v255:bool = compare.ne(v253,v251)
  v256:bool = bool.or(v254,v255)
  branch v256 b26(v235,v236,v237,v238,v239,v240,v241,v242,v252) b13(v235,v236,v237,v238,v239,v240,v241,v242)
block b26(v257:readbuf,v258:mutbuf,v259:mutbuf,v260:u64,v261:u64,v262:u64,v263:u64,v264:u64,v268:u64)
  v283:u64 = const() {"value":1}
  v284:u64 = int.add.wrap(v261,v283)
  v285:u64 = call(v257,v284) {"function":"f1"}
  v286:bool = compare.eq(v285,v260)
  branch v286 b29(v257,v258,v259,v260,v262,v263,v264,v268,v285,v286) b28(v257,v258,v259,v260,v262,v263,v264,v268,v285)
block b28(v287:readbuf,v288:mutbuf,v289:mutbuf,v290:u64,v292:u64,v293:u64,v294:u64,v298:u64,v300:u64)
  v317:usize = int.cast(v300) {"mode":"wrap"}
  v318:u8 = buffer.load(v287,v317)
  v319:u64 = int.cast(v318) {"mode":"wrap"}
  v320:u64 = const() {"value":34}
  v321:bool = compare.ne(v319,v320)
  jump b29(v287,v288,v289,v290,v292,v293,v294,v298,v300,v321)
block b29(v302:readbuf,v303:mutbuf,v304:mutbuf,v305:u64,v307:u64,v308:u64,v309:u64,v313:u64,v315:u64,v316:bool)
  branch v316 b30(v302,v303,v304) b31(v302,v303,v304,v305,v307,v308,v309,v313,v315)
block b30(v322:readbuf,v323:mutbuf,v324:mutbuf)
  v350:u64 = const() {"value":0}
  v351:u32 = int.cast(v350) {"mode":"wrap"}
  ret(v351)
block b31(v336:readbuf,v337:mutbuf,v338:mutbuf,v339:u64,v341:u64,v342:u64,v343:u64,v347:u64,v349:u64)
  v352:u64 = const() {"value":1}
  v353:u64 = int.add.wrap(v349,v352)
  v354:u64 = call(v336,v353) {"function":"f2"}
  v355:bool = compare.eq(v354,v339)
  branch v355 b32(v336,v337,v338) b33(v336,v337,v338,v339,v341,v342,v343,v354,v347,v349)
block b32(v356:readbuf,v357:mutbuf,v358:mutbuf)
  v384:u64 = const() {"value":0}
  v385:u32 = int.cast(v384) {"mode":"wrap"}
  ret(v385)
block b33(v370:readbuf,v371:mutbuf,v372:mutbuf,v373:u64,v375:u64,v376:u64,v377:u64,v380:u64,v381:u64,v383:u64)
  v386:u64 = const() {"value":0}
  v387:bool = compare.ne(v381,v386)
  branch v387 b34(v370,v371,v372,v373,v375,v376,v377,v380,v383) b35(v370,v371,v372,v373,v375,v376,v377,v380,v383)
block b34(v388:readbuf,v389:mutbuf,v390:mutbuf,v391:u64,v393:u64,v394:u64,v395:u64,v398:u64,v401:u64)
  v416:u64 = const() {"value":0}
  v417:bool = compare.ne(v394,v416)
  v418:u64 = const() {"value":1}
  v419:u64 = int.add.wrap(v401,v418)
  v420:bool = compare.le(v398,v419)
  v421:bool = bool.or(v417,v420)
  branch v421 b36(v388,v389,v390) b37(v388,v389,v390,v391,v393,v395,v398,v401)
block b35(v402:readbuf,v403:mutbuf,v404:mutbuf,v405:u64,v407:u64,v408:u64,v409:u64,v412:u64,v415:u64)
  v619:u64 = const() {"value":1}
  v620:u64 = int.add.wrap(v415,v619)
  v621:u64 = call(v402,v620,v412) {"function":"f5"}
  v622:u64 = const() {"value":0}
  v623:bool = compare.ne(v621,v622)
  v624:u64 = select(v623,v619,v409)
  jump b47(v402,v403,v404,v405,v407,v408,v624,v412)
block b36(v422:readbuf,v423:mutbuf,v424:mutbuf)
  v450:u64 = const() {"value":0}
  v451:u32 = int.cast(v450) {"mode":"wrap"}
  ret(v451)
block b37(v436:readbuf,v437:mutbuf,v438:mutbuf,v439:u64,v441:u64,v443:u64,v446:u64,v449:u64)
  v452:u64 = const() {"value":1}
  v453:u64 = int.sub.wrap(v446,v452)
  v454:usize = int.cast(v453) {"mode":"wrap"}
  v455:u8 = buffer.load(v436,v454)
  v456:u64 = int.cast(v455) {"mode":"wrap"}
  v457:u64 = const() {"value":49}
  v458:bool = compare.lt(v456,v457)
  v459:u64 = const() {"value":57}
  v460:bool = compare.gt(v456,v459)
  v461:bool = bool.or(v458,v460)
  branch v461 b38(v436,v437,v438) b39(v436,v437,v438,v439,v441,v443,v446,v449,v456)
block b38(v462:readbuf,v463:mutbuf,v464:mutbuf)
  v492:u64 = const() {"value":0}
  v493:u32 = int.cast(v492) {"mode":"wrap"}
  ret(v493)
block b39(v477:readbuf,v478:mutbuf,v479:mutbuf,v480:u64,v482:u64,v484:u64,v487:u64,v490:u64,v491:u64)
  v494:u64 = const() {"value":1}
  v495:u64 = int.add.wrap(v490,v494)
  v496:u64 = int.sub.wrap(v487,v494)
  v497:u64 = call(v477,v495,v496) {"function":"f6"}
  v498:u64 = const() {"value":0}
  v499:bool = compare.ne(v497,v498)
  branch v499 b40(v477,v478,v479,v480,v482,v484,v487) b41(v477,v478,v479,v480,v482,v484,v487,v490,v491)
block b40(v500:readbuf,v501:mutbuf,v502:mutbuf,v503:u64,v505:u64,v507:u64,v510:u64)
  v530:u64 = const() {"value":1}
  jump b47(v500,v501,v502,v503,v505,v530,v507,v510)
block b41(v515:readbuf,v516:mutbuf,v517:mutbuf,v518:u64,v520:u64,v522:u64,v525:u64,v528:u64,v529:u64)
  v531:u64 = const() {"value":1}
  v532:u64 = int.add.wrap(v528,v531)
  v533:u64 = int.sub.wrap(v525,v531)
  v534:u64 = call(v515,v532,v533) {"function":"f7"}
  v535:u64 = const() {"value":0}
  v536:bool = compare.ne(v534,v535)
  branch v536 b42(v515,v516,v517,v518,v520,v522,v525,v529) b43(v515,v516,v517,v518,v520,v522,v525,v536)
block b42(v537:readbuf,v538:mutbuf,v539:mutbuf,v540:u64,v542:u64,v544:u64,v547:u64,v551:u64)
  v569:u64 = const() {"value":51}
  v570:bool = compare.le(v551,v569)
  jump b43(v537,v538,v539,v540,v542,v544,v547,v570)
block b43(v553:readbuf,v554:mutbuf,v555:mutbuf,v556:u64,v558:u64,v560:u64,v563:u64,v568:bool)
  branch v568 b44(v553,v554,v555,v556,v558,v560,v563) b45(v553,v554,v555)
block b44(v571:readbuf,v572:mutbuf,v573:mutbuf,v574:u64,v576:u64,v578:u64,v581:u64)
  v601:u64 = const() {"value":2}
  jump b47(v571,v572,v573,v574,v576,v601,v578,v581)
block b45(v586:readbuf,v587:mutbuf,v588:mutbuf)
  v602:u64 = const() {"value":0}
  v603:u32 = int.cast(v602) {"mode":"wrap"}
  ret(v603)
block b47(v625:readbuf,v626:mutbuf,v627:mutbuf,v628:u64,v630:u64,v631:u64,v632:u64,v635:u64)
  v639:u64 = const() {"value":1}
  v640:u64 = int.add.wrap(v635,v639)
  jump b13(v625,v626,v627,v628,v640,v630,v631,v632)
block b50(v670:readbuf,v671:mutbuf,v672:mutbuf,v673:u64,v674:u64,v675:u64,v676:u64,v677:u64)
  v688:u64 = const() {"value":1}
  v689:u64 = int.add.wrap(v675,v688)
  jump b57(v670,v671,v672,v673,v674,v689,v676,v677)
block b51(v679:readbuf,v680:mutbuf,v681:mutbuf,v682:u64,v683:u64,v684:u64,v685:u64,v686:u64,v687:u64)
  v690:u64 = const() {"value":125}
  v691:bool = compare.eq(v687,v690)
  v692:u64 = const() {"value":93}
  v693:bool = compare.eq(v687,v692)
  v694:bool = bool.or(v691,v693)
  branch v694 b52(v679,v680,v681,v682,v683,v684,v685,v686) b57(v679,v680,v681,v682,v683,v684,v685,v686)
block b52(v695:readbuf,v696:mutbuf,v697:mutbuf,v698:u64,v699:u64,v700:u64,v701:u64,v702:u64)
  v713:u64 = const() {"value":0}
  v714:bool = compare.eq(v700,v713)
  branch v714 b54(v695,v696,v697) b55(v695,v696,v697,v698,v699,v700,v701,v702)
block b54(v715:readbuf,v716:mutbuf,v717:mutbuf)
  v733:u64 = const() {"value":0}
  v734:u32 = int.cast(v733) {"mode":"wrap"}
  ret(v734)
block b55(v724:readbuf,v725:mutbuf,v726:mutbuf,v727:u64,v728:u64,v729:u64,v730:u64,v731:u64)
  v735:u64 = const() {"value":1}
  v736:u64 = int.sub.wrap(v729,v735)
  jump b57(v724,v725,v726,v727,v728,v736,v730,v731)
block b57(v746:readbuf,v747:mutbuf,v748:mutbuf,v749:u64,v750:u64,v751:u64,v752:u64,v753:u64)
  v755:u64 = const() {"value":1}
  v756:u64 = int.add.wrap(v750,v755)
  jump b13(v746,v747,v748,v749,v756,v751,v752,v753)
block b59(v768:readbuf,v769:mutbuf,v770:mutbuf)
  v784:u64 = const() {"value":0}
  v785:u32 = int.cast(v784) {"mode":"wrap"}
  ret(v785)
block b60(v776:readbuf,v777:mutbuf,v778:mutbuf,v779:u64,v782:u64,v783:u64)
  v786:u64 = const() {"value":2}
  v787:bool = compare.eq(v782,v786)
  branch v787 b61(v776,v777,v778,v779,v783) b62(v776,v777,v778,v782)
block b61(v788:readbuf,v789:mutbuf,v790:mutbuf,v791:u64,v795:u64)
  v804:u64 = const() {"value":131072}
  v805:bool = compare.gt(v791,v804)
  branch v805 b63(v788,v789,v790) b64(v788,v789,v790,v795)
block b62(v796:readbuf,v797:mutbuf,v798:mutbuf,v802:u64)
  v831:u64 = const() {"value":1}
  v832:bool = compare.eq(v802,v831)
  v833:u32 = int.cast(v831) {"mode":"wrap"}
  v834:u64 = const() {"value":0}
  v835:u32 = int.cast(v834) {"mode":"wrap"}
  v836:u32 = select(v832,v833,v835)
  ret(v836)
block b63(v806:readbuf,v807:mutbuf,v808:mutbuf)
  v822:u64 = const() {"value":0}
  v823:u32 = int.cast(v822) {"mode":"wrap"}
  ret(v823)
block b64(v814:readbuf,v815:mutbuf,v816:mutbuf,v821:u64)
  v824:u64 = const() {"value":1}
  v825:bool = compare.eq(v821,v824)
  v826:u64 = const() {"value":3}
  v827:u32 = int.cast(v826) {"mode":"wrap"}
  v828:u64 = const() {"value":2}
  v829:u32 = int.cast(v828) {"mode":"wrap"}
  v830:u32 = select(v825,v827,v829)
  ret(v830)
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
fn f3(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f4(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f6(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f7(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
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
