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
  v468:u64 = const() {"value":2}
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
  v528:u64 = const() {"value":10}
  v529:bool = compare.ne(v527,v528)
  branch v529 b45(v509,v510,v511) b46(v509,v510,v511,v512,v516,v517)
block b45(v530:readbuf,v531:mutbuf,v532:mutbuf)
  v552:u64 = const() {"value":4294967295}
  v553:u32 = int.cast(v552) {"mode":"wrap"}
  ret(v553)
block b46(v541:readbuf,v542:mutbuf,v543:mutbuf,v544:u64,v548:u64,v549:u64)
  v554:u64 = const() {"value":32}
  v555:u64 = call(v543,v548,v554) {"function":"f17"}
  v556:u64 = const() {"value":64}
  v557:u64 = call(v543,v548,v556) {"function":"f17"}
  v558:u64 = call(v543,v555) {"function":"f15"}
  v559:u64 = const() {"value":0}
  v560:bool = compare.eq(v558,v559)
  branch v560 b48(v541,v542,v543,v544,v548,v549,v555,v557,v560) b47(v541,v542,v543,v544,v548,v549,v555,v557)
block b47(v561:readbuf,v562:mutbuf,v563:mutbuf,v564:u64,v568:u64,v569:u64,v572:u64,v573:u64)
  v589:u64 = call(v563,v572) {"function":"f15"}
  v590:u64 = const() {"value":5}
  v591:bool = compare.gt(v589,v590)
  jump b48(v561,v562,v563,v564,v568,v569,v572,v573,v591)
block b48(v575:readbuf,v576:mutbuf,v577:mutbuf,v578:u64,v582:u64,v583:u64,v586:u64,v587:u64,v588:bool)
  branch v588 b50(v575,v576,v577,v578,v582,v583,v586,v587,v588) b49(v575,v576,v577,v578,v582,v583,v586,v587)
block b49(v592:readbuf,v593:mutbuf,v594:mutbuf,v595:u64,v599:u64,v600:u64,v603:u64,v604:u64)
  v620:u64 = call(v594,v604) {"function":"f15"}
  v621:u64 = const() {"value":1}
  v622:bool = compare.ne(v620,v621)
  jump b50(v592,v593,v594,v595,v599,v600,v603,v604,v622)
block b50(v606:readbuf,v607:mutbuf,v608:mutbuf,v609:u64,v613:u64,v614:u64,v617:u64,v618:u64,v619:bool)
  branch v619 b52(v606,v607,v608,v609,v613,v614,v617,v619) b51(v606,v607,v608,v609,v613,v614,v617,v618)
block b51(v623:readbuf,v624:mutbuf,v625:mutbuf,v626:u64,v630:u64,v631:u64,v634:u64,v635:u64)
  v651:u64 = call(v625,v635) {"function":"f16"}
  v652:u64 = call(v625,v651) {"function":"f22"}
  v653:u64 = const() {"value":7}
  v654:bool = compare.ne(v652,v653)
  jump b52(v623,v624,v625,v626,v630,v631,v634,v654)
block b52(v637:readbuf,v638:mutbuf,v639:mutbuf,v640:u64,v644:u64,v645:u64,v648:u64,v650:bool)
  branch v650 b53(v637,v638,v639) b54(v637,v638,v639,v640,v644,v645,v648)
block b53(v655:readbuf,v656:mutbuf,v657:mutbuf)
  v681:u64 = const() {"value":4294967295}
  v682:u32 = int.cast(v681) {"mode":"wrap"}
  ret(v682)
block b54(v668:readbuf,v669:mutbuf,v670:mutbuf,v671:u64,v675:u64,v676:u64,v679:u64)
  v683:u64 = call(v670,v679) {"function":"f16"}
  v684:u64 = call(v670,v683) {"function":"f46"}
  v685:u64 = const() {"value":15}
  v686:bool = compare.ne(v684,v685)
  branch v686 b55(v668,v669,v670) b56(v668,v669,v670,v671,v675,v676,v679)
block b55(v687:readbuf,v688:mutbuf,v689:mutbuf)
  v713:u64 = const() {"value":4294967295}
  v714:u32 = int.cast(v713) {"mode":"wrap"}
  ret(v714)
block b56(v700:readbuf,v701:mutbuf,v702:mutbuf,v703:u64,v707:u64,v708:u64,v711:u64)
  v715:u64 = call(v702,v711) {"function":"f16"}
  v716:u64 = call(v702,v715) {"function":"f26"}
  jump b57(v700,v701,v702,v703,v707,v708,v716)
block b57(v717:readbuf,v718:mutbuf,v719:mutbuf,v720:u64,v724:u64,v725:u64,v730:u64)
  v731:u64 = const() {"value":18446744073709551615}
  v732:bool = compare.ne(v730,v731)
  branch v732 b58(v717,v718,v719,v720,v724,v725,v730) b59(v717,v718,v719,v720,v724,v725)
block b58(v733:readbuf,v734:mutbuf,v735:mutbuf,v736:u64,v740:u64,v741:u64,v746:u64)
  v761:u64 = call(v735,v746) {"function":"f46"}
  v762:u64 = const() {"value":7}
  v763:bool = compare.ne(v761,v762)
  branch v763 b60(v733,v734,v735) b61(v733,v734,v735,v736,v740,v741,v746)
block b59(v747:readbuf,v748:mutbuf,v749:mutbuf,v750:u64,v754:u64,v755:u64)
  v795:u64 = const() {"value":512}
  v796:u64 = call(v749,v754,v795) {"function":"f17"}
  v797:u64 = call(v749,v796) {"function":"f15"}
  v798:u64 = const() {"value":16}
  v799:bool = compare.gt(v797,v798)
  branch v799 b63(v747,v748,v749,v750,v754,v755,v796,v799) b62(v747,v748,v749,v750,v754,v755,v796)
block b60(v764:readbuf,v765:mutbuf,v766:mutbuf)
  v792:u64 = const() {"value":4294967295}
  v793:u32 = int.cast(v792) {"mode":"wrap"}
  ret(v793)
block b61(v778:readbuf,v779:mutbuf,v780:mutbuf,v781:u64,v785:u64,v786:u64,v791:u64)
  v794:u64 = call(v780,v791) {"function":"f26"}
  jump b57(v778,v779,v780,v781,v785,v786,v794)
block b62(v800:readbuf,v801:mutbuf,v802:mutbuf,v803:u64,v807:u64,v808:u64,v814:u64)
  v832:u64 = call(v802,v801,v814) {"function":"f77"}
  v833:u64 = const() {"value":0}
  v834:bool = compare.eq(v832,v833)
  jump b63(v800,v801,v802,v803,v807,v808,v814,v834)
block b63(v816:readbuf,v817:mutbuf,v818:mutbuf,v819:u64,v823:u64,v824:u64,v830:u64,v831:bool)
  branch v831 b64(v816,v817,v818) b65(v816,v817,v818,v819,v823,v824,v830)
block b64(v835:readbuf,v836:mutbuf,v837:mutbuf)
  v865:u64 = const() {"value":4294967295}
  v866:u32 = int.cast(v865) {"mode":"wrap"}
  ret(v866)
block b65(v850:readbuf,v851:mutbuf,v852:mutbuf,v853:u64,v857:u64,v858:u64,v864:u64)
  v867:u64 = const() {"value":983040}
  v868:u64 = const() {"value":65536}
  v869:u64 = const() {"value":0}
  v870:usize = int.cast(v867) {"mode":"wrap"}
  v871:usize = int.cast(v868) {"mode":"wrap"}
  v872:u8 = int.cast(v869) {"mode":"wrap"}
  _ = buffer.fill_range(v851,v870,v871,v872)
  v873:u64 = const() {"value":985088}
  v874:u64 = call(v851,v867,v873) {"function":"f41"}
  v875:u64 = const() {"value":983072}
  v876:u64 = call(v851,v875,v869) {"function":"f41"}
  v877:u64 = const() {"value":983048}
  v878:u64 = const() {"value":749625271110744184}
  v879:bool = compare.eq(v853,v878)
  v880:u64 = const() {"value":1}
  v881:u64 = select(v879,v880,v869)
  v882:u64 = call(v851,v877,v881) {"function":"f41"}
  v883:u64 = const() {"value":256}
  v884:u64 = call(v852,v857,v883) {"function":"f17"}
  v885:u64 = const() {"value":2}
  v886:u64 = call(v852,v851,v884,v885,v869,v869) {"function":"f13"}
  v887:u64 = const() {"value":32}
  v888:u64 = call(v851,v887) {"function":"f40"}
  v889:u64 = int.mul.wrap(v886,v887)
  v890:u64 = int.add.wrap(v888,v889)
  v891:u64 = call(v851,v890) {"function":"f40"}
  v892:u64 = call(v852,v851,v891) {"function":"f83"}
  v893:bool = compare.ne(v886,v869)
  branch v893 b66(v850,v851,v852,v853,v858,v864,v886) b68(v850,v851,v852,v853,v858,v864)
block b66(v894:readbuf,v895:mutbuf,v896:mutbuf,v897:u64,v902:u64,v908:u64,v909:u64)
  v926:u64 = call(v895,v909) {"function":"f87"}
  jump b68(v894,v895,v896,v897,v902,v908)
block b68(v927:readbuf,v928:mutbuf,v929:mutbuf,v930:u64,v935:u64,v941:u64)
  v943:u64 = call(v929,v941) {"function":"f16"}
  v944:u64 = const() {"value":0}
  jump b69(v927,v928,v929,v930,v935,v941,v943,v944)
block b69(v945:readbuf,v946:mutbuf,v947:mutbuf,v948:u64,v953:u64,v959:u64,v961:u64,v962:u64)
  v963:u64 = const() {"value":18446744073709551615}
  v964:bool = compare.ne(v961,v963)
  branch v964 b70(v945,v946,v947,v948,v953,v959,v961,v962) b71(v945,v946,v947,v948,v953,v959)
block b70(v965:readbuf,v966:mutbuf,v967:mutbuf,v968:u64,v973:u64,v979:u64,v981:u64,v982:u64)
  v1001:u64 = const() {"value":983168}
  v1002:u64 = const() {"value":8}
  v1003:u64 = int.mul.wrap(v982,v1002)
  v1004:u64 = int.add.wrap(v1001,v1003)
  v1005:u64 = const() {"value":983040}
  v1006:u64 = call(v966,v1005) {"function":"f40"}
  v1007:u64 = call(v966,v1004,v1006) {"function":"f41"}
  v1008:u64 = const() {"value":4096}
  v1009:u64 = call(v967,v981,v1008) {"function":"f17"}
  v1010:u64 = call(v967,v1009) {"function":"f16"}
  jump b72(v965,v966,v967,v968,v973,v979,v981,v982,v1010)
block b71(v983:readbuf,v984:mutbuf,v985:mutbuf,v986:u64,v991:u64,v997:u64)
  v1162:u64 = const() {"value":983040}
  v1163:u64 = call(v984,v1162) {"function":"f40"}
  v1164:u64 = const() {"value":983072}
  v1165:u64 = call(v984,v1164) {"function":"f40"}
  v1166:u64 = const() {"value":0}
  v1167:bool = compare.eq(v1165,v1166)
  branch v1167 b80(v983,v984,v985,v986,v991,v997,v1163,v1167) b79(v983,v984,v985,v986,v991,v997,v1163)
block b72(v1011:readbuf,v1012:mutbuf,v1013:mutbuf,v1014:u64,v1019:u64,v1025:u64,v1027:u64,v1028:u64,v1029:u64)
  v1030:u64 = const() {"value":18446744073709551615}
  v1031:bool = compare.ne(v1029,v1030)
  branch v1031 b73(v1011,v1012,v1013,v1014,v1019,v1025,v1027,v1028,v1029) b74(v1011,v1012,v1013,v1014,v1019,v1025,v1027,v1028)
block b73(v1032:readbuf,v1033:mutbuf,v1034:mutbuf,v1035:u64,v1040:u64,v1046:u64,v1048:u64,v1049:u64,v1050:u64)
  v1070:u64 = call(v1032,v1034,v1033,v1050) {"function":"f86"}
  v1071:u64 = const() {"value":0}
  v1072:bool = compare.eq(v1070,v1071)
  branch v1072 b75(v1032,v1033,v1034) b76(v1032,v1033,v1034,v1035,v1040,v1046,v1048,v1049,v1050)
block b74(v1051:readbuf,v1052:mutbuf,v1053:mutbuf,v1054:u64,v1059:u64,v1065:u64,v1067:u64,v1068:u64)
  v1114:u64 = const() {"value":8192}
  v1115:u64 = call(v1053,v1067,v1114) {"function":"f17"}
  v1116:u64 = call(v1053,v1052,v1115) {"function":"f90"}
  v1117:u64 = const() {"value":0}
  v1118:bool = compare.eq(v1116,v1117)
  branch v1118 b77(v1051,v1052,v1053) b78(v1051,v1052,v1053,v1054,v1059,v1065,v1067,v1068)
block b75(v1073:readbuf,v1074:mutbuf,v1075:mutbuf)
  v1111:u64 = const() {"value":4294967295}
  v1112:u32 = int.cast(v1111) {"mode":"wrap"}
  ret(v1112)
block b76(v1092:readbuf,v1093:mutbuf,v1094:mutbuf,v1095:u64,v1100:u64,v1106:u64,v1108:u64,v1109:u64,v1110:u64)
  v1113:u64 = call(v1094,v1110) {"function":"f26"}
  jump b72(v1092,v1093,v1094,v1095,v1100,v1106,v1108,v1109,v1113)
block b77(v1119:readbuf,v1120:mutbuf,v1121:mutbuf)
  v1157:u64 = const() {"value":4294967295}
  v1158:u32 = int.cast(v1157) {"mode":"wrap"}
  ret(v1158)
block b78(v1138:readbuf,v1139:mutbuf,v1140:mutbuf,v1141:u64,v1146:u64,v1152:u64,v1154:u64,v1155:u64)
  v1159:u64 = const() {"value":1}
  v1160:u64 = int.add.wrap(v1155,v1159)
  v1161:u64 = call(v1140,v1154) {"function":"f26"}
  jump b69(v1138,v1139,v1140,v1141,v1146,v1152,v1161,v1160)
block b79(v1168:readbuf,v1169:mutbuf,v1170:mutbuf,v1171:u64,v1176:u64,v1182:u64,v1186:u64)
  v1208:u64 = const() {"value":983064}
  v1209:u64 = call(v1169,v1208) {"function":"f40"}
  v1210:u64 = const() {"value":0}
  v1211:bool = compare.ne(v1209,v1210)
  jump b80(v1168,v1169,v1170,v1171,v1176,v1182,v1186,v1211)
block b80(v1188:readbuf,v1189:mutbuf,v1190:mutbuf,v1191:u64,v1196:u64,v1202:u64,v1206:u64,v1207:bool)
  branch v1207 b82(v1188,v1189,v1190,v1191,v1196,v1202,v1206,v1207) b81(v1188,v1189,v1190,v1191,v1196,v1202,v1206)
block b81(v1212:readbuf,v1213:mutbuf,v1214:mutbuf,v1215:u64,v1220:u64,v1226:u64,v1230:u64)
  v1252:u64 = const() {"value":985088}
  v1253:bool = compare.le(v1230,v1252)
  jump b82(v1212,v1213,v1214,v1215,v1220,v1226,v1230,v1253)
block b82(v1232:readbuf,v1233:mutbuf,v1234:mutbuf,v1235:u64,v1240:u64,v1246:u64,v1250:u64,v1251:bool)
  branch v1251 b84(v1232,v1233,v1234,v1235,v1240,v1246,v1250,v1251) b83(v1232,v1233,v1234,v1235,v1240,v1246,v1250)
block b83(v1254:readbuf,v1255:mutbuf,v1256:mutbuf,v1257:u64,v1262:u64,v1268:u64,v1272:u64)
  v1294:u64 = const() {"value":985088}
  v1295:u64 = const() {"value":8192}
  v1296:u64 = int.add.wrap(v1294,v1295)
  v1297:bool = compare.gt(v1272,v1296)
  jump b84(v1254,v1255,v1256,v1257,v1262,v1268,v1272,v1297)
block b84(v1274:readbuf,v1275:mutbuf,v1276:mutbuf,v1277:u64,v1282:u64,v1288:u64,v1292:u64,v1293:bool)
  branch v1293 b85(v1274,v1275,v1276) b86(v1274,v1275,v1276,v1277,v1282,v1288,v1292)
block b85(v1298:readbuf,v1299:mutbuf,v1300:mutbuf)
  v1336:u64 = const() {"value":4294967295}
  v1337:u32 = int.cast(v1336) {"mode":"wrap"}
  ret(v1337)
block b86(v1317:readbuf,v1318:mutbuf,v1319:mutbuf,v1320:u64,v1325:u64,v1331:u64,v1335:u64)
  v1338:u64 = const() {"value":749625271110744184}
  v1339:bool = compare.ne(v1320,v1338)
  v1340:u64 = const() {"value":985088}
  v1341:u64 = const() {"value":4096}
  v1342:u64 = int.add.wrap(v1340,v1341)
  v1343:bool = compare.gt(v1335,v1342)
  v1344:bool = bool.and(v1339,v1343)
  branch v1344 b87(v1317,v1318,v1319) b88(v1317,v1318,v1319,v1320,v1325,v1331,v1335)
block b87(v1345:readbuf,v1346:mutbuf,v1347:mutbuf)
  v1383:u64 = const() {"value":4294967295}
  v1384:u32 = int.cast(v1383) {"mode":"wrap"}
  ret(v1384)
block b88(v1364:readbuf,v1365:mutbuf,v1366:mutbuf,v1367:u64,v1372:u64,v1378:u64,v1382:u64)
  v1385:u64 = call(v1366,v1378) {"function":"f15"}
  v1386:u64 = call(v1365,v1385) {"function":"f88"}
  v1387:u64 = const() {"value":0}
  v1388:bool = compare.eq(v1386,v1387)
  branch v1388 b89(v1364,v1365,v1366) b90(v1364,v1365,v1366,v1367,v1372,v1382)
block b89(v1389:readbuf,v1390:mutbuf,v1391:mutbuf)
  v1427:u64 = const() {"value":4294967295}
  v1428:u32 = int.cast(v1427) {"mode":"wrap"}
  ret(v1428)
block b90(v1408:readbuf,v1409:mutbuf,v1410:mutbuf,v1411:u64,v1416:u64,v1426:u64)
  v1429:u64 = const() {"value":0}
  v1430:u64 = const() {"value":16384}
  v1431:usize = int.cast(v1429) {"mode":"wrap"}
  v1432:usize = int.cast(v1430) {"mode":"wrap"}
  v1433:u8 = int.cast(v1429) {"mode":"wrap"}
  _ = buffer.fill_range(v1409,v1431,v1432,v1433)
  v1434:u64 = const() {"value":734985536051306861}
  v1435:bool = compare.eq(v1411,v1434)
  v1436:u64 = const() {"value":734137549554151273}
  v1437:bool = compare.eq(v1411,v1436)
  v1438:bool = bool.or(v1435,v1437)
  v1439:u64 = const() {"value":320}
  v1440:u64 = const() {"value":64}
  v1441:u64 = select(v1438,v1439,v1440)
  jump b91(v1408,v1409,v1410,v1411,v1416,v1426,v1438,v1441,v1429)
block b91(v1442:readbuf,v1443:mutbuf,v1444:mutbuf,v1445:u64,v1450:u64,v1460:u64,v1461:bool,v1462:u64,v1463:u64)
  v1464:u64 = const() {"value":985088}
  v1465:u64 = int.sub.wrap(v1460,v1464)
  v1466:bool = compare.lt(v1463,v1465)
  branch v1466 b92(v1442,v1443,v1444,v1445,v1450,v1460,v1461,v1462,v1463) b93(v1442,v1443,v1444,v1445,v1450,v1461,v1462,v1463)
block b92(v1467:readbuf,v1468:mutbuf,v1469:mutbuf,v1470:u64,v1475:u64,v1485:u64,v1486:bool,v1487:u64,v1488:u64)
  v1511:u64 = int.add.wrap(v1487,v1488)
  v1512:u64 = const() {"value":985088}
  v1513:u64 = int.add.wrap(v1512,v1488)
  v1514:usize = int.cast(v1513) {"mode":"wrap"}
  v1515:u8 = buffer.load(v1468,v1514)
  v1516:u64 = int.cast(v1515) {"mode":"wrap"}
  v1517:usize = int.cast(v1511) {"mode":"wrap"}
  v1518:u8 = int.cast(v1516) {"mode":"wrap"}
  _ = buffer.store(v1468,v1517,v1518)
  v1519:u64 = const() {"value":1}
  v1520:u64 = int.add.wrap(v1488,v1519)
  jump b91(v1467,v1468,v1469,v1470,v1475,v1485,v1486,v1487,v1520)
block b93(v1489:readbuf,v1490:mutbuf,v1491:mutbuf,v1492:u64,v1497:u64,v1508:bool,v1509:u64,v1510:u64)
  branch v1508 b94(v1489,v1490,v1491,v1492,v1497,v1509,v1510) b95(v1489,v1490,v1491,v1492,v1497,v1509,v1510)
block b94(v1521:readbuf,v1522:mutbuf,v1523:mutbuf,v1524:u64,v1529:u64,v1541:u64,v1542:u64)
  v1565:u64 = int.add.wrap(v1541,v1542)
  v1566:u64 = const() {"value":734985536051306861}
  v1567:bool = compare.eq(v1524,v1566)
  v1568:u64 = const() {"value":1}
  v1569:u64 = const() {"value":2}
  v1570:u64 = select(v1567,v1568,v1569)
  v1571:u64 = const() {"value":13}
  v1572:u64 = const() {"value":16}
  v1573:u64 = select(v1567,v1571,v1572)
  v1574:u32 = call(v1522,v1523,v1529,v1565,v1570,v1573) {"function":"f97"}
  ret(v1574)
block b95(v1543:readbuf,v1544:mutbuf,v1545:mutbuf,v1546:u64,v1551:u64,v1563:u64,v1564:u64)
  v1575:u64 = int.add.wrap(v1563,v1564)
  v1576:u64 = const() {"value":749625271110744184}
  v1577:bool = compare.eq(v1546,v1576)
  v1578:u64 = const() {"value":62}
  v1579:u64 = const() {"value":183}
  v1580:u64 = select(v1577,v1578,v1579)
  v1581:u32 = call(v1544,v1545,v1551,v1575,v1580) {"function":"f95"}
  ret(v1581)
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
  v429:u64 = const() {"value":1}
  ret(v429)
block b4(v31:mutbuf,v32:mutbuf)
  v45:u64 = const() {"value":0}
  ret(v45)
block b5(v38:mutbuf,v39:mutbuf,v41:u64,v42:u64,v43:u64,v44:u64)
  v46:u64 = call(v38,v44) {"function":"f16"}
  v47:u64 = const() {"value":0}
  jump b6(v38,v39,v41,v42,v43,v46,v47)
block b6(v48:mutbuf,v49:mutbuf,v51:u64,v52:u64,v53:u64,v55:u64,v56:u64)
  v57:u64 = const() {"value":18446744073709551615}
  v58:bool = compare.ne(v55,v57)
  branch v58 b7(v48,v49,v51,v52,v53,v55,v56) b8(v48,v49,v51,v52,v53)
block b7(v59:mutbuf,v60:mutbuf,v62:u64,v63:u64,v64:u64,v66:u64,v67:u64)
  v77:u64 = call(v59,v66) {"function":"f46"}
  v78:u64 = const() {"value":15}
  v79:bool = compare.eq(v77,v78)
  branch v79 b9(v59,v60,v62,v63,v64,v66,v67) b10(v59,v60,v62,v63,v64,v66,v67,v77)
block b8(v68:mutbuf,v69:mutbuf,v71:u64,v72:u64,v73:u64)
  v165:u64 = const() {"value":4096}
  v166:u64 = call(v68,v73,v165) {"function":"f17"}
  v167:u64 = call(v68,v166) {"function":"f16"}
  jump b16(v68,v69,v71,v72,v73,v167)
block b9(v80:mutbuf,v81:mutbuf,v83:u64,v84:u64,v85:u64,v87:u64,v88:u64)
  v100:u64 = const() {"value":1}
  v101:u64 = int.add.wrap(v88,v100)
  v102:bool = compare.gt(v101,v100)
  branch v102 b11(v80,v81) b15(v80,v81,v83,v84,v85,v87,v101)
block b10(v90:mutbuf,v91:mutbuf,v93:u64,v94:u64,v95:u64,v97:u64,v98:u64,v99:u64)
  v124:u64 = call(v99) {"function":"f78"}
  v125:u64 = const() {"value":0}
  v126:bool = compare.eq(v124,v125)
  branch v126 b13(v90,v91) b15(v90,v91,v93,v94,v95,v97,v98)
block b11(v103:mutbuf,v104:mutbuf)
  v123:u64 = const() {"value":0}
  ret(v123)
block b13(v127:mutbuf,v128:mutbuf)
  v147:u64 = const() {"value":0}
  ret(v147)
block b15(v148:mutbuf,v149:mutbuf,v151:u64,v152:u64,v153:u64,v155:u64,v156:u64)
  v158:u64 = call(v149,v155) {"function":"f43"}
  v159:u64 = const() {"value":96}
  v160:u64 = int.add.wrap(v158,v159)
  v161:u64 = call(v149,v160,v151) {"function":"f41"}
  v162:u64 = const() {"value":1}
  v163:u64 = int.add.wrap(v151,v162)
  v164:u64 = call(v148,v155) {"function":"f26"}
  jump b6(v148,v149,v163,v152,v153,v164,v156)
block b16(v168:mutbuf,v169:mutbuf,v171:u64,v172:u64,v173:u64,v177:u64)
  v178:u64 = const() {"value":18446744073709551615}
  v179:bool = compare.ne(v177,v178)
  branch v179 b17(v168,v169,v171,v172,v173,v177) b18(v168,v169,v171,v172,v173)
block b17(v180:mutbuf,v181:mutbuf,v183:u64,v184:u64,v185:u64,v189:u64)
  v200:u64 = const() {"value":65536}
  v201:u64 = call(v180,v189,v200) {"function":"f17"}
  v202:u64 = call(v180,v201) {"function":"f15"}
  v203:u64 = const() {"value":1}
  v204:bool = compare.ne(v202,v203)
  branch v204 b19(v180,v181) b20(v180,v181,v183,v184,v185,v189,v201)
block b18(v190:mutbuf,v191:mutbuf,v193:u64,v194:u64,v195:u64)
  v267:u64 = const() {"value":8192}
  v268:u64 = call(v190,v195,v267) {"function":"f17"}
  v269:u64 = const() {"value":16384}
  v270:u64 = call(v190,v268,v269) {"function":"f17"}
  v271:u64 = const() {"value":4}
  v272:u64 = const() {"value":1886221674}
  v273:u64 = const() {"value":0}
  v274:u64 = call(v190,v270,v271,v272,v273,v273) {"function":"f20"}
  v275:bool = compare.ne(v274,v273)
  branch v275 b23(v190,v191,v193,v194,v195,v268) b24(v190,v191,v193,v194,v195,v268,v270)
block b19(v205:mutbuf,v206:mutbuf)
  v227:u64 = const() {"value":0}
  ret(v227)
block b20(v216:mutbuf,v217:mutbuf,v219:u64,v220:u64,v221:u64,v225:u64,v226:u64)
  v228:u64 = call(v216,v226) {"function":"f16"}
  v229:u64 = call(v216,v228) {"function":"f46"}
  v230:u64 = call(v229) {"function":"f78"}
  v231:u64 = const() {"value":0}
  v232:bool = compare.eq(v230,v231)
  branch v232 b21(v216,v217) b22(v216,v217,v219,v220,v221,v225,v228)
block b21(v233:mutbuf,v234:mutbuf)
  v259:u64 = const() {"value":0}
  ret(v259)
block b22(v246:mutbuf,v247:mutbuf,v249:u64,v250:u64,v251:u64,v255:u64,v257:u64)
  v260:u64 = call(v247,v257) {"function":"f43"}
  v261:u64 = const() {"value":96}
  v262:u64 = int.add.wrap(v260,v261)
  v263:u64 = call(v247,v262,v249) {"function":"f41"}
  v264:u64 = const() {"value":1}
  v265:u64 = int.add.wrap(v249,v264)
  v266:u64 = call(v246,v255) {"function":"f26"}
  jump b16(v246,v247,v265,v250,v251,v266)
block b23(v276:mutbuf,v277:mutbuf,v279:u64,v280:u64,v281:u64,v286:u64)
  v300:u64 = const() {"value":32768}
  v301:u64 = call(v276,v286,v300) {"function":"f17"}
  v302:u64 = call(v276,v301) {"function":"f15"}
  v303:u64 = int.add.wrap(v280,v302)
  jump b30(v276,v277,v279,v303,v281)
block b24(v288:mutbuf,v289:mutbuf,v291:u64,v292:u64,v293:u64,v298:u64,v299:u64)
  v304:u64 = const() {"value":6}
  v305:u64 = const() {"value":114776262931042}
  v306:u64 = const() {"value":0}
  v307:u64 = call(v288,v299,v304,v305,v306,v306) {"function":"f20"}
  v308:bool = compare.ne(v307,v306)
  branch v308 b25(v288,v289,v291,v292,v293,v298) b26(v288,v289,v291,v292,v293,v299)
block b25(v309:mutbuf,v310:mutbuf,v312:u64,v313:u64,v314:u64,v319:u64)
  v333:u64 = const() {"value":2097152}
  v334:u64 = call(v309,v319,v333) {"function":"f17"}
  v335:u64 = const() {"value":32768}
  v336:u64 = call(v309,v334,v335) {"function":"f17"}
  v337:u64 = call(v309,v336) {"function":"f15"}
  v338:u64 = int.add.wrap(v313,v337)
  v339:u64 = const() {"value":4194304}
  v340:u64 = call(v309,v319,v339) {"function":"f17"}
  v341:u64 = call(v309,v340,v335) {"function":"f17"}
  v342:u64 = call(v309,v341) {"function":"f15"}
  v343:u64 = int.add.wrap(v338,v342)
  jump b30(v309,v310,v312,v343,v314)
block b26(v321:mutbuf,v322:mutbuf,v324:u64,v325:u64,v326:u64,v332:u64)
  v344:u64 = const() {"value":3}
  v345:u64 = const() {"value":7628146}
  v346:u64 = const() {"value":0}
  v347:u64 = call(v321,v332,v344,v345,v346,v346) {"function":"f20"}
  v348:bool = compare.eq(v347,v346)
  branch v348 b27(v321,v322) b30(v321,v322,v324,v325,v326)
block b27(v349:mutbuf,v350:mutbuf)
  v373:u64 = const() {"value":0}
  ret(v373)
block b30(v386:mutbuf,v387:mutbuf,v389:u64,v390:u64,v391:u64)
  v398:u64 = const() {"value":144}
  v399:bool = compare.gt(v389,v398)
  v400:u64 = const() {"value":40}
  v401:bool = compare.gt(v390,v400)
  v402:bool = bool.or(v399,v401)
  branch v402 b31(v386,v387) b32(v386,v387,v389,v390,v391)
block b31(v403:mutbuf,v404:mutbuf)
  v427:u64 = const() {"value":0}
  ret(v427)
block b32(v415:mutbuf,v416:mutbuf,v418:u64,v419:u64,v420:u64)
  v428:u64 = call(v415,v420) {"function":"f26"}
  jump b1(v415,v416,v418,v419,v428)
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
  v3:u64 = const() {"value":983048}
  v4:u64 = call(v1,v3) {"function":"f40"}
  v5:u64 = const() {"value":0}
  v6:bool = compare.ne(v4,v5)
  branch v6 b1(v0,v1,v2,v4) b2(v0,v1,v2,v4)
block b1(v7:mutbuf,v8:mutbuf,v9:u64,v10:u64)
  v15:u64 = const() {"value":7}
  v16:u64 = const() {"value":1099511529800}
  v17:u64 = call(v8,v15,v16) {"function":"f81"}
  v18:u64 = const() {"value":2}
  v19:u64 = const() {"value":2678}
  v20:u64 = call(v8,v18,v19) {"function":"f81"}
  v21:u64 = const() {"value":5}
  v22:u64 = const() {"value":440}
  v23:u64 = call(v8,v21,v22) {"function":"f81"}
  v24:u64 = const() {"value":838070223176}
  v25:u64 = call(v8,v21,v24) {"function":"f81"}
  v26:u64 = const() {"value":143696233800}
  v27:u64 = call(v8,v21,v26) {"function":"f81"}
  v28:u64 = const() {"value":44929353032}
  v29:u64 = call(v8,v21,v28) {"function":"f81"}
  v30:u64 = const() {"value":696}
  v31:u64 = call(v8,v21,v30) {"function":"f81"}
  v32:u64 = call(v8,v21,v24) {"function":"f81"}
  v33:u64 = const() {"value":8}
  v34:u64 = const() {"value":753209451010885960}
  v35:u64 = call(v8,v33,v34) {"function":"f81"}
  v36:u64 = const() {"value":952}
  v37:u64 = call(v8,v21,v36) {"function":"f81"}
  v38:u64 = call(v8,v21,v24) {"function":"f81"}
  v39:u64 = const() {"value":19342852424}
  v40:u64 = call(v8,v15,v39) {"function":"f81"}
  jump b3(v7,v8,v9,v10)
block b2(v11:mutbuf,v12:mutbuf,v13:u64,v14:u64)
  v41:u64 = const() {"value":4}
  v42:u64 = const() {"value":3533701097}
  v43:u64 = call(v12,v41,v42) {"function":"f81"}
  v44:u64 = const() {"value":3943235647}
  v45:u64 = call(v12,v41,v44) {"function":"f81"}
  v46:u64 = const() {"value":1409286249}
  v47:u64 = call(v12,v41,v46) {"function":"f81"}
  v48:u64 = const() {"value":3535798304}
  v49:u64 = call(v12,v41,v48) {"function":"f81"}
  v50:u64 = const() {"value":3596551104}
  v51:u64 = call(v12,v41,v50) {"function":"f81"}
  v52:u64 = const() {"value":3019899137}
  v53:u64 = call(v12,v41,v52) {"function":"f81"}
  v54:u64 = const() {"value":3036676192}
  v55:u64 = call(v12,v41,v54) {"function":"f81"}
  v56:u64 = const() {"value":3535798336}
  v57:u64 = call(v12,v41,v56) {"function":"f81"}
  v58:u64 = call(v12,v41,v50) {"function":"f81"}
  v59:u64 = const() {"value":2868969481}
  v60:u64 = call(v12,v41,v59) {"function":"f81"}
  v61:u64 = const() {"value":1409286243}
  v62:u64 = call(v12,v41,v61) {"function":"f81"}
  v63:u64 = const() {"value":3535798368}
  v64:u64 = call(v12,v41,v63) {"function":"f81"}
  v65:u64 = call(v12,v41,v50) {"function":"f81"}
  v66:u64 = const() {"value":3506439167}
  v67:u64 = const() {"value":1152}
  v68:u64 = const() {"value":10}
  v69:u64 = int.shl.checked(v67,v68)
  v70:u64 = bit.or(v66,v69)
  v71:u64 = call(v12,v41,v70) {"function":"f81"}
  jump b3(v11,v12,v13,v14)
block b3(v72:mutbuf,v73:mutbuf,v74:u64,v75:u64)
  v76:u64 = const() {"value":32}
  v77:u64 = call(v72,v74,v76) {"function":"f17"}
  v78:u64 = call(v72,v77) {"function":"f16"}
  v79:u64 = call(v72,v78) {"function":"f26"}
  v80:u64 = const() {"value":0}
  jump b4(v72,v73,v75,v79,v80)
block b4(v81:mutbuf,v82:mutbuf,v84:u64,v85:u64,v86:u64)
  v87:u64 = const() {"value":18446744073709551615}
  v88:bool = compare.ne(v85,v87)
  branch v88 b5(v81,v82,v84,v85,v86) b6(v81,v82)
block b5(v89:mutbuf,v90:mutbuf,v92:u64,v93:u64,v94:u64)
  v101:u64 = const() {"value":0}
  v102:bool = compare.ne(v92,v101)
  branch v102 b7(v89,v90,v92,v93,v94) b8(v89,v90,v92,v93,v94)
block b6(v95:mutbuf,v96:mutbuf)
  v172:u64 = const() {"value":0}
  ret(v172)
block b7(v103:mutbuf,v104:mutbuf,v106:u64,v107:u64,v108:u64)
  v115:u64 = const() {"value":2}
  v116:bool = compare.lt(v108,v115)
  branch v116 b9(v103,v104,v106,v107,v108) b10(v103,v104,v106,v107,v108)
block b8(v109:mutbuf,v110:mutbuf,v112:u64,v113:u64,v114:u64)
  v149:u64 = const() {"value":4}
  v150:u64 = const() {"value":704644073}
  v151:u64 = const() {"value":2}
  v152:u64 = int.add.wrap(v114,v151)
  v153:u64 = const() {"value":16}
  v154:u64 = int.shl.checked(v152,v153)
  v155:u64 = bit.or(v150,v154)
  v156:u64 = call(v110,v149,v155) {"function":"f81"}
  jump b12(v109,v110,v112,v113,v114)
block b9(v117:mutbuf,v118:mutbuf,v120:u64,v121:u64,v122:u64)
  v129:u64 = const() {"value":2}
  v130:u64 = const() {"value":0}
  v131:bool = compare.eq(v122,v130)
  v132:u64 = const() {"value":53385}
  v133:u64 = const() {"value":51337}
  v134:u64 = select(v131,v132,v133)
  v135:u64 = call(v118,v129,v134) {"function":"f81"}
  jump b12(v117,v118,v120,v121,v122)
block b10(v123:mutbuf,v124:mutbuf,v126:u64,v127:u64,v128:u64)
  v136:u64 = const() {"value":3}
  v137:u64 = const() {"value":2}
  v138:bool = compare.eq(v128,v137)
  v139:u64 = const() {"value":12618052}
  v140:u64 = const() {"value":13142340}
  v141:u64 = select(v138,v139,v140)
  v142:u64 = call(v124,v136,v141) {"function":"f81"}
  jump b12(v123,v124,v126,v127,v128)
block b12(v157:mutbuf,v158:mutbuf,v160:u64,v161:u64,v162:u64)
  v163:u64 = const() {"value":1}
  v164:u64 = const() {"value":0}
  v165:bool = compare.ne(v160,v164)
  v166:u64 = const() {"value":9}
  v167:u64 = select(v165,v164,v166)
  v168:u64 = call(v158,v161) {"function":"f79"}
  v169:u64 = call(v158,v163,v167,v168) {"function":"f82"}
  v170:u64 = int.add.wrap(v162,v163)
  v171:u64 = call(v157,v161) {"function":"f26"}
  jump b4(v157,v158,v160,v171,v170)
end
fn f84(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":983048}
  v5:u64 = call(v1,v4) {"function":"f40"}
  v6:u64 = const() {"value":19}
  v7:bool = compare.eq(v3,v6)
  branch v7 b1(v0,v1,v5) b2(v0,v1,v2,v3,v5)
block b1(v8:mutbuf,v9:mutbuf,v12:u64)
  v18:u64 = const() {"value":0}
  v19:bool = compare.ne(v12,v18)
  branch v19 b3(v8,v9) b4(v8,v9)
block b2(v13:mutbuf,v14:mutbuf,v15:u64,v16:u64,v17:u64)
  v42:u64 = const() {"value":983072}
  v43:u64 = const() {"value":1}
  v44:u64 = call(v14,v42,v43) {"function":"f41"}
  v45:u64 = const() {"value":0}
  v46:bool = compare.ne(v17,v45)
  v47:u64 = const() {"value":9}
  v48:u64 = select(v46,v45,v47)
  v49:u64 = call(v13,v14,v15,v43) {"function":"f58"}
  v50:u64 = call(v14,v49) {"function":"f79"}
  v51:u64 = call(v14,v45,v48,v50) {"function":"f82"}
  branch v46 b6(v13,v14,v16) b7(v13,v14,v16)
block b3(v20:mutbuf,v21:mutbuf)
  v30:u64 = const() {"value":3}
  v31:u64 = const() {"value":15763784}
  v32:u64 = call(v21,v30,v31) {"function":"f81"}
  jump b5(v20,v21)
block b4(v25:mutbuf,v26:mutbuf)
  v33:u64 = const() {"value":4}
  v34:u64 = const() {"value":2852193257}
  v35:u64 = call(v26,v33,v34) {"function":"f81"}
  jump b5(v25,v26)
block b5(v36:mutbuf,v37:mutbuf)
  v41:u64 = const() {"value":0}
  ret(v41)
block b6(v52:mutbuf,v53:mutbuf,v55:u64)
  v62:u64 = const() {"value":20}
  v63:bool = compare.eq(v55,v62)
  branch v63 b8(v52,v53) b9(v52,v53)
block b7(v57:mutbuf,v58:mutbuf,v60:u64)
  v96:u64 = const() {"value":20}
  v97:bool = compare.eq(v60,v96)
  branch v97 b11(v57,v58) b12(v57,v58)
block b8(v64:mutbuf,v65:mutbuf)
  v74:u64 = const() {"value":7}
  v75:u64 = const() {"value":3112727936514376}
  v76:u64 = call(v65,v74,v75) {"function":"f81"}
  v77:u64 = const() {"value":4}
  v78:u64 = const() {"value":117749263}
  v79:u64 = call(v65,v77,v78) {"function":"f81"}
  jump b14(v64,v65)
block b9(v69:mutbuf,v70:mutbuf)
  v80:u64 = const() {"value":8}
  v81:u64 = const() {"value":796858352163259208}
  v82:u64 = call(v70,v80,v81) {"function":"f81"}
  v83:u64 = const() {"value":7}
  v84:u64 = const() {"value":2508549887461704}
  v85:u64 = call(v70,v83,v84) {"function":"f81"}
  v86:u64 = const() {"value":3112728001001800}
  v87:u64 = call(v70,v83,v86) {"function":"f81"}
  v88:u64 = const() {"value":4}
  v89:u64 = const() {"value":117738312}
  v90:u64 = call(v70,v88,v89) {"function":"f81"}
  jump b14(v69,v70)
block b11(v98:mutbuf,v99:mutbuf)
  v108:u64 = const() {"value":4}
  v109:u64 = const() {"value":3942711615}
  v110:u64 = call(v99,v108,v109) {"function":"f81"}
  v111:u64 = const() {"value":1409286211}
  v112:u64 = call(v99,v108,v111) {"function":"f81"}
  v113:u64 = const() {"value":0}
  v114:u64 = call(v99,v108,v113) {"function":"f81"}
  v115:u64 = const() {"value":946432009}
  v116:u64 = call(v99,v108,v115) {"function":"f81"}
  jump b14(v98,v99)
block b12(v103:mutbuf,v104:mutbuf)
  v117:u64 = const() {"value":4}
  v118:u64 = const() {"value":4043317311}
  v119:u64 = call(v104,v117,v118) {"function":"f81"}
  v120:u64 = const() {"value":1409286210}
  v121:u64 = call(v104,v117,v120) {"function":"f81"}
  v122:u64 = const() {"value":0}
  v123:u64 = call(v104,v117,v122) {"function":"f81"}
  v124:u64 = const() {"value":3506446378}
  v125:u64 = call(v104,v117,v124) {"function":"f81"}
  v126:u64 = const() {"value":3943301439}
  v127:u64 = call(v104,v117,v126) {"function":"f81"}
  v128:u64 = const() {"value":1409286217}
  v129:u64 = call(v104,v117,v128) {"function":"f81"}
  v130:u64 = call(v104,v117,v122) {"function":"f81"}
  v131:u64 = const() {"value":4167657481}
  v132:u64 = call(v104,v117,v131) {"function":"f81"}
  jump b14(v103,v104)
block b14(v138:mutbuf,v139:mutbuf)
  v143:u64 = const() {"value":0}
  ret(v143)
end
fn f85(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f86(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":16384}
  v5:u64 = call(v1,v3,v4) {"function":"f17"}
  v6:u64 = call(v1,v5) {"function":"f91"}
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
  v29:u64 = call(v15,v22) {"function":"f46"}
  v30:u64 = const() {"value":1}
  v31:bool = compare.eq(v18,v30)
  branch v31 b3(v14,v15,v16,v17,v22,v24,v28,v29) b4(v14,v15,v16,v17,v18,v22,v24,v28,v29)
block b3(v32:readbuf,v33:mutbuf,v34:mutbuf,v35:u64,v37:u64,v38:u64,v39:u64,v40:u64)
  v50:u64 = const() {"value":131072}
  v51:u64 = call(v33,v35,v50) {"function":"f17"}
  v52:u64 = call(v33,v51) {"function":"f16"}
  v53:u64 = const() {"value":11}
  v54:bool = compare.eq(v40,v53)
  branch v54 b6(v32,v33,v34,v37,v38,v39,v40,v52,v54) b5(v32,v33,v34,v37,v38,v39,v40,v52)
block b4(v41:readbuf,v42:mutbuf,v43:mutbuf,v44:u64,v45:u64,v46:u64,v47:u64,v48:u64,v49:u64)
  v266:u64 = const() {"value":19}
  v267:bool = compare.ge(v45,v266)
  v268:u64 = const() {"value":21}
  v269:bool = compare.le(v45,v268)
  v270:bool = bool.and(v267,v269)
  branch v270 b17(v41,v42,v43,v44,v45,v46,v47,v48,v49) b18(v41,v42,v43,v44,v45,v46,v47,v48,v49)
block b5(v55:readbuf,v56:mutbuf,v57:mutbuf,v60:u64,v61:u64,v62:u64,v63:u64,v64:u64)
  v77:u64 = call(v56,v64) {"function":"f14"}
  v78:u64 = const() {"value":3}
  v79:bool = compare.ne(v77,v78)
  jump b6(v55,v56,v57,v60,v61,v62,v63,v64,v79)
block b6(v66:readbuf,v67:mutbuf,v68:mutbuf,v71:u64,v72:u64,v73:u64,v74:u64,v75:u64,v76:bool)
  branch v76 b7(v66,v67,v68) b8(v66,v67,v68,v71,v72,v73,v74,v75)
block b7(v80:readbuf,v81:mutbuf,v82:mutbuf)
  v100:u64 = const() {"value":0}
  ret(v100)
block b8(v90:readbuf,v91:mutbuf,v92:mutbuf,v95:u64,v96:u64,v97:u64,v98:u64,v99:u64)
  v101:u64 = const() {"value":64}
  v102:u64 = const() {"value":56}
  v103:u64 = int.mul.wrap(v99,v102)
  v104:u64 = int.add.wrap(v101,v103)
  v105:u64 = const() {"value":24}
  v106:u64 = int.add.wrap(v104,v105)
  v107:u64 = call(v91,v106) {"function":"f40"}
  v108:u64 = call(v91,v99) {"function":"f15"}
  v109:u64 = int.add.wrap(v107,v108)
  v110:u64 = const() {"value":0}
  jump b9(v90,v91,v92,v95,v96,v97,v98,v107,v109,v110)
block b9(v111:readbuf,v112:mutbuf,v113:mutbuf,v116:u64,v117:u64,v118:u64,v119:u64,v121:u64,v122:u64,v123:u64)
  v124:bool = compare.lt(v121,v122)
  branch v124 b10(v111,v112,v113,v116,v117,v118,v119,v121,v122,v123) b11(v111,v112,v113,v116,v117,v118,v119,v123)
block b10(v125:readbuf,v126:mutbuf,v127:mutbuf,v130:u64,v131:u64,v132:u64,v133:u64,v135:u64,v136:u64,v137:u64)
  v151:usize = int.cast(v135) {"mode":"wrap"}
  v152:u8 = buffer.load(v125,v151)
  v153:u64 = int.cast(v152) {"mode":"wrap"}
  v154:u64 = const() {"value":48}
  v155:u64 = int.sub.wrap(v153,v154)
  v156:u64 = const() {"value":9}
  v157:bool = compare.gt(v155,v156)
  branch v157 b12(v125,v126,v127) b13(v125,v126,v127,v130,v131,v132,v133,v135,v136,v137,v155)
block b11(v138:readbuf,v139:mutbuf,v140:mutbuf,v143:u64,v144:u64,v145:u64,v146:u64,v150:u64)
  v192:u64 = const() {"value":0}
  v193:bool = compare.ne(v144,v192)
  branch v193 b14(v138,v139,v140,v143,v144,v145,v146,v150) b15(v138,v139,v140,v143,v144,v145,v146,v150)
block b12(v158:readbuf,v159:mutbuf,v160:mutbuf)
  v186:u64 = const() {"value":0}
  ret(v186)
block b13(v172:readbuf,v173:mutbuf,v174:mutbuf,v177:u64,v178:u64,v179:u64,v180:u64,v182:u64,v183:u64,v184:u64,v185:u64)
  v187:u64 = const() {"value":10}
  v188:u64 = int.mul.wrap(v184,v187)
  v189:u64 = int.add.wrap(v188,v185)
  v190:u64 = const() {"value":1}
  v191:u64 = int.add.wrap(v182,v190)
  jump b9(v172,v173,v174,v177,v178,v179,v180,v191,v183,v189)
block b14(v194:readbuf,v195:mutbuf,v196:mutbuf,v199:u64,v200:u64,v201:u64,v202:u64,v206:u64)
  v220:u64 = const() {"value":2}
  v221:u64 = const() {"value":47176}
  v222:u64 = call(v196,v220,v221) {"function":"f81"}
  v223:u64 = const() {"value":8}
  v224:u64 = call(v196,v223,v206) {"function":"f81"}
  jump b38(v194,v195,v196,v199,v200,v201,v202)
block b15(v207:readbuf,v208:mutbuf,v209:mutbuf,v212:u64,v213:u64,v214:u64,v215:u64,v219:u64)
  v225:u64 = const() {"value":4}
  v226:u64 = const() {"value":3531603977}
  v227:u64 = const() {"value":65535}
  v228:u64 = bit.and(v219,v227)
  v229:u64 = const() {"value":5}
  v230:u64 = int.shl.checked(v228,v229)
  v231:u64 = bit.or(v226,v230)
  v232:u64 = call(v209,v225,v231) {"function":"f81"}
  v233:u64 = const() {"value":4070572041}
  v234:u64 = const() {"value":16}
  v235:u64 = int.shr.checked(v219,v234)
  v236:u64 = bit.and(v235,v227)
  v237:u64 = int.shl.checked(v236,v229)
  v238:u64 = bit.or(v233,v237)
  v239:u64 = call(v209,v225,v238) {"function":"f81"}
  v240:u64 = const() {"value":4072669193}
  v241:u64 = const() {"value":32}
  v242:u64 = int.shr.checked(v219,v241)
  v243:u64 = bit.and(v242,v227)
  v244:u64 = int.shl.checked(v243,v229)
  v245:u64 = bit.or(v240,v244)
  v246:u64 = call(v209,v225,v245) {"function":"f81"}
  v247:u64 = const() {"value":4074766345}
  v248:u64 = const() {"value":48}
  v249:u64 = int.shr.checked(v219,v248)
  v250:u64 = int.shl.checked(v249,v229)
  v251:u64 = bit.or(v247,v250)
  v252:u64 = call(v209,v225,v251) {"function":"f81"}
  jump b38(v207,v208,v209,v212,v213,v214,v215)
block b17(v271:readbuf,v272:mutbuf,v273:mutbuf,v274:u64,v275:u64,v276:u64,v277:u64,v278:u64,v279:u64)
  v289:u64 = call(v272,v273,v274,v275) {"function":"f84"}
  jump b38(v271,v272,v273,v276,v277,v278,v279)
block b18(v280:readbuf,v281:mutbuf,v282:mutbuf,v283:u64,v284:u64,v285:u64,v286:u64,v287:u64,v288:u64)
  v290:u64 = const() {"value":32768}
  v291:u64 = call(v281,v283,v290) {"function":"f17"}
  v292:u64 = call(v281,v291) {"function":"f16"}
  v293:u64 = const() {"value":0}
  jump b19(v280,v281,v282,v283,v284,v285,v286,v287,v288,v292,v293)
block b19(v294:readbuf,v295:mutbuf,v296:mutbuf,v297:u64,v298:u64,v299:u64,v300:u64,v301:u64,v302:u64,v304:u64,v305:u64)
  v306:u64 = const() {"value":18446744073709551615}
  v307:bool = compare.ne(v304,v306)
  branch v307 b20(v294,v295,v296,v297,v298,v299,v300,v301,v302,v304,v305) b21(v294,v295,v296,v297,v298,v299,v300,v301,v302)
block b20(v308:readbuf,v309:mutbuf,v310:mutbuf,v311:u64,v312:u64,v313:u64,v314:u64,v315:u64,v316:u64,v318:u64,v319:u64)
  v332:u64 = const() {"value":3}
  v333:bool = compare.ge(v319,v332)
  branch v333 b22(v308,v309,v310) b23(v308,v309,v310,v311,v312,v313,v314,v315,v316,v318,v319)
block b21(v320:readbuf,v321:mutbuf,v322:mutbuf,v323:u64,v324:u64,v325:u64,v326:u64,v327:u64,v328:u64)
  v367:u64 = const() {"value":22}
  v368:bool = compare.eq(v324,v367)
  branch v368 b24(v320,v321,v322,v323,v325,v326,v327,v328) b25(v320,v321,v322,v324,v325,v326,v327,v328)
block b22(v334:readbuf,v335:mutbuf,v336:mutbuf)
  v358:u64 = const() {"value":0}
  ret(v358)
block b23(v346:readbuf,v347:mutbuf,v348:mutbuf,v349:u64,v350:u64,v351:u64,v352:u64,v353:u64,v354:u64,v356:u64,v357:u64)
  v359:u64 = const() {"value":0}
  v360:u64 = int.add.wrap(v353,v357)
  v361:u64 = call(v347,v348,v356) {"function":"f44"}
  v362:u64 = call(v348,v361) {"function":"f79"}
  v363:u64 = call(v348,v359,v360,v362) {"function":"f82"}
  v364:u64 = const() {"value":1}
  v365:u64 = int.add.wrap(v357,v364)
  v366:u64 = call(v347,v356) {"function":"f26"}
  jump b19(v346,v347,v348,v349,v350,v351,v352,v353,v354,v366,v365)
block b24(v369:readbuf,v370:mutbuf,v371:mutbuf,v372:u64,v374:u64,v375:u64,v376:u64,v377:u64)
  v393:u64 = const() {"value":131072}
  v394:u64 = call(v370,v372,v393) {"function":"f17"}
  v395:u64 = call(v370,v394) {"function":"f16"}
  v396:u64 = call(v370,v395) {"function":"f73"}
  v397:u64 = const() {"value":2}
  v398:bool = compare.ne(v396,v397)
  branch v398 b26(v369,v370,v371) b38(v369,v370,v371,v374,v375,v376,v377)
block b25(v381:readbuf,v382:mutbuf,v383:mutbuf,v385:u64,v386:u64,v387:u64,v388:u64,v389:u64)
  v424:u64 = const() {"value":23}
  v425:bool = compare.ge(v385,v424)
  branch v425 b28(v381,v382,v383,v385,v386,v387,v388,v389) b29(v381,v382,v383,v385,v386,v387,v388,v389)
block b26(v399:readbuf,v400:mutbuf,v401:mutbuf)
  v423:u64 = const() {"value":0}
  ret(v423)
block b28(v426:readbuf,v427:mutbuf,v428:mutbuf,v430:u64,v431:u64,v432:u64,v433:u64,v434:u64)
  v450:u64 = const() {"value":8}
  v451:bool = compare.ne(v434,v450)
  v452:u64 = const() {"value":10}
  v453:bool = compare.ne(v434,v452)
  v454:bool = bool.and(v451,v453)
  branch v454 b30(v426,v427,v428) b31(v426,v427,v428,v430,v431,v432,v433,v434)
block b29(v438:readbuf,v439:mutbuf,v440:mutbuf,v442:u64,v443:u64,v444:u64,v445:u64,v446:u64)
  v481:u64 = const() {"value":0}
  v482:bool = compare.ne(v444,v481)
  branch v482 b32(v438,v439,v440,v442,v443,v444,v445,v446) b33(v438,v439,v440,v442,v443,v444,v445,v446)
block b30(v455:readbuf,v456:mutbuf,v457:mutbuf)
  v479:u64 = const() {"value":0}
  ret(v479)
block b31(v467:readbuf,v468:mutbuf,v469:mutbuf,v471:u64,v472:u64,v473:u64,v474:u64,v475:u64)
  v480:u64 = call(v469,v471) {"function":"f85"}
  jump b38(v467,v468,v469,v472,v473,v474,v475)
block b32(v483:readbuf,v484:mutbuf,v485:mutbuf,v487:u64,v488:u64,v489:u64,v490:u64,v491:u64)
  v507:u64 = call(v485,v487) {"function":"f93"}
  jump b38(v483,v484,v485,v488,v489,v490,v491)
block b33(v495:readbuf,v496:mutbuf,v497:mutbuf,v499:u64,v500:u64,v501:u64,v502:u64,v503:u64)
  v508:u64 = call(v497,v499) {"function":"f92"}
  jump b38(v495,v496,v497,v500,v501,v502,v503)
block b38(v554:readbuf,v555:mutbuf,v556:mutbuf,v559:u64,v560:u64,v561:u64,v562:u64)
  v563:u64 = const() {"value":5}
  v564:bool = compare.eq(v562,v563)
  branch v564 b39(v554,v555,v556,v559,v560,v561,v562) b44(v554,v555,v556,v559,v560,v561,v562)
block b39(v565:readbuf,v566:mutbuf,v567:mutbuf,v570:u64,v571:u64,v572:u64,v573:u64)
  v583:u64 = const() {"value":0}
  v584:bool = compare.ne(v571,v583)
  branch v584 b41(v565,v566,v567,v570,v571,v572,v573) b42(v565,v566,v567,v570,v571,v572,v573)
block b41(v585:readbuf,v586:mutbuf,v587:mutbuf,v590:u64,v591:u64,v592:u64,v593:u64)
  v603:u64 = const() {"value":3}
  v604:u64 = const() {"value":12629519}
  v605:u64 = call(v587,v603,v604) {"function":"f81"}
  jump b44(v585,v586,v587,v590,v591,v592,v593)
block b42(v594:readbuf,v595:mutbuf,v596:mutbuf,v599:u64,v600:u64,v601:u64,v602:u64)
  v606:u64 = const() {"value":4}
  v607:u64 = const() {"value":301997353}
  v608:u64 = call(v596,v606,v607) {"function":"f81"}
  jump b44(v594,v595,v596,v599,v600,v601,v602)
block b44(v618:readbuf,v619:mutbuf,v620:mutbuf,v623:u64,v624:u64,v625:u64,v626:u64)
  v627:u64 = const() {"value":7}
  v628:bool = compare.eq(v626,v627)
  branch v628 b45(v618,v619,v620,v623,v624,v625) b50(v618,v619,v620,v623,v625)
block b45(v629:readbuf,v630:mutbuf,v631:mutbuf,v634:u64,v635:u64,v636:u64)
  v647:u64 = const() {"value":0}
  v648:bool = compare.ne(v635,v647)
  branch v648 b47(v629,v630,v631,v634,v636) b48(v629,v630,v631,v634,v636)
block b47(v649:readbuf,v650:mutbuf,v651:mutbuf,v654:u64,v656:u64)
  v667:u64 = const() {"value":2}
  v668:u64 = const() {"value":49289}
  v669:u64 = call(v651,v667,v668) {"function":"f81"}
  jump b50(v649,v650,v651,v654,v656)
block b48(v658:readbuf,v659:mutbuf,v660:mutbuf,v663:u64,v665:u64)
  v670:u64 = const() {"value":4}
  v671:u64 = const() {"value":705233897}
  v672:u64 = call(v660,v670,v671) {"function":"f81"}
  jump b50(v658,v659,v660,v663,v665)
block b50(v682:readbuf,v683:mutbuf,v684:mutbuf,v687:u64,v689:u64)
  v691:u64 = const() {"value":1}
  v692:u64 = call(v684,v687) {"function":"f79"}
  v693:u64 = call(v684,v691,v689,v692) {"function":"f82"}
  ret(v691)
end
fn f87(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f88(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f89(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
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
  v65:bool = compare.ne(v63,v64)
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
  v136:bool = compare.ne(v134,v135)
  branch v136 b12(v116,v117,v119,v121,v123,v124) b14(v116,v117,v119,v121,v123,v124)
block b11(v125:mutbuf,v126:mutbuf,v128:u64)
  v172:u64 = call(v126,v128) {"function":"f87"}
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
fn f90(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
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
  v81:u64 = call(v71,v72,v73) {"function":"f89"}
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
  v134:u64 = call(v121,v122,v133) {"function":"f89"}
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
  v176:u64 = call(v167,v168,v175) {"function":"f89"}
  jump b17(v167,v168)
block b17(v183:mutbuf,v184:mutbuf)
  v188:u64 = const() {"value":1}
  ret(v188)
end
fn f91(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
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
  v263:u64 = const() {"value":25}
  v264:u64 = select(v262,v263,v260)
  ret(v264)
end
fn f92(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f93(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f94(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f95(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u32) effects(read,write,trap) entry(b0)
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
  v17:u64 = call(v0,v16) {"function":"f98"}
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
  v106:u64 = call(v94,v95,v96,v105) {"function":"f94"}
  v107:u64 = const() {"value":1}
  v108:u64 = const() {"value":6}
  v109:u64 = const() {"value":64}
  v110:u64 = const() {"value":0}
  v111:u64 = const() {"value":16}
  v112:u64 = call(v94,v103,v107,v107,v107,v108,v109,v99,v110,v111,v110) {"function":"f96"}
  v113:u64 = const() {"value":2}
  v114:u64 = const() {"value":7}
  v115:u64 = const() {"value":3}
  v116:u64 = const() {"value":32}
  v117:u64 = int.shl.checked(v107,v116)
  v118:u64 = bit.or(v115,v117)
  v119:u64 = const() {"value":8}
  v120:u64 = const() {"value":24}
  v121:u64 = call(v94,v103,v113,v114,v104,v110,v100,v110,v118,v119,v120) {"function":"f96"}
  v122:u64 = const() {"value":18}
  v123:u64 = const() {"value":96}
  v124:u64 = int.shl.checked(v115,v116)
  v125:u64 = bit.or(v104,v124)
  v126:u64 = call(v94,v103,v115,v122,v113,v110,v100,v123,v125,v119,v120) {"function":"f96"}
  v127:u64 = const() {"value":26}
  v128:u64 = const() {"value":5}
  v129:u64 = call(v95,v96) {"function":"f15"}
  v130:u64 = int.add.wrap(v128,v129)
  v131:u64 = call(v94,v103,v104,v127,v115,v110,v101,v130,v110,v107,v110) {"function":"f96"}
  v132:u64 = const() {"value":34}
  v133:u64 = const() {"value":60}
  v134:u64 = call(v94,v103,v128,v132,v115,v110,v102,v133,v110,v107,v110) {"function":"f96"}
  v135:u64 = const() {"value":44}
  v136:u64 = int.add.wrap(v102,v133)
  v137:u64 = call(v94,v103,v108,v135,v107,v110,v136,v110,v110,v107,v110) {"function":"f96"}
  v138:u64 = const() {"value":448}
  v139:u64 = int.add.wrap(v103,v138)
  v140:u32 = int.cast(v139) {"mode":"wrap"}
  ret(v140)
end
fn f96(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64,v8:u64,v9:u64,v10:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f97(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64) -> (u32) effects(read,write,trap) entry(b0)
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
  v109:u64 = call(v0,v1,v2,v108) {"function":"f94"}
  v110:u64 = call(v1,v2) {"function":"f15"}
  v111:u64 = int.add.wrap(v13,v110)
  v112:u64 = int.add.wrap(v111,v82)
  v113:u32 = int.cast(v112) {"mode":"wrap"}
  ret(v113)
end
fn f98(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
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
