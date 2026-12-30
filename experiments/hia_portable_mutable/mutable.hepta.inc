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
  branch v127 b16(v113,v114,v115,v116,v122,v127) b15(v113,v114,v115,v116,v122,v124)
block b15(v128:readbuf,v129:mutbuf,v130:mutbuf,v131:u64,v133:u64,v134:u64)
  v144:u64 = const() {"value":18446744073709551615}
  v145:bool = compare.ne(v134,v144)
  jump b16(v128,v129,v130,v131,v133,v145)
block b16(v136:readbuf,v137:mutbuf,v138:mutbuf,v139:u64,v141:u64,v143:bool)
  branch v143 b17(v136,v137,v138) b18(v136,v137,v138,v139,v141)
block b17(v146:readbuf,v147:mutbuf,v148:mutbuf)
  v160:u64 = const() {"value":4294967295}
  v161:u32 = int.cast(v160) {"mode":"wrap"}
  ret(v161)
block b18(v153:readbuf,v154:mutbuf,v155:mutbuf,v156:u64,v158:u64)
  v162:u64 = call(v155,v158) {"function":"f16"}
  v163:u64 = const() {"value":16}
  v164:u64 = call(v155,v162,v163) {"function":"f17"}
  v165:u64 = call(v155,v164) {"function":"f15"}
  v166:u64 = const() {"value":63}
  v167:bool = compare.gt(v165,v166)
  branch v167 b19(v153,v154,v155) b20(v153,v154,v155,v156,v162,v164)
block b19(v168:readbuf,v169:mutbuf,v170:mutbuf)
  v186:u64 = const() {"value":4294967295}
  v187:u32 = int.cast(v186) {"mode":"wrap"}
  ret(v187)
block b20(v177:readbuf,v178:mutbuf,v179:mutbuf,v180:u64,v184:u64,v185:u64)
  v188:u64 = const() {"value":64}
  v189:u64 = const() {"value":56}
  v190:u64 = int.mul.wrap(v185,v189)
  v191:u64 = int.add.wrap(v188,v190)
  v192:u64 = const() {"value":24}
  v193:u64 = int.add.wrap(v191,v192)
  v194:u64 = call(v179,v193) {"function":"f40"}
  v195:usize = int.cast(v194) {"mode":"wrap"}
  v196:u8 = buffer.load(v179,v195)
  v197:u64 = int.cast(v196) {"mode":"wrap"}
  v198:u64 = const() {"value":95}
  v199:bool = compare.eq(v197,v198)
  branch v199 b22(v177,v178,v179,v180,v184,v185,v199) b21(v177,v178,v179,v180,v184,v185)
block b21(v200:readbuf,v201:mutbuf,v202:mutbuf,v203:u64,v207:u64,v208:u64)
  v222:u64 = const() {"value":4}
  v223:u64 = const() {"value":1852399981}
  v224:u64 = const() {"value":0}
  v225:u64 = call(v202,v208,v222,v223,v224,v224) {"function":"f20"}
  v226:bool = compare.ne(v225,v224)
  jump b22(v200,v201,v202,v203,v207,v208,v226)
block b22(v211:readbuf,v212:mutbuf,v213:mutbuf,v214:u64,v218:u64,v219:u64,v221:bool)
  branch v221 b24(v211,v212,v213,v214,v218,v219,v221) b23(v211,v212,v213,v214,v218,v219)
block b23(v227:readbuf,v228:mutbuf,v229:mutbuf,v230:u64,v234:u64,v235:u64)
  v249:u64 = const() {"value":5}
  v250:u64 = const() {"value":500135195763}
  v251:u64 = const() {"value":0}
  v252:u64 = call(v229,v235,v249,v250,v251,v251) {"function":"f20"}
  v253:bool = compare.ne(v252,v251)
  jump b24(v227,v228,v229,v230,v234,v235,v253)
block b24(v238:readbuf,v239:mutbuf,v240:mutbuf,v241:u64,v245:u64,v246:u64,v248:bool)
  branch v248 b25(v238,v239,v240) b26(v238,v239,v240,v241,v245,v246)
block b25(v254:readbuf,v255:mutbuf,v256:mutbuf)
  v274:u64 = const() {"value":4294967295}
  v275:u32 = int.cast(v274) {"mode":"wrap"}
  ret(v275)
block b26(v264:readbuf,v265:mutbuf,v266:mutbuf,v267:u64,v271:u64,v272:u64)
  v276:u64 = const() {"value":5}
  v277:u64 = const() {"value":500136108641}
  v278:u64 = const() {"value":0}
  v279:u64 = call(v266,v272,v276,v277,v278,v278) {"function":"f20"}
  v280:bool = compare.ne(v279,v278)
  branch v280 b28(v264,v265,v266,v267,v271,v272,v280) b27(v264,v265,v266,v267,v271,v272)
block b27(v281:readbuf,v282:mutbuf,v283:mutbuf,v284:u64,v288:u64,v289:u64)
  v303:u64 = const() {"value":6}
  v304:u64 = const() {"value":109330211561827}
  v305:u64 = const() {"value":0}
  v306:u64 = call(v283,v289,v303,v304,v305,v305) {"function":"f20"}
  v307:bool = compare.ne(v306,v305)
  jump b28(v281,v282,v283,v284,v288,v289,v307)
block b28(v292:readbuf,v293:mutbuf,v294:mutbuf,v295:u64,v299:u64,v300:u64,v302:bool)
  branch v302 b30(v292,v293,v294,v295,v299,v300,v302) b29(v292,v293,v294,v295,v299,v300)
block b29(v308:readbuf,v309:mutbuf,v310:mutbuf,v311:u64,v315:u64,v316:u64)
  v330:u64 = const() {"value":6}
  v331:u64 = const() {"value":109330211561837}
  v332:u64 = const() {"value":0}
  v333:u64 = call(v310,v316,v330,v331,v332,v332) {"function":"f20"}
  v334:bool = compare.ne(v333,v332)
  jump b30(v308,v309,v310,v311,v315,v316,v334)
block b30(v319:readbuf,v320:mutbuf,v321:mutbuf,v322:u64,v326:u64,v327:u64,v329:bool)
  branch v329 b31(v319,v320,v321) b32(v319,v320,v321,v322,v326,v327)
block b31(v335:readbuf,v336:mutbuf,v337:mutbuf)
  v355:u64 = const() {"value":4294967295}
  v356:u32 = int.cast(v355) {"mode":"wrap"}
  ret(v356)
block b32(v345:readbuf,v346:mutbuf,v347:mutbuf,v348:u64,v352:u64,v353:u64)
  v357:u64 = const() {"value":4}
  v358:u64 = const() {"value":1701147238}
  v359:u64 = const() {"value":0}
  v360:u64 = call(v347,v353,v357,v358,v359,v359) {"function":"f20"}
  v361:bool = compare.ne(v360,v359)
  branch v361 b34(v345,v346,v347,v348,v352,v353,v361) b33(v345,v346,v347,v348,v352,v353)
block b33(v362:readbuf,v363:mutbuf,v364:mutbuf,v365:u64,v369:u64,v370:u64)
  v384:u64 = const() {"value":6}
  v385:u64 = const() {"value":127979077068141}
  v386:u64 = const() {"value":0}
  v387:u64 = call(v364,v370,v384,v385,v386,v386) {"function":"f20"}
  v388:bool = compare.ne(v387,v386)
  jump b34(v362,v363,v364,v365,v369,v370,v388)
block b34(v373:readbuf,v374:mutbuf,v375:mutbuf,v376:u64,v380:u64,v381:u64,v383:bool)
  branch v383 b35(v373,v374,v375) b36(v373,v374,v375,v376,v380,v381)
block b35(v389:readbuf,v390:mutbuf,v391:mutbuf)
  v409:u64 = const() {"value":4294967295}
  v410:u32 = int.cast(v409) {"mode":"wrap"}
  ret(v410)
block b36(v399:readbuf,v400:mutbuf,v401:mutbuf,v402:u64,v406:u64,v407:u64)
  v411:u64 = const() {"value":6}
  v412:u64 = const() {"value":133523611411821}
  v413:u64 = const() {"value":0}
  v414:u64 = call(v401,v407,v411,v412,v413,v413) {"function":"f20"}
  v415:bool = compare.ne(v414,v413)
  branch v415 b38(v399,v400,v401,v402,v406,v407,v415) b37(v399,v400,v401,v402,v406,v407)
block b37(v416:readbuf,v417:mutbuf,v418:mutbuf,v419:u64,v423:u64,v424:u64)
  v438:u64 = const() {"value":7}
  v439:u64 = const() {"value":28559193597109613}
  v440:u64 = const() {"value":0}
  v441:u64 = call(v418,v424,v438,v439,v440,v440) {"function":"f20"}
  v442:bool = compare.ne(v441,v440)
  jump b38(v416,v417,v418,v419,v423,v424,v442)
block b38(v427:readbuf,v428:mutbuf,v429:mutbuf,v430:u64,v434:u64,v435:u64,v437:bool)
  branch v437 b39(v427,v428,v429) b40(v427,v428,v429,v430,v434,v435)
block b39(v443:readbuf,v444:mutbuf,v445:mutbuf)
  v463:u64 = const() {"value":4294967295}
  v464:u32 = int.cast(v463) {"mode":"wrap"}
  ret(v464)
block b40(v453:readbuf,v454:mutbuf,v455:mutbuf,v456:u64,v460:u64,v461:u64)
  v465:u64 = const() {"value":128}
  v466:u64 = call(v455,v460,v465) {"function":"f17"}
  v467:u64 = call(v455,v466) {"function":"f15"}
  v468:u64 = const() {"value":3}
  v469:bool = compare.ne(v467,v468)
  branch v469 b42(v453,v454,v455,v456,v460,v461,v466,v469) b41(v453,v454,v455,v456,v460,v461,v466)
block b41(v470:readbuf,v471:mutbuf,v472:mutbuf,v473:u64,v477:u64,v478:u64,v480:u64)
  v494:u64 = const() {"value":1024}
  v495:u64 = call(v472,v477,v494) {"function":"f17"}
  v496:u64 = const() {"value":18446744073709551615}
  v497:bool = compare.ne(v495,v496)
  jump b42(v470,v471,v472,v473,v477,v478,v480,v497)
block b42(v482:readbuf,v483:mutbuf,v484:mutbuf,v485:u64,v489:u64,v490:u64,v492:u64,v493:bool)
  branch v493 b43(v482,v483,v484) b44(v482,v483,v484,v485,v489,v490,v492)
block b43(v498:readbuf,v499:mutbuf,v500:mutbuf)
  v520:u64 = const() {"value":4294967295}
  v521:u32 = int.cast(v520) {"mode":"wrap"}
  ret(v521)
block b44(v509:readbuf,v510:mutbuf,v511:mutbuf,v512:u64,v516:u64,v517:u64,v519:u64)
  v522:u64 = call(v511,v519) {"function":"f16"}
  v523:u64 = call(v511,v522) {"function":"f23"}
  v524:u64 = const() {"value":1}
  v525:u64 = call(v511,v519,v524) {"function":"f56"}
  v526:u64 = call(v511,v525) {"function":"f23"}
  v527:u64 = bit.or(v523,v526)
  v528:u64 = const() {"value":2}
  v529:u64 = call(v511,v519,v528) {"function":"f56"}
  v530:u64 = call(v511,v529) {"function":"f23"}
  v531:u64 = bit.or(v527,v530)
  v532:u64 = const() {"value":14}
  v533:bool = compare.ne(v531,v532)
  branch v533 b45(v509,v510,v511) b46(v509,v510,v511,v512,v516,v517)
block b45(v534:readbuf,v535:mutbuf,v536:mutbuf)
  v556:u64 = const() {"value":4294967295}
  v557:u32 = int.cast(v556) {"mode":"wrap"}
  ret(v557)
block b46(v545:readbuf,v546:mutbuf,v547:mutbuf,v548:u64,v552:u64,v553:u64)
  v558:u64 = const() {"value":32}
  v559:u64 = call(v547,v552,v558) {"function":"f17"}
  v560:u64 = const() {"value":64}
  v561:u64 = call(v547,v552,v560) {"function":"f17"}
  v562:u64 = call(v547,v559) {"function":"f15"}
  v563:u64 = const() {"value":2}
  v564:bool = compare.lt(v562,v563)
  branch v564 b48(v545,v546,v547,v548,v552,v553,v559,v561,v564) b47(v545,v546,v547,v548,v552,v553,v559,v561)
block b47(v565:readbuf,v566:mutbuf,v567:mutbuf,v568:u64,v572:u64,v573:u64,v576:u64,v577:u64)
  v593:u64 = call(v567,v576) {"function":"f15"}
  v594:u64 = const() {"value":4}
  v595:bool = compare.gt(v593,v594)
  jump b48(v565,v566,v567,v568,v572,v573,v576,v577,v595)
block b48(v579:readbuf,v580:mutbuf,v581:mutbuf,v582:u64,v586:u64,v587:u64,v590:u64,v591:u64,v592:bool)
  branch v592 b50(v579,v580,v581,v582,v586,v587,v590,v591,v592) b49(v579,v580,v581,v582,v586,v587,v590,v591)
block b49(v596:readbuf,v597:mutbuf,v598:mutbuf,v599:u64,v603:u64,v604:u64,v607:u64,v608:u64)
  v624:u64 = call(v598,v608) {"function":"f15"}
  v625:u64 = const() {"value":1}
  v626:bool = compare.ne(v624,v625)
  jump b50(v596,v597,v598,v599,v603,v604,v607,v608,v626)
block b50(v610:readbuf,v611:mutbuf,v612:mutbuf,v613:u64,v617:u64,v618:u64,v621:u64,v622:u64,v623:bool)
  branch v623 b52(v610,v611,v612,v613,v617,v618,v621,v623) b51(v610,v611,v612,v613,v617,v618,v621,v622)
block b51(v627:readbuf,v628:mutbuf,v629:mutbuf,v630:u64,v634:u64,v635:u64,v638:u64,v639:u64)
  v655:u64 = call(v629,v639) {"function":"f16"}
  v656:u64 = call(v629,v655) {"function":"f22"}
  v657:u64 = const() {"value":7}
  v658:bool = compare.ne(v656,v657)
  jump b52(v627,v628,v629,v630,v634,v635,v638,v658)
block b52(v641:readbuf,v642:mutbuf,v643:mutbuf,v644:u64,v648:u64,v649:u64,v652:u64,v654:bool)
  branch v654 b53(v641,v642,v643) b54(v641,v642,v643,v644,v648,v649,v652)
block b53(v659:readbuf,v660:mutbuf,v661:mutbuf)
  v685:u64 = const() {"value":4294967295}
  v686:u32 = int.cast(v685) {"mode":"wrap"}
  ret(v686)
block b54(v672:readbuf,v673:mutbuf,v674:mutbuf,v675:u64,v679:u64,v680:u64,v683:u64)
  v687:u64 = call(v674,v683) {"function":"f16"}
  v688:u64 = call(v674,v687) {"function":"f46"}
  v689:u64 = const() {"value":15}
  v690:bool = compare.ne(v688,v689)
  branch v690 b55(v672,v673,v674) b56(v672,v673,v674,v675,v679,v680,v683)
block b55(v691:readbuf,v692:mutbuf,v693:mutbuf)
  v717:u64 = const() {"value":4294967295}
  v718:u32 = int.cast(v717) {"mode":"wrap"}
  ret(v718)
block b56(v704:readbuf,v705:mutbuf,v706:mutbuf,v707:u64,v711:u64,v712:u64,v715:u64)
  v719:u64 = const() {"value":1}
  v720:u64 = call(v706,v715,v719) {"function":"f56"}
  v721:u64 = call(v706,v720) {"function":"f46"}
  v722:u64 = const() {"value":16}
  v723:bool = compare.ne(v721,v722)
  branch v723 b57(v704,v705,v706) b58(v704,v705,v706,v707,v711,v712,v715)
block b57(v724:readbuf,v725:mutbuf,v726:mutbuf)
  v750:u64 = const() {"value":4294967295}
  v751:u32 = int.cast(v750) {"mode":"wrap"}
  ret(v751)
block b58(v737:readbuf,v738:mutbuf,v739:mutbuf,v740:u64,v744:u64,v745:u64,v748:u64)
  v752:u64 = const() {"value":1}
  v753:u64 = call(v739,v748,v752) {"function":"f56"}
  v754:u64 = call(v739,v753) {"function":"f26"}
  jump b59(v737,v738,v739,v740,v744,v745,v754)
block b59(v755:readbuf,v756:mutbuf,v757:mutbuf,v758:u64,v762:u64,v763:u64,v768:u64)
  v769:u64 = const() {"value":18446744073709551615}
  v770:bool = compare.ne(v768,v769)
  branch v770 b60(v755,v756,v757,v758,v762,v763,v768) b61(v755,v756,v757,v758,v762,v763)
block b60(v771:readbuf,v772:mutbuf,v773:mutbuf,v774:u64,v778:u64,v779:u64,v784:u64)
  v799:u64 = call(v773,v784) {"function":"f46"}
  v800:u64 = const() {"value":7}
  v801:bool = compare.ne(v799,v800)
  branch v801 b62(v771,v772,v773) b63(v771,v772,v773,v774,v778,v779,v784)
block b61(v785:readbuf,v786:mutbuf,v787:mutbuf,v788:u64,v792:u64,v793:u64)
  v833:u64 = const() {"value":512}
  v834:u64 = call(v787,v792,v833) {"function":"f17"}
  v835:u64 = call(v787,v834) {"function":"f15"}
  v836:u64 = const() {"value":16}
  v837:bool = compare.gt(v835,v836)
  branch v837 b65(v785,v786,v787,v788,v792,v793,v834,v837) b64(v785,v786,v787,v788,v792,v793,v834)
block b62(v802:readbuf,v803:mutbuf,v804:mutbuf)
  v830:u64 = const() {"value":4294967295}
  v831:u32 = int.cast(v830) {"mode":"wrap"}
  ret(v831)
block b63(v816:readbuf,v817:mutbuf,v818:mutbuf,v819:u64,v823:u64,v824:u64,v829:u64)
  v832:u64 = call(v818,v829) {"function":"f26"}
  jump b59(v816,v817,v818,v819,v823,v824,v832)
block b64(v838:readbuf,v839:mutbuf,v840:mutbuf,v841:u64,v845:u64,v846:u64,v852:u64)
  v870:u64 = call(v840,v839,v852) {"function":"f77"}
  v871:u64 = const() {"value":0}
  v872:bool = compare.eq(v870,v871)
  jump b65(v838,v839,v840,v841,v845,v846,v852,v872)
block b65(v854:readbuf,v855:mutbuf,v856:mutbuf,v857:u64,v861:u64,v862:u64,v868:u64,v869:bool)
  branch v869 b66(v854,v855,v856) b67(v854,v855,v856,v857,v861,v862,v868)
block b66(v873:readbuf,v874:mutbuf,v875:mutbuf)
  v903:u64 = const() {"value":4294967295}
  v904:u32 = int.cast(v903) {"mode":"wrap"}
  ret(v904)
block b67(v888:readbuf,v889:mutbuf,v890:mutbuf,v891:u64,v895:u64,v896:u64,v902:u64)
  v905:u64 = const() {"value":983040}
  v906:u64 = const() {"value":65536}
  v907:u64 = const() {"value":0}
  v908:usize = int.cast(v905) {"mode":"wrap"}
  v909:usize = int.cast(v906) {"mode":"wrap"}
  v910:u8 = int.cast(v907) {"mode":"wrap"}
  _ = buffer.fill_range(v889,v908,v909,v910)
  v911:u64 = const() {"value":985088}
  v912:u64 = call(v889,v905,v911) {"function":"f41"}
  v913:u64 = const() {"value":983072}
  v914:u64 = call(v889,v913,v907) {"function":"f41"}
  v915:u64 = const() {"value":983080}
  v916:u64 = call(v889,v915,v907) {"function":"f41"}
  v917:u64 = const() {"value":983048}
  v918:u64 = const() {"value":749625271110744184}
  v919:bool = compare.eq(v891,v918)
  v920:u64 = const() {"value":1}
  v921:u64 = select(v919,v920,v907)
  v922:u64 = call(v889,v917,v921) {"function":"f41"}
  v923:u64 = const() {"value":256}
  v924:u64 = call(v890,v895,v923) {"function":"f17"}
  v925:u64 = const() {"value":2}
  v926:u64 = call(v890,v889,v924,v925,v907,v907) {"function":"f13"}
  v927:u64 = const() {"value":32}
  v928:u64 = call(v889,v927) {"function":"f40"}
  v929:u64 = int.mul.wrap(v926,v927)
  v930:u64 = int.add.wrap(v928,v929)
  v931:u64 = call(v889,v930) {"function":"f40"}
  v932:u64 = call(v890,v889,v931) {"function":"f83"}
  v933:bool = compare.ne(v926,v907)
  branch v933 b68(v888,v889,v890,v891,v896,v902,v926) b70(v888,v889,v890,v891,v896,v902)
block b68(v934:readbuf,v935:mutbuf,v936:mutbuf,v937:u64,v942:u64,v948:u64,v949:u64)
  v966:u64 = call(v935,v949) {"function":"f89"}
  jump b70(v934,v935,v936,v937,v942,v948)
block b70(v967:readbuf,v968:mutbuf,v969:mutbuf,v970:u64,v975:u64,v981:u64)
  v983:u64 = call(v969,v981) {"function":"f16"}
  v984:u64 = const() {"value":0}
  jump b71(v967,v968,v969,v970,v975,v981,v983,v984)
block b71(v985:readbuf,v986:mutbuf,v987:mutbuf,v988:u64,v993:u64,v999:u64,v1001:u64,v1002:u64)
  v1003:u64 = const() {"value":18446744073709551615}
  v1004:bool = compare.ne(v1001,v1003)
  branch v1004 b72(v985,v986,v987,v988,v993,v999,v1001,v1002) b73(v985,v986,v987,v988,v993,v999)
block b72(v1005:readbuf,v1006:mutbuf,v1007:mutbuf,v1008:u64,v1013:u64,v1019:u64,v1021:u64,v1022:u64)
  v1041:u64 = const() {"value":983168}
  v1042:u64 = const() {"value":8}
  v1043:u64 = int.mul.wrap(v1022,v1042)
  v1044:u64 = int.add.wrap(v1041,v1043)
  v1045:u64 = const() {"value":983040}
  v1046:u64 = call(v1006,v1045) {"function":"f40"}
  v1047:u64 = call(v1006,v1044,v1046) {"function":"f41"}
  v1048:u64 = const() {"value":4096}
  v1049:u64 = call(v1007,v1021,v1048) {"function":"f17"}
  v1050:u64 = call(v1007,v1049) {"function":"f16"}
  jump b74(v1005,v1006,v1007,v1008,v1013,v1019,v1021,v1022,v1050)
block b73(v1023:readbuf,v1024:mutbuf,v1025:mutbuf,v1026:u64,v1031:u64,v1037:u64)
  v1202:u64 = const() {"value":983040}
  v1203:u64 = call(v1024,v1202) {"function":"f40"}
  v1204:u64 = const() {"value":983072}
  v1205:u64 = call(v1024,v1204) {"function":"f40"}
  v1206:u64 = const() {"value":0}
  v1207:bool = compare.eq(v1205,v1206)
  branch v1207 b82(v1023,v1024,v1025,v1026,v1031,v1037,v1203,v1207) b81(v1023,v1024,v1025,v1026,v1031,v1037,v1203)
block b74(v1051:readbuf,v1052:mutbuf,v1053:mutbuf,v1054:u64,v1059:u64,v1065:u64,v1067:u64,v1068:u64,v1069:u64)
  v1070:u64 = const() {"value":18446744073709551615}
  v1071:bool = compare.ne(v1069,v1070)
  branch v1071 b75(v1051,v1052,v1053,v1054,v1059,v1065,v1067,v1068,v1069) b76(v1051,v1052,v1053,v1054,v1059,v1065,v1067,v1068)
block b75(v1072:readbuf,v1073:mutbuf,v1074:mutbuf,v1075:u64,v1080:u64,v1086:u64,v1088:u64,v1089:u64,v1090:u64)
  v1110:u64 = call(v1072,v1074,v1073,v1090) {"function":"f88"}
  v1111:u64 = const() {"value":0}
  v1112:bool = compare.eq(v1110,v1111)
  branch v1112 b77(v1072,v1073,v1074) b78(v1072,v1073,v1074,v1075,v1080,v1086,v1088,v1089,v1090)
block b76(v1091:readbuf,v1092:mutbuf,v1093:mutbuf,v1094:u64,v1099:u64,v1105:u64,v1107:u64,v1108:u64)
  v1154:u64 = const() {"value":8192}
  v1155:u64 = call(v1093,v1107,v1154) {"function":"f17"}
  v1156:u64 = call(v1093,v1092,v1155) {"function":"f92"}
  v1157:u64 = const() {"value":0}
  v1158:bool = compare.eq(v1156,v1157)
  branch v1158 b79(v1091,v1092,v1093) b80(v1091,v1092,v1093,v1094,v1099,v1105,v1107,v1108)
block b77(v1113:readbuf,v1114:mutbuf,v1115:mutbuf)
  v1151:u64 = const() {"value":4294967295}
  v1152:u32 = int.cast(v1151) {"mode":"wrap"}
  ret(v1152)
block b78(v1132:readbuf,v1133:mutbuf,v1134:mutbuf,v1135:u64,v1140:u64,v1146:u64,v1148:u64,v1149:u64,v1150:u64)
  v1153:u64 = call(v1134,v1150) {"function":"f26"}
  jump b74(v1132,v1133,v1134,v1135,v1140,v1146,v1148,v1149,v1153)
block b79(v1159:readbuf,v1160:mutbuf,v1161:mutbuf)
  v1197:u64 = const() {"value":4294967295}
  v1198:u32 = int.cast(v1197) {"mode":"wrap"}
  ret(v1198)
block b80(v1178:readbuf,v1179:mutbuf,v1180:mutbuf,v1181:u64,v1186:u64,v1192:u64,v1194:u64,v1195:u64)
  v1199:u64 = const() {"value":1}
  v1200:u64 = int.add.wrap(v1195,v1199)
  v1201:u64 = call(v1180,v1194) {"function":"f26"}
  jump b71(v1178,v1179,v1180,v1181,v1186,v1192,v1201,v1200)
block b81(v1208:readbuf,v1209:mutbuf,v1210:mutbuf,v1211:u64,v1216:u64,v1222:u64,v1226:u64)
  v1248:u64 = const() {"value":983080}
  v1249:u64 = call(v1209,v1248) {"function":"f40"}
  v1250:u64 = const() {"value":0}
  v1251:bool = compare.eq(v1249,v1250)
  jump b82(v1208,v1209,v1210,v1211,v1216,v1222,v1226,v1251)
block b82(v1228:readbuf,v1229:mutbuf,v1230:mutbuf,v1231:u64,v1236:u64,v1242:u64,v1246:u64,v1247:bool)
  branch v1247 b84(v1228,v1229,v1230,v1231,v1236,v1242,v1246,v1247) b83(v1228,v1229,v1230,v1231,v1236,v1242,v1246)
block b83(v1252:readbuf,v1253:mutbuf,v1254:mutbuf,v1255:u64,v1260:u64,v1266:u64,v1270:u64)
  v1292:u64 = const() {"value":983064}
  v1293:u64 = call(v1253,v1292) {"function":"f40"}
  v1294:u64 = const() {"value":0}
  v1295:bool = compare.ne(v1293,v1294)
  jump b84(v1252,v1253,v1254,v1255,v1260,v1266,v1270,v1295)
block b84(v1272:readbuf,v1273:mutbuf,v1274:mutbuf,v1275:u64,v1280:u64,v1286:u64,v1290:u64,v1291:bool)
  branch v1291 b86(v1272,v1273,v1274,v1275,v1280,v1286,v1290,v1291) b85(v1272,v1273,v1274,v1275,v1280,v1286,v1290)
block b85(v1296:readbuf,v1297:mutbuf,v1298:mutbuf,v1299:u64,v1304:u64,v1310:u64,v1314:u64)
  v1336:u64 = const() {"value":985088}
  v1337:bool = compare.le(v1314,v1336)
  jump b86(v1296,v1297,v1298,v1299,v1304,v1310,v1314,v1337)
block b86(v1316:readbuf,v1317:mutbuf,v1318:mutbuf,v1319:u64,v1324:u64,v1330:u64,v1334:u64,v1335:bool)
  branch v1335 b88(v1316,v1317,v1318,v1319,v1324,v1330,v1334,v1335) b87(v1316,v1317,v1318,v1319,v1324,v1330,v1334)
block b87(v1338:readbuf,v1339:mutbuf,v1340:mutbuf,v1341:u64,v1346:u64,v1352:u64,v1356:u64)
  v1378:u64 = const() {"value":985088}
  v1379:u64 = const() {"value":8192}
  v1380:u64 = int.add.wrap(v1378,v1379)
  v1381:bool = compare.gt(v1356,v1380)
  jump b88(v1338,v1339,v1340,v1341,v1346,v1352,v1356,v1381)
block b88(v1358:readbuf,v1359:mutbuf,v1360:mutbuf,v1361:u64,v1366:u64,v1372:u64,v1376:u64,v1377:bool)
  branch v1377 b89(v1358,v1359,v1360) b90(v1358,v1359,v1360,v1361,v1366,v1372,v1376)
block b89(v1382:readbuf,v1383:mutbuf,v1384:mutbuf)
  v1420:u64 = const() {"value":4294967295}
  v1421:u32 = int.cast(v1420) {"mode":"wrap"}
  ret(v1421)
block b90(v1401:readbuf,v1402:mutbuf,v1403:mutbuf,v1404:u64,v1409:u64,v1415:u64,v1419:u64)
  v1422:u64 = const() {"value":749625271110744184}
  v1423:bool = compare.ne(v1404,v1422)
  v1424:u64 = const() {"value":985088}
  v1425:u64 = const() {"value":4096}
  v1426:u64 = int.add.wrap(v1424,v1425)
  v1427:bool = compare.gt(v1419,v1426)
  v1428:bool = bool.and(v1423,v1427)
  branch v1428 b91(v1401,v1402,v1403) b92(v1401,v1402,v1403,v1404,v1409,v1415,v1419)
block b91(v1429:readbuf,v1430:mutbuf,v1431:mutbuf)
  v1467:u64 = const() {"value":4294967295}
  v1468:u32 = int.cast(v1467) {"mode":"wrap"}
  ret(v1468)
block b92(v1448:readbuf,v1449:mutbuf,v1450:mutbuf,v1451:u64,v1456:u64,v1462:u64,v1466:u64)
  v1469:u64 = call(v1450,v1462) {"function":"f15"}
  v1470:u64 = call(v1449,v1469) {"function":"f90"}
  v1471:u64 = const() {"value":0}
  v1472:bool = compare.eq(v1470,v1471)
  branch v1472 b93(v1448,v1449,v1450) b94(v1448,v1449,v1450,v1451,v1456,v1466)
block b93(v1473:readbuf,v1474:mutbuf,v1475:mutbuf)
  v1511:u64 = const() {"value":4294967295}
  v1512:u32 = int.cast(v1511) {"mode":"wrap"}
  ret(v1512)
block b94(v1492:readbuf,v1493:mutbuf,v1494:mutbuf,v1495:u64,v1500:u64,v1510:u64)
  v1513:u64 = const() {"value":0}
  v1514:u64 = const() {"value":16384}
  v1515:usize = int.cast(v1513) {"mode":"wrap"}
  v1516:usize = int.cast(v1514) {"mode":"wrap"}
  v1517:u8 = int.cast(v1513) {"mode":"wrap"}
  _ = buffer.fill_range(v1493,v1515,v1516,v1517)
  v1518:u64 = const() {"value":734985536051306861}
  v1519:bool = compare.eq(v1495,v1518)
  v1520:u64 = const() {"value":734137549554151273}
  v1521:bool = compare.eq(v1495,v1520)
  v1522:bool = bool.or(v1519,v1521)
  v1523:u64 = const() {"value":320}
  v1524:u64 = const() {"value":64}
  v1525:u64 = select(v1522,v1523,v1524)
  jump b95(v1492,v1493,v1494,v1495,v1500,v1510,v1522,v1525,v1513)
block b95(v1526:readbuf,v1527:mutbuf,v1528:mutbuf,v1529:u64,v1534:u64,v1544:u64,v1545:bool,v1546:u64,v1547:u64)
  v1548:u64 = const() {"value":985088}
  v1549:u64 = int.sub.wrap(v1544,v1548)
  v1550:bool = compare.lt(v1547,v1549)
  branch v1550 b96(v1526,v1527,v1528,v1529,v1534,v1544,v1545,v1546,v1547) b97(v1526,v1527,v1528,v1529,v1534,v1545,v1546,v1547)
block b96(v1551:readbuf,v1552:mutbuf,v1553:mutbuf,v1554:u64,v1559:u64,v1569:u64,v1570:bool,v1571:u64,v1572:u64)
  v1595:u64 = int.add.wrap(v1571,v1572)
  v1596:u64 = const() {"value":985088}
  v1597:u64 = int.add.wrap(v1596,v1572)
  v1598:usize = int.cast(v1597) {"mode":"wrap"}
  v1599:u8 = buffer.load(v1552,v1598)
  v1600:u64 = int.cast(v1599) {"mode":"wrap"}
  v1601:usize = int.cast(v1595) {"mode":"wrap"}
  v1602:u8 = int.cast(v1600) {"mode":"wrap"}
  _ = buffer.store(v1552,v1601,v1602)
  v1603:u64 = const() {"value":1}
  v1604:u64 = int.add.wrap(v1572,v1603)
  jump b95(v1551,v1552,v1553,v1554,v1559,v1569,v1570,v1571,v1604)
block b97(v1573:readbuf,v1574:mutbuf,v1575:mutbuf,v1576:u64,v1581:u64,v1592:bool,v1593:u64,v1594:u64)
  branch v1592 b98(v1573,v1574,v1575,v1576,v1581,v1593,v1594) b99(v1573,v1574,v1575,v1576,v1581,v1593,v1594)
block b98(v1605:readbuf,v1606:mutbuf,v1607:mutbuf,v1608:u64,v1613:u64,v1625:u64,v1626:u64)
  v1649:u64 = int.add.wrap(v1625,v1626)
  v1650:u64 = const() {"value":734985536051306861}
  v1651:bool = compare.eq(v1608,v1650)
  v1652:u64 = const() {"value":1}
  v1653:u64 = const() {"value":2}
  v1654:u64 = select(v1651,v1652,v1653)
  v1655:u64 = const() {"value":13}
  v1656:u64 = const() {"value":16}
  v1657:u64 = select(v1651,v1655,v1656)
  v1658:u32 = call(v1606,v1607,v1613,v1649,v1654,v1657) {"function":"f118"}
  ret(v1658)
block b99(v1627:readbuf,v1628:mutbuf,v1629:mutbuf,v1630:u64,v1635:u64,v1647:u64,v1648:u64)
  v1659:u64 = int.add.wrap(v1647,v1648)
  v1660:u64 = const() {"value":749625271110744184}
  v1661:bool = compare.eq(v1630,v1660)
  v1662:u64 = const() {"value":62}
  v1663:u64 = const() {"value":183}
  v1664:u64 = select(v1661,v1662,v1663)
  v1665:u32 = call(v1628,v1629,v1635,v1659,v1664) {"function":"f116"}
  ret(v1665)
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
  v18:u64 = const() {"value":983048}
  v19:u64 = call(v10,v18) {"function":"f40"}
  v20:u64 = const() {"value":0}
  v21:bool = compare.ne(v19,v20)
  branch v21 b3(v10,v11,v12,v13) b4(v10,v11,v12,v13)
block b3(v22:mutbuf,v23:u64,v24:u64,v25:u64)
  v30:u64 = const() {"value":4}
  v31:u64 = const() {"value":1}
  v32:bool = compare.eq(v23,v31)
  v33:u64 = const() {"value":612665672}
  v34:u64 = const() {"value":612666184}
  v35:u64 = select(v32,v33,v34)
  v36:u64 = const() {"value":19}
  v37:u64 = int.shl.checked(v24,v36)
  v38:u64 = bit.or(v35,v37)
  v39:u64 = call(v22,v30,v38) {"function":"f81"}
  v40:u64 = const() {"value":8}
  v41:u64 = int.mul.wrap(v25,v40)
  v42:u64 = call(v22,v30,v41) {"function":"f81"}
  jump b5(v22)
block b4(v26:mutbuf,v27:u64,v28:u64,v29:u64)
  v43:u64 = const() {"value":4}
  v44:u64 = const() {"value":1}
  v45:bool = compare.eq(v27,v44)
  v46:u64 = const() {"value":4177527776}
  v47:u64 = const() {"value":4181722080}
  v48:u64 = select(v45,v46,v47)
  v49:u64 = bit.or(v48,v28)
  v50:u64 = const() {"value":10}
  v51:u64 = int.shl.checked(v29,v50)
  v52:u64 = bit.or(v49,v51)
  v53:u64 = call(v26,v43,v52) {"function":"f81"}
  jump b5(v26)
block b5(v54:mutbuf)
  v58:u64 = const() {"value":0}
  ret(v58)
end
fn f83(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = call(v1) {"function":"f93"}
  v4:u64 = const() {"value":983048}
  v5:u64 = call(v1,v4) {"function":"f40"}
  v6:u64 = const() {"value":32}
  v7:u64 = call(v0,v2,v6) {"function":"f17"}
  v8:u64 = const() {"value":1}
  v9:u64 = call(v0,v7,v8) {"function":"f56"}
  v10:u64 = call(v0,v9) {"function":"f26"}
  v11:u64 = const() {"value":0}
  jump b1(v0,v1,v5,v10,v11)
block b1(v12:mutbuf,v13:mutbuf,v15:u64,v16:u64,v17:u64)
  v18:u64 = const() {"value":18446744073709551615}
  v19:bool = compare.ne(v16,v18)
  branch v19 b2(v12,v13,v15,v16,v17) b3(v12,v13)
block b2(v20:mutbuf,v21:mutbuf,v23:u64,v24:u64,v25:u64)
  v32:u64 = const() {"value":0}
  v33:bool = compare.ne(v23,v32)
  branch v33 b4(v20,v21,v23,v24,v25) b5(v20,v21,v23,v24,v25)
block b3(v26:mutbuf,v27:mutbuf)
  v75:u64 = const() {"value":0}
  ret(v75)
block b4(v34:mutbuf,v35:mutbuf,v37:u64,v38:u64,v39:u64)
  v46:u64 = const() {"value":3}
  v47:u64 = const() {"value":0}
  v48:bool = compare.eq(v39,v47)
  v49:u64 = const() {"value":12618052}
  v50:u64 = const() {"value":13142340}
  v51:u64 = select(v48,v49,v50)
  v52:u64 = call(v35,v46,v51) {"function":"f81"}
  jump b6(v34,v35,v37,v38,v39)
block b5(v40:mutbuf,v41:mutbuf,v43:u64,v44:u64,v45:u64)
  v53:u64 = const() {"value":4}
  v54:u64 = const() {"value":704644073}
  v55:u64 = int.add.wrap(v45,v53)
  v56:u64 = const() {"value":16}
  v57:u64 = int.shl.checked(v55,v56)
  v58:u64 = bit.or(v54,v57)
  v59:u64 = call(v41,v53,v58) {"function":"f81"}
  jump b6(v40,v41,v43,v44,v45)
block b6(v60:mutbuf,v61:mutbuf,v63:u64,v64:u64,v65:u64)
  v66:u64 = const() {"value":1}
  v67:u64 = const() {"value":0}
  v68:bool = compare.ne(v63,v67)
  v69:u64 = const() {"value":9}
  v70:u64 = select(v68,v67,v69)
  v71:u64 = call(v61,v64) {"function":"f79"}
  v72:u64 = call(v61,v66,v70,v71) {"function":"f82"}
  v73:u64 = int.add.wrap(v65,v66)
  v74:u64 = call(v60,v64) {"function":"f26"}
  jump b1(v60,v61,v63,v74,v73)
end
fn f84(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":983048}
  v6:u64 = call(v1,v5) {"function":"f40"}
  v7:u64 = const() {"value":0}
  v8:bool = compare.ne(v6,v7)
  v9:u64 = const() {"value":9}
  v10:u64 = select(v8,v7,v9)
  v11:u64 = int.add.wrap(v10,v4)
  v12:u64 = call(v0,v1,v2,v3) {"function":"f58"}
  v13:u64 = call(v1,v12) {"function":"f79"}
  v14:u64 = call(v1,v7,v11,v13) {"function":"f82"}
  ret(v7)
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
  v2:u64 = const() {"value":983048}
  v3:u64 = call(v0,v2) {"function":"f40"}
  v4:u64 = const() {"value":0}
  v5:bool = compare.ne(v3,v4)
  branch v5 b1(v0,v1) b2(v0,v1)
block b1(v6:mutbuf,v7:u64)
  v10:u64 = const() {"value":23}
  v11:bool = compare.eq(v7,v10)
  branch v11 b3(v6) b4(v6,v7)
block b2(v8:mutbuf,v9:u64)
  v38:u64 = const() {"value":23}
  v39:bool = compare.eq(v9,v38)
  branch v39 b9(v8,v9) b10(v8,v9)
block b3(v12:mutbuf)
  v16:u64 = const() {"value":7}
  v17:u64 = const() {"value":3112727950655816}
  v18:u64 = call(v12,v16,v17) {"function":"f81"}
  jump b18(v12)
block b4(v14:mutbuf,v15:u64)
  v19:u64 = const() {"value":24}
  v20:bool = compare.eq(v15,v19)
  branch v20 b5(v14) b6(v14)
block b5(v21:mutbuf)
  v25:u64 = const() {"value":7}
  v26:u64 = const() {"value":3112727950666056}
  v27:u64 = call(v21,v25,v26) {"function":"f81"}
  jump b18(v21)
block b6(v23:mutbuf)
  v28:u64 = const() {"value":8}
  v29:u64 = const() {"value":796858348807488328}
  v30:u64 = call(v23,v28,v29) {"function":"f81"}
  v31:u64 = const() {"value":3}
  v32:u64 = const() {"value":15258440}
  v33:u64 = call(v23,v31,v32) {"function":"f81"}
  jump b18(v23)
block b9(v40:mutbuf,v41:u64)
  v44:u64 = const() {"value":4}
  v45:u64 = const() {"value":2869559593}
  v46:u64 = call(v40,v44,v45) {"function":"f81"}
  jump b14(v40,v41)
block b10(v42:mutbuf,v43:u64)
  v47:u64 = const() {"value":24}
  v48:bool = compare.eq(v43,v47)
  branch v48 b11(v42,v43) b12(v42,v43)
block b11(v49:mutbuf,v50:u64)
  v53:u64 = const() {"value":4}
  v54:u64 = const() {"value":3943301417}
  v55:u64 = call(v49,v53,v54) {"function":"f81"}
  jump b14(v49,v50)
block b12(v51:mutbuf,v52:u64)
  v56:u64 = const() {"value":4}
  v57:u64 = const() {"value":4043374943}
  v58:u64 = call(v51,v56,v57) {"function":"f81"}
  jump b14(v51,v52)
block b14(v61:mutbuf,v62:u64)
  v63:u64 = const() {"value":4}
  v64:u64 = const() {"value":24}
  v65:bool = compare.eq(v62,v64)
  v66:u64 = const() {"value":1409286210}
  v67:u64 = const() {"value":1409286211}
  v68:u64 = select(v65,v66,v67)
  v69:u64 = call(v61,v63,v68) {"function":"f81"}
  v70:u64 = const() {"value":0}
  v71:u64 = call(v61,v63,v70) {"function":"f81"}
  v72:u64 = const() {"value":25}
  v73:bool = compare.eq(v62,v72)
  branch v73 b15(v61) b18(v61)
block b15(v74:mutbuf)
  v78:u64 = const() {"value":4}
  v79:u64 = const() {"value":2596939049}
  v80:u64 = call(v74,v78,v79) {"function":"f81"}
  jump b18(v74)
block b18(v83:mutbuf)
  v85:u64 = const() {"value":0}
  ret(v85)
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
  v36:u64 = const() {"value":983048}
  v37:u64 = call(v29,v36) {"function":"f40"}
  v38:u64 = const() {"value":0}
  v39:bool = compare.ne(v37,v38)
  v40:u64 = const() {"value":9}
  v41:u64 = select(v39,v38,v40)
  v42:u64 = call(v28,v35) {"function":"f46"}
  v43:u64 = const() {"value":1}
  v44:bool = compare.eq(v31,v43)
  branch v44 b5(v27,v28,v29,v30,v35,v37,v41,v42) b6(v27,v28,v29,v30,v31,v35,v37,v41,v42)
block b5(v45:readbuf,v46:mutbuf,v47:mutbuf,v48:u64,v50:u64,v51:u64,v52:u64,v53:u64)
  v63:u64 = const() {"value":131072}
  v64:u64 = call(v46,v48,v63) {"function":"f17"}
  v65:u64 = call(v46,v64) {"function":"f16"}
  v66:u64 = const() {"value":11}
  v67:bool = compare.eq(v53,v66)
  branch v67 b8(v45,v46,v47,v50,v51,v52,v53,v65,v67) b7(v45,v46,v47,v50,v51,v52,v53,v65)
block b6(v54:readbuf,v55:mutbuf,v56:mutbuf,v57:u64,v58:u64,v59:u64,v60:u64,v61:u64,v62:u64)
  v279:u64 = const() {"value":19}
  v280:bool = compare.ge(v58,v279)
  v281:u64 = const() {"value":21}
  v282:bool = compare.le(v58,v281)
  v283:bool = bool.and(v280,v282)
  branch v283 b19(v54,v55,v56,v57,v58,v59,v60,v61,v62) b20(v54,v55,v56,v57,v58,v59,v60,v61,v62)
block b7(v68:readbuf,v69:mutbuf,v70:mutbuf,v73:u64,v74:u64,v75:u64,v76:u64,v77:u64)
  v90:u64 = call(v69,v77) {"function":"f14"}
  v91:u64 = const() {"value":3}
  v92:bool = compare.ne(v90,v91)
  jump b8(v68,v69,v70,v73,v74,v75,v76,v77,v92)
block b8(v79:readbuf,v80:mutbuf,v81:mutbuf,v84:u64,v85:u64,v86:u64,v87:u64,v88:u64,v89:bool)
  branch v89 b9(v79,v80,v81) b10(v79,v80,v81,v84,v85,v86,v87,v88)
block b9(v93:readbuf,v94:mutbuf,v95:mutbuf)
  v113:u64 = const() {"value":0}
  ret(v113)
block b10(v103:readbuf,v104:mutbuf,v105:mutbuf,v108:u64,v109:u64,v110:u64,v111:u64,v112:u64)
  v114:u64 = const() {"value":64}
  v115:u64 = const() {"value":56}
  v116:u64 = int.mul.wrap(v112,v115)
  v117:u64 = int.add.wrap(v114,v116)
  v118:u64 = const() {"value":24}
  v119:u64 = int.add.wrap(v117,v118)
  v120:u64 = call(v104,v119) {"function":"f40"}
  v121:u64 = call(v104,v112) {"function":"f15"}
  v122:u64 = int.add.wrap(v120,v121)
  v123:u64 = const() {"value":0}
  jump b11(v103,v104,v105,v108,v109,v110,v111,v120,v122,v123)
block b11(v124:readbuf,v125:mutbuf,v126:mutbuf,v129:u64,v130:u64,v131:u64,v132:u64,v134:u64,v135:u64,v136:u64)
  v137:bool = compare.lt(v134,v135)
  branch v137 b12(v124,v125,v126,v129,v130,v131,v132,v134,v135,v136) b13(v124,v125,v126,v129,v130,v131,v132,v136)
block b12(v138:readbuf,v139:mutbuf,v140:mutbuf,v143:u64,v144:u64,v145:u64,v146:u64,v148:u64,v149:u64,v150:u64)
  v164:usize = int.cast(v148) {"mode":"wrap"}
  v165:u8 = buffer.load(v138,v164)
  v166:u64 = int.cast(v165) {"mode":"wrap"}
  v167:u64 = const() {"value":48}
  v168:u64 = int.sub.wrap(v166,v167)
  v169:u64 = const() {"value":9}
  v170:bool = compare.gt(v168,v169)
  branch v170 b14(v138,v139,v140) b15(v138,v139,v140,v143,v144,v145,v146,v148,v149,v150,v168)
block b13(v151:readbuf,v152:mutbuf,v153:mutbuf,v156:u64,v157:u64,v158:u64,v159:u64,v163:u64)
  v205:u64 = const() {"value":0}
  v206:bool = compare.ne(v157,v205)
  branch v206 b16(v151,v152,v153,v156,v157,v158,v159,v163) b17(v151,v152,v153,v156,v157,v158,v159,v163)
block b14(v171:readbuf,v172:mutbuf,v173:mutbuf)
  v199:u64 = const() {"value":0}
  ret(v199)
block b15(v185:readbuf,v186:mutbuf,v187:mutbuf,v190:u64,v191:u64,v192:u64,v193:u64,v195:u64,v196:u64,v197:u64,v198:u64)
  v200:u64 = const() {"value":10}
  v201:u64 = int.mul.wrap(v197,v200)
  v202:u64 = int.add.wrap(v201,v198)
  v203:u64 = const() {"value":1}
  v204:u64 = int.add.wrap(v195,v203)
  jump b11(v185,v186,v187,v190,v191,v192,v193,v204,v196,v202)
block b16(v207:readbuf,v208:mutbuf,v209:mutbuf,v212:u64,v213:u64,v214:u64,v215:u64,v219:u64)
  v233:u64 = const() {"value":2}
  v234:u64 = const() {"value":47176}
  v235:u64 = call(v209,v233,v234) {"function":"f81"}
  v236:u64 = const() {"value":8}
  v237:u64 = call(v209,v236,v219) {"function":"f81"}
  jump b40(v207,v208,v209,v212,v213,v214,v215)
block b17(v220:readbuf,v221:mutbuf,v222:mutbuf,v225:u64,v226:u64,v227:u64,v228:u64,v232:u64)
  v238:u64 = const() {"value":4}
  v239:u64 = const() {"value":3531603977}
  v240:u64 = const() {"value":65535}
  v241:u64 = bit.and(v232,v240)
  v242:u64 = const() {"value":5}
  v243:u64 = int.shl.checked(v241,v242)
  v244:u64 = bit.or(v239,v243)
  v245:u64 = call(v222,v238,v244) {"function":"f81"}
  v246:u64 = const() {"value":4070572041}
  v247:u64 = const() {"value":16}
  v248:u64 = int.shr.checked(v232,v247)
  v249:u64 = bit.and(v248,v240)
  v250:u64 = int.shl.checked(v249,v242)
  v251:u64 = bit.or(v246,v250)
  v252:u64 = call(v222,v238,v251) {"function":"f81"}
  v253:u64 = const() {"value":4072669193}
  v254:u64 = const() {"value":32}
  v255:u64 = int.shr.checked(v232,v254)
  v256:u64 = bit.and(v255,v240)
  v257:u64 = int.shl.checked(v256,v242)
  v258:u64 = bit.or(v253,v257)
  v259:u64 = call(v222,v238,v258) {"function":"f81"}
  v260:u64 = const() {"value":4074766345}
  v261:u64 = const() {"value":48}
  v262:u64 = int.shr.checked(v232,v261)
  v263:u64 = int.shl.checked(v262,v242)
  v264:u64 = bit.or(v260,v263)
  v265:u64 = call(v222,v238,v264) {"function":"f81"}
  jump b40(v220,v221,v222,v225,v226,v227,v228)
block b19(v284:readbuf,v285:mutbuf,v286:mutbuf,v287:u64,v288:u64,v289:u64,v290:u64,v291:u64,v292:u64)
  v302:u64 = call(v285,v286,v287,v288) {"function":"f85"}
  jump b40(v284,v285,v286,v289,v290,v291,v292)
block b20(v293:readbuf,v294:mutbuf,v295:mutbuf,v296:u64,v297:u64,v298:u64,v299:u64,v300:u64,v301:u64)
  v303:u64 = const() {"value":32768}
  v304:u64 = call(v294,v296,v303) {"function":"f17"}
  v305:u64 = call(v294,v304) {"function":"f16"}
  v306:u64 = const() {"value":0}
  jump b21(v293,v294,v295,v296,v297,v298,v299,v300,v301,v305,v306)
block b21(v307:readbuf,v308:mutbuf,v309:mutbuf,v310:u64,v311:u64,v312:u64,v313:u64,v314:u64,v315:u64,v317:u64,v318:u64)
  v319:u64 = const() {"value":18446744073709551615}
  v320:bool = compare.ne(v317,v319)
  branch v320 b22(v307,v308,v309,v310,v311,v312,v313,v314,v315,v317,v318) b23(v307,v308,v309,v310,v311,v312,v313,v314,v315)
block b22(v321:readbuf,v322:mutbuf,v323:mutbuf,v324:u64,v325:u64,v326:u64,v327:u64,v328:u64,v329:u64,v331:u64,v332:u64)
  v345:u64 = const() {"value":3}
  v346:bool = compare.ge(v332,v345)
  branch v346 b24(v321,v322,v323) b25(v321,v322,v323,v324,v325,v326,v327,v328,v329,v331,v332)
block b23(v333:readbuf,v334:mutbuf,v335:mutbuf,v336:u64,v337:u64,v338:u64,v339:u64,v340:u64,v341:u64)
  v380:u64 = const() {"value":22}
  v381:bool = compare.eq(v337,v380)
  branch v381 b26(v333,v334,v335,v336,v338,v339,v340,v341) b27(v333,v334,v335,v337,v338,v339,v340,v341)
block b24(v347:readbuf,v348:mutbuf,v349:mutbuf)
  v371:u64 = const() {"value":0}
  ret(v371)
block b25(v359:readbuf,v360:mutbuf,v361:mutbuf,v362:u64,v363:u64,v364:u64,v365:u64,v366:u64,v367:u64,v369:u64,v370:u64)
  v372:u64 = const() {"value":0}
  v373:u64 = int.add.wrap(v366,v370)
  v374:u64 = call(v360,v361,v369) {"function":"f44"}
  v375:u64 = call(v361,v374) {"function":"f79"}
  v376:u64 = call(v361,v372,v373,v375) {"function":"f82"}
  v377:u64 = const() {"value":1}
  v378:u64 = int.add.wrap(v370,v377)
  v379:u64 = call(v360,v369) {"function":"f26"}
  jump b21(v359,v360,v361,v362,v363,v364,v365,v366,v367,v379,v378)
block b26(v382:readbuf,v383:mutbuf,v384:mutbuf,v385:u64,v387:u64,v388:u64,v389:u64,v390:u64)
  v406:u64 = const() {"value":131072}
  v407:u64 = call(v383,v385,v406) {"function":"f17"}
  v408:u64 = call(v383,v407) {"function":"f16"}
  v409:u64 = call(v383,v408) {"function":"f73"}
  v410:u64 = const() {"value":2}
  v411:bool = compare.ne(v409,v410)
  branch v411 b28(v382,v383,v384) b40(v382,v383,v384,v387,v388,v389,v390)
block b27(v394:readbuf,v395:mutbuf,v396:mutbuf,v398:u64,v399:u64,v400:u64,v401:u64,v402:u64)
  v437:u64 = const() {"value":23}
  v438:bool = compare.ge(v398,v437)
  branch v438 b30(v394,v395,v396,v398,v399,v400,v401,v402) b31(v394,v395,v396,v398,v399,v400,v401,v402)
block b28(v412:readbuf,v413:mutbuf,v414:mutbuf)
  v436:u64 = const() {"value":0}
  ret(v436)
block b30(v439:readbuf,v440:mutbuf,v441:mutbuf,v443:u64,v444:u64,v445:u64,v446:u64,v447:u64)
  v463:u64 = const() {"value":8}
  v464:bool = compare.ne(v447,v463)
  v465:u64 = const() {"value":10}
  v466:bool = compare.ne(v447,v465)
  v467:bool = bool.and(v464,v466)
  branch v467 b32(v439,v440,v441) b33(v439,v440,v441,v443,v444,v445,v446,v447)
block b31(v451:readbuf,v452:mutbuf,v453:mutbuf,v455:u64,v456:u64,v457:u64,v458:u64,v459:u64)
  v494:u64 = const() {"value":0}
  v495:bool = compare.ne(v457,v494)
  branch v495 b34(v451,v452,v453,v455,v456,v457,v458,v459) b35(v451,v452,v453,v455,v456,v457,v458,v459)
block b32(v468:readbuf,v469:mutbuf,v470:mutbuf)
  v492:u64 = const() {"value":0}
  ret(v492)
block b33(v480:readbuf,v481:mutbuf,v482:mutbuf,v484:u64,v485:u64,v486:u64,v487:u64,v488:u64)
  v493:u64 = call(v482,v484) {"function":"f87"}
  jump b40(v480,v481,v482,v485,v486,v487,v488)
block b34(v496:readbuf,v497:mutbuf,v498:mutbuf,v500:u64,v501:u64,v502:u64,v503:u64,v504:u64)
  v520:u64 = call(v498,v500) {"function":"f114"}
  jump b40(v496,v497,v498,v501,v502,v503,v504)
block b35(v508:readbuf,v509:mutbuf,v510:mutbuf,v512:u64,v513:u64,v514:u64,v515:u64,v516:u64)
  v521:u64 = call(v510,v512) {"function":"f113"}
  jump b40(v508,v509,v510,v513,v514,v515,v516)
block b40(v567:readbuf,v568:mutbuf,v569:mutbuf,v572:u64,v573:u64,v574:u64,v575:u64)
  v576:u64 = const() {"value":5}
  v577:bool = compare.eq(v575,v576)
  branch v577 b41(v567,v568,v569,v572,v573,v574,v575) b46(v567,v568,v569,v572,v573,v574,v575)
block b41(v578:readbuf,v579:mutbuf,v580:mutbuf,v583:u64,v584:u64,v585:u64,v586:u64)
  v596:u64 = const() {"value":0}
  v597:bool = compare.ne(v584,v596)
  branch v597 b43(v578,v579,v580,v583,v584,v585,v586) b44(v578,v579,v580,v583,v584,v585,v586)
block b43(v598:readbuf,v599:mutbuf,v600:mutbuf,v603:u64,v604:u64,v605:u64,v606:u64)
  v616:u64 = const() {"value":3}
  v617:u64 = const() {"value":12629519}
  v618:u64 = call(v600,v616,v617) {"function":"f81"}
  jump b46(v598,v599,v600,v603,v604,v605,v606)
block b44(v607:readbuf,v608:mutbuf,v609:mutbuf,v612:u64,v613:u64,v614:u64,v615:u64)
  v619:u64 = const() {"value":4}
  v620:u64 = const() {"value":301997353}
  v621:u64 = call(v609,v619,v620) {"function":"f81"}
  jump b46(v607,v608,v609,v612,v613,v614,v615)
block b46(v631:readbuf,v632:mutbuf,v633:mutbuf,v636:u64,v637:u64,v638:u64,v639:u64)
  v640:u64 = const() {"value":7}
  v641:bool = compare.eq(v639,v640)
  branch v641 b47(v631,v632,v633,v636,v637,v638) b52(v631,v632,v633,v636,v638)
block b47(v642:readbuf,v643:mutbuf,v644:mutbuf,v647:u64,v648:u64,v649:u64)
  v660:u64 = const() {"value":0}
  v661:bool = compare.ne(v648,v660)
  branch v661 b49(v642,v643,v644,v647,v649) b50(v642,v643,v644,v647,v649)
block b49(v662:readbuf,v663:mutbuf,v664:mutbuf,v667:u64,v669:u64)
  v680:u64 = const() {"value":2}
  v681:u64 = const() {"value":49289}
  v682:u64 = call(v664,v680,v681) {"function":"f81"}
  jump b52(v662,v663,v664,v667,v669)
block b50(v671:readbuf,v672:mutbuf,v673:mutbuf,v676:u64,v678:u64)
  v683:u64 = const() {"value":4}
  v684:u64 = const() {"value":705233897}
  v685:u64 = call(v673,v683,v684) {"function":"f81"}
  jump b52(v671,v672,v673,v676,v678)
block b52(v695:readbuf,v696:mutbuf,v697:mutbuf,v700:u64,v702:u64)
  v704:u64 = const() {"value":1}
  v705:u64 = call(v697,v700) {"function":"f79"}
  v706:u64 = call(v697,v704,v702,v705) {"function":"f82"}
  ret(v704)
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
  v19:u64 = const() {"value":983048}
  v20:u64 = call(v12,v19) {"function":"f40"}
  v21:u64 = const() {"value":0}
  v22:bool = compare.ne(v20,v21)
  branch v22 b3(v12,v13,v14) b5(v12,v13,v14)
block b3(v23:mutbuf,v24:u64,v25:u64)
  v29:u64 = const() {"value":1}
  v30:u64 = const() {"value":233}
  v31:u64 = call(v23,v29,v30) {"function":"f81"}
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
  v51:u64 = call(v32,v49,v50) {"function":"f81"}
  ret(v50)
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
  v128:u64 = call(v111,v114,v123,v127) {"function":"f80"}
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
  v139:u64 = call(v117,v120,v129,v138) {"function":"f80"}
  jump b16(v117,v118,v119)
block b16(v140:mutbuf,v141:u64,v142:u64)
  v146:u64 = const() {"value":1}
  v147:u64 = int.add.wrap(v142,v146)
  jump b1(v140,v141,v147)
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
  v62:u64 = call(v46,v47,v52) {"function":"f44"}
  v63:u64 = call(v46,v62) {"function":"f46"}
  v64:u64 = const() {"value":15}
  v65:bool = compare.lt(v63,v64)
  branch v65 b6(v46,v47,v49,v50,v51,v52,v53,v62) b8(v46,v47,v49,v50,v51,v52,v53)
block b5(v54:mutbuf,v55:mutbuf,v57:u64,v58:u64,v59:u64)
  v101:u64 = const() {"value":32}
  v102:u64 = call(v54,v58,v101) {"function":"f17"}
  v103:u64 = call(v54,v102) {"function":"f16"}
  v104:u64 = const() {"value":0}
  jump b9(v54,v55,v57,v59,v104,v103)
block b6(v66:mutbuf,v67:mutbuf,v69:u64,v70:u64,v71:u64,v72:u64,v73:u64,v74:u64)
  v84:u64 = const() {"value":0}
  v85:u64 = call(v67,v74) {"function":"f79"}
  v86:u64 = call(v67,v84,v71,v85) {"function":"f82"}
  v87:u64 = const() {"value":1}
  v88:u64 = call(v67,v87,v71,v73) {"function":"f82"}
  jump b8(v66,v67,v69,v70,v71,v72,v73)
block b8(v89:mutbuf,v90:mutbuf,v92:u64,v93:u64,v94:u64,v95:u64,v96:u64)
  v98:u64 = const() {"value":1}
  v99:u64 = int.add.wrap(v96,v98)
  v100:u64 = call(v89,v95) {"function":"f26"}
  jump b3(v89,v90,v92,v93,v94,v100,v99)
block b9(v105:mutbuf,v106:mutbuf,v108:u64,v110:u64,v112:u64,v113:u64)
  v114:u64 = const() {"value":18446744073709551615}
  v115:bool = compare.ne(v113,v114)
  branch v115 b10(v105,v106,v108,v110,v112,v113) b11(v105,v106,v108)
block b10(v116:mutbuf,v117:mutbuf,v119:u64,v121:u64,v123:u64,v124:u64)
  v134:u64 = call(v116,v124) {"function":"f46"}
  v135:u64 = const() {"value":15}
  v136:bool = compare.lt(v134,v135)
  branch v136 b12(v116,v117,v119,v121,v123,v124) b14(v116,v117,v119,v121,v123,v124)
block b11(v125:mutbuf,v126:mutbuf,v128:u64)
  v172:u64 = call(v126,v128) {"function":"f89"}
  v173:u64 = const() {"value":0}
  ret(v173)
block b12(v137:mutbuf,v138:mutbuf,v140:u64,v142:u64,v144:u64,v145:u64)
  v155:u64 = const() {"value":0}
  v156:u64 = call(v138,v155,v142,v144) {"function":"f82"}
  v157:u64 = const() {"value":1}
  v158:u64 = call(v138,v145) {"function":"f79"}
  v159:u64 = call(v138,v157,v142,v158) {"function":"f82"}
  jump b14(v137,v138,v140,v142,v144,v145)
block b14(v160:mutbuf,v161:mutbuf,v163:u64,v165:u64,v167:u64,v168:u64)
  v169:u64 = const() {"value":1}
  v170:u64 = int.add.wrap(v167,v169)
  v171:u64 = call(v160,v168) {"function":"f26"}
  jump b9(v160,v161,v163,v165,v170,v171)
end
fn f92(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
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
  v27:u64 = call(v13,v26) {"function":"f79"}
  v28:u64 = call(v13,v25,v25,v27) {"function":"f82"}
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
  v44:u64 = call(v31,v42,v43) {"function":"f81"}
  v45:u64 = const() {"value":4}
  v46:u64 = const() {"value":1152}
  v47:u64 = call(v31,v45,v46) {"function":"f81"}
  v48:u64 = const() {"value":1}
  v49:u64 = const() {"value":195}
  v50:u64 = call(v31,v48,v49) {"function":"f81"}
  jump b17(v30,v31)
block b4(v36:mutbuf,v37:mutbuf)
  v51:u64 = const() {"value":4}
  v52:u64 = const() {"value":2432697343}
  v53:u64 = const() {"value":1152}
  v54:u64 = const() {"value":10}
  v55:u64 = int.shl.checked(v53,v54)
  v56:u64 = bit.or(v52,v55)
  v57:u64 = call(v37,v51,v56) {"function":"f81"}
  v58:u64 = const() {"value":3596551104}
  v59:u64 = call(v37,v51,v58) {"function":"f81"}
  jump b17(v36,v37)
block b6(v71:mutbuf,v72:mutbuf,v73:u64)
  v81:u64 = call(v71,v72,v73) {"function":"f91"}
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
  v104:u64 = call(v88,v103) {"function":"f79"}
  v105:u64 = call(v88,v99,v102,v104) {"function":"f82"}
  branch v100 b10(v87,v88,v89,v91) b12(v87,v88,v89,v91)
block b9(v92:mutbuf,v93:mutbuf)
  v177:u64 = const() {"value":0}
  ret(v177)
block b10(v106:mutbuf,v107:mutbuf,v108:u64,v110:u64)
  v118:u64 = const() {"value":4}
  v119:u64 = const() {"value":2215624837}
  v120:u64 = call(v107,v118,v119) {"function":"f81"}
  jump b12(v106,v107,v108,v110)
block b12(v121:mutbuf,v122:mutbuf,v123:u64,v125:u64)
  v127:u64 = const() {"value":983040}
  v128:u64 = call(v122,v127) {"function":"f40"}
  v129:u64 = const() {"value":4}
  v130:u64 = const() {"value":0}
  v131:u64 = call(v122,v129,v130) {"function":"f81"}
  v132:u64 = const() {"value":2097152}
  v133:u64 = call(v121,v123,v132) {"function":"f17"}
  v134:u64 = call(v121,v122,v133) {"function":"f91"}
  v135:bool = compare.ne(v125,v130)
  branch v135 b13(v121,v122,v123,v128) b14(v121,v122,v123,v128)
block b13(v136:mutbuf,v137:mutbuf,v138:u64,v142:u64)
  v150:u64 = const() {"value":4}
  v151:u64 = const() {"value":983040}
  v152:u64 = call(v137,v151) {"function":"f40"}
  v153:u64 = int.sub.wrap(v152,v142)
  v154:u64 = int.sub.wrap(v153,v150)
  v155:u64 = call(v137,v142,v150,v154) {"function":"f80"}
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
  v166:u64 = call(v144,v149,v156,v165) {"function":"f80"}
  jump b15(v143,v144,v145)
block b15(v167:mutbuf,v168:mutbuf,v169:u64)
  v174:u64 = const() {"value":4194304}
  v175:u64 = call(v167,v169,v174) {"function":"f17"}
  v176:u64 = call(v167,v168,v175) {"function":"f91"}
  jump b17(v167,v168)
block b17(v183:mutbuf,v184:mutbuf)
  v188:u64 = const() {"value":1}
  ret(v188)
end
fn f93(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":983048}
  v2:u64 = call(v0,v1) {"function":"f40"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.ne(v2,v3)
  branch v4 b1(v0) b2(v0)
block b1(v5:mutbuf)
  v7:u64 = const() {"value":8}
  v8:u64 = const() {"value":8502797195987026248}
  v9:u64 = call(v5,v7,v8) {"function":"f81"}
  v10:u64 = const() {"value":13927381847643371530}
  v11:u64 = call(v5,v7,v10) {"function":"f81"}
  v12:u64 = const() {"value":2410822752861888736}
  v13:u64 = call(v5,v7,v12) {"function":"f81"}
  v14:u64 = const() {"value":765305022285128}
  v15:u64 = call(v5,v7,v14) {"function":"f81"}
  v16:u64 = const() {"value":5243070540876873728}
  v17:u64 = call(v5,v7,v16) {"function":"f81"}
  v18:u64 = const() {"value":13261539527396751497}
  v19:u64 = call(v5,v7,v18) {"function":"f81"}
  v20:u64 = const() {"value":2369105918978686979}
  v21:u64 = call(v5,v7,v20) {"function":"f81"}
  v22:u64 = const() {"value":281474867742915}
  v23:u64 = call(v5,v7,v22) {"function":"f81"}
  v24:u64 = const() {"value":5188146770759649910}
  v25:u64 = call(v5,v7,v24) {"function":"f81"}
  v26:u64 = const() {"value":8415403926276333761}
  v27:u64 = call(v5,v7,v26) {"function":"f81"}
  v28:u64 = const() {"value":195918084950018112}
  v29:u64 = call(v5,v7,v28) {"function":"f81"}
  v30:u64 = const() {"value":14060485157391958016}
  v31:u64 = call(v5,v7,v30) {"function":"f81"}
  v32:u64 = const() {"value":753165470543153480}
  v33:u64 = call(v5,v7,v32) {"function":"f81"}
  v34:u64 = const() {"value":16195304899838215096}
  v35:u64 = call(v5,v7,v34) {"function":"f81"}
  v36:u64 = const() {"value":5195593722272203552}
  v37:u64 = call(v5,v7,v36) {"function":"f81"}
  v38:u64 = const() {"value":5258103507645823033}
  v39:u64 = call(v5,v7,v38) {"function":"f81"}
  v40:u64 = const() {"value":13261542689432203265}
  v41:u64 = call(v5,v7,v40) {"function":"f81"}
  v42:u64 = const() {"value":2369105918978686980}
  v43:u64 = call(v5,v7,v42) {"function":"f81"}
  v44:u64 = const() {"value":5245437141160905155}
  v45:u64 = call(v5,v7,v44) {"function":"f81"}
  v46:u64 = const() {"value":6}
  v47:u64 = const() {"value":75558017}
  v48:u64 = call(v5,v46,v47) {"function":"f81"}
  jump b3(v5)
block b2(v6:mutbuf)
  v49:u64 = const() {"value":8}
  v50:u64 = const() {"value":16936068147820101609}
  v51:u64 = call(v6,v49,v50) {"function":"f81"}
  v52:u64 = const() {"value":15186138082341552233}
  v53:u64 = call(v6,v49,v52) {"function":"f81"}
  v54:u64 = const() {"value":12970368034230174656}
  v55:u64 = call(v6,v49,v54) {"function":"f81"}
  v56:u64 = const() {"value":15186138221407895648}
  v57:u64 = call(v6,v49,v56) {"function":"f81"}
  v58:u64 = const() {"value":12322130102008611776}
  v59:u64 = call(v6,v49,v58) {"function":"f81"}
  v60:u64 = const() {"value":15186138357219459171}
  v61:u64 = call(v6,v49,v60) {"function":"f81"}
  v62:u64 = const() {"value":16936068422760858560}
  v63:u64 = call(v6,v49,v62) {"function":"f81"}
  v64:u64 = call(v6,v49,v52) {"function":"f81"}
  v65:u64 = const() {"value":12970369004892783552}
  v66:u64 = call(v6,v49,v65) {"function":"f81"}
  v67:u64 = const() {"value":15186138221407895650}
  v68:u64 = call(v6,v49,v67) {"function":"f81"}
  v69:u64 = const() {"value":12322693331134907328}
  v70:u64 = call(v6,v49,v69) {"function":"f81"}
  v71:u64 = call(v6,v49,v60) {"function":"f81"}
  v72:u64 = const() {"value":12970367896791221184}
  v73:u64 = call(v6,v49,v72) {"function":"f81"}
  v74:u64 = const() {"value":6052838628978065791}
  v75:u64 = call(v6,v49,v74) {"function":"f81"}
  v76:u64 = const() {"value":6052838354100289887}
  v77:u64 = call(v6,v49,v76) {"function":"f81"}
  v78:u64 = const() {"value":15447069373608493184}
  v79:u64 = call(v6,v49,v78) {"function":"f81"}
  v80:u64 = const() {"value":4}
  v81:u64 = const() {"value":3507618815}
  v82:u64 = call(v6,v80,v81) {"function":"f81"}
  jump b3(v6)
block b3(v83:mutbuf)
  v84:u64 = const() {"value":0}
  ret(v84)
end
fn f94(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":983048}
  v2:u64 = call(v0,v1) {"function":"f40"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.ne(v2,v3)
  branch v4 b1(v0) b2(v0)
block b1(v5:mutbuf)
  v7:u64 = const() {"value":8}
  v8:u64 = const() {"value":327148773292803400}
  v9:u64 = call(v5,v7,v8) {"function":"f81"}
  v10:u64 = const() {"value":13978970941884482831}
  v11:u64 = call(v5,v7,v10) {"function":"f81"}
  v12:u64 = const() {"value":17110805557050146632}
  v13:u64 = call(v5,v7,v12) {"function":"f81"}
  jump b3(v5)
block b2(v6:mutbuf)
  v14:u64 = const() {"value":8}
  v15:u64 = const() {"value":4065176017424089323}
  v16:u64 = call(v6,v14,v15) {"function":"f81"}
  v17:u64 = const() {"value":10448356951827507276}
  v18:u64 = call(v6,v14,v17) {"function":"f81"}
  v19:u64 = const() {"value":17365886122692969769}
  v20:u64 = call(v6,v14,v19) {"function":"f81"}
  v21:u64 = const() {"value":4}
  v22:u64 = const() {"value":1426063201}
  v23:u64 = call(v6,v21,v22) {"function":"f81"}
  jump b3(v6)
block b3(v24:mutbuf)
  v25:u64 = const() {"value":0}
  ret(v25)
end
fn f95(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":983048}
  v2:u64 = call(v0,v1) {"function":"f40"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.ne(v2,v3)
  branch v4 b1(v0) b2(v0)
block b1(v5:mutbuf)
  v7:u64 = const() {"value":8}
  v8:u64 = const() {"value":903043247043151176}
  v9:u64 = call(v5,v7,v8) {"function":"f81"}
  v10:u64 = const() {"value":8487877135673804802}
  v11:u64 = call(v5,v7,v10) {"function":"f81"}
  v12:u64 = const() {"value":1}
  v13:u64 = const() {"value":244}
  v14:u64 = call(v5,v12,v13) {"function":"f81"}
  jump b3(v5)
block b2(v6:mutbuf)
  v15:u64 = const() {"value":8}
  v16:u64 = const() {"value":4046880410225868971}
  v17:u64 = call(v6,v15,v16) {"function":"f81"}
  v18:u64 = const() {"value":17365886122692969769}
  v19:u64 = call(v6,v15,v18) {"function":"f81"}
  v20:u64 = const() {"value":4}
  v21:u64 = const() {"value":1426063265}
  v22:u64 = call(v6,v20,v21) {"function":"f81"}
  jump b3(v6)
block b3(v23:mutbuf)
  v24:u64 = const() {"value":0}
  ret(v24)
end
fn f96(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":983048}
  v2:u64 = call(v0,v1) {"function":"f40"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.ne(v2,v3)
  branch v4 b1(v0) b2(v0)
block b1(v5:mutbuf)
  v7:u64 = const() {"value":4}
  v8:u64 = const() {"value":3375480881}
  v9:u64 = call(v5,v7,v8) {"function":"f81"}
  jump b3(v5)
block b2(v6:mutbuf)
  v10:u64 = const() {"value":8}
  v11:u64 = const() {"value":12258521017137169385}
  v12:u64 = call(v6,v10,v11) {"function":"f81"}
  jump b3(v6)
block b3(v13:mutbuf)
  v14:u64 = const() {"value":0}
  ret(v14)
end
fn f97(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":983048}
  v2:u64 = call(v0,v1) {"function":"f40"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.ne(v2,v3)
  branch v4 b1(v0) b2(v0)
block b1(v5:mutbuf)
  v7:u64 = const() {"value":5}
  v8:u64 = const() {"value":938606379057}
  v9:u64 = call(v5,v7,v8) {"function":"f81"}
  jump b3(v5)
block b2(v6:mutbuf)
  v10:u64 = const() {"value":8}
  v11:u64 = const() {"value":12250639722084238313}
  v12:u64 = call(v6,v10,v11) {"function":"f81"}
  jump b3(v6)
block b3(v13:mutbuf)
  v14:u64 = const() {"value":0}
  ret(v14)
end
fn f98(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":983048}
  v2:u64 = call(v0,v1) {"function":"f40"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.ne(v2,v3)
  branch v4 b1(v0) b2(v0)
block b1(v5:mutbuf)
  v7:u64 = const() {"value":8}
  v8:u64 = const() {"value":5263317092772428104}
  v9:u64 = call(v5,v7,v8) {"function":"f81"}
  v10:u64 = const() {"value":13995301739600408713}
  v11:u64 = call(v5,v7,v10) {"function":"f81"}
  v12:u64 = const() {"value":4}
  v13:u64 = const() {"value":185533046}
  v14:u64 = call(v5,v12,v13) {"function":"f81"}
  jump b3(v5)
block b2(v6:mutbuf)
  v15:u64 = const() {"value":8}
  v16:u64 = const() {"value":6052838216661270879}
  v17:u64 = call(v6,v15,v16) {"function":"f81"}
  v18:u64 = const() {"value":14630506528445038592}
  v19:u64 = call(v6,v15,v18) {"function":"f81"}
  v20:u64 = const() {"value":6052838216661991807}
  v21:u64 = call(v6,v15,v20) {"function":"f81"}
  v22:u64 = const() {"value":4}
  v23:u64 = const() {"value":0}
  v24:u64 = call(v6,v22,v23) {"function":"f81"}
  jump b3(v6)
block b3(v25:mutbuf)
  v26:u64 = const() {"value":0}
  ret(v26)
end
fn f99(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":983048}
  v2:u64 = call(v0,v1) {"function":"f40"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.ne(v2,v3)
  branch v4 b1(v0) b2(v0)
block b1(v5:mutbuf)
  v7:u64 = const() {"value":3}
  v8:u64 = const() {"value":15763784}
  v9:u64 = call(v5,v7,v8) {"function":"f81"}
  jump b3(v5)
block b2(v6:mutbuf)
  v10:u64 = const() {"value":4}
  v11:u64 = const() {"value":2852193257}
  v12:u64 = call(v6,v10,v11) {"function":"f81"}
  jump b3(v6)
block b3(v13:mutbuf)
  v14:u64 = const() {"value":0}
  ret(v14)
end
fn f100(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":983048}
  v2:u64 = call(v0,v1) {"function":"f40"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.ne(v2,v3)
  branch v4 b1(v0) b2(v0)
block b1(v5:mutbuf)
  v7:u64 = const() {"value":7}
  v8:u64 = const() {"value":3112727936514376}
  v9:u64 = call(v5,v7,v8) {"function":"f81"}
  jump b3(v5)
block b2(v6:mutbuf)
  v10:u64 = const() {"value":8}
  v11:u64 = const() {"value":6052838190891467071}
  v12:u64 = call(v6,v10,v11) {"function":"f81"}
  v13:u64 = const() {"value":4}
  v14:u64 = const() {"value":0}
  v15:u64 = call(v6,v13,v14) {"function":"f81"}
  jump b3(v6)
block b3(v16:mutbuf)
  v17:u64 = const() {"value":0}
  ret(v17)
end
fn f101(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":983048}
  v2:u64 = call(v0,v1) {"function":"f40"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.ne(v2,v3)
  branch v4 b1(v0) b2(v0)
block b1(v5:mutbuf)
  v7:u64 = const() {"value":4}
  v8:u64 = const() {"value":117749263}
  v9:u64 = call(v5,v7,v8) {"function":"f81"}
  jump b3(v5)
block b2(v6:mutbuf)
  v10:u64 = const() {"value":4}
  v11:u64 = const() {"value":946432009}
  v12:u64 = call(v6,v10,v11) {"function":"f81"}
  jump b3(v6)
block b3(v13:mutbuf)
  v14:u64 = const() {"value":0}
  ret(v14)
end
fn f102(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":983048}
  v2:u64 = call(v0,v1) {"function":"f40"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.ne(v2,v3)
  branch v4 b1(v0) b2(v0)
block b1(v5:mutbuf)
  v7:u64 = const() {"value":8}
  v8:u64 = const() {"value":796858352163259208}
  v9:u64 = call(v5,v7,v8) {"function":"f81"}
  v10:u64 = const() {"value":5190655320618273096}
  v11:u64 = call(v5,v7,v10) {"function":"f81"}
  v12:u64 = const() {"value":6}
  v13:u64 = const() {"value":12159093753913}
  v14:u64 = call(v5,v12,v13) {"function":"f81"}
  jump b3(v5)
block b2(v6:mutbuf)
  v15:u64 = const() {"value":8}
  v16:u64 = const() {"value":6052838186697105471}
  v17:u64 = call(v6,v15,v16) {"function":"f81"}
  v18:u64 = const() {"value":15060072518687653888}
  v19:u64 = call(v6,v15,v18) {"function":"f81"}
  v20:u64 = const() {"value":6052838216661860671}
  v21:u64 = call(v6,v15,v20) {"function":"f81"}
  v22:u64 = const() {"value":4}
  v23:u64 = const() {"value":0}
  v24:u64 = call(v6,v22,v23) {"function":"f81"}
  jump b3(v6)
block b3(v25:mutbuf)
  v26:u64 = const() {"value":0}
  ret(v26)
end
fn f103(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":983048}
  v2:u64 = call(v0,v1) {"function":"f40"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.ne(v2,v3)
  branch v4 b1(v0) b2(v0)
block b1(v5:mutbuf)
  v7:u64 = const() {"value":4}
  v8:u64 = const() {"value":117738312}
  v9:u64 = call(v5,v7,v8) {"function":"f81"}
  jump b3(v5)
block b2(v6:mutbuf)
  v10:u64 = const() {"value":4}
  v11:u64 = const() {"value":4167657481}
  v12:u64 = call(v6,v10,v11) {"function":"f81"}
  jump b3(v6)
block b3(v13:mutbuf)
  v14:u64 = const() {"value":0}
  ret(v14)
end
fn f104(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":983048}
  v2:u64 = call(v0,v1) {"function":"f40"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.ne(v2,v3)
  branch v4 b1(v0) b2(v0)
block b1(v5:mutbuf)
  v7:u64 = const() {"value":8}
  v8:u64 = const() {"value":5551547468922501452}
  v9:u64 = call(v5,v7,v8) {"function":"f81"}
  v10:u64 = const() {"value":13995301705240664201}
  v11:u64 = call(v5,v7,v10) {"function":"f81"}
  v12:u64 = const() {"value":4}
  v13:u64 = const() {"value":185533046}
  v14:u64 = call(v5,v12,v13) {"function":"f81"}
  jump b3(v5)
block b2(v6:mutbuf)
  v15:u64 = const() {"value":8}
  v16:u64 = const() {"value":6052838216661401919}
  v17:u64 = call(v6,v15,v16) {"function":"f81"}
  v18:u64 = const() {"value":14630225328346234880}
  v19:u64 = call(v6,v15,v18) {"function":"f81"}
  v20:u64 = const() {"value":6052838216661991807}
  v21:u64 = call(v6,v15,v20) {"function":"f81"}
  v22:u64 = const() {"value":4}
  v23:u64 = const() {"value":0}
  v24:u64 = call(v6,v22,v23) {"function":"f81"}
  jump b3(v6)
block b3(v25:mutbuf)
  v26:u64 = const() {"value":0}
  ret(v26)
end
fn f105(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":983048}
  v2:u64 = call(v0,v1) {"function":"f40"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.ne(v2,v3)
  branch v4 b1(v0) b2(v0)
block b1(v5:mutbuf)
  v7:u64 = const() {"value":3}
  v8:u64 = const() {"value":14190924}
  v9:u64 = call(v5,v7,v8) {"function":"f81"}
  jump b3(v5)
block b2(v6:mutbuf)
  v10:u64 = const() {"value":4}
  v11:u64 = const() {"value":2852324329}
  v12:u64 = call(v6,v10,v11) {"function":"f81"}
  jump b3(v6)
block b3(v13:mutbuf)
  v14:u64 = const() {"value":0}
  ret(v14)
end
fn f106(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":983048}
  v2:u64 = call(v0,v1) {"function":"f40"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.ne(v2,v3)
  branch v4 b1(v0) b2(v0)
block b1(v5:mutbuf)
  v7:u64 = const() {"value":7}
  v8:u64 = const() {"value":3112727934941516}
  v9:u64 = call(v5,v7,v8) {"function":"f81"}
  jump b3(v5)
block b2(v6:mutbuf)
  v10:u64 = const() {"value":8}
  v11:u64 = const() {"value":6052838190891598143}
  v12:u64 = call(v6,v10,v11) {"function":"f81"}
  v13:u64 = const() {"value":4}
  v14:u64 = const() {"value":0}
  v15:u64 = call(v6,v13,v14) {"function":"f81"}
  jump b3(v6)
block b3(v16:mutbuf)
  v17:u64 = const() {"value":0}
  ret(v17)
end
fn f107(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":983048}
  v2:u64 = call(v0,v1) {"function":"f40"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.ne(v2,v3)
  branch v4 b1(v0) b2(v0)
block b1(v5:mutbuf)
  v7:u64 = const() {"value":5}
  v8:u64 = const() {"value":8668974913}
  v9:u64 = call(v5,v7,v8) {"function":"f81"}
  jump b3(v5)
block b2(v6:mutbuf)
  v10:u64 = const() {"value":4}
  v11:u64 = const() {"value":946432073}
  v12:u64 = call(v6,v10,v11) {"function":"f81"}
  jump b3(v6)
block b3(v13:mutbuf)
  v14:u64 = const() {"value":0}
  ret(v14)
end
fn f108(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":983048}
  v2:u64 = call(v0,v1) {"function":"f40"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.ne(v2,v3)
  branch v4 b1(v0) b2(v0)
block b1(v5:mutbuf)
  v7:u64 = const() {"value":4}
  v8:u64 = const() {"value":34900033}
  v9:u64 = call(v5,v7,v8) {"function":"f81"}
  jump b3(v5)
block b2(v6:mutbuf)
  v10:u64 = const() {"value":4}
  v11:u64 = const() {"value":942237771}
  v12:u64 = call(v6,v10,v11) {"function":"f81"}
  jump b3(v6)
block b3(v13:mutbuf)
  v14:u64 = const() {"value":0}
  ret(v14)
end
fn f109(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":983048}
  v2:u64 = call(v0,v1) {"function":"f40"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.ne(v2,v3)
  branch v4 b1(v0) b2(v0)
block b1(v5:mutbuf)
  v7:u64 = const() {"value":8}
  v8:u64 = const() {"value":796858352163062601}
  v9:u64 = call(v5,v7,v8) {"function":"f81"}
  v10:u64 = const() {"value":5190655320616700236}
  v11:u64 = call(v5,v7,v10) {"function":"f81"}
  v12:u64 = const() {"value":6}
  v13:u64 = const() {"value":12159093753913}
  v14:u64 = call(v5,v12,v13) {"function":"f81"}
  jump b3(v5)
block b2(v6:mutbuf)
  v15:u64 = const() {"value":8}
  v16:u64 = const() {"value":6052838186697105535}
  v17:u64 = call(v6,v15,v16) {"function":"f81"}
  v18:u64 = const() {"value":15060072793565560832}
  v19:u64 = call(v6,v15,v18) {"function":"f81"}
  v20:u64 = const() {"value":6052838216661860671}
  v21:u64 = call(v6,v15,v20) {"function":"f81"}
  v22:u64 = const() {"value":4}
  v23:u64 = const() {"value":0}
  v24:u64 = call(v6,v22,v23) {"function":"f81"}
  jump b3(v6)
block b3(v25:mutbuf)
  v26:u64 = const() {"value":0}
  ret(v26)
end
fn f110(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":983048}
  v2:u64 = call(v0,v1) {"function":"f40"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.ne(v2,v3)
  branch v4 b1(v0) b2(v0)
block b1(v5:mutbuf)
  v7:u64 = const() {"value":4}
  v8:u64 = const() {"value":33852233}
  v9:u64 = call(v5,v7,v8) {"function":"f81"}
  jump b3(v5)
block b2(v6:mutbuf)
  v10:u64 = const() {"value":4}
  v11:u64 = const() {"value":4167657545}
  v12:u64 = call(v6,v10,v11) {"function":"f81"}
  jump b3(v6)
block b3(v13:mutbuf)
  v14:u64 = const() {"value":0}
  ret(v14)
end
fn f111(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":983048}
  v2:u64 = call(v0,v1) {"function":"f40"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.ne(v2,v3)
  branch v4 b1(v0) b2(v0)
block b1(v5:mutbuf)
  v7:u64 = const() {"value":4}
  v8:u64 = const() {"value":34900297}
  v9:u64 = call(v5,v7,v8) {"function":"f81"}
  jump b3(v5)
block b2(v6:mutbuf)
  v10:u64 = const() {"value":4}
  v11:u64 = const() {"value":4163463243}
  v12:u64 = call(v6,v10,v11) {"function":"f81"}
  jump b3(v6)
block b3(v13:mutbuf)
  v14:u64 = const() {"value":0}
  ret(v14)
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
  v8:u64 = const() {"value":4}
  v9:u64 = const() {"value":2332688681}
  v10:u64 = call(v4,v8,v9) {"function":"f81"}
  ret(v10)
block b2(v6:mutbuf,v7:u64)
  v11:u64 = const() {"value":3}
  v12:bool = compare.eq(v7,v11)
  branch v12 b3(v6) b4(v6,v7)
block b3(v13:mutbuf)
  v17:u64 = const() {"value":4}
  v18:u64 = const() {"value":3406430505}
  v19:u64 = call(v13,v17,v18) {"function":"f81"}
  ret(v19)
block b4(v15:mutbuf,v16:u64)
  v20:u64 = const() {"value":4}
  v21:bool = compare.eq(v16,v20)
  branch v21 b5(v15) b6(v15,v16)
block b5(v22:mutbuf)
  v26:u64 = const() {"value":4}
  v27:u64 = const() {"value":2601155881}
  v28:u64 = call(v22,v26,v27) {"function":"f81"}
  ret(v28)
block b6(v24:mutbuf,v25:u64)
  v29:u64 = const() {"value":5}
  v30:bool = compare.eq(v25,v29)
  branch v30 b7(v24) b8(v24,v25)
block b7(v31:mutbuf)
  v35:u64 = const() {"value":4}
  v36:u64 = const() {"value":2315911465}
  v37:u64 = call(v31,v35,v36) {"function":"f81"}
  ret(v37)
block b8(v33:mutbuf,v34:u64)
  v38:u64 = const() {"value":6}
  v39:bool = compare.eq(v34,v38)
  branch v39 b9(v33) b10(v33,v34)
block b9(v40:mutbuf)
  v44:u64 = const() {"value":4}
  v45:u64 = const() {"value":2852782377}
  v46:u64 = call(v40,v44,v45) {"function":"f81"}
  ret(v46)
block b10(v42:mutbuf,v43:u64)
  v47:u64 = const() {"value":7}
  v48:bool = compare.eq(v43,v47)
  branch v48 b11(v42) b12(v42,v43)
block b11(v49:mutbuf)
  v53:u64 = const() {"value":4}
  v54:u64 = const() {"value":3389653289}
  v55:u64 = call(v49,v53,v54) {"function":"f81"}
  ret(v55)
block b12(v51:mutbuf,v52:u64)
  v56:u64 = const() {"value":8}
  v57:bool = compare.eq(v52,v56)
  branch v57 b13(v51) b14(v51,v52)
block b13(v58:mutbuf)
  v62:u64 = const() {"value":4}
  v63:u64 = const() {"value":2854814697}
  v64:u64 = call(v58,v62,v63) {"function":"f81"}
  ret(v64)
block b14(v60:mutbuf,v61:u64)
  v65:u64 = const() {"value":9}
  v66:bool = compare.eq(v61,v65)
  branch v66 b15(v60) b16(v60,v61)
block b15(v67:mutbuf)
  v71:u64 = const() {"value":4}
  v72:u64 = const() {"value":2315911465}
  v73:u64 = call(v67,v71,v72) {"function":"f81"}
  ret(v73)
block b16(v69:mutbuf,v70:u64)
  v74:u64 = const() {"value":10}
  v75:bool = compare.eq(v70,v74)
  branch v75 b17(v69) b18(v69,v70)
block b17(v76:mutbuf)
  v80:u64 = const() {"value":4}
  v81:u64 = const() {"value":2852782377}
  v82:u64 = call(v76,v80,v81) {"function":"f81"}
  ret(v82)
block b18(v78:mutbuf,v79:u64)
  v83:u64 = const() {"value":11}
  v84:bool = compare.eq(v79,v83)
  branch v84 b19(v78) b20(v78,v79)
block b19(v85:mutbuf)
  v89:u64 = const() {"value":4}
  v90:u64 = const() {"value":1375732009}
  v91:u64 = call(v85,v89,v90) {"function":"f81"}
  ret(v91)
block b20(v87:mutbuf,v88:u64)
  v92:u64 = const() {"value":12}
  v93:bool = compare.eq(v88,v92)
  branch v93 b21(v87) b22(v87,v88)
block b21(v94:mutbuf)
  v98:u64 = const() {"value":4}
  v99:u64 = const() {"value":3943301439}
  v100:u64 = call(v94,v98,v99) {"function":"f81"}
  v101:u64 = const() {"value":446633961}
  v102:u64 = call(v94,v98,v101) {"function":"f81"}
  ret(v102)
block b22(v96:mutbuf,v97:u64)
  v103:u64 = const() {"value":13}
  v104:bool = compare.eq(v97,v103)
  branch v104 b23(v96) b24(v96,v97)
block b23(v105:mutbuf)
  v109:u64 = const() {"value":4}
  v110:u64 = const() {"value":3943301439}
  v111:u64 = call(v105,v109,v110) {"function":"f81"}
  v112:u64 = const() {"value":446629865}
  v113:u64 = call(v105,v109,v112) {"function":"f81"}
  ret(v113)
block b24(v107:mutbuf,v108:u64)
  v114:u64 = const() {"value":14}
  v115:bool = compare.eq(v108,v114)
  branch v115 b25(v107) b26(v107,v108)
block b25(v116:mutbuf)
  v120:u64 = const() {"value":4}
  v121:u64 = const() {"value":3943301439}
  v122:u64 = call(v116,v120,v121) {"function":"f81"}
  v123:u64 = const() {"value":446638057}
  v124:u64 = call(v116,v120,v123) {"function":"f81"}
  ret(v124)
block b26(v118:mutbuf,v119:u64)
  v125:u64 = const() {"value":15}
  v126:bool = compare.eq(v119,v125)
  branch v126 b27(v118) b28(v118,v119)
block b27(v127:mutbuf)
  v131:u64 = const() {"value":4}
  v132:u64 = const() {"value":3943301439}
  v133:u64 = call(v127,v131,v132) {"function":"f81"}
  v134:u64 = const() {"value":446662633}
  v135:u64 = call(v127,v131,v134) {"function":"f81"}
  ret(v135)
block b28(v129:mutbuf,v130:u64)
  v136:u64 = const() {"value":16}
  v137:bool = compare.eq(v130,v136)
  branch v137 b29(v129) b30(v129,v130)
block b29(v138:mutbuf)
  v142:u64 = const() {"value":4}
  v143:u64 = const() {"value":3943301439}
  v144:u64 = call(v138,v142,v143) {"function":"f81"}
  v145:u64 = const() {"value":446666729}
  v146:u64 = call(v138,v142,v145) {"function":"f81"}
  ret(v146)
block b30(v140:mutbuf,v141:u64)
  v147:u64 = const() {"value":17}
  v148:bool = compare.eq(v141,v147)
  branch v148 b31(v140) b32(v140)
block b31(v149:mutbuf)
  v153:u64 = const() {"value":4}
  v154:u64 = const() {"value":3943301439}
  v155:u64 = call(v149,v153,v154) {"function":"f81"}
  v156:u64 = const() {"value":446642153}
  v157:u64 = call(v149,v153,v156) {"function":"f81"}
  ret(v157)
block b32(v151:mutbuf)
  v158:u64 = const() {"value":4}
  v159:u64 = const() {"value":4043309375}
  v160:u64 = call(v151,v158,v159) {"function":"f81"}
  v161:u64 = const() {"value":2592805193}
  v162:u64 = call(v151,v158,v161) {"function":"f81"}
  ret(v162)
end
fn f114(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f115(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f116(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u32) effects(read,write,trap) entry(b0)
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
  v17:u64 = call(v0,v16) {"function":"f119"}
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
  v106:u64 = call(v94,v95,v96,v105) {"function":"f115"}
  v107:u64 = const() {"value":1}
  v108:u64 = const() {"value":6}
  v109:u64 = const() {"value":64}
  v110:u64 = const() {"value":0}
  v111:u64 = const() {"value":16}
  v112:u64 = call(v94,v103,v107,v107,v107,v108,v109,v99,v110,v111,v110) {"function":"f117"}
  v113:u64 = const() {"value":2}
  v114:u64 = const() {"value":7}
  v115:u64 = const() {"value":3}
  v116:u64 = const() {"value":32}
  v117:u64 = int.shl.checked(v107,v116)
  v118:u64 = bit.or(v115,v117)
  v119:u64 = const() {"value":8}
  v120:u64 = const() {"value":24}
  v121:u64 = call(v94,v103,v113,v114,v104,v110,v100,v110,v118,v119,v120) {"function":"f117"}
  v122:u64 = const() {"value":18}
  v123:u64 = const() {"value":96}
  v124:u64 = int.shl.checked(v115,v116)
  v125:u64 = bit.or(v104,v124)
  v126:u64 = call(v94,v103,v115,v122,v113,v110,v100,v123,v125,v119,v120) {"function":"f117"}
  v127:u64 = const() {"value":26}
  v128:u64 = const() {"value":5}
  v129:u64 = call(v95,v96) {"function":"f15"}
  v130:u64 = int.add.wrap(v128,v129)
  v131:u64 = call(v94,v103,v104,v127,v115,v110,v101,v130,v110,v107,v110) {"function":"f117"}
  v132:u64 = const() {"value":34}
  v133:u64 = const() {"value":60}
  v134:u64 = call(v94,v103,v128,v132,v115,v110,v102,v133,v110,v107,v110) {"function":"f117"}
  v135:u64 = const() {"value":44}
  v136:u64 = int.add.wrap(v102,v133)
  v137:u64 = call(v94,v103,v108,v135,v107,v110,v136,v110,v110,v107,v110) {"function":"f117"}
  v138:u64 = const() {"value":448}
  v139:u64 = int.add.wrap(v103,v138)
  v140:u32 = int.cast(v139) {"mode":"wrap"}
  ret(v140)
end
fn f117(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64,v8:u64,v9:u64,v10:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f118(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64) -> (u32) effects(read,write,trap) entry(b0)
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
  v109:u64 = call(v0,v1,v2,v108) {"function":"f115"}
  v110:u64 = call(v1,v2) {"function":"f15"}
  v111:u64 = int.add.wrap(v13,v110)
  v112:u64 = int.add.wrap(v111,v82)
  v113:u32 = int.cast(v112) {"mode":"wrap"}
  ret(v113)
end
fn f119(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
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
