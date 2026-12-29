fn qf0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":8388608}
  v6:bool = compare.gt(v4,v5)
  branch v6 b1(v0,v1,v2) b2(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v13:u64 = const() {"value":4294967291}
  v14:u32 = int.cast(v13) {"mode":"wrap"}
  ret(v14)
block b2(v10:readbuf,v11:mutbuf,v12:mutbuf)
  v15:usize = buffer.len(v12)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":128}
  v18:bool = compare.lt(v16,v17)
  branch v18 b4(v10,v11,v12,v18) b3(v10,v11,v12)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf)
  v27:usize = buffer.len(v20)
  v28:u64 = int.cast(v27) {"mode":"wrap"}
  v29:u64 = const() {"value":128}
  v30:bool = compare.lt(v28,v29)
  jump b4(v19,v20,v21,v30)
block b4(v23:readbuf,v24:mutbuf,v25:mutbuf,v26:bool)
  branch v26 b5(v23,v24,v25) b6(v23,v24,v25)
block b5(v31:readbuf,v32:mutbuf,v33:mutbuf)
  v37:u64 = const() {"value":4294967293}
  v38:u32 = int.cast(v37) {"mode":"wrap"}
  ret(v38)
block b6(v34:readbuf,v35:mutbuf,v36:mutbuf)
  v39:u64 = const() {"value":0}
  v40:u64 = call(v36,v39) {"function":"qmodulef0_f20"}
  v41:u64 = const() {"value":3544422286322911560}
  v42:bool = compare.ne(v40,v41)
  branch v42 b7(v34,v35,v36) b8(v34,v35,v36)
block b7(v43:readbuf,v44:mutbuf,v45:mutbuf)
  v49:u64 = const() {"value":4294967293}
  v50:u32 = int.cast(v49) {"mode":"wrap"}
  ret(v50)
block b8(v46:readbuf,v47:mutbuf,v48:mutbuf)
  v51:u64 = const() {"value":8}
  v52:u64 = call(v48,v51) {"function":"qmodulef0_f20"}
  v53:u64 = const() {"value":16}
  v54:u64 = call(v48,v53) {"function":"qmodulef0_f20"}
  v55:u64 = const() {"value":24}
  v56:u64 = call(v48,v55) {"function":"qmodulef0_f20"}
  v57:u64 = const() {"value":0}
  v58:bool = compare.ne(v52,v57)
  v59:u64 = const() {"value":640}
  v60:bool = compare.lt(v52,v59)
  v61:bool = bool.and(v58,v60)
  v62:u64 = const() {"value":1}
  v63:bool = compare.gt(v54,v62)
  v64:bool = bool.or(v61,v63)
  v65:bool = compare.gt(v56,v62)
  v66:bool = bool.or(v64,v65)
  branch v66 b9(v46,v47,v48) b10(v46,v47,v48,v52,v54,v56)
block b9(v67:readbuf,v68:mutbuf,v69:mutbuf)
  v79:u64 = const() {"value":4294967293}
  v80:u32 = int.cast(v79) {"mode":"wrap"}
  ret(v80)
block b10(v73:readbuf,v74:mutbuf,v75:mutbuf,v76:u64,v77:u64,v78:u64)
  v81:u64 = const() {"value":0}
  v82:bool = compare.eq(v77,v81)
  v83:bool = compare.ne(v78,v81)
  v84:bool = bool.and(v82,v83)
  branch v84 b11(v73,v74,v75) b12(v73,v74,v75,v76,v77,v78)
block b11(v85:readbuf,v86:mutbuf,v87:mutbuf)
  v97:u64 = const() {"value":4294967293}
  v98:u32 = int.cast(v97) {"mode":"wrap"}
  ret(v98)
block b12(v91:readbuf,v92:mutbuf,v93:mutbuf,v94:u64,v95:u64,v96:u64)
  v99:u64 = const() {"value":32}
  v100:u64 = call(v93,v99) {"function":"qmodulef0_f20"}
  v101:u64 = const() {"value":0}
  v102:bool = compare.ne(v100,v101)
  branch v102 b14(v91,v92,v93,v94,v95,v96,v102) b13(v91,v92,v93,v94,v95,v96)
block b13(v103:readbuf,v104:mutbuf,v105:mutbuf,v106:u64,v107:u64,v108:u64)
  v117:u64 = const() {"value":40}
  v118:u64 = call(v105,v117) {"function":"qmodulef0_f20"}
  v119:u64 = const() {"value":0}
  v120:bool = compare.ne(v118,v119)
  jump b14(v103,v104,v105,v106,v107,v108,v120)
block b14(v110:readbuf,v111:mutbuf,v112:mutbuf,v113:u64,v114:u64,v115:u64,v116:bool)
  branch v116 b16(v110,v111,v112,v113,v114,v115,v116) b15(v110,v111,v112,v113,v114,v115)
block b15(v121:readbuf,v122:mutbuf,v123:mutbuf,v124:u64,v125:u64,v126:u64)
  v135:u64 = const() {"value":48}
  v136:u64 = call(v123,v135) {"function":"qmodulef0_f20"}
  v137:u64 = const() {"value":0}
  v138:bool = compare.ne(v136,v137)
  jump b16(v121,v122,v123,v124,v125,v126,v138)
block b16(v128:readbuf,v129:mutbuf,v130:mutbuf,v131:u64,v132:u64,v133:u64,v134:bool)
  branch v134 b18(v128,v129,v130,v131,v132,v133,v134) b17(v128,v129,v130,v131,v132,v133)
block b17(v139:readbuf,v140:mutbuf,v141:mutbuf,v142:u64,v143:u64,v144:u64)
  v153:u64 = const() {"value":56}
  v154:u64 = call(v141,v153) {"function":"qmodulef0_f20"}
  v155:u64 = const() {"value":0}
  v156:bool = compare.ne(v154,v155)
  jump b18(v139,v140,v141,v142,v143,v144,v156)
block b18(v146:readbuf,v147:mutbuf,v148:mutbuf,v149:u64,v150:u64,v151:u64,v152:bool)
  branch v152 b19(v146,v147,v148) b20(v146,v147,v148,v149,v150,v151)
block b19(v157:readbuf,v158:mutbuf,v159:mutbuf)
  v169:u64 = const() {"value":4294967293}
  v170:u32 = int.cast(v169) {"mode":"wrap"}
  ret(v170)
block b20(v163:readbuf,v164:mutbuf,v165:mutbuf,v166:u64,v167:u64,v168:u64)
  v171:usize = buffer.len(v163)
  v172:u64 = int.cast(v171) {"mode":"wrap"}
  v173:u64 = const() {"value":1}
  v174:u64 = int.add.wrap(v172,v173)
  v175:u64 = int.shr.checked(v174,v173)
  v176:u64 = int.add.wrap(v175,v173)
  v177:u64 = const() {"value":262144}
  v178:bool = compare.gt(v176,v177)
  v179:u64 = select(v178,v177,v176)
  v180:u64 = const() {"value":64}
  v181:u64 = const() {"value":56}
  v182:u64 = int.mul.wrap(v179,v181)
  v183:u64 = int.add.wrap(v180,v182)
  v184:usize = buffer.len(v163)
  v185:u64 = int.cast(v184) {"mode":"wrap"}
  v186:u64 = int.add.wrap(v183,v185)
  v187:u64 = const() {"value":128}
  v188:u64 = int.add.wrap(v187,v173)
  v189:u64 = const() {"value":32}
  v190:u64 = int.mul.wrap(v188,v189)
  v191:u64 = int.add.wrap(v187,v190)
  v192:bool = compare.lt(v186,v191)
  v193:u64 = select(v192,v191,v186)
  v194:u64 = const() {"value":40}
  v195:u64 = int.mul.wrap(v179,v194)
  v196:usize = buffer.len(v163)
  v197:u64 = int.cast(v196) {"mode":"wrap"}
  v198:u64 = int.add.wrap(v195,v197)
  v199:u64 = const() {"value":41}
  v200:u64 = int.add.wrap(v198,v199)
  v201:usize = buffer.len(v165)
  v202:u64 = int.cast(v201) {"mode":"wrap"}
  v203:u64 = const() {"value":8}
  v204:u64 = int.mul.wrap(v179,v203)
  v205:u64 = int.add.wrap(v193,v204)
  v206:bool = compare.lt(v202,v205)
  branch v206 b22(v163,v164,v165,v166,v167,v168,v179,v200,v206) b21(v163,v164,v165,v166,v167,v168,v179,v200)
block b21(v207:readbuf,v208:mutbuf,v209:mutbuf,v210:u64,v211:u64,v212:u64,v213:u64,v215:u64)
  v227:usize = buffer.len(v208)
  v228:u64 = int.cast(v227) {"mode":"wrap"}
  v229:bool = compare.lt(v228,v215)
  jump b22(v207,v208,v209,v210,v211,v212,v213,v215,v229)
block b22(v217:readbuf,v218:mutbuf,v219:mutbuf,v220:u64,v221:u64,v222:u64,v223:u64,v225:u64,v226:bool)
  branch v226 b23(v217,v218,v219) b24(v217,v218,v219,v220,v221,v222,v223,v225)
block b23(v230:readbuf,v231:mutbuf,v232:mutbuf)
  v248:u64 = const() {"value":4294967293}
  v249:u32 = int.cast(v248) {"mode":"wrap"}
  ret(v249)
block b24(v239:readbuf,v240:mutbuf,v241:mutbuf,v242:u64,v243:u64,v244:u64,v245:u64,v247:u64)
  v250:u64 = call(v239) {"function":"qmodulef0_f6"}
  v251:u64 = const() {"value":0}
  v252:bool = compare.eq(v250,v251)
  branch v252 b25(v239,v240,v241) b26(v239,v240,v241,v242,v243,v244,v245,v247)
block b25(v253:readbuf,v254:mutbuf,v255:mutbuf)
  v271:u64 = const() {"value":4294967295}
  v272:u32 = int.cast(v271) {"mode":"wrap"}
  ret(v272)
block b26(v262:readbuf,v263:mutbuf,v264:mutbuf,v265:u64,v266:u64,v267:u64,v268:u64,v270:u64)
  v273:u64 = const() {"value":48}
  v274:u64 = const() {"value":262144}
  v275:u64 = call(v263,v273,v274) {"function":"qmodulef0_f21"}
  v276:u64 = const() {"value":56}
  v277:u64 = const() {"value":64}
  v278:u64 = call(v263,v276,v277) {"function":"qmodulef0_f21"}
  v279:u32 = call(v262,v264,v263) {"function":"qmodulef0_f7"}
  v280:u64 = int.cast(v279) {"mode":"wrap"}
  v281:u64 = call(v280) {"function":"qmodulef0_f8"}
  v282:u64 = const() {"value":4294967292}
  v283:bool = compare.ge(v281,v282)
  branch v283 b27(v262,v263,v264,v281) b28(v262,v263,v264,v265,v266,v267,v268,v270,v281)
block b27(v284:readbuf,v285:mutbuf,v286:mutbuf,v293:u64)
  v304:u32 = int.cast(v293) {"mode":"wrap"}
  ret(v304)
block b28(v294:readbuf,v295:mutbuf,v296:mutbuf,v297:u64,v298:u64,v299:u64,v300:u64,v302:u64,v303:u64)
  v305:u64 = const() {"value":64}
  v306:bool = compare.lt(v303,v305)
  branch v306 b30(v294,v295,v296,v297,v298,v299,v300,v302,v303,v306) b29(v294,v295,v296,v297,v298,v299,v300,v302,v303)
block b29(v307:readbuf,v308:mutbuf,v309:mutbuf,v310:u64,v311:u64,v312:u64,v313:u64,v315:u64,v316:u64)
  v329:usize = buffer.len(v309)
  v330:u64 = int.cast(v329) {"mode":"wrap"}
  v331:bool = compare.gt(v316,v330)
  jump b30(v307,v308,v309,v310,v311,v312,v313,v315,v316,v331)
block b30(v318:readbuf,v319:mutbuf,v320:mutbuf,v321:u64,v322:u64,v323:u64,v324:u64,v326:u64,v327:u64,v328:bool)
  branch v328 b31(v318,v319,v320) b32(v318,v319,v320,v321,v322,v323,v324,v326,v327)
block b31(v332:readbuf,v333:mutbuf,v334:mutbuf)
  v352:u64 = const() {"value":4294967289}
  v353:u32 = int.cast(v352) {"mode":"wrap"}
  ret(v353)
block b32(v342:readbuf,v343:mutbuf,v344:mutbuf,v345:u64,v346:u64,v347:u64,v348:u64,v350:u64,v351:u64)
  v354:u64 = const() {"value":8}
  v355:u64 = call(v344,v354) {"function":"qmodulef0_f20"}
  v356:u64 = const() {"value":16}
  v357:u64 = call(v344,v356) {"function":"qmodulef0_f20"}
  v358:u64 = const() {"value":0}
  v359:u64 = call(v344,v358) {"function":"qmodulef0_f20"}
  v360:u64 = const() {"value":5208772604367785521}
  v361:bool = compare.ne(v359,v360)
  branch v361 b34(v342,v343,v344,v345,v346,v347,v348,v350,v351,v355,v357,v361) b33(v342,v343,v344,v345,v346,v347,v348,v350,v351,v355,v357)
block b33(v362:readbuf,v363:mutbuf,v364:mutbuf,v365:u64,v366:u64,v367:u64,v368:u64,v370:u64,v371:u64,v372:u64,v373:u64)
  v388:u64 = const() {"value":1}
  v389:bool = compare.lt(v372,v388)
  jump b34(v362,v363,v364,v365,v366,v367,v368,v370,v371,v372,v373,v389)
block b34(v375:readbuf,v376:mutbuf,v377:mutbuf,v378:u64,v379:u64,v380:u64,v381:u64,v383:u64,v384:u64,v385:u64,v386:u64,v387:bool)
  branch v387 b36(v375,v376,v377,v378,v379,v380,v383,v384,v385,v386,v387) b35(v375,v376,v377,v378,v379,v380,v381,v383,v384,v385,v386)
block b35(v390:readbuf,v391:mutbuf,v392:mutbuf,v393:u64,v394:u64,v395:u64,v396:u64,v398:u64,v399:u64,v400:u64,v401:u64)
  v416:bool = compare.gt(v400,v396)
  jump b36(v390,v391,v392,v393,v394,v395,v398,v399,v400,v401,v416)
block b36(v403:readbuf,v404:mutbuf,v405:mutbuf,v406:u64,v407:u64,v408:u64,v411:u64,v412:u64,v413:u64,v414:u64,v415:bool)
  branch v415 b38(v403,v404,v405,v406,v407,v408,v411,v412,v413,v414,v415) b37(v403,v404,v405,v406,v407,v408,v411,v412,v413,v414)
block b37(v417:readbuf,v418:mutbuf,v419:mutbuf,v420:u64,v421:u64,v422:u64,v425:u64,v426:u64,v427:u64,v428:u64)
  v443:u64 = const() {"value":64}
  v444:u64 = const() {"value":56}
  v445:u64 = int.mul.wrap(v427,v444)
  v446:u64 = int.add.wrap(v443,v445)
  v447:bool = compare.ne(v428,v446)
  jump b38(v417,v418,v419,v420,v421,v422,v425,v426,v427,v428,v447)
block b38(v430:readbuf,v431:mutbuf,v432:mutbuf,v433:u64,v434:u64,v435:u64,v438:u64,v439:u64,v440:u64,v441:u64,v442:bool)
  branch v442 b39(v430,v431,v432) b40(v430,v431,v432,v433,v434,v435,v438,v439,v440,v441)
block b39(v448:readbuf,v449:mutbuf,v450:mutbuf)
  v472:u64 = const() {"value":4294967289}
  v473:u32 = int.cast(v472) {"mode":"wrap"}
  ret(v473)
block b40(v460:readbuf,v461:mutbuf,v462:mutbuf,v463:u64,v464:u64,v465:u64,v468:u64,v469:u64,v470:u64,v471:u64)
  v474:u64 = const() {"value":24}
  v475:u64 = call(v462,v474) {"function":"qmodulef0_f20"}
  v476:bool = compare.ne(v475,v469)
  branch v476 b42(v460,v461,v462,v463,v464,v465,v468,v469,v470,v471,v476) b41(v460,v461,v462,v463,v464,v465,v468,v469,v470,v471)
block b41(v477:readbuf,v478:mutbuf,v479:mutbuf,v480:u64,v481:u64,v482:u64,v485:u64,v486:u64,v487:u64,v488:u64)
  v503:u64 = const() {"value":32}
  v504:u64 = call(v479,v503) {"function":"qmodulef0_f20"}
  v505:bool = compare.ne(v504,v486)
  jump b42(v477,v478,v479,v480,v481,v482,v485,v486,v487,v488,v505)
block b42(v490:readbuf,v491:mutbuf,v492:mutbuf,v493:u64,v494:u64,v495:u64,v498:u64,v499:u64,v500:u64,v501:u64,v502:bool)
  branch v502 b44(v490,v491,v492,v493,v494,v495,v498,v499,v500,v501,v502) b43(v490,v491,v492,v493,v494,v495,v498,v499,v500,v501)
block b43(v506:readbuf,v507:mutbuf,v508:mutbuf,v509:u64,v510:u64,v511:u64,v514:u64,v515:u64,v516:u64,v517:u64)
  v532:u64 = const() {"value":40}
  v533:u64 = call(v508,v532) {"function":"qmodulef0_f20"}
  v534:usize = buffer.len(v506)
  v535:u64 = int.cast(v534) {"mode":"wrap"}
  v536:bool = compare.ne(v533,v535)
  jump b44(v506,v507,v508,v509,v510,v511,v514,v515,v516,v517,v536)
block b44(v519:readbuf,v520:mutbuf,v521:mutbuf,v522:u64,v523:u64,v524:u64,v527:u64,v528:u64,v529:u64,v530:u64,v531:bool)
  branch v531 b45(v519,v520,v521) b46(v519,v520,v521,v522,v523,v524,v527,v528,v529,v530)
block b45(v537:readbuf,v538:mutbuf,v539:mutbuf)
  v561:u64 = const() {"value":4294967289}
  v562:u32 = int.cast(v561) {"mode":"wrap"}
  ret(v562)
block b46(v549:readbuf,v550:mutbuf,v551:mutbuf,v552:u64,v553:u64,v554:u64,v557:u64,v558:u64,v559:u64,v560:u64)
  v563:u64 = const() {"value":48}
  v564:u64 = call(v551,v563) {"function":"qmodulef0_f20"}
  v565:u64 = const() {"value":1}
  v566:bool = compare.ne(v564,v565)
  branch v566 b48(v549,v550,v551,v552,v553,v554,v557,v558,v559,v560,v566) b47(v549,v550,v551,v552,v553,v554,v557,v558,v559,v560)
block b47(v567:readbuf,v568:mutbuf,v569:mutbuf,v570:u64,v571:u64,v572:u64,v575:u64,v576:u64,v577:u64,v578:u64)
  v593:u64 = const() {"value":56}
  v594:u64 = call(v569,v593) {"function":"qmodulef0_f20"}
  v595:u64 = const() {"value":0}
  v596:bool = compare.ne(v594,v595)
  jump b48(v567,v568,v569,v570,v571,v572,v575,v576,v577,v578,v596)
block b48(v580:readbuf,v581:mutbuf,v582:mutbuf,v583:u64,v584:u64,v585:u64,v588:u64,v589:u64,v590:u64,v591:u64,v592:bool)
  branch v592 b50(v580,v581,v582,v583,v584,v585,v588,v589,v590,v591,v592) b49(v580,v581,v582,v583,v584,v585,v588,v589,v590,v591)
block b49(v597:readbuf,v598:mutbuf,v599:mutbuf,v600:u64,v601:u64,v602:u64,v605:u64,v606:u64,v607:u64,v608:u64)
  v623:bool = compare.lt(v606,v608)
  jump b50(v597,v598,v599,v600,v601,v602,v605,v606,v607,v608,v623)
block b50(v610:readbuf,v611:mutbuf,v612:mutbuf,v613:u64,v614:u64,v615:u64,v618:u64,v619:u64,v620:u64,v621:u64,v622:bool)
  branch v622 b51(v610,v611,v612) b52(v610,v611,v612,v613,v614,v615,v618,v619,v620,v621)
block b51(v624:readbuf,v625:mutbuf,v626:mutbuf)
  v648:u64 = const() {"value":4294967289}
  v649:u32 = int.cast(v648) {"mode":"wrap"}
  ret(v649)
block b52(v636:readbuf,v637:mutbuf,v638:mutbuf,v639:u64,v640:u64,v641:u64,v644:u64,v645:u64,v646:u64,v647:u64)
  v650:u64 = const() {"value":8}
  v651:u64 = int.mul.wrap(v646,v650)
  v652:usize = buffer.len(v638)
  v653:u64 = int.cast(v652) {"mode":"wrap"}
  v654:u64 = int.sub.wrap(v653,v645)
  v655:bool = compare.gt(v651,v654)
  branch v655 b53(v636,v637,v638) b54(v636,v637,v638,v639,v640,v641,v644,v645,v646,v647)
block b53(v656:readbuf,v657:mutbuf,v658:mutbuf)
  v680:u64 = const() {"value":4294967289}
  v681:u32 = int.cast(v680) {"mode":"wrap"}
  ret(v681)
block b54(v668:readbuf,v669:mutbuf,v670:mutbuf,v671:u64,v672:u64,v673:u64,v676:u64,v677:u64,v678:u64,v679:u64)
  v682:u64 = call(v668,v670,v678,v679,v677,v671) {"function":"qmodulef0_f1"}
  v683:u64 = const() {"value":0}
  v684:bool = compare.ne(v682,v683)
  branch v684 b55(v668,v669,v670,v682) b56(v668,v669,v670,v671,v672,v673,v676,v678,v677)
block b55(v685:readbuf,v686:mutbuf,v687:mutbuf,v698:u64)
  v713:u32 = int.cast(v698) {"mode":"wrap"}
  ret(v713)
block b56(v699:readbuf,v700:mutbuf,v701:mutbuf,v702:u64,v703:u64,v704:u64,v707:u64,v709:u64,v711:u64)
  v714:u64 = call(v699,v701,v709,v707,v711) {"function":"qmodulef0_f2"}
  v715:u64 = const() {"value":4294967289}
  v716:bool = compare.eq(v714,v715)
  branch v716 b57(v699,v700,v701) b58(v699,v700,v701,v702,v703,v704,v709,v711,v714)
block b57(v717:readbuf,v718:mutbuf,v719:mutbuf)
  v747:u64 = const() {"value":4294967289}
  v748:u32 = int.cast(v747) {"mode":"wrap"}
  ret(v748)
block b58(v732:readbuf,v733:mutbuf,v734:mutbuf,v735:u64,v736:u64,v737:u64,v742:u64,v744:u64,v746:u64)
  v749:u64 = const() {"value":1}
  v750:bool = compare.eq(v736,v749)
  v751:u64 = const() {"value":41}
  v752:u64 = int.add.wrap(v746,v751)
  v753:u64 = select(v750,v752,v746)
  v754:usize = buffer.len(v733)
  v755:u64 = int.cast(v754) {"mode":"wrap"}
  v756:bool = compare.gt(v753,v755)
  branch v756 b59(v732,v733,v734) b60(v732,v733,v734,v735,v736,v737,v742,v744,v753)
block b59(v757:readbuf,v758:mutbuf,v759:mutbuf)
  v787:u64 = const() {"value":4294967293}
  v788:u32 = int.cast(v787) {"mode":"wrap"}
  ret(v788)
block b60(v772:readbuf,v773:mutbuf,v774:mutbuf,v775:u64,v776:u64,v777:u64,v782:u64,v784:u64,v786:u64)
  v789:u64 = const() {"value":0}
  v790:u64 = const() {"value":1}
  v791:bool = compare.eq(v776,v790)
  branch v791 b61(v772,v773,v774,v775,v776,v777,v782,v784,v786) b63(v772,v773,v774,v775,v776,v777,v782,v784,v786,v789)
block b61(v792:readbuf,v793:mutbuf,v794:mutbuf,v795:u64,v796:u64,v797:u64,v802:u64,v804:u64,v806:u64)
  v824:u64 = const() {"value":0}
  v825:u64 = const() {"value":5}
  v826:u64 = call(v793,v824,v825) {"function":"qmodulef0_f21"}
  v827:u64 = const() {"value":8}
  v828:u64 = const() {"value":16}
  v829:u64 = int.sub.wrap(v806,v828)
  v830:u64 = call(v793,v827,v829) {"function":"qmodulef0_f21"}
  v831:u64 = const() {"value":2}
  v832:u64 = call(v793,v828,v831) {"function":"qmodulef0_f21"}
  v833:u64 = const() {"value":24}
  jump b63(v792,v793,v794,v795,v796,v797,v802,v804,v806,v833)
block b63(v834:readbuf,v835:mutbuf,v836:mutbuf,v837:u64,v838:u64,v839:u64,v844:u64,v846:u64,v848:u64,v849:u64)
  v850:u64 = call(v834,v835,v836,v844,v846,v849) {"function":"qmodulef0_f3"}
  v851:u64 = const() {"value":1}
  v852:bool = compare.eq(v838,v851)
  branch v852 b64(v834,v835,v836,v837,v838,v839,v844,v848,v850) b66(v834,v835,v836,v837,v838,v839,v844,v848,v850)
block b64(v853:readbuf,v854:mutbuf,v855:mutbuf,v856:u64,v857:u64,v858:u64,v863:u64,v867:u64,v868:u64)
  v885:u64 = const() {"value":1}
  v886:u64 = call(v854,v868,v885) {"function":"qmodulef0_f21"}
  v887:u64 = const() {"value":8}
  v888:u64 = int.add.wrap(v868,v887)
  v889:u64 = call(v854,v888,v885) {"function":"qmodulef0_f21"}
  v890:u64 = const() {"value":16}
  v891:u64 = int.add.wrap(v868,v890)
  v892:usize = int.cast(v891) {"mode":"wrap"}
  v893:u8 = int.cast(v858) {"mode":"wrap"}
  _ = buffer.store(v854,v892,v893)
  v894:u64 = const() {"value":17}
  v895:u64 = int.add.wrap(v868,v894)
  jump b66(v853,v854,v855,v856,v857,v858,v863,v867,v895)
block b66(v896:readbuf,v897:mutbuf,v898:mutbuf,v899:u64,v900:u64,v901:u64,v906:u64,v910:u64,v911:u64)
  v912:bool = compare.ne(v911,v910)
  branch v912 b67(v896,v897,v898) b68(v896,v897,v898,v899,v900,v901,v906,v910)
block b67(v913:readbuf,v914:mutbuf,v915:mutbuf)
  v945:u64 = const() {"value":4294967289}
  v946:u32 = int.cast(v945) {"mode":"wrap"}
  ret(v946)
block b68(v929:readbuf,v930:mutbuf,v931:mutbuf,v932:u64,v933:u64,v934:u64,v939:u64,v943:u64)
  v947:u64 = const() {"value":0}
  v948:u64 = const() {"value":3544421186811283784}
  v949:u64 = call(v931,v947,v948) {"function":"qmodulef0_f21"}
  v950:u64 = const() {"value":8}
  v951:u64 = call(v931,v950,v943) {"function":"qmodulef0_f21"}
  v952:u64 = const() {"value":16}
  v953:u64 = call(v931,v952,v932) {"function":"qmodulef0_f21"}
  v954:u64 = const() {"value":24}
  v955:u64 = call(v931,v954,v933) {"function":"qmodulef0_f21"}
  v956:u64 = const() {"value":32}
  v957:u64 = call(v931,v956,v934) {"function":"qmodulef0_f21"}
  v958:u64 = const() {"value":40}
  v959:usize = buffer.len(v929)
  v960:u64 = int.cast(v959) {"mode":"wrap"}
  v961:u64 = call(v931,v958,v960) {"function":"qmodulef0_f21"}
  v962:u64 = const() {"value":48}
  v963:u64 = call(v931,v962,v939) {"function":"qmodulef0_f21"}
  v964:u64 = const() {"value":56}
  v965:u64 = const() {"value":1}
  v966:u64 = call(v931,v964,v965) {"function":"qmodulef0_f21"}
  v967:u32 = int.cast(v943) {"mode":"wrap"}
  ret(v967)
end
fn qmodulef0_f1(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4,v5,v6)
block b1(v7:readbuf,v8:mutbuf,v9:u64,v10:u64,v11:u64,v12:u64,v13:u64)
  v14:bool = compare.lt(v13,v9)
  branch v14 b2(v7,v8,v9,v10,v11,v12,v13) b3(v7,v8)
block b2(v15:readbuf,v16:mutbuf,v17:u64,v18:u64,v19:u64,v20:u64,v21:u64)
  v29:u64 = const() {"value":64}
  v30:u64 = const() {"value":56}
  v31:u64 = int.mul.wrap(v21,v30)
  v32:u64 = int.add.wrap(v29,v31)
  v33:u64 = call(v16,v32) {"function":"qmodulef0_f20"}
  v34:u64 = const() {"value":8}
  v35:u64 = int.add.wrap(v32,v34)
  v36:u64 = call(v16,v35) {"function":"qmodulef0_f20"}
  v37:u64 = const() {"value":16}
  v38:u64 = int.add.wrap(v32,v37)
  v39:u64 = call(v16,v38) {"function":"qmodulef0_f20"}
  v40:u64 = const() {"value":24}
  v41:u64 = int.add.wrap(v32,v40)
  v42:u64 = call(v16,v41) {"function":"qmodulef0_f20"}
  v43:u64 = const() {"value":32}
  v44:u64 = int.add.wrap(v32,v43)
  v45:u64 = call(v16,v44) {"function":"qmodulef0_f20"}
  v46:u64 = const() {"value":40}
  v47:u64 = int.add.wrap(v32,v46)
  v48:u64 = call(v16,v47) {"function":"qmodulef0_f20"}
  v49:u64 = const() {"value":48}
  v50:u64 = int.add.wrap(v32,v49)
  v51:u64 = call(v16,v50) {"function":"qmodulef0_f20"}
  v52:u64 = const() {"value":6}
  v53:bool = compare.gt(v33,v52)
  branch v53 b4(v15,v16) b5(v15,v16,v17,v18,v19,v20,v21,v33,v36,v39,v42,v45,v48,v51)
block b3(v22:readbuf,v23:mutbuf)
  v720:u64 = const() {"value":0}
  ret(v720)
block b4(v54:readbuf,v55:mutbuf)
  v84:u64 = const() {"value":4294967289}
  ret(v84)
block b5(v69:readbuf,v70:mutbuf,v71:u64,v72:u64,v73:u64,v74:u64,v75:u64,v77:u64,v78:u64,v79:u64,v80:u64,v81:u64,v82:u64,v83:u64)
  v85:u64 = const() {"value":0}
  v86:bool = compare.eq(v75,v85)
  branch v86 b6(v69,v70,v71,v72,v73,v74,v75,v77,v78,v79,v80,v81,v82,v83) b7(v69,v70,v71,v72,v73,v74,v75,v77,v78,v79,v80,v81,v82,v83)
block b6(v87:readbuf,v88:mutbuf,v89:u64,v90:u64,v91:u64,v92:u64,v93:u64,v95:u64,v96:u64,v97:u64,v98:u64,v99:u64,v100:u64,v101:u64)
  v117:u64 = const() {"value":18446744073709551615}
  v118:bool = compare.ne(v96,v117)
  v119:bool = compare.ne(v97,v117)
  v120:bool = bool.or(v118,v119)
  branch v120 b8(v87,v88) b12(v87,v88,v89,v90,v91,v92,v93,v95,v96,v97,v98,v99,v100,v101)
block b7(v102:readbuf,v103:mutbuf,v104:u64,v105:u64,v106:u64,v107:u64,v108:u64,v110:u64,v111:u64,v112:u64,v113:u64,v114:u64,v115:u64,v116:u64)
  v152:bool = compare.ge(v111,v108)
  branch v152 b10(v102,v103) b12(v102,v103,v104,v105,v106,v107,v108,v110,v111,v112,v113,v114,v115,v116)
block b8(v121:readbuf,v122:mutbuf)
  v151:u64 = const() {"value":4294967289}
  ret(v151)
block b10(v153:readbuf,v154:mutbuf)
  v183:u64 = const() {"value":4294967289}
  ret(v183)
block b12(v184:readbuf,v185:mutbuf,v186:u64,v187:u64,v188:u64,v189:u64,v190:u64,v192:u64,v193:u64,v194:u64,v195:u64,v196:u64,v197:u64,v198:u64)
  v199:u64 = const() {"value":18446744073709551615}
  v200:bool = compare.ne(v194,v199)
  branch v200 b13(v184,v185,v186,v187,v188,v189,v190,v192,v193,v194,v195,v196,v197,v198) b17(v184,v185,v186,v187,v188,v189,v190,v192,v193,v195,v196,v197,v198)
block b13(v201:readbuf,v202:mutbuf,v203:u64,v204:u64,v205:u64,v206:u64,v207:u64,v209:u64,v210:u64,v211:u64,v212:u64,v213:u64,v214:u64,v215:u64)
  v231:bool = compare.le(v211,v207)
  v232:bool = compare.ge(v211,v203)
  v233:bool = bool.or(v231,v232)
  branch v233 b15(v201,v202) b17(v201,v202,v203,v204,v205,v206,v207,v209,v210,v212,v213,v214,v215)
block b15(v234:readbuf,v235:mutbuf)
  v264:u64 = const() {"value":4294967289}
  ret(v264)
block b17(v265:readbuf,v266:mutbuf,v267:u64,v268:u64,v269:u64,v270:u64,v271:u64,v273:u64,v274:u64,v276:u64,v277:u64,v278:u64,v279:u64)
  v280:u64 = const() {"value":18446744073709551615}
  v281:bool = compare.ne(v274,v280)
  branch v281 b18(v265,v266,v267,v268,v269,v270,v271,v273,v274,v276,v277,v278,v279) b19(v265,v266,v267,v268,v269,v270,v271,v273,v276,v277,v278,v279,v281)
block b18(v282:readbuf,v283:mutbuf,v284:u64,v285:u64,v286:u64,v287:u64,v288:u64,v290:u64,v291:u64,v293:u64,v294:u64,v295:u64,v296:u64)
  v314:u64 = const() {"value":64}
  v315:u64 = const() {"value":56}
  v316:u64 = int.mul.wrap(v291,v315)
  v317:u64 = int.add.wrap(v314,v316)
  v318:u64 = call(v283,v317) {"function":"qmodulef0_f20"}
  v319:u64 = const() {"value":6}
  v320:bool = compare.eq(v318,v319)
  jump b19(v282,v283,v284,v285,v286,v287,v288,v290,v293,v294,v295,v296,v320)
block b19(v298:readbuf,v299:mutbuf,v300:u64,v301:u64,v302:u64,v303:u64,v304:u64,v306:u64,v309:u64,v310:u64,v311:u64,v312:u64,v313:bool)
  branch v313 b20(v298,v299,v300,v301,v302,v303,v304,v306,v309,v310,v311,v312) b21(v298,v299,v300,v301,v302,v303,v304,v306,v309,v310,v311,v312)
block b20(v321:readbuf,v322:mutbuf,v323:u64,v324:u64,v325:u64,v326:u64,v327:u64,v329:u64,v332:u64,v333:u64,v334:u64,v335:u64)
  v351:bool = compare.lt(v334,v324)
  v352:bool = compare.gt(v334,v325)
  v353:bool = bool.or(v351,v352)
  v354:u64 = int.sub.wrap(v325,v334)
  v355:bool = compare.gt(v335,v354)
  v356:bool = bool.or(v353,v355)
  branch v356 b22(v321,v322) b26(v321,v322,v323,v324,v325,v326,v327,v329,v332,v333)
block b21(v336:readbuf,v337:mutbuf,v338:u64,v339:u64,v340:u64,v341:u64,v342:u64,v344:u64,v347:u64,v348:u64,v349:u64,v350:u64)
  v388:u64 = const() {"value":0}
  v389:bool = compare.ne(v349,v388)
  v390:bool = compare.ne(v350,v388)
  v391:bool = bool.or(v389,v390)
  branch v391 b24(v336,v337) b26(v336,v337,v338,v339,v340,v341,v342,v344,v347,v348)
block b22(v357:readbuf,v358:mutbuf)
  v387:u64 = const() {"value":4294967289}
  ret(v387)
block b24(v392:readbuf,v393:mutbuf)
  v422:u64 = const() {"value":4294967289}
  ret(v422)
block b26(v423:readbuf,v424:mutbuf,v425:u64,v426:u64,v427:u64,v428:u64,v429:u64,v431:u64,v434:u64,v435:u64)
  v438:u64 = const() {"value":4}
  v439:bool = compare.eq(v431,v438)
  branch v439 b27(v423,v424,v425,v426,v427,v428,v429,v431,v434,v435) b31(v423,v424,v425,v426,v427,v428,v429,v431,v434,v435)
block b27(v440:readbuf,v441:mutbuf,v442:u64,v443:u64,v444:u64,v445:u64,v446:u64,v448:u64,v451:u64,v452:u64)
  v470:bool = compare.lt(v451,v443)
  v471:bool = compare.gt(v451,v444)
  v472:bool = bool.or(v470,v471)
  v473:u64 = int.sub.wrap(v444,v451)
  v474:bool = compare.gt(v452,v473)
  v475:bool = bool.or(v472,v474)
  branch v475 b29(v440,v441) b31(v440,v441,v442,v443,v444,v445,v446,v448,v451,v452)
block b29(v476:readbuf,v477:mutbuf)
  v506:u64 = const() {"value":4294967289}
  ret(v506)
block b31(v507:readbuf,v508:mutbuf,v509:u64,v510:u64,v511:u64,v512:u64,v513:u64,v515:u64,v518:u64,v519:u64)
  v522:u64 = const() {"value":3}
  v523:bool = compare.eq(v515,v522)
  branch v523 b32(v507,v508,v509,v510,v511,v512,v513,v518,v519) b42(v507,v508,v509,v510,v511,v512,v513)
block b32(v524:readbuf,v525:mutbuf,v526:u64,v527:u64,v528:u64,v529:u64,v530:u64,v535:u64,v536:u64)
  v554:usize = buffer.len(v524)
  v555:u64 = int.cast(v554) {"mode":"wrap"}
  v556:bool = compare.gt(v535,v555)
  branch v556 b35(v524,v525,v526,v527,v528,v529,v530,v535,v536,v556) b34(v524,v525,v526,v527,v528,v529,v530,v535,v536)
block b34(v557:readbuf,v558:mutbuf,v559:u64,v560:u64,v561:u64,v562:u64,v563:u64,v568:u64,v569:u64)
  v589:u64 = const() {"value":1}
  v590:bool = compare.lt(v569,v589)
  jump b35(v557,v558,v559,v560,v561,v562,v563,v568,v569,v590)
block b35(v573:readbuf,v574:mutbuf,v575:u64,v576:u64,v577:u64,v578:u64,v579:u64,v584:u64,v585:u64,v588:bool)
  branch v588 b37(v573,v574,v575,v576,v577,v578,v579,v584,v585,v588) b36(v573,v574,v575,v576,v577,v578,v579,v584,v585)
block b36(v591:readbuf,v592:mutbuf,v593:u64,v594:u64,v595:u64,v596:u64,v597:u64,v602:u64,v603:u64)
  v623:usize = buffer.len(v591)
  v624:u64 = int.cast(v623) {"mode":"wrap"}
  v625:u64 = int.sub.wrap(v624,v602)
  v626:bool = compare.gt(v603,v625)
  jump b37(v591,v592,v593,v594,v595,v596,v597,v602,v603,v626)
block b37(v607:readbuf,v608:mutbuf,v609:u64,v610:u64,v611:u64,v612:u64,v613:u64,v618:u64,v619:u64,v622:bool)
  branch v622 b38(v607,v608) b39(v607,v608,v609,v610,v611,v612,v613,v618,v619)
block b38(v627:readbuf,v628:mutbuf)
  v657:u64 = const() {"value":4294967289}
  ret(v657)
block b39(v642:readbuf,v643:mutbuf,v644:u64,v645:u64,v646:u64,v647:u64,v648:u64,v653:u64,v654:u64)
  v658:usize = int.cast(v653) {"mode":"wrap"}
  v659:u8 = buffer.load(v642,v658)
  v660:u64 = int.cast(v659) {"mode":"wrap"}
  v661:u64 = const() {"value":45}
  v662:bool = compare.eq(v660,v661)
  v663:u64 = const() {"value":1}
  v664:u64 = int.sub.wrap(v654,v663)
  v665:u64 = select(v662,v664,v654)
  v666:u64 = const() {"value":0}
  v667:bool = compare.ne(v647,v666)
  v668:bool = compare.gt(v665,v647)
  v669:bool = bool.and(v667,v668)
  branch v669 b40(v642,v643) b42(v642,v643,v644,v645,v646,v647,v648)
block b40(v670:readbuf,v671:mutbuf)
  v702:u64 = const() {"value":4294967290}
  ret(v702)
block b42(v703:readbuf,v704:mutbuf,v705:u64,v706:u64,v707:u64,v708:u64,v709:u64)
  v718:u64 = const() {"value":1}
  v719:u64 = int.add.wrap(v709,v718)
  jump b1(v703,v704,v705,v706,v707,v708,v719)
end
fn qmodulef0_f2(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4,v5,v2)
block b1(v6:readbuf,v7:mutbuf,v8:u64,v9:u64,v10:u64,v11:u64,v12:u64)
  v13:u64 = const() {"value":0}
  v14:bool = compare.ne(v12,v13)
  branch v14 b2(v6,v7,v8,v9,v10,v11,v12) b3(v6,v7,v8,v10,v11)
block b2(v15:readbuf,v16:mutbuf,v17:u64,v18:u64,v19:u64,v20:u64,v21:u64)
  v29:u64 = const() {"value":1}
  v30:u64 = int.sub.wrap(v21,v29)
  v31:u64 = const() {"value":64}
  v32:u64 = const() {"value":56}
  v33:u64 = int.mul.wrap(v30,v32)
  v34:u64 = int.add.wrap(v31,v33)
  v35:u64 = call(v16,v34) {"function":"qmodulef0_f20"}
  v36:u64 = const() {"value":24}
  v37:u64 = int.add.wrap(v34,v36)
  v38:u64 = call(v16,v37) {"function":"qmodulef0_f20"}
  v39:u64 = const() {"value":32}
  v40:u64 = int.add.wrap(v34,v39)
  v41:u64 = call(v16,v40) {"function":"qmodulef0_f20"}
  v42:u64 = const() {"value":16}
  v43:bool = compare.eq(v35,v29)
  v44:u64 = const() {"value":2}
  v45:bool = compare.eq(v35,v44)
  v46:bool = bool.or(v43,v45)
  v47:u64 = const() {"value":17}
  v48:u64 = select(v46,v47,v42)
  v49:u64 = const() {"value":3}
  v50:bool = compare.eq(v35,v49)
  v51:u64 = const() {"value":4}
  v52:bool = compare.eq(v35,v51)
  v53:bool = bool.or(v50,v52)
  branch v53 b4(v15,v16,v17,v18,v19,v20,v30,v35,v38,v41,v48) b12(v15,v16,v17,v18,v19,v20,v30,v35,v38,v41,v48)
block b3(v22:readbuf,v23:mutbuf,v24:u64,v26:u64,v27:u64)
  v499:u64 = const() {"value":1}
  v500:u64 = int.sub.wrap(v24,v499)
  v501:bool = compare.ne(v27,v500)
  branch v501 b32(v22,v23) b33(v22,v23,v26)
block b4(v54:readbuf,v55:mutbuf,v56:u64,v57:u64,v58:u64,v59:u64,v60:u64,v62:u64,v63:u64,v64:u64,v65:u64)
  v78:u64 = int.add.wrap(v65,v64)
  v79:u64 = const() {"value":3}
  v80:bool = compare.eq(v62,v79)
  branch v80 b6(v54,v55,v56,v57,v58,v59,v60,v62,v63,v64,v78) b7(v54,v55,v56,v57,v58,v59,v60,v62,v63,v64,v78,v80)
block b6(v81:readbuf,v82:mutbuf,v83:u64,v84:u64,v85:u64,v86:u64,v87:u64,v89:u64,v90:u64,v91:u64,v92:u64)
  v107:u64 = const() {"value":2}
  v108:bool = compare.eq(v91,v107)
  jump b7(v81,v82,v83,v84,v85,v86,v87,v89,v90,v91,v92,v108)
block b7(v94:readbuf,v95:mutbuf,v96:u64,v97:u64,v98:u64,v99:u64,v100:u64,v102:u64,v103:u64,v104:u64,v105:u64,v106:bool)
  branch v106 b8(v94,v95,v96,v97,v98,v99,v100,v102,v103,v104,v105) b9(v94,v95,v96,v97,v98,v99,v100,v102,v103,v104,v105,v106)
block b8(v109:readbuf,v110:mutbuf,v111:u64,v112:u64,v113:u64,v114:u64,v115:u64,v117:u64,v118:u64,v119:u64,v120:u64)
  v135:usize = int.cast(v118) {"mode":"wrap"}
  v136:u8 = buffer.load(v109,v135)
  v137:u64 = int.cast(v136) {"mode":"wrap"}
  v138:u64 = const() {"value":45}
  v139:bool = compare.eq(v137,v138)
  jump b9(v109,v110,v111,v112,v113,v114,v115,v117,v118,v119,v120,v139)
block b9(v122:readbuf,v123:mutbuf,v124:u64,v125:u64,v126:u64,v127:u64,v128:u64,v130:u64,v131:u64,v132:u64,v133:u64,v134:bool)
  branch v134 b10(v122,v123,v124,v125,v126,v127,v128,v130,v131,v132,v133) b11(v122,v123,v124,v125,v126,v127,v128,v130,v131,v132,v133,v134)
block b10(v140:readbuf,v141:mutbuf,v142:u64,v143:u64,v144:u64,v145:u64,v146:u64,v148:u64,v149:u64,v150:u64,v151:u64)
  v166:u64 = const() {"value":1}
  v167:u64 = int.add.wrap(v149,v166)
  v168:usize = int.cast(v167) {"mode":"wrap"}
  v169:u8 = buffer.load(v140,v168)
  v170:u64 = int.cast(v169) {"mode":"wrap"}
  v171:u64 = const() {"value":48}
  v172:bool = compare.eq(v170,v171)
  jump b11(v140,v141,v142,v143,v144,v145,v146,v148,v149,v150,v151,v172)
block b11(v153:readbuf,v154:mutbuf,v155:u64,v156:u64,v157:u64,v158:u64,v159:u64,v161:u64,v162:u64,v163:u64,v164:u64,v165:bool)
  v173:u64 = const() {"value":17}
  v174:u64 = select(v165,v173,v164)
  jump b12(v153,v154,v155,v156,v157,v158,v159,v161,v162,v163,v174)
block b12(v175:readbuf,v176:mutbuf,v177:u64,v178:u64,v179:u64,v180:u64,v181:u64,v183:u64,v184:u64,v185:u64,v186:u64)
  v187:u64 = const() {"value":5}
  v188:bool = compare.eq(v183,v187)
  v189:u64 = const() {"value":6}
  v190:bool = compare.eq(v183,v189)
  v191:bool = bool.or(v188,v190)
  branch v191 b13(v175,v176,v177,v178,v179,v180,v181,v183,v184,v185) b29(v175,v176,v177,v178,v179,v180,v181,v186)
block b13(v192:readbuf,v193:mutbuf,v194:u64,v195:u64,v196:u64,v197:u64,v198:u64,v200:u64,v201:u64,v202:u64)
  v216:u64 = const() {"value":24}
  v217:u64 = const() {"value":0}
  v218:bool = compare.gt(v202,v194)
  branch v218 b15(v192,v193) b17(v192,v193,v194,v195,v196,v197,v198,v200,v202,v216,v201,v217)
block b15(v219:readbuf,v220:mutbuf)
  v247:u64 = const() {"value":4294967289}
  ret(v247)
block b17(v248:readbuf,v249:mutbuf,v250:u64,v251:u64,v252:u64,v253:u64,v254:u64,v256:u64,v258:u64,v259:u64,v260:u64,v261:u64)
  v262:bool = compare.lt(v261,v258)
  branch v262 b18(v248,v249,v250,v251,v252,v253,v254,v256,v258,v259,v260,v261) b19(v248,v249,v250,v251,v252,v253,v254,v258,v259,v260)
block b18(v263:readbuf,v264:mutbuf,v265:u64,v266:u64,v267:u64,v268:u64,v269:u64,v271:u64,v273:u64,v274:u64,v275:u64,v276:u64)
  v291:bool = compare.le(v275,v269)
  v292:bool = compare.ge(v275,v265)
  v293:bool = bool.or(v291,v292)
  branch v293 b20(v263,v264) b21(v263,v264,v265,v266,v267,v268,v269,v271,v273,v274,v275,v276)
block b19(v277:readbuf,v278:mutbuf,v279:u64,v280:u64,v281:u64,v282:u64,v283:u64,v287:u64,v288:u64,v289:u64)
  v425:u64 = const() {"value":18446744073709551615}
  v426:bool = compare.ne(v289,v425)
  branch v426 b27(v277,v278) b28(v277,v278,v279,v280,v281,v282,v283,v287,v288)
block b20(v294:readbuf,v295:mutbuf)
  v322:u64 = const() {"value":4294967289}
  ret(v322)
block b21(v308:readbuf,v309:mutbuf,v310:u64,v311:u64,v312:u64,v313:u64,v314:u64,v316:u64,v318:u64,v319:u64,v320:u64,v321:u64)
  v323:u64 = const() {"value":64}
  v324:u64 = const() {"value":56}
  v325:u64 = int.mul.wrap(v320,v324)
  v326:u64 = int.add.wrap(v323,v325)
  v327:u64 = const() {"value":8}
  v328:u64 = int.add.wrap(v326,v327)
  v329:u64 = call(v309,v328) {"function":"qmodulef0_f20"}
  v330:bool = compare.ne(v329,v314)
  branch v330 b22(v308,v309) b23(v308,v309,v310,v311,v312,v313,v314,v316,v318,v319,v320,v321,v326)
block b22(v331:readbuf,v332:mutbuf)
  v361:u64 = const() {"value":4294967289}
  ret(v361)
block b23(v346:readbuf,v347:mutbuf,v348:u64,v349:u64,v350:u64,v351:u64,v352:u64,v354:u64,v356:u64,v357:u64,v358:u64,v359:u64,v360:u64)
  v362:u64 = const() {"value":8}
  v363:u64 = int.mul.wrap(v358,v362)
  v364:u64 = int.add.wrap(v350,v363)
  v365:u64 = call(v347,v364) {"function":"qmodulef0_f20"}
  v366:u64 = int.add.wrap(v357,v365)
  v367:u64 = const() {"value":6}
  v368:bool = compare.eq(v354,v367)
  branch v368 b24(v346,v347,v348,v349,v350,v351,v352,v354,v356,v366,v359,v360) b26(v346,v347,v348,v349,v350,v351,v352,v354,v356,v366,v359,v360)
block b24(v369:readbuf,v370:mutbuf,v371:u64,v372:u64,v373:u64,v374:u64,v375:u64,v377:u64,v379:u64,v380:u64,v382:u64,v383:u64)
  v399:u64 = const() {"value":16}
  v400:u64 = int.add.wrap(v380,v399)
  v401:u64 = const() {"value":48}
  v402:u64 = int.add.wrap(v383,v401)
  v403:u64 = call(v370,v402) {"function":"qmodulef0_f20"}
  v404:u64 = int.add.wrap(v400,v403)
  jump b26(v369,v370,v371,v372,v373,v374,v375,v377,v379,v404,v382,v383)
block b26(v405:readbuf,v406:mutbuf,v407:u64,v408:u64,v409:u64,v410:u64,v411:u64,v413:u64,v415:u64,v416:u64,v418:u64,v419:u64)
  v420:u64 = const() {"value":16}
  v421:u64 = int.add.wrap(v419,v420)
  v422:u64 = call(v406,v421) {"function":"qmodulef0_f20"}
  v423:u64 = const() {"value":1}
  v424:u64 = int.add.wrap(v418,v423)
  jump b17(v405,v406,v407,v408,v409,v410,v411,v413,v415,v416,v422,v424)
block b27(v427:readbuf,v428:mutbuf)
  v455:u64 = const() {"value":4294967289}
  ret(v455)
block b28(v441:readbuf,v442:mutbuf,v443:u64,v444:u64,v445:u64,v446:u64,v447:u64,v451:u64,v452:u64)
  v456:u64 = int.add.wrap(v446,v451)
  jump b29(v441,v442,v443,v444,v445,v456,v447,v452)
block b29(v457:readbuf,v458:mutbuf,v459:u64,v460:u64,v461:u64,v462:u64,v463:u64,v468:u64)
  v469:bool = compare.gt(v468,v460)
  branch v469 b30(v457,v458) b31(v457,v458,v459,v460,v461,v462,v463,v468)
block b30(v470:readbuf,v471:mutbuf)
  v494:u64 = const() {"value":4294967289}
  ret(v494)
block b31(v482:readbuf,v483:mutbuf,v484:u64,v485:u64,v486:u64,v487:u64,v488:u64,v493:u64)
  v495:u64 = const() {"value":8}
  v496:u64 = int.mul.wrap(v488,v495)
  v497:u64 = int.add.wrap(v486,v496)
  v498:u64 = call(v483,v497,v493) {"function":"qmodulef0_f21"}
  jump b1(v482,v483,v484,v485,v486,v487,v488)
block b32(v502:readbuf,v503:mutbuf)
  v516:u64 = const() {"value":4294967289}
  ret(v516)
block b33(v509:readbuf,v510:mutbuf,v513:u64)
  v517:u64 = call(v510,v513) {"function":"qmodulef0_f20"}
  ret(v517)
end
fn qmodulef0_f3(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4,v5,v6)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf,v10:u64,v11:u64,v12:u64,v13:u64)
  v14:bool = compare.lt(v13,v10)
  branch v14 b2(v7,v8,v9,v10,v11,v12,v13) b3(v7,v8,v9,v12)
block b2(v15:readbuf,v16:mutbuf,v17:mutbuf,v18:u64,v19:u64,v20:u64,v21:u64)
  v29:u64 = const() {"value":64}
  v30:u64 = const() {"value":56}
  v31:u64 = int.mul.wrap(v21,v30)
  v32:u64 = int.add.wrap(v29,v31)
  v33:u64 = call(v17,v32) {"function":"qmodulef0_f20"}
  v34:u64 = const() {"value":8}
  v35:u64 = int.add.wrap(v32,v34)
  v36:u64 = call(v17,v35) {"function":"qmodulef0_f20"}
  v37:u64 = const() {"value":24}
  v38:u64 = int.add.wrap(v32,v37)
  v39:u64 = call(v17,v38) {"function":"qmodulef0_f20"}
  v40:u64 = const() {"value":32}
  v41:u64 = int.add.wrap(v32,v40)
  v42:u64 = call(v17,v41) {"function":"qmodulef0_f20"}
  v43:u64 = const() {"value":18446744073709551615}
  v44:bool = compare.ne(v36,v43)
  branch v44 b4(v15,v16,v17,v18,v19,v20,v21,v32,v33,v36,v39,v42) b5(v15,v16,v17,v18,v19,v20,v21,v32,v33,v39,v42,v44)
block b3(v22:readbuf,v23:mutbuf,v24:mutbuf,v27:u64)
  ret(v27)
block b4(v45:readbuf,v46:mutbuf,v47:mutbuf,v48:u64,v49:u64,v50:u64,v51:u64,v52:u64,v53:u64,v54:u64,v55:u64,v56:u64)
  v71:u64 = const() {"value":64}
  v72:u64 = const() {"value":56}
  v73:u64 = int.mul.wrap(v54,v72)
  v74:u64 = int.add.wrap(v71,v73)
  v75:u64 = call(v47,v74) {"function":"qmodulef0_f20"}
  v76:u64 = const() {"value":6}
  v77:bool = compare.eq(v75,v76)
  jump b5(v45,v46,v47,v48,v49,v50,v51,v52,v53,v55,v56,v77)
block b5(v58:readbuf,v59:mutbuf,v60:mutbuf,v61:u64,v62:u64,v63:u64,v64:u64,v65:u64,v66:u64,v68:u64,v69:u64,v70:bool)
  branch v70 b6(v58,v59,v60,v61,v62,v63,v64,v65,v66,v68,v69) b8(v58,v59,v60,v61,v62,v63,v64,v66,v68,v69)
block b6(v78:readbuf,v79:mutbuf,v80:mutbuf,v81:u64,v82:u64,v83:u64,v84:u64,v85:u64,v86:u64,v88:u64,v89:u64)
  v102:u64 = const() {"value":40}
  v103:u64 = int.add.wrap(v85,v102)
  v104:u64 = call(v80,v103) {"function":"qmodulef0_f20"}
  v105:u64 = const() {"value":48}
  v106:u64 = int.add.wrap(v85,v105)
  v107:u64 = call(v80,v106) {"function":"qmodulef0_f20"}
  v108:u64 = const() {"value":4}
  v109:u64 = call(v79,v83,v108) {"function":"qmodulef0_f21"}
  v110:u64 = const() {"value":8}
  v111:u64 = int.add.wrap(v83,v110)
  v112:u64 = call(v79,v111,v107) {"function":"qmodulef0_f21"}
  v113:u64 = const() {"value":16}
  v114:u64 = int.add.wrap(v83,v113)
  v115:u64 = call(v80,v79,v104,v114,v107) {"function":"qmodulef0_f5"}
  v116:u64 = int.add.wrap(v114,v107)
  jump b8(v78,v79,v80,v81,v82,v116,v84,v86,v88,v89)
block b8(v117:readbuf,v118:mutbuf,v119:mutbuf,v120:u64,v121:u64,v122:u64,v123:u64,v125:u64,v127:u64,v128:u64)
  v129:u64 = const() {"value":1}
  v130:bool = compare.eq(v125,v129)
  v131:u64 = const() {"value":2}
  v132:bool = compare.eq(v125,v131)
  v133:bool = bool.or(v130,v132)
  v134:u64 = select(v133,v129,v125)
  v135:u64 = const() {"value":3}
  v136:bool = compare.eq(v125,v135)
  v137:u64 = select(v136,v131,v134)
  v138:u64 = const() {"value":8}
  v139:u64 = int.mul.wrap(v123,v138)
  v140:u64 = int.add.wrap(v121,v139)
  v141:u64 = call(v119,v140) {"function":"qmodulef0_f20"}
  v142:u64 = const() {"value":16}
  v143:u64 = int.sub.wrap(v141,v142)
  v144:u64 = call(v118,v122,v137) {"function":"qmodulef0_f21"}
  v145:u64 = int.add.wrap(v122,v138)
  v146:u64 = call(v118,v145,v143) {"function":"qmodulef0_f21"}
  v147:u64 = int.add.wrap(v122,v142)
  v148:u64 = const() {"value":5}
  v149:bool = compare.eq(v125,v148)
  v150:u64 = const() {"value":6}
  v151:bool = compare.eq(v125,v150)
  v152:bool = bool.or(v149,v151)
  branch v152 b9(v117,v118,v119,v120,v121,v147,v123,v128) b10(v117,v118,v119,v120,v121,v147,v123,v125,v127,v128,v143)
block b9(v153:readbuf,v154:mutbuf,v155:mutbuf,v156:u64,v157:u64,v158:u64,v159:u64,v164:u64)
  v181:u64 = call(v154,v158,v164) {"function":"qmodulef0_f21"}
  v182:u64 = const() {"value":8}
  v183:u64 = int.add.wrap(v158,v182)
  jump b27(v153,v154,v155,v156,v157,v183,v159)
block b10(v167:readbuf,v168:mutbuf,v169:mutbuf,v170:u64,v171:u64,v172:u64,v173:u64,v175:u64,v177:u64,v178:u64,v180:u64)
  v184:u64 = const() {"value":1}
  v185:bool = compare.eq(v175,v184)
  v186:u64 = const() {"value":2}
  v187:bool = compare.eq(v175,v186)
  v188:bool = bool.or(v185,v187)
  branch v188 b11(v167,v168,v169,v170,v171,v172,v173,v175,v177,v178,v180) b13(v167,v168,v169,v170,v171,v172,v173,v175,v177,v178,v180)
block b11(v189:readbuf,v190:mutbuf,v191:mutbuf,v192:u64,v193:u64,v194:u64,v195:u64,v197:u64,v199:u64,v200:u64,v202:u64)
  v217:u64 = const() {"value":1}
  v218:u64 = int.sub.wrap(v197,v217)
  v219:usize = int.cast(v194) {"mode":"wrap"}
  v220:u8 = int.cast(v218) {"mode":"wrap"}
  _ = buffer.store(v190,v219,v220)
  jump b13(v189,v190,v191,v192,v193,v194,v195,v197,v199,v200,v202)
block b13(v221:readbuf,v222:mutbuf,v223:mutbuf,v224:u64,v225:u64,v226:u64,v227:u64,v229:u64,v231:u64,v232:u64,v234:u64)
  v235:u64 = const() {"value":3}
  v236:bool = compare.eq(v229,v235)
  branch v236 b14(v221,v222,v223,v224,v225,v226,v227,v229,v231,v232,v234) b23(v221,v222,v223,v224,v225,v226,v227,v229,v231,v232,v234)
block b14(v237:readbuf,v238:mutbuf,v239:mutbuf,v240:u64,v241:u64,v242:u64,v243:u64,v245:u64,v247:u64,v248:u64,v250:u64)
  v265:u64 = const() {"value":2}
  v266:bool = compare.eq(v248,v265)
  branch v266 b16(v237,v238,v239,v240,v241,v242,v243,v245,v247,v248,v250) b17(v237,v238,v239,v240,v241,v242,v243,v245,v247,v248,v250,v266)
block b16(v267:readbuf,v268:mutbuf,v269:mutbuf,v270:u64,v271:u64,v272:u64,v273:u64,v275:u64,v277:u64,v278:u64,v280:u64)
  v297:usize = int.cast(v277) {"mode":"wrap"}
  v298:u8 = buffer.load(v267,v297)
  v299:u64 = int.cast(v298) {"mode":"wrap"}
  v300:u64 = const() {"value":45}
  v301:bool = compare.eq(v299,v300)
  jump b17(v267,v268,v269,v270,v271,v272,v273,v275,v277,v278,v280,v301)
block b17(v282:readbuf,v283:mutbuf,v284:mutbuf,v285:u64,v286:u64,v287:u64,v288:u64,v290:u64,v292:u64,v293:u64,v295:u64,v296:bool)
  branch v296 b18(v282,v283,v284,v285,v286,v287,v288,v290,v292,v293,v295) b19(v282,v283,v284,v285,v286,v287,v288,v290,v292,v293,v295,v296)
block b18(v302:readbuf,v303:mutbuf,v304:mutbuf,v305:u64,v306:u64,v307:u64,v308:u64,v310:u64,v312:u64,v313:u64,v315:u64)
  v332:u64 = const() {"value":1}
  v333:u64 = int.add.wrap(v312,v332)
  v334:usize = int.cast(v333) {"mode":"wrap"}
  v335:u8 = buffer.load(v302,v334)
  v336:u64 = int.cast(v335) {"mode":"wrap"}
  v337:u64 = const() {"value":48}
  v338:bool = compare.eq(v336,v337)
  jump b19(v302,v303,v304,v305,v306,v307,v308,v310,v312,v313,v315,v338)
block b19(v317:readbuf,v318:mutbuf,v319:mutbuf,v320:u64,v321:u64,v322:u64,v323:u64,v325:u64,v327:u64,v328:u64,v330:u64,v331:bool)
  branch v331 b20(v317,v318,v319,v320,v321,v322,v323,v325,v327,v328,v330) b21(v317,v318,v319,v320,v321,v322,v323,v325,v327,v328,v330)
block b20(v339:readbuf,v340:mutbuf,v341:mutbuf,v342:u64,v343:u64,v344:u64,v345:u64,v347:u64,v349:u64,v350:u64,v352:u64)
  v367:u64 = const() {"value":48}
  v368:usize = int.cast(v344) {"mode":"wrap"}
  v369:u8 = int.cast(v367) {"mode":"wrap"}
  _ = buffer.store(v340,v368,v369)
  jump b23(v339,v340,v341,v342,v343,v344,v345,v347,v349,v350,v352)
block b21(v353:readbuf,v354:mutbuf,v355:mutbuf,v356:u64,v357:u64,v358:u64,v359:u64,v361:u64,v363:u64,v364:u64,v366:u64)
  v370:u64 = call(v353,v354,v363,v358,v364) {"function":"qmodulef0_f4"}
  jump b23(v353,v354,v355,v356,v357,v358,v359,v361,v363,v364,v366)
block b23(v385:readbuf,v386:mutbuf,v387:mutbuf,v388:u64,v389:u64,v390:u64,v391:u64,v393:u64,v395:u64,v396:u64,v398:u64)
  v399:u64 = const() {"value":4}
  v400:bool = compare.eq(v393,v399)
  branch v400 b24(v385,v386,v387,v388,v389,v390,v391,v395,v396,v398) b26(v385,v386,v387,v388,v389,v390,v391,v398)
block b24(v401:readbuf,v402:mutbuf,v403:mutbuf,v404:u64,v405:u64,v406:u64,v407:u64,v411:u64,v412:u64,v414:u64)
  v429:u64 = call(v403,v402,v411,v406,v412) {"function":"qmodulef0_f5"}
  jump b26(v401,v402,v403,v404,v405,v406,v407,v414)
block b26(v430:readbuf,v431:mutbuf,v432:mutbuf,v433:u64,v434:u64,v435:u64,v436:u64,v443:u64)
  v444:u64 = int.add.wrap(v435,v443)
  jump b27(v430,v431,v432,v433,v434,v444,v436)
block b27(v445:readbuf,v446:mutbuf,v447:mutbuf,v448:u64,v449:u64,v450:u64,v451:u64)
  v459:u64 = const() {"value":1}
  v460:u64 = int.add.wrap(v451,v459)
  jump b1(v445,v446,v447,v448,v449,v450,v460)
end
fn qmodulef0_f4(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4,v5)
block b1(v6:readbuf,v7:mutbuf,v8:u64,v9:u64,v10:u64,v11:u64)
  v12:bool = compare.lt(v11,v10)
  branch v12 b2(v6,v7,v8,v9,v10,v11) b3(v6,v7)
block b2(v13:readbuf,v14:mutbuf,v15:u64,v16:u64,v17:u64,v18:u64)
  v25:u64 = int.add.wrap(v16,v18)
  v26:u64 = int.add.wrap(v15,v18)
  v27:usize = int.cast(v26) {"mode":"wrap"}
  v28:u8 = buffer.load(v13,v27)
  v29:u64 = int.cast(v28) {"mode":"wrap"}
  v30:usize = int.cast(v25) {"mode":"wrap"}
  v31:u8 = int.cast(v29) {"mode":"wrap"}
  _ = buffer.store(v14,v30,v31)
  v32:u64 = const() {"value":1}
  v33:u64 = int.add.wrap(v18,v32)
  jump b1(v13,v14,v15,v16,v17,v33)
block b3(v19:readbuf,v20:mutbuf)
  v34:u64 = const() {"value":0}
  ret(v34)
end
fn qmodulef0_f5(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4,v5)
block b1(v6:mutbuf,v7:mutbuf,v8:u64,v9:u64,v10:u64,v11:u64)
  v12:bool = compare.lt(v11,v10)
  branch v12 b2(v6,v7,v8,v9,v10,v11) b3(v6,v7)
block b2(v13:mutbuf,v14:mutbuf,v15:u64,v16:u64,v17:u64,v18:u64)
  v25:u64 = int.add.wrap(v16,v18)
  v26:u64 = int.add.wrap(v15,v18)
  v27:usize = int.cast(v26) {"mode":"wrap"}
  v28:u8 = buffer.load(v13,v27)
  v29:u64 = int.cast(v28) {"mode":"wrap"}
  v30:usize = int.cast(v25) {"mode":"wrap"}
  v31:u8 = int.cast(v29) {"mode":"wrap"}
  _ = buffer.store(v14,v30,v31)
  v32:u64 = const() {"value":1}
  v33:u64 = int.add.wrap(v18,v32)
  jump b1(v13,v14,v15,v16,v17,v33)
block b3(v19:mutbuf,v20:mutbuf)
  v34:u64 = const() {"value":0}
  ret(v34)
end
fn qmodulef0_f6(v0:readbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf)
  v1:u64 = const() {"value":0}
  jump b1(v0,v1)
block b1(v2:readbuf,v3:u64)
  v4:usize = buffer.len(v2)
  v5:u64 = int.cast(v4) {"mode":"wrap"}
  v6:bool = compare.lt(v3,v5)
  branch v6 b2(v2,v3) b3(v2)
block b2(v7:readbuf,v8:u64)
  v11:usize = int.cast(v8) {"mode":"wrap"}
  v12:u8 = buffer.load(v7,v11)
  v13:u64 = int.cast(v12) {"mode":"wrap"}
  v14:u64 = const() {"value":1}
  v15:u64 = const() {"value":128}
  v16:bool = compare.ge(v13,v15)
  branch v16 b4(v7,v8,v13) b25(v7,v8,v14)
block b3(v9:readbuf)
  v207:u64 = const() {"value":1}
  ret(v207)
block b4(v17:readbuf,v18:u64,v19:u64)
  v25:u64 = const() {"value":0}
  v26:u64 = const() {"value":194}
  v27:bool = compare.ge(v19,v26)
  v28:u64 = const() {"value":223}
  v29:bool = compare.le(v19,v28)
  v30:bool = bool.and(v27,v29)
  v31:u64 = const() {"value":2}
  v32:u64 = select(v30,v31,v25)
  v33:u64 = const() {"value":224}
  v34:bool = compare.ge(v19,v33)
  v35:u64 = const() {"value":239}
  v36:bool = compare.le(v19,v35)
  v37:bool = bool.and(v34,v36)
  v38:u64 = const() {"value":3}
  v39:u64 = select(v37,v38,v32)
  v40:u64 = const() {"value":240}
  v41:bool = compare.ge(v19,v40)
  v42:u64 = const() {"value":244}
  v43:bool = compare.le(v19,v42)
  v44:bool = bool.and(v41,v43)
  v45:u64 = const() {"value":4}
  v46:u64 = select(v44,v45,v39)
  v47:bool = compare.eq(v46,v25)
  branch v47 b7(v17,v18,v19,v46,v47) b6(v17,v18,v19,v46)
block b6(v48:readbuf,v49:u64,v50:u64,v51:u64)
  v58:usize = buffer.len(v48)
  v59:u64 = int.cast(v58) {"mode":"wrap"}
  v60:u64 = int.sub.wrap(v59,v49)
  v61:bool = compare.gt(v51,v60)
  jump b7(v48,v49,v50,v51,v61)
block b7(v53:readbuf,v54:u64,v55:u64,v56:u64,v57:bool)
  branch v57 b8(v53) b9(v53,v54,v55,v56)
block b8(v62:readbuf)
  v70:u64 = const() {"value":0}
  ret(v70)
block b9(v66:readbuf,v67:u64,v68:u64,v69:u64)
  v71:u64 = const() {"value":1}
  v72:u64 = int.add.wrap(v67,v71)
  v73:usize = int.cast(v72) {"mode":"wrap"}
  v74:u8 = buffer.load(v66,v73)
  v75:u64 = int.cast(v74) {"mode":"wrap"}
  v76:u64 = const() {"value":128}
  v77:bool = compare.lt(v75,v76)
  v78:u64 = const() {"value":191}
  v79:bool = compare.gt(v75,v78)
  v80:bool = bool.or(v77,v79)
  branch v80 b10(v66) b11(v66,v67,v68,v69,v75)
block b10(v81:readbuf)
  v91:u64 = const() {"value":0}
  ret(v91)
block b11(v86:readbuf,v87:u64,v88:u64,v89:u64,v90:u64)
  v92:u64 = const() {"value":224}
  v93:bool = compare.eq(v88,v92)
  v94:u64 = const() {"value":160}
  v95:bool = compare.lt(v90,v94)
  v96:bool = bool.and(v93,v95)
  branch v96 b12(v86) b13(v86,v87,v88,v89,v90)
block b12(v97:readbuf)
  v107:u64 = const() {"value":0}
  ret(v107)
block b13(v102:readbuf,v103:u64,v104:u64,v105:u64,v106:u64)
  v108:u64 = const() {"value":237}
  v109:bool = compare.eq(v104,v108)
  v110:u64 = const() {"value":159}
  v111:bool = compare.gt(v106,v110)
  v112:bool = bool.and(v109,v111)
  branch v112 b14(v102) b15(v102,v103,v104,v105,v106)
block b14(v113:readbuf)
  v123:u64 = const() {"value":0}
  ret(v123)
block b15(v118:readbuf,v119:u64,v120:u64,v121:u64,v122:u64)
  v124:u64 = const() {"value":240}
  v125:bool = compare.eq(v120,v124)
  v126:u64 = const() {"value":144}
  v127:bool = compare.lt(v122,v126)
  v128:bool = bool.and(v125,v127)
  branch v128 b16(v118) b17(v118,v119,v120,v121,v122)
block b16(v129:readbuf)
  v139:u64 = const() {"value":0}
  ret(v139)
block b17(v134:readbuf,v135:u64,v136:u64,v137:u64,v138:u64)
  v140:u64 = const() {"value":244}
  v141:bool = compare.eq(v136,v140)
  v142:u64 = const() {"value":143}
  v143:bool = compare.gt(v138,v142)
  v144:bool = bool.and(v141,v143)
  branch v144 b18(v134) b19(v134,v135,v137)
block b18(v145:readbuf)
  v155:u64 = const() {"value":0}
  ret(v155)
block b19(v150:readbuf,v151:u64,v153:u64)
  v156:u64 = const() {"value":2}
  jump b20(v150,v151,v153,v156)
block b20(v157:readbuf,v158:u64,v160:u64,v162:u64)
  v163:bool = compare.lt(v162,v160)
  branch v163 b21(v157,v158,v160,v162) b25(v157,v158,v160)
block b21(v164:readbuf,v165:u64,v167:u64,v169:u64)
  v176:u64 = int.add.wrap(v165,v169)
  v177:usize = int.cast(v176) {"mode":"wrap"}
  v178:u8 = buffer.load(v164,v177)
  v179:u64 = int.cast(v178) {"mode":"wrap"}
  v180:u64 = const() {"value":128}
  v181:bool = compare.lt(v179,v180)
  v182:u64 = const() {"value":191}
  v183:bool = compare.gt(v179,v182)
  v184:bool = bool.or(v181,v183)
  branch v184 b23(v164) b24(v164,v165,v167,v169)
block b23(v185:readbuf)
  v199:u64 = const() {"value":0}
  ret(v199)
block b24(v192:readbuf,v193:u64,v195:u64,v197:u64)
  v200:u64 = const() {"value":1}
  v201:u64 = int.add.wrap(v197,v200)
  jump b20(v192,v193,v195,v201)
block b25(v202:readbuf,v203:u64,v205:u64)
  v206:u64 = int.add.wrap(v203,v205)
  jump b1(v202,v206)
end
fn qmodulef0_f7(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":8388608}
  v6:bool = compare.gt(v4,v5)
  branch v6 b2(v0,v1,v2,v6) b1(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v15:usize = buffer.len(v9)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":128}
  v18:bool = compare.lt(v16,v17)
  jump b2(v7,v8,v9,v18)
block b2(v11:readbuf,v12:mutbuf,v13:mutbuf,v14:bool)
  branch v14 b4(v11,v12,v13,v14) b3(v11,v12,v13)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf)
  v27:usize = buffer.len(v20)
  v28:u64 = int.cast(v27) {"mode":"wrap"}
  v29:u64 = const() {"value":128}
  v30:bool = compare.lt(v28,v29)
  jump b4(v19,v20,v21,v30)
block b4(v23:readbuf,v24:mutbuf,v25:mutbuf,v26:bool)
  branch v26 b5(v23,v24,v25) b6(v23,v24,v25)
block b5(v31:readbuf,v32:mutbuf,v33:mutbuf)
  v37:u64 = const() {"value":4294967293}
  v38:u32 = int.cast(v37) {"mode":"wrap"}
  ret(v38)
block b6(v34:readbuf,v35:mutbuf,v36:mutbuf)
  v39:u64 = const() {"value":48}
  v40:u64 = call(v36,v39) {"function":"qmodulef0_f20"}
  v41:u64 = const() {"value":56}
  v42:u64 = call(v36,v41) {"function":"qmodulef0_f20"}
  v43:u64 = const() {"value":1}
  v44:bool = compare.lt(v40,v43)
  v45:u64 = const() {"value":1048576}
  v46:bool = compare.gt(v40,v45)
  v47:bool = bool.or(v44,v46)
  v48:u64 = const() {"value":128}
  v49:bool = compare.gt(v42,v48)
  v50:bool = bool.or(v47,v49)
  branch v50 b7(v34,v35,v36) b8(v34,v35,v36,v40,v42)
block b7(v51:readbuf,v52:mutbuf,v53:mutbuf)
  v61:u64 = const() {"value":4294967293}
  v62:u32 = int.cast(v61) {"mode":"wrap"}
  ret(v62)
block b8(v56:readbuf,v57:mutbuf,v58:mutbuf,v59:u64,v60:u64)
  v63:usize = buffer.len(v58)
  v64:u64 = int.cast(v63) {"mode":"wrap"}
  v65:u64 = const() {"value":128}
  v66:u64 = const() {"value":1}
  v67:u64 = int.add.wrap(v60,v66)
  v68:u64 = const() {"value":48}
  v69:u64 = int.mul.wrap(v67,v68)
  v70:u64 = int.add.wrap(v65,v69)
  v71:bool = compare.lt(v64,v70)
  branch v71 b9(v56,v57,v58) b10(v56,v57,v58,v59,v60)
block b9(v72:readbuf,v73:mutbuf,v74:mutbuf)
  v82:u64 = const() {"value":4294967293}
  v83:u32 = int.cast(v82) {"mode":"wrap"}
  ret(v83)
block b10(v77:readbuf,v78:mutbuf,v79:mutbuf,v80:u64,v81:u64)
  v84:u64 = const() {"value":48}
  v85:u64 = call(v78,v84,v80) {"function":"qmodulef0_f21"}
  v86:u64 = const() {"value":56}
  v87:u64 = call(v78,v86,v81) {"function":"qmodulef0_f21"}
  v88:u32 = call(v77,v79,v78) {"function":"qmodulef0_f12"}
  v89:u64 = int.cast(v88) {"mode":"wrap"}
  v90:u64 = call(v89) {"function":"qmodulef0_f8"}
  v91:u64 = const() {"value":1}
  v92:bool = compare.eq(v90,v91)
  branch v92 b11(v77,v78,v79) b12(v77,v78,v79,v90)
block b11(v93:readbuf,v94:mutbuf,v95:mutbuf)
  v105:u64 = const() {"value":4294967295}
  v106:u32 = int.cast(v105) {"mode":"wrap"}
  ret(v106)
block b12(v99:readbuf,v100:mutbuf,v101:mutbuf,v104:u64)
  v107:u64 = const() {"value":2}
  v108:bool = compare.eq(v104,v107)
  branch v108 b13(v99,v100,v101) b14(v99,v100,v101,v104)
block b13(v109:readbuf,v110:mutbuf,v111:mutbuf)
  v121:u64 = const() {"value":4294967294}
  v122:u32 = int.cast(v121) {"mode":"wrap"}
  ret(v122)
block b14(v115:readbuf,v116:mutbuf,v117:mutbuf,v120:u64)
  v123:u64 = const() {"value":4}
  v124:bool = compare.eq(v120,v123)
  branch v124 b15(v115,v116,v117) b16(v115,v116,v117,v120)
block b15(v125:readbuf,v126:mutbuf,v127:mutbuf)
  v137:u64 = const() {"value":4294967292}
  v138:u32 = int.cast(v137) {"mode":"wrap"}
  ret(v138)
block b16(v131:readbuf,v132:mutbuf,v133:mutbuf,v136:u64)
  v139:u64 = const() {"value":0}
  v140:bool = compare.ne(v136,v139)
  branch v140 b17(v131,v132,v133) b18(v131,v132,v133)
block b17(v141:readbuf,v142:mutbuf,v143:mutbuf)
  v153:u64 = const() {"value":4294967293}
  v154:u32 = int.cast(v153) {"mode":"wrap"}
  ret(v154)
block b18(v147:readbuf,v148:mutbuf,v149:mutbuf)
  v155:u64 = const() {"value":64}
  v156:u64 = call(v148,v155) {"function":"qmodulef0_f20"}
  v157:u64 = const() {"value":56}
  v158:u64 = int.mul.wrap(v156,v157)
  v159:u64 = int.add.wrap(v155,v158)
  v160:usize = buffer.len(v148)
  v161:u64 = int.cast(v160) {"mode":"wrap"}
  v162:usize = buffer.len(v147)
  v163:u64 = int.cast(v162) {"mode":"wrap"}
  v164:u64 = int.add.wrap(v159,v163)
  v165:bool = compare.lt(v161,v164)
  branch v165 b19(v147,v148,v149) b20(v147,v148,v149,v156,v159)
block b19(v166:readbuf,v167:mutbuf,v168:mutbuf)
  v182:u64 = const() {"value":4294967293}
  v183:u32 = int.cast(v182) {"mode":"wrap"}
  ret(v183)
block b20(v174:readbuf,v175:mutbuf,v176:mutbuf,v180:u64,v181:u64)
  v184:u64 = const() {"value":0}
  v185:u64 = call(v176,v184,v184) {"function":"qmodulef0_f21"}
  v186:u64 = const() {"value":64}
  v187:u64 = call(v176,v186,v184) {"function":"qmodulef0_f21"}
  v188:u64 = const() {"value":72}
  v189:u64 = call(v176,v188,v181) {"function":"qmodulef0_f21"}
  v190:u64 = const() {"value":96}
  v191:u64 = call(v176,v190,v184) {"function":"qmodulef0_f21"}
  v192:bool = const() {"value":true}
  jump b21(v174,v175,v176,v180,v181,v192)
block b21(v193:readbuf,v194:mutbuf,v195:mutbuf,v199:u64,v200:u64,v201:bool)
  branch v201 b22(v193,v194,v195,v199,v200,v201) b23(v193,v194,v195,v199,v200)
block b22(v202:readbuf,v203:mutbuf,v204:mutbuf,v208:u64,v209:u64,v210:bool)
  v220:u64 = const() {"value":0}
  v221:u64 = call(v204,v220) {"function":"qmodulef0_f20"}
  v222:u64 = call(v202,v221) {"function":"qmodulef0_f13"}
  v223:u64 = call(v204,v220,v222) {"function":"qmodulef0_f21"}
  v224:usize = buffer.len(v202)
  v225:u64 = int.cast(v224) {"mode":"wrap"}
  v226:bool = compare.eq(v222,v225)
  branch v226 b24(v202,v203,v204,v208,v209) b25(v202,v203,v204,v208,v209,v210,v222)
block b23(v211:readbuf,v212:mutbuf,v213:mutbuf,v217:u64,v218:u64)
  v633:u64 = const() {"value":64}
  v634:u64 = call(v213,v633) {"function":"qmodulef0_f20"}
  v635:bool = compare.ne(v634,v217)
  branch v635 b48(v211,v212,v213,v217,v218,v635) b47(v211,v212,v213,v217,v218)
block b24(v227:readbuf,v228:mutbuf,v229:mutbuf,v233:u64,v234:u64)
  v247:bool = const() {"value":false}
  jump b21(v227,v228,v229,v233,v234,v247)
block b25(v237:readbuf,v238:mutbuf,v239:mutbuf,v243:u64,v244:u64,v245:bool,v246:u64)
  v248:usize = int.cast(v246) {"mode":"wrap"}
  v249:u8 = buffer.load(v237,v248)
  v250:u64 = int.cast(v249) {"mode":"wrap"}
  v251:u64 = const() {"value":44}
  v252:bool = compare.eq(v250,v251)
  v253:u64 = const() {"value":58}
  v254:bool = compare.eq(v250,v253)
  v255:bool = bool.or(v252,v254)
  branch v255 b26(v237,v238,v239,v243,v244,v245,v246) b27(v237,v238,v239,v243,v244,v245,v246,v250)
block b26(v256:readbuf,v257:mutbuf,v258:mutbuf,v262:u64,v263:u64,v264:bool,v265:u64)
  v278:u64 = const() {"value":0}
  v279:u64 = const() {"value":1}
  v280:u64 = int.add.wrap(v265,v279)
  v281:u64 = call(v258,v278,v280) {"function":"qmodulef0_f21"}
  jump b21(v256,v257,v258,v262,v263,v264)
block b27(v267:readbuf,v268:mutbuf,v269:mutbuf,v273:u64,v274:u64,v275:bool,v276:u64,v277:u64)
  v282:u64 = const() {"value":93}
  v283:bool = compare.eq(v277,v282)
  v284:u64 = const() {"value":125}
  v285:bool = compare.eq(v277,v284)
  v286:bool = bool.or(v283,v285)
  branch v286 b28(v267,v268,v269,v273,v274,v275,v276) b29(v267,v268,v269,v273,v274,v275,v276,v277)
block b28(v287:readbuf,v288:mutbuf,v289:mutbuf,v293:u64,v294:u64,v295:bool,v296:u64)
  v309:u64 = const() {"value":96}
  v310:u64 = call(v289,v309) {"function":"qmodulef0_f20"}
  v311:u64 = const() {"value":1}
  v312:u64 = int.sub.wrap(v310,v311)
  v313:u64 = call(v289,v309,v312) {"function":"qmodulef0_f21"}
  v314:u64 = const() {"value":0}
  v315:u64 = int.add.wrap(v296,v311)
  v316:u64 = call(v289,v314,v315) {"function":"qmodulef0_f21"}
  jump b21(v287,v288,v289,v293,v294,v295)
block b29(v298:readbuf,v299:mutbuf,v300:mutbuf,v304:u64,v305:u64,v306:bool,v307:u64,v308:u64)
  v317:u64 = const() {"value":91}
  v318:bool = compare.eq(v308,v317)
  v319:u64 = const() {"value":123}
  v320:bool = compare.eq(v308,v319)
  v321:bool = bool.or(v318,v320)
  branch v321 b30(v298,v299,v300,v304,v305,v306,v307,v308) b31(v298,v299,v300,v304,v305,v306,v307,v308)
block b30(v322:readbuf,v323:mutbuf,v324:mutbuf,v328:u64,v329:u64,v330:bool,v331:u64,v332:u64)
  v344:u64 = const() {"value":91}
  v345:bool = compare.eq(v332,v344)
  v346:u64 = const() {"value":5}
  v347:u64 = const() {"value":6}
  v348:u64 = select(v345,v346,v347)
  v349:u64 = const() {"value":18446744073709551615}
  v350:u64 = const() {"value":0}
  v351:u64 = call(v323,v324,v348,v349,v350) {"function":"qmodulef0_f9"}
  v352:u64 = const() {"value":96}
  v353:u64 = call(v324,v352) {"function":"qmodulef0_f20"}
  v354:u64 = const() {"value":128}
  v355:u64 = const() {"value":48}
  v356:u64 = int.mul.wrap(v353,v355)
  v357:u64 = int.add.wrap(v354,v356)
  v358:u64 = call(v324,v357,v351) {"function":"qmodulef0_f21"}
  v359:u64 = const() {"value":8}
  v360:u64 = int.add.wrap(v357,v359)
  v361:u64 = call(v324,v360,v348) {"function":"qmodulef0_f21"}
  v362:u64 = const() {"value":16}
  v363:u64 = int.add.wrap(v357,v362)
  v364:u64 = call(v324,v363,v349) {"function":"qmodulef0_f21"}
  v365:u64 = const() {"value":24}
  v366:u64 = int.add.wrap(v357,v365)
  v367:u64 = call(v324,v366,v350) {"function":"qmodulef0_f21"}
  v368:u64 = const() {"value":32}
  v369:u64 = int.add.wrap(v357,v368)
  v370:u64 = call(v324,v369,v350) {"function":"qmodulef0_f21"}
  v371:u64 = const() {"value":40}
  v372:u64 = int.add.wrap(v357,v371)
  v373:u64 = call(v324,v372,v350) {"function":"qmodulef0_f21"}
  v374:u64 = const() {"value":1}
  v375:u64 = int.add.wrap(v353,v374)
  v376:u64 = call(v324,v352,v375) {"function":"qmodulef0_f21"}
  v377:u64 = int.add.wrap(v331,v374)
  v378:u64 = call(v324,v350,v377) {"function":"qmodulef0_f21"}
  jump b21(v322,v323,v324,v328,v329,v330)
block b31(v333:readbuf,v334:mutbuf,v335:mutbuf,v339:u64,v340:u64,v341:bool,v342:u64,v343:u64)
  v379:u64 = const() {"value":34}
  v380:bool = compare.eq(v343,v379)
  branch v380 b32(v333,v334,v335,v339,v340,v341) b33(v333,v334,v335,v339,v340,v341,v342,v343)
block b32(v381:readbuf,v382:mutbuf,v383:mutbuf,v387:u64,v388:u64,v389:bool)
  v403:u64 = call(v381,v382,v383) {"function":"qmodulef0_f10"}
  v404:u64 = const() {"value":96}
  v405:u64 = call(v383,v404) {"function":"qmodulef0_f20"}
  v406:bool = const() {"value":false}
  v407:u64 = const() {"value":128}
  v408:u64 = const() {"value":0}
  v409:bool = compare.gt(v405,v408)
  branch v409 b34(v381,v382,v383,v387,v388,v389,v405,v406) b38(v381,v382,v383,v387,v388,v389,v406,v407)
block b33(v392:readbuf,v393:mutbuf,v394:mutbuf,v398:u64,v399:u64,v400:bool,v401:u64,v402:u64)
  v562:u64 = call(v392,v401) {"function":"qmodulef0_f14"}
  v563:u64 = const() {"value":3}
  v564:u64 = const() {"value":110}
  v565:bool = compare.eq(v402,v564)
  v566:u64 = const() {"value":0}
  v567:u64 = select(v565,v566,v563)
  v568:u64 = const() {"value":102}
  v569:bool = compare.eq(v402,v568)
  v570:u64 = const() {"value":1}
  v571:u64 = select(v569,v570,v567)
  v572:u64 = const() {"value":116}
  v573:bool = compare.eq(v402,v572)
  v574:u64 = const() {"value":2}
  v575:u64 = select(v573,v574,v571)
  v576:u64 = int.sub.wrap(v562,v401)
  v577:u64 = call(v393,v394,v575,v401,v576) {"function":"qmodulef0_f9"}
  v578:u64 = call(v394,v566,v562) {"function":"qmodulef0_f21"}
  jump b21(v392,v393,v394,v398,v399,v400)
block b34(v410:readbuf,v411:mutbuf,v412:mutbuf,v416:u64,v417:u64,v418:bool,v421:u64,v422:bool)
  v438:u64 = const() {"value":128}
  v439:u64 = const() {"value":1}
  v440:u64 = int.sub.wrap(v421,v439)
  v441:u64 = const() {"value":48}
  v442:u64 = int.mul.wrap(v440,v441)
  v443:u64 = int.add.wrap(v438,v442)
  v444:u64 = const() {"value":8}
  v445:u64 = int.add.wrap(v443,v444)
  v446:u64 = call(v412,v445) {"function":"qmodulef0_f20"}
  v447:u64 = const() {"value":6}
  v448:bool = compare.eq(v446,v447)
  branch v448 b36(v410,v411,v412,v416,v417,v418,v422,v443) b37(v410,v411,v412,v416,v417,v418,v422,v443,v448)
block b36(v449:readbuf,v450:mutbuf,v451:mutbuf,v455:u64,v456:u64,v457:bool,v461:bool,v462:u64)
  v479:u64 = const() {"value":40}
  v480:u64 = int.add.wrap(v462,v479)
  v481:u64 = call(v451,v480) {"function":"qmodulef0_f20"}
  v482:u64 = const() {"value":0}
  v483:bool = compare.eq(v481,v482)
  jump b37(v449,v450,v451,v455,v456,v457,v461,v462,v483)
block b37(v464:readbuf,v465:mutbuf,v466:mutbuf,v470:u64,v471:u64,v472:bool,v476:bool,v477:u64,v478:bool)
  v484:bool = const() {"value":true}
  v485:bool = select(v478,v484,v476)
  jump b38(v464,v465,v466,v470,v471,v472,v485,v477)
block b38(v486:readbuf,v487:mutbuf,v488:mutbuf,v492:u64,v493:u64,v494:bool,v498:bool,v499:u64)
  branch v498 b39(v486,v487,v488,v492,v493,v494,v499) b40(v486,v487,v488,v492,v493,v494)
block b39(v500:readbuf,v501:mutbuf,v502:mutbuf,v506:u64,v507:u64,v508:bool,v513:u64)
  v528:u64 = const() {"value":24}
  v529:u64 = int.add.wrap(v513,v528)
  v530:u64 = const() {"value":80}
  v531:u64 = call(v502,v530) {"function":"qmodulef0_f20"}
  v532:u64 = call(v502,v529,v531) {"function":"qmodulef0_f21"}
  v533:u64 = const() {"value":32}
  v534:u64 = int.add.wrap(v513,v533)
  v535:u64 = const() {"value":88}
  v536:u64 = call(v502,v535) {"function":"qmodulef0_f20"}
  v537:u64 = call(v502,v534,v536) {"function":"qmodulef0_f21"}
  v538:u64 = const() {"value":40}
  v539:u64 = int.add.wrap(v513,v538)
  v540:u64 = const() {"value":1}
  v541:u64 = call(v502,v539,v540) {"function":"qmodulef0_f21"}
  jump b21(v500,v501,v502,v506,v507,v508)
block b40(v514:readbuf,v515:mutbuf,v516:mutbuf,v520:u64,v521:u64,v522:bool)
  v542:u64 = const() {"value":4}
  v543:u64 = const() {"value":80}
  v544:u64 = call(v516,v543) {"function":"qmodulef0_f20"}
  v545:u64 = const() {"value":88}
  v546:u64 = call(v516,v545) {"function":"qmodulef0_f20"}
  v547:u64 = call(v515,v516,v542,v544,v546) {"function":"qmodulef0_f9"}
  jump b21(v514,v515,v516,v520,v521,v522)
block b47(v636:readbuf,v637:mutbuf,v638:mutbuf,v642:u64,v643:u64)
  v656:u64 = const() {"value":96}
  v657:u64 = call(v638,v656) {"function":"qmodulef0_f20"}
  v658:u64 = const() {"value":0}
  v659:bool = compare.ne(v657,v658)
  jump b48(v636,v637,v638,v642,v643,v659)
block b48(v646:readbuf,v647:mutbuf,v648:mutbuf,v652:u64,v653:u64,v655:bool)
  branch v655 b49(v646,v647,v648) b50(v646,v647,v648,v652,v653)
block b49(v660:readbuf,v661:mutbuf,v662:mutbuf)
  v678:u64 = const() {"value":4294967293}
  v679:u32 = int.cast(v678) {"mode":"wrap"}
  ret(v679)
block b50(v669:readbuf,v670:mutbuf,v671:mutbuf,v675:u64,v676:u64)
  v680:u64 = const() {"value":0}
  v681:u64 = const() {"value":5208772604367785521}
  v682:u64 = call(v670,v680,v681) {"function":"qmodulef0_f21"}
  v683:u64 = const() {"value":8}
  v684:u64 = call(v670,v683,v675) {"function":"qmodulef0_f21"}
  v685:u64 = const() {"value":16}
  v686:u64 = call(v670,v685,v676) {"function":"qmodulef0_f21"}
  v687:u64 = const() {"value":24}
  v688:u64 = const() {"value":72}
  v689:u64 = call(v671,v688) {"function":"qmodulef0_f20"}
  v690:u64 = call(v670,v687,v689) {"function":"qmodulef0_f21"}
  v691:u64 = const() {"value":32}
  v692:u64 = call(v671,v688) {"function":"qmodulef0_f20"}
  v693:u64 = call(v670,v691,v692) {"function":"qmodulef0_f21"}
  v694:u64 = const() {"value":40}
  v695:usize = buffer.len(v669)
  v696:u64 = int.cast(v695) {"mode":"wrap"}
  v697:u64 = call(v670,v694,v696) {"function":"qmodulef0_f21"}
  v698:u64 = const() {"value":48}
  v699:u64 = const() {"value":1}
  v700:u64 = call(v670,v698,v699) {"function":"qmodulef0_f21"}
  v701:u64 = const() {"value":56}
  v702:u64 = call(v670,v701,v680) {"function":"qmodulef0_f21"}
  v703:u64 = call(v671,v688) {"function":"qmodulef0_f20"}
  v704:u32 = int.cast(v703) {"mode":"wrap"}
  ret(v704)
end
fn qmodulef0_f8(v0:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  ret(v0)
end
fn qmodulef0_f9(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":64}
  v6:u64 = call(v1,v5) {"function":"qmodulef0_f20"}
  v7:u64 = const() {"value":56}
  v8:u64 = int.mul.wrap(v6,v7)
  v9:u64 = int.add.wrap(v5,v8)
  v10:u64 = const() {"value":1}
  v11:u64 = int.add.wrap(v6,v10)
  v12:u64 = call(v1,v5,v11) {"function":"qmodulef0_f21"}
  v13:u64 = call(v0,v9,v2) {"function":"qmodulef0_f21"}
  v14:u64 = const() {"value":8}
  v15:u64 = int.add.wrap(v9,v14)
  v16:u64 = const() {"value":18446744073709551615}
  v17:u64 = call(v0,v15,v16) {"function":"qmodulef0_f21"}
  v18:u64 = const() {"value":16}
  v19:u64 = int.add.wrap(v9,v18)
  v20:u64 = call(v0,v19,v16) {"function":"qmodulef0_f21"}
  v21:u64 = const() {"value":24}
  v22:u64 = int.add.wrap(v9,v21)
  v23:u64 = call(v0,v22,v3) {"function":"qmodulef0_f21"}
  v24:u64 = const() {"value":32}
  v25:u64 = int.add.wrap(v9,v24)
  v26:u64 = call(v0,v25,v4) {"function":"qmodulef0_f21"}
  v27:u64 = const() {"value":40}
  v28:u64 = int.add.wrap(v9,v27)
  v29:u64 = const() {"value":0}
  v30:u64 = call(v0,v28,v29) {"function":"qmodulef0_f21"}
  v31:u64 = const() {"value":48}
  v32:u64 = int.add.wrap(v9,v31)
  v33:u64 = call(v0,v32,v29) {"function":"qmodulef0_f21"}
  v34:u64 = const() {"value":96}
  v35:u64 = call(v1,v34) {"function":"qmodulef0_f20"}
  v36:bool = compare.gt(v35,v29)
  branch v36 b1(v0,v1,v6,v9,v35) b9(v0,v1,v6)
block b1(v37:mutbuf,v38:mutbuf,v42:u64,v43:u64,v44:u64)
  v53:u64 = const() {"value":128}
  v54:u64 = const() {"value":1}
  v55:u64 = int.sub.wrap(v44,v54)
  v56:u64 = const() {"value":48}
  v57:u64 = int.mul.wrap(v55,v56)
  v58:u64 = int.add.wrap(v53,v57)
  v59:u64 = call(v38,v58) {"function":"qmodulef0_f20"}
  v60:u64 = const() {"value":8}
  v61:u64 = int.add.wrap(v43,v60)
  v62:u64 = call(v37,v61,v59) {"function":"qmodulef0_f21"}
  v63:u64 = const() {"value":64}
  v64:u64 = const() {"value":56}
  v65:u64 = int.mul.wrap(v59,v64)
  v66:u64 = int.add.wrap(v63,v65)
  v67:u64 = const() {"value":16}
  v68:u64 = int.add.wrap(v58,v67)
  v69:u64 = call(v38,v68) {"function":"qmodulef0_f20"}
  v70:u64 = const() {"value":18446744073709551615}
  v71:bool = compare.eq(v69,v70)
  branch v71 b3(v37,v38,v42,v43,v58,v66) b4(v37,v38,v42,v43,v58,v66,v69)
block b3(v72:mutbuf,v73:mutbuf,v77:u64,v78:u64,v80:u64,v82:u64)
  v96:u64 = const() {"value":24}
  v97:u64 = int.add.wrap(v82,v96)
  v98:u64 = call(v72,v97,v77) {"function":"qmodulef0_f21"}
  jump b5(v72,v73,v77,v78,v80,v82)
block b4(v84:mutbuf,v85:mutbuf,v89:u64,v90:u64,v92:u64,v94:u64,v95:u64)
  v99:u64 = const() {"value":64}
  v100:u64 = const() {"value":56}
  v101:u64 = int.mul.wrap(v95,v100)
  v102:u64 = int.add.wrap(v99,v101)
  v103:u64 = const() {"value":16}
  v104:u64 = int.add.wrap(v102,v103)
  v105:u64 = call(v84,v104,v89) {"function":"qmodulef0_f21"}
  jump b5(v84,v85,v89,v90,v92,v94)
block b5(v106:mutbuf,v107:mutbuf,v111:u64,v112:u64,v114:u64,v116:u64)
  v118:u64 = const() {"value":16}
  v119:u64 = int.add.wrap(v114,v118)
  v120:u64 = call(v107,v119,v111) {"function":"qmodulef0_f21"}
  v121:u64 = const() {"value":32}
  v122:u64 = int.add.wrap(v116,v121)
  v123:u64 = call(v106,v122) {"function":"qmodulef0_f20"}
  v124:u64 = const() {"value":1}
  v125:u64 = int.add.wrap(v123,v124)
  v126:u64 = call(v106,v122,v125) {"function":"qmodulef0_f21"}
  v127:u64 = const() {"value":8}
  v128:u64 = int.add.wrap(v114,v127)
  v129:u64 = call(v107,v128) {"function":"qmodulef0_f20"}
  v130:u64 = const() {"value":6}
  v131:bool = compare.eq(v129,v130)
  branch v131 b6(v106,v107,v111,v112,v114) b9(v106,v107,v111)
block b6(v132:mutbuf,v133:mutbuf,v137:u64,v138:u64,v140:u64)
  v156:u64 = const() {"value":40}
  v157:u64 = int.add.wrap(v138,v156)
  v158:u64 = const() {"value":24}
  v159:u64 = int.add.wrap(v140,v158)
  v160:u64 = call(v133,v159) {"function":"qmodulef0_f20"}
  v161:u64 = call(v132,v157,v160) {"function":"qmodulef0_f21"}
  v162:u64 = const() {"value":48}
  v163:u64 = int.add.wrap(v138,v162)
  v164:u64 = const() {"value":32}
  v165:u64 = int.add.wrap(v140,v164)
  v166:u64 = call(v133,v165) {"function":"qmodulef0_f20"}
  v167:u64 = call(v132,v163,v166) {"function":"qmodulef0_f21"}
  v168:u64 = int.add.wrap(v140,v156)
  v169:u64 = const() {"value":0}
  v170:u64 = call(v133,v168,v169) {"function":"qmodulef0_f21"}
  jump b9(v132,v133,v137)
block b9(v183:mutbuf,v184:mutbuf,v188:u64)
  ret(v188)
end
fn qmodulef0_f10(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:u64 = const() {"value":0}
  v4:u64 = call(v2,v3) {"function":"qmodulef0_f20"}
  v5:u64 = const() {"value":1}
  v6:u64 = int.add.wrap(v4,v5)
  v7:u64 = const() {"value":72}
  v8:u64 = call(v2,v7) {"function":"qmodulef0_f20"}
  v9:bool = const() {"value":true}
  jump b1(v0,v1,v2,v6,v8,v9)
block b1(v10:readbuf,v11:mutbuf,v12:mutbuf,v13:u64,v14:u64,v15:bool)
  branch v15 b2(v10,v11,v12,v13,v14,v15) b3(v10,v11,v12,v13,v14)
block b2(v16:readbuf,v17:mutbuf,v18:mutbuf,v19:u64,v20:u64,v21:bool)
  v28:u64 = call(v16,v19) {"function":"qmodulef0_f19"}
  v29:u64 = const() {"value":4294967295}
  v30:u64 = bit.and(v28,v29)
  v31:u64 = const() {"value":32}
  v32:u64 = int.shr.checked(v28,v31)
  v33:u64 = const() {"value":1114112}
  v34:bool = compare.eq(v30,v33)
  branch v34 b4(v16,v17,v18,v32,v20) b5(v16,v17,v18,v32,v20,v21,v30)
block b3(v22:readbuf,v23:mutbuf,v24:mutbuf,v25:u64,v26:u64)
  v61:u64 = const() {"value":0}
  v62:u64 = call(v24,v61,v25) {"function":"qmodulef0_f21"}
  v63:u64 = const() {"value":80}
  v64:u64 = call(v24,v63,v26) {"function":"qmodulef0_f21"}
  v65:u64 = const() {"value":88}
  v66:u64 = const() {"value":72}
  v67:u64 = call(v24,v66) {"function":"qmodulef0_f20"}
  v68:u64 = int.sub.wrap(v67,v26)
  v69:u64 = call(v24,v65,v68) {"function":"qmodulef0_f21"}
  ret(v61)
block b4(v35:readbuf,v36:mutbuf,v37:mutbuf,v38:u64,v39:u64)
  v51:bool = const() {"value":false}
  jump b1(v35,v36,v37,v38,v39,v51)
block b5(v43:readbuf,v44:mutbuf,v45:mutbuf,v46:u64,v47:u64,v48:bool,v50:u64)
  v52:u64 = call(v44,v45,v50) {"function":"qmodulef0_f11"}
  jump b1(v43,v44,v45,v46,v47,v48)
end
fn qmodulef0_f11(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":72}
  v4:u64 = call(v1,v3) {"function":"qmodulef0_f20"}
  v5:u64 = const() {"value":128}
  v6:bool = compare.lt(v2,v5)
  branch v6 b1(v0,v1,v2,v4) b2(v0,v1,v2,v4)
block b1(v7:mutbuf,v8:mutbuf,v9:u64,v10:u64)
  v15:usize = int.cast(v10) {"mode":"wrap"}
  v16:u8 = int.cast(v9) {"mode":"wrap"}
  _ = buffer.store(v7,v15,v16)
  v17:u64 = const() {"value":1}
  v18:u64 = int.add.wrap(v10,v17)
  jump b9(v7,v8,v18)
block b2(v11:mutbuf,v12:mutbuf,v13:u64,v14:u64)
  v19:u64 = const() {"value":2048}
  v20:bool = compare.lt(v13,v19)
  branch v20 b3(v11,v12,v13,v14) b4(v11,v12,v13,v14)
block b3(v21:mutbuf,v22:mutbuf,v23:u64,v24:u64)
  v29:u64 = const() {"value":192}
  v30:u64 = const() {"value":6}
  v31:u64 = int.shr.checked(v23,v30)
  v32:u64 = bit.or(v29,v31)
  v33:usize = int.cast(v24) {"mode":"wrap"}
  v34:u8 = int.cast(v32) {"mode":"wrap"}
  _ = buffer.store(v21,v33,v34)
  v35:u64 = const() {"value":1}
  v36:u64 = int.add.wrap(v24,v35)
  v37:u64 = const() {"value":128}
  v38:u64 = const() {"value":63}
  v39:u64 = bit.and(v23,v38)
  v40:u64 = bit.or(v37,v39)
  v41:usize = int.cast(v36) {"mode":"wrap"}
  v42:u8 = int.cast(v40) {"mode":"wrap"}
  _ = buffer.store(v21,v41,v42)
  v43:u64 = const() {"value":2}
  v44:u64 = int.add.wrap(v24,v43)
  jump b9(v21,v22,v44)
block b4(v25:mutbuf,v26:mutbuf,v27:u64,v28:u64)
  v45:u64 = const() {"value":65536}
  v46:bool = compare.lt(v27,v45)
  branch v46 b5(v25,v26,v27,v28) b6(v25,v26,v27,v28)
block b5(v47:mutbuf,v48:mutbuf,v49:u64,v50:u64)
  v55:u64 = const() {"value":224}
  v56:u64 = const() {"value":12}
  v57:u64 = int.shr.checked(v49,v56)
  v58:u64 = bit.or(v55,v57)
  v59:usize = int.cast(v50) {"mode":"wrap"}
  v60:u8 = int.cast(v58) {"mode":"wrap"}
  _ = buffer.store(v47,v59,v60)
  v61:u64 = const() {"value":1}
  v62:u64 = int.add.wrap(v50,v61)
  v63:u64 = const() {"value":128}
  v64:u64 = const() {"value":6}
  v65:u64 = int.shr.checked(v49,v64)
  v66:u64 = const() {"value":63}
  v67:u64 = bit.and(v65,v66)
  v68:u64 = bit.or(v63,v67)
  v69:usize = int.cast(v62) {"mode":"wrap"}
  v70:u8 = int.cast(v68) {"mode":"wrap"}
  _ = buffer.store(v47,v69,v70)
  v71:u64 = const() {"value":2}
  v72:u64 = int.add.wrap(v50,v71)
  v73:u64 = bit.and(v49,v66)
  v74:u64 = bit.or(v63,v73)
  v75:usize = int.cast(v72) {"mode":"wrap"}
  v76:u8 = int.cast(v74) {"mode":"wrap"}
  _ = buffer.store(v47,v75,v76)
  v77:u64 = const() {"value":3}
  v78:u64 = int.add.wrap(v50,v77)
  jump b9(v47,v48,v78)
block b6(v51:mutbuf,v52:mutbuf,v53:u64,v54:u64)
  v79:u64 = const() {"value":240}
  v80:u64 = const() {"value":18}
  v81:u64 = int.shr.checked(v53,v80)
  v82:u64 = bit.or(v79,v81)
  v83:usize = int.cast(v54) {"mode":"wrap"}
  v84:u8 = int.cast(v82) {"mode":"wrap"}
  _ = buffer.store(v51,v83,v84)
  v85:u64 = const() {"value":1}
  v86:u64 = int.add.wrap(v54,v85)
  v87:u64 = const() {"value":128}
  v88:u64 = const() {"value":12}
  v89:u64 = int.shr.checked(v53,v88)
  v90:u64 = const() {"value":63}
  v91:u64 = bit.and(v89,v90)
  v92:u64 = bit.or(v87,v91)
  v93:usize = int.cast(v86) {"mode":"wrap"}
  v94:u8 = int.cast(v92) {"mode":"wrap"}
  _ = buffer.store(v51,v93,v94)
  v95:u64 = const() {"value":2}
  v96:u64 = int.add.wrap(v54,v95)
  v97:u64 = const() {"value":6}
  v98:u64 = int.shr.checked(v53,v97)
  v99:u64 = bit.and(v98,v90)
  v100:u64 = bit.or(v87,v99)
  v101:usize = int.cast(v96) {"mode":"wrap"}
  v102:u8 = int.cast(v100) {"mode":"wrap"}
  _ = buffer.store(v51,v101,v102)
  v103:u64 = const() {"value":3}
  v104:u64 = int.add.wrap(v54,v103)
  v105:u64 = bit.and(v53,v90)
  v106:u64 = bit.or(v87,v105)
  v107:usize = int.cast(v104) {"mode":"wrap"}
  v108:u8 = int.cast(v106) {"mode":"wrap"}
  _ = buffer.store(v51,v107,v108)
  v109:u64 = const() {"value":4}
  v110:u64 = int.add.wrap(v54,v109)
  jump b9(v51,v52,v110)
block b9(v119:mutbuf,v120:mutbuf,v122:u64)
  v123:u64 = const() {"value":72}
  v124:u64 = call(v120,v123,v122) {"function":"qmodulef0_f21"}
  v125:u64 = const() {"value":0}
  ret(v125)
end
fn qmodulef0_f12(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":8388608}
  v6:bool = compare.gt(v4,v5)
  branch v6 b2(v0,v1,v2,v6) b1(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v15:usize = buffer.len(v9)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":128}
  v18:bool = compare.lt(v16,v17)
  jump b2(v7,v8,v9,v18)
block b2(v11:readbuf,v12:mutbuf,v13:mutbuf,v14:bool)
  branch v14 b3(v11,v12,v13) b4(v11,v12,v13)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf)
  v25:u64 = const() {"value":3}
  v26:u32 = int.cast(v25) {"mode":"wrap"}
  ret(v26)
block b4(v22:readbuf,v23:mutbuf,v24:mutbuf)
  v27:u64 = const() {"value":32}
  v28:u64 = const() {"value":0}
  v29:u64 = call(v24,v27,v28) {"function":"qmodulef0_f21"}
  v30:u64 = const() {"value":48}
  v31:u64 = call(v24,v30) {"function":"qmodulef0_f20"}
  v32:u64 = const() {"value":56}
  v33:u64 = call(v24,v32) {"function":"qmodulef0_f20"}
  v34:u64 = const() {"value":1}
  v35:bool = compare.lt(v31,v34)
  v36:u64 = const() {"value":1048576}
  v37:bool = compare.gt(v31,v36)
  v38:bool = bool.or(v35,v37)
  v39:u64 = const() {"value":128}
  v40:bool = compare.gt(v33,v39)
  v41:bool = bool.or(v38,v40)
  branch v41 b5(v22,v23,v24) b6(v22,v23,v24,v31,v33)
block b5(v42:readbuf,v43:mutbuf,v44:mutbuf)
  v52:u64 = const() {"value":3}
  v53:u32 = int.cast(v52) {"mode":"wrap"}
  ret(v53)
block b6(v47:readbuf,v48:mutbuf,v49:mutbuf,v50:u64,v51:u64)
  v54:usize = buffer.len(v49)
  v55:u64 = int.cast(v54) {"mode":"wrap"}
  v56:u64 = const() {"value":128}
  v57:u64 = const() {"value":1}
  v58:u64 = int.add.wrap(v51,v57)
  v59:u64 = const() {"value":32}
  v60:u64 = int.mul.wrap(v58,v59)
  v61:u64 = int.add.wrap(v56,v60)
  v62:bool = compare.lt(v55,v61)
  branch v62 b7(v47,v48,v49) b8(v47,v48,v49,v50,v51)
block b7(v63:readbuf,v64:mutbuf,v65:mutbuf)
  v73:u64 = const() {"value":3}
  v74:u32 = int.cast(v73) {"mode":"wrap"}
  ret(v74)
block b8(v68:readbuf,v69:mutbuf,v70:mutbuf,v71:u64,v72:u64)
  v75:usize = buffer.len(v68)
  v76:u64 = int.cast(v75) {"mode":"wrap"}
  v77:u64 = const() {"value":2}
  v78:u64 = int.shr.checked(v76,v77)
  v79:u64 = const() {"value":1}
  v80:u64 = int.add.wrap(v78,v79)
  v81:bool = compare.lt(v71,v80)
  v82:usize = buffer.len(v68)
  v83:u64 = int.cast(v82) {"mode":"wrap"}
  v84:u64 = int.shr.checked(v83,v77)
  v85:u64 = int.add.wrap(v84,v79)
  v86:u64 = select(v81,v71,v85)
  jump b9(v68,v69,v70,v71,v72,v86,v77)
block b9(v87:readbuf,v88:mutbuf,v89:mutbuf,v90:u64,v91:u64,v92:u64,v93:u64)
  v94:u64 = const() {"value":2}
  v95:u64 = int.mul.wrap(v92,v94)
  v96:bool = compare.lt(v93,v95)
  branch v96 b10(v87,v88,v89,v90,v91,v92,v93) b11(v87,v88,v89,v90,v91,v93)
block b10(v97:readbuf,v98:mutbuf,v99:mutbuf,v100:u64,v101:u64,v102:u64,v103:u64)
  v111:u64 = const() {"value":2}
  v112:u64 = int.mul.wrap(v103,v111)
  jump b9(v97,v98,v99,v100,v101,v102,v112)
block b11(v104:readbuf,v105:mutbuf,v106:mutbuf,v107:u64,v108:u64,v110:u64)
  v113:usize = buffer.len(v105)
  v114:u64 = int.cast(v113) {"mode":"wrap"}
  v115:u64 = const() {"value":8}
  v116:u64 = int.mul.wrap(v110,v115)
  v117:bool = compare.lt(v114,v116)
  branch v117 b12(v104,v105,v106) b13(v104,v105,v106,v107,v108,v110)
block b12(v118:readbuf,v119:mutbuf,v120:mutbuf)
  v132:u64 = const() {"value":3}
  v133:u32 = int.cast(v132) {"mode":"wrap"}
  ret(v133)
block b13(v125:readbuf,v126:mutbuf,v127:mutbuf,v128:u64,v129:u64,v131:u64)
  v134:u64 = const() {"value":0}
  jump b14(v125,v126,v127,v128,v129,v131,v134)
block b14(v135:readbuf,v136:mutbuf,v137:mutbuf,v138:u64,v139:u64,v141:u64,v142:u64)
  v143:u64 = const() {"value":8}
  v144:u64 = int.mul.wrap(v141,v143)
  v145:bool = compare.lt(v142,v144)
  branch v145 b15(v135,v136,v137,v138,v139,v141,v142) b16(v135,v136,v137,v138,v139,v141)
block b15(v146:readbuf,v147:mutbuf,v148:mutbuf,v149:u64,v150:u64,v152:u64,v153:u64)
  v162:u64 = const() {"value":0}
  v163:u64 = call(v147,v153,v162) {"function":"qmodulef0_f21"}
  v164:u64 = const() {"value":8}
  v165:u64 = int.add.wrap(v153,v164)
  jump b14(v146,v147,v148,v149,v150,v152,v165)
block b16(v154:readbuf,v155:mutbuf,v156:mutbuf,v157:u64,v158:u64,v160:u64)
  v166:u64 = const() {"value":0}
  v167:u64 = call(v156,v166,v166) {"function":"qmodulef0_f21"}
  v168:bool = const() {"value":true}
  v169:bool = const() {"value":false}
  jump b17(v154,v155,v156,v157,v158,v160,v166,v166,v168,v169)
block b17(v170:readbuf,v171:mutbuf,v172:mutbuf,v173:u64,v174:u64,v176:u64,v178:u64,v179:u64,v180:bool,v181:bool)
  v182:bool = const() {"value":true}
  branch v182 b18(v170,v171,v172,v173,v174,v176,v178,v179,v180,v181) b19(v170,v171,v172)
block b18(v183:readbuf,v184:mutbuf,v185:mutbuf,v186:u64,v187:u64,v189:u64,v191:u64,v192:u64,v193:bool,v194:bool)
  v207:u64 = const() {"value":0}
  v208:u64 = call(v185,v207) {"function":"qmodulef0_f20"}
  v209:u64 = call(v183,v208) {"function":"qmodulef0_f13"}
  v210:u64 = call(v185,v207,v209) {"function":"qmodulef0_f21"}
  branch v194 b20(v183,v184,v185,v191,v209) b21(v183,v184,v185,v186,v187,v189,v191,v192,v193,v194,v209)
block b19(v195:readbuf,v196:mutbuf,v197:mutbuf)
  v1762:u64 = const() {"value":32}
  v1763:u64 = const() {"value":13}
  v1764:u64 = call(v197,v1762,v1763) {"function":"qmodulef0_f21"}
  v1765:u64 = const() {"value":1}
  v1766:u32 = int.cast(v1765) {"mode":"wrap"}
  ret(v1766)
block b20(v211:readbuf,v212:mutbuf,v213:mutbuf,v219:u64,v223:u64)
  v237:usize = buffer.len(v211)
  v238:u64 = int.cast(v237) {"mode":"wrap"}
  v239:bool = compare.eq(v223,v238)
  branch v239 b22(v211,v212,v213,v219) b23(v211,v212,v213)
block b21(v224:readbuf,v225:mutbuf,v226:mutbuf,v227:u64,v228:u64,v230:u64,v232:u64,v233:u64,v234:bool,v235:bool,v236:u64)
  branch v234 b24(v224,v225,v226,v227,v228,v230,v232,v233,v235,v236) b25(v224,v225,v226,v227,v228,v230,v232,v233,v234,v235,v236)
block b22(v240:readbuf,v241:mutbuf,v242:mutbuf,v248:u64)
  v266:u64 = const() {"value":64}
  v267:u64 = call(v242,v266,v248) {"function":"qmodulef0_f21"}
  v268:u64 = const() {"value":0}
  v269:u32 = int.cast(v268) {"mode":"wrap"}
  ret(v269)
block b23(v253:readbuf,v254:mutbuf,v255:mutbuf)
  v270:u64 = const() {"value":32}
  v271:u64 = const() {"value":12}
  v272:u64 = call(v255,v270,v271) {"function":"qmodulef0_f21"}
  v273:u64 = const() {"value":1}
  v274:u32 = int.cast(v273) {"mode":"wrap"}
  ret(v274)
block b24(v275:readbuf,v276:mutbuf,v277:mutbuf,v278:u64,v279:u64,v281:u64,v283:u64,v284:u64,v286:bool,v287:u64)
  v301:usize = buffer.len(v275)
  v302:u64 = int.cast(v301) {"mode":"wrap"}
  v303:bool = compare.ge(v287,v302)
  branch v303 b26(v275,v276,v277) b27(v275,v276,v277,v278,v279,v281,v283,v284,v286,v287)
block b25(v288:readbuf,v289:mutbuf,v290:mutbuf,v291:u64,v292:u64,v294:u64,v296:u64,v297:u64,v298:bool,v299:bool,v300:u64)
  v617:u64 = const() {"value":0}
  v618:bool = compare.eq(v297,v617)
  branch v618 b43(v288,v289,v290) b44(v288,v289,v290,v291,v292,v294,v296,v297,v298,v299,v300)
block b26(v304:readbuf,v305:mutbuf,v306:mutbuf)
  v330:u64 = const() {"value":32}
  v331:u64 = const() {"value":9}
  v332:u64 = call(v306,v330,v331) {"function":"qmodulef0_f21"}
  v333:u64 = const() {"value":1}
  v334:u32 = int.cast(v333) {"mode":"wrap"}
  ret(v334)
block b27(v317:readbuf,v318:mutbuf,v319:mutbuf,v320:u64,v321:u64,v323:u64,v325:u64,v326:u64,v328:bool,v329:u64)
  v335:u64 = const() {"value":1}
  v336:u64 = int.add.wrap(v325,v335)
  v337:bool = compare.gt(v336,v320)
  v338:bool = compare.gt(v326,v321)
  v339:bool = bool.or(v337,v338)
  branch v339 b28(v317,v318,v319) b29(v317,v318,v319,v320,v321,v323,v336,v326,v328,v329)
block b28(v340:readbuf,v341:mutbuf,v342:mutbuf)
  v366:u64 = const() {"value":2}
  v367:u32 = int.cast(v366) {"mode":"wrap"}
  ret(v367)
block b29(v353:readbuf,v354:mutbuf,v355:mutbuf,v356:u64,v357:u64,v359:u64,v361:u64,v362:u64,v364:bool,v365:u64)
  v368:usize = int.cast(v365) {"mode":"wrap"}
  v369:u8 = buffer.load(v353,v368)
  v370:u64 = int.cast(v369) {"mode":"wrap"}
  v371:u64 = const() {"value":91}
  v372:bool = compare.eq(v370,v371)
  v373:u64 = const() {"value":123}
  v374:bool = compare.eq(v370,v373)
  v375:bool = bool.or(v372,v374)
  branch v375 b30(v353,v354,v355,v356,v357,v359,v361,v362,v364,v365,v370) b31(v353,v354,v355,v356,v357,v359,v361,v362,v364,v365,v370)
block b30(v376:readbuf,v377:mutbuf,v378:mutbuf,v379:u64,v380:u64,v382:u64,v384:u64,v385:u64,v387:bool,v388:u64,v389:u64)
  v404:u64 = const() {"value":128}
  v405:u64 = const() {"value":32}
  v406:u64 = int.mul.wrap(v385,v405)
  v407:u64 = int.add.wrap(v404,v406)
  v408:u64 = const() {"value":91}
  v409:bool = compare.eq(v389,v408)
  v410:u64 = const() {"value":1}
  v411:u64 = const() {"value":2}
  v412:u64 = select(v409,v410,v411)
  v413:u64 = call(v378,v407,v412) {"function":"qmodulef0_f21"}
  v414:u64 = const() {"value":8}
  v415:u64 = int.add.wrap(v407,v414)
  v416:u64 = const() {"value":0}
  v417:u64 = call(v378,v415,v416) {"function":"qmodulef0_f21"}
  v418:u64 = const() {"value":16}
  v419:u64 = int.add.wrap(v407,v418)
  v420:u64 = int.add.wrap(v388,v410)
  v421:u64 = call(v378,v419,v420) {"function":"qmodulef0_f21"}
  v422:u64 = int.add.wrap(v385,v410)
  v423:u64 = call(v378,v416,v420) {"function":"qmodulef0_f21"}
  jump b42(v376,v377,v378,v379,v380,v382,v384,v422,v387)
block b31(v390:readbuf,v391:mutbuf,v392:mutbuf,v393:u64,v394:u64,v396:u64,v398:u64,v399:u64,v401:bool,v402:u64,v403:u64)
  v424:u64 = const() {"value":34}
  v425:bool = compare.eq(v403,v424)
  branch v425 b32(v390,v391,v392,v393,v394,v396,v398,v399,v401) b33(v390,v391,v392,v393,v394,v396,v398,v399,v401,v402)
block b32(v426:readbuf,v427:mutbuf,v428:mutbuf,v429:u64,v430:u64,v432:u64,v434:u64,v435:u64,v437:bool)
  v454:u64 = call(v426,v428) {"function":"qmodulef0_f15"}
  v455:u64 = const() {"value":0}
  v456:bool = compare.ne(v454,v455)
  branch v456 b34(v426,v427,v428) b38(v426,v427,v428,v429,v430,v432,v434,v435,v437)
block b33(v440:readbuf,v441:mutbuf,v442:mutbuf,v443:u64,v444:u64,v446:u64,v448:u64,v449:u64,v451:bool,v452:u64)
  v489:u64 = call(v440,v452) {"function":"qmodulef0_f14"}
  v490:u64 = const() {"value":4294967295}
  v491:bool = compare.eq(v489,v490)
  branch v491 b36(v440,v441,v442) b37(v440,v441,v442,v443,v444,v446,v448,v449,v451,v489)
block b34(v457:readbuf,v458:mutbuf,v459:mutbuf)
  v487:u64 = const() {"value":1}
  v488:u32 = int.cast(v487) {"mode":"wrap"}
  ret(v488)
block b36(v492:readbuf,v493:mutbuf,v494:mutbuf)
  v522:u64 = const() {"value":32}
  v523:u64 = const() {"value":10}
  v524:u64 = call(v494,v522,v523) {"function":"qmodulef0_f21"}
  v525:u64 = const() {"value":1}
  v526:u32 = int.cast(v525) {"mode":"wrap"}
  ret(v526)
block b37(v507:readbuf,v508:mutbuf,v509:mutbuf,v510:u64,v511:u64,v513:u64,v515:u64,v516:u64,v518:bool,v521:u64)
  v527:u64 = const() {"value":0}
  v528:u64 = call(v509,v527,v521) {"function":"qmodulef0_f21"}
  jump b38(v507,v508,v509,v510,v511,v513,v515,v516,v518)
block b38(v529:readbuf,v530:mutbuf,v531:mutbuf,v532:u64,v533:u64,v535:u64,v537:u64,v538:u64,v540:bool)
  v544:u64 = const() {"value":0}
  v545:bool = compare.eq(v538,v544)
  branch v545 b39(v529,v530,v531,v532,v533,v535,v537,v538) b40(v529,v530,v531,v532,v533,v535,v537,v538,v540)
block b39(v546:readbuf,v547:mutbuf,v548:mutbuf,v549:u64,v550:u64,v552:u64,v554:u64,v555:u64)
  v576:bool = const() {"value":true}
  jump b42(v546,v547,v548,v549,v550,v552,v554,v555,v576)
block b40(v561:readbuf,v562:mutbuf,v563:mutbuf,v564:u64,v565:u64,v567:u64,v569:u64,v570:u64,v572:bool)
  v577:u64 = const() {"value":128}
  v578:u64 = const() {"value":1}
  v579:u64 = int.sub.wrap(v570,v578)
  v580:u64 = const() {"value":32}
  v581:u64 = int.mul.wrap(v579,v580)
  v582:u64 = int.add.wrap(v577,v581)
  v583:u64 = const() {"value":8}
  v584:u64 = int.add.wrap(v582,v583)
  v585:u64 = const() {"value":5}
  v586:u64 = call(v563,v584,v585) {"function":"qmodulef0_f21"}
  jump b42(v561,v562,v563,v564,v565,v567,v569,v570,v572)
block b42(v602:readbuf,v603:mutbuf,v604:mutbuf,v605:u64,v606:u64,v608:u64,v610:u64,v611:u64,v613:bool)
  v616:bool = const() {"value":false}
  jump b17(v602,v603,v604,v605,v606,v608,v610,v611,v616,v613)
block b43(v619:readbuf,v620:mutbuf,v621:mutbuf)
  v645:u64 = const() {"value":32}
  v646:u64 = const() {"value":13}
  v647:u64 = call(v621,v645,v646) {"function":"qmodulef0_f21"}
  v648:u64 = const() {"value":1}
  v649:u32 = int.cast(v648) {"mode":"wrap"}
  ret(v649)
block b44(v632:readbuf,v633:mutbuf,v634:mutbuf,v635:u64,v636:u64,v638:u64,v640:u64,v641:u64,v642:bool,v643:bool,v644:u64)
  v650:u64 = const() {"value":128}
  v651:u64 = const() {"value":1}
  v652:u64 = int.sub.wrap(v641,v651)
  v653:u64 = const() {"value":32}
  v654:u64 = int.mul.wrap(v652,v653)
  v655:u64 = int.add.wrap(v650,v654)
  v656:u64 = call(v634,v655) {"function":"qmodulef0_f20"}
  v657:u64 = const() {"value":8}
  v658:u64 = int.add.wrap(v655,v657)
  v659:u64 = call(v634,v658) {"function":"qmodulef0_f20"}
  v660:u64 = const() {"value":256}
  v661:usize = buffer.len(v632)
  v662:u64 = int.cast(v661) {"mode":"wrap"}
  v663:bool = compare.lt(v644,v662)
  branch v663 b45(v632,v633,v634,v635,v636,v638,v640,v641,v642,v643,v644,v655,v656,v659) b47(v632,v633,v634,v635,v636,v638,v640,v641,v642,v643,v644,v655,v656,v659,v660)
block b45(v664:readbuf,v665:mutbuf,v666:mutbuf,v667:u64,v668:u64,v670:u64,v672:u64,v673:u64,v674:bool,v675:bool,v676:u64,v677:u64,v678:u64,v679:u64)
  v698:usize = int.cast(v676) {"mode":"wrap"}
  v699:u8 = buffer.load(v664,v698)
  v700:u64 = int.cast(v699) {"mode":"wrap"}
  jump b47(v664,v665,v666,v667,v668,v670,v672,v673,v674,v675,v676,v677,v678,v679,v700)
block b47(v701:readbuf,v702:mutbuf,v703:mutbuf,v704:u64,v705:u64,v707:u64,v709:u64,v710:u64,v711:bool,v712:bool,v713:u64,v714:u64,v715:u64,v716:u64,v717:u64)
  v718:bool = const() {"value":false}
  v719:u64 = const() {"value":1}
  v720:bool = compare.eq(v715,v719)
  branch v720 b48(v701,v702,v703,v704,v705,v707,v709,v710,v711,v712,v713,v714,v716,v717,v718) b49(v701,v702,v703,v704,v705,v707,v709,v710,v711,v712,v713,v714,v716,v717,v718)
block b48(v721:readbuf,v722:mutbuf,v723:mutbuf,v724:u64,v725:u64,v727:u64,v729:u64,v730:u64,v731:bool,v732:bool,v733:u64,v734:u64,v736:u64,v737:u64,v738:bool)
  v757:u64 = const() {"value":0}
  v758:bool = compare.eq(v736,v757)
  v759:u64 = const() {"value":1}
  v760:bool = compare.eq(v736,v759)
  v761:bool = bool.or(v758,v760)
  branch v761 b50(v721,v722,v723,v724,v725,v727,v729,v730,v731,v732,v733,v734,v736,v737,v738) b51(v721,v722,v723,v724,v725,v727,v729,v730,v731,v732,v733,v734,v736,v737,v738)
block b49(v739:readbuf,v740:mutbuf,v741:mutbuf,v742:u64,v743:u64,v745:u64,v747:u64,v748:u64,v749:bool,v750:bool,v751:u64,v752:u64,v754:u64,v755:u64,v756:bool)
  v1031:u64 = const() {"value":0}
  v1032:bool = compare.eq(v754,v1031)
  v1033:u64 = const() {"value":1}
  v1034:bool = compare.eq(v754,v1033)
  v1035:bool = bool.or(v1032,v1034)
  branch v1035 b63(v739,v740,v741,v742,v743,v745,v747,v748,v749,v750,v751,v752,v754,v755,v756) b64(v739,v740,v741,v742,v743,v745,v747,v748,v749,v750,v751,v752,v754,v755,v756)
block b50(v762:readbuf,v763:mutbuf,v764:mutbuf,v765:u64,v766:u64,v768:u64,v770:u64,v771:u64,v772:bool,v773:bool,v774:u64,v775:u64,v777:u64,v778:u64,v779:bool)
  v798:u64 = const() {"value":0}
  v799:bool = compare.eq(v777,v798)
  v800:u64 = const() {"value":93}
  v801:bool = compare.eq(v778,v800)
  v802:bool = bool.and(v799,v801)
  branch v802 b52(v762,v763,v764,v765,v766,v768,v770,v771,v772,v773,v774) b53(v762,v763,v764,v765,v766,v768,v770,v771,v773,v774,v775,v779)
block b51(v780:readbuf,v781:mutbuf,v782:mutbuf,v783:u64,v784:u64,v786:u64,v788:u64,v789:u64,v790:bool,v791:bool,v792:u64,v793:u64,v795:u64,v796:u64,v797:bool)
  v863:u64 = const() {"value":5}
  v864:bool = compare.ne(v795,v863)
  branch v864 b55(v780,v781,v782) b56(v780,v781,v782,v783,v784,v786,v788,v789,v790,v791,v792,v793,v796,v797)
block b52(v803:readbuf,v804:mutbuf,v805:mutbuf,v806:u64,v807:u64,v809:u64,v811:u64,v812:u64,v813:bool,v814:bool,v815:u64)
  v839:bool = const() {"value":true}
  jump b90(v803,v804,v805,v806,v807,v809,v811,v812,v813,v814,v815,v839)
block b53(v821:readbuf,v822:mutbuf,v823:mutbuf,v824:u64,v825:u64,v827:u64,v829:u64,v830:u64,v832:bool,v833:u64,v834:u64,v838:bool)
  v840:u64 = const() {"value":8}
  v841:u64 = int.add.wrap(v834,v840)
  v842:u64 = const() {"value":4}
  v843:u64 = call(v823,v841,v842) {"function":"qmodulef0_f21"}
  v844:bool = const() {"value":true}
  jump b90(v821,v822,v823,v824,v825,v827,v829,v830,v844,v832,v833,v838)
block b55(v865:readbuf,v866:mutbuf,v867:mutbuf)
  v901:u64 = const() {"value":32}
  v902:u64 = const() {"value":15}
  v903:u64 = call(v867,v901,v902) {"function":"qmodulef0_f21"}
  v904:u64 = const() {"value":1}
  v905:u32 = int.cast(v904) {"mode":"wrap"}
  ret(v905)
block b56(v883:readbuf,v884:mutbuf,v885:mutbuf,v886:u64,v887:u64,v889:u64,v891:u64,v892:u64,v893:bool,v894:bool,v895:u64,v896:u64,v899:u64,v900:bool)
  v906:u64 = const() {"value":44}
  v907:bool = compare.eq(v899,v906)
  branch v907 b57(v883,v884,v885,v886,v887,v889,v891,v892,v893,v894,v895,v896,v900) b58(v883,v884,v885,v886,v887,v889,v891,v892,v893,v894,v895,v899)
block b57(v908:readbuf,v909:mutbuf,v910:mutbuf,v911:u64,v912:u64,v914:u64,v916:u64,v917:u64,v918:bool,v919:bool,v920:u64,v921:u64,v925:bool)
  v944:u64 = const() {"value":0}
  v945:u64 = const() {"value":1}
  v946:u64 = int.add.wrap(v920,v945)
  v947:u64 = call(v910,v944,v946) {"function":"qmodulef0_f21"}
  v948:u64 = const() {"value":8}
  v949:u64 = int.add.wrap(v921,v948)
  v950:u64 = call(v910,v949,v945) {"function":"qmodulef0_f21"}
  jump b90(v908,v909,v910,v911,v912,v914,v916,v917,v918,v919,v920,v925)
block b58(v926:readbuf,v927:mutbuf,v928:mutbuf,v929:u64,v930:u64,v932:u64,v934:u64,v935:u64,v936:bool,v937:bool,v938:u64,v942:u64)
  v951:u64 = const() {"value":93}
  v952:bool = compare.eq(v942,v951)
  branch v952 b59(v926,v927,v928,v929,v930,v932,v934,v935,v936,v937,v938) b60(v926,v927,v928)
block b59(v953:readbuf,v954:mutbuf,v955:mutbuf,v956:u64,v957:u64,v959:u64,v961:u64,v962:u64,v963:bool,v964:bool,v965:u64)
  v989:bool = const() {"value":true}
  jump b90(v953,v954,v955,v956,v957,v959,v961,v962,v963,v964,v965,v989)
block b60(v971:readbuf,v972:mutbuf,v973:mutbuf)
  v990:u64 = const() {"value":32}
  v991:u64 = const() {"value":14}
  v992:u64 = call(v973,v990,v991) {"function":"qmodulef0_f21"}
  v993:u64 = const() {"value":1}
  v994:u32 = int.cast(v993) {"mode":"wrap"}
  ret(v994)
block b63(v1036:readbuf,v1037:mutbuf,v1038:mutbuf,v1039:u64,v1040:u64,v1042:u64,v1044:u64,v1045:u64,v1046:bool,v1047:bool,v1048:u64,v1049:u64,v1051:u64,v1052:u64,v1053:bool)
  v1072:u64 = const() {"value":0}
  v1073:bool = compare.eq(v1051,v1072)
  v1074:u64 = const() {"value":125}
  v1075:bool = compare.eq(v1052,v1074)
  v1076:bool = bool.and(v1073,v1075)
  branch v1076 b65(v1036,v1037,v1038,v1039,v1040,v1042,v1044,v1045,v1046,v1047,v1048) b66(v1036,v1037,v1038,v1039,v1040,v1042,v1044,v1045,v1046,v1047,v1048,v1049,v1052,v1053)
block b64(v1054:readbuf,v1055:mutbuf,v1056:mutbuf,v1057:u64,v1058:u64,v1060:u64,v1062:u64,v1063:u64,v1064:bool,v1065:bool,v1066:u64,v1067:u64,v1069:u64,v1070:u64,v1071:bool)
  v1269:u64 = const() {"value":2}
  v1270:bool = compare.eq(v1069,v1269)
  branch v1270 b74(v1054,v1055,v1056,v1057,v1058,v1060,v1062,v1063,v1064,v1065,v1066,v1067,v1070,v1071) b75(v1054,v1055,v1056,v1057,v1058,v1060,v1062,v1063,v1064,v1065,v1066,v1067,v1069,v1070,v1071)
block b65(v1077:readbuf,v1078:mutbuf,v1079:mutbuf,v1080:u64,v1081:u64,v1083:u64,v1085:u64,v1086:u64,v1087:bool,v1088:bool,v1089:u64)
  v1113:bool = const() {"value":true}
  jump b90(v1077,v1078,v1079,v1080,v1081,v1083,v1085,v1086,v1087,v1088,v1089,v1113)
block b66(v1095:readbuf,v1096:mutbuf,v1097:mutbuf,v1098:u64,v1099:u64,v1101:u64,v1103:u64,v1104:u64,v1105:bool,v1106:bool,v1107:u64,v1108:u64,v1111:u64,v1112:bool)
  v1114:u64 = const() {"value":34}
  v1115:bool = compare.ne(v1111,v1114)
  branch v1115 b67(v1095,v1096,v1097) b68(v1095,v1096,v1097,v1098,v1099,v1101,v1103,v1104,v1105,v1106,v1107,v1108,v1112)
block b67(v1116:readbuf,v1117:mutbuf,v1118:mutbuf)
  v1152:u64 = const() {"value":32}
  v1153:u64 = const() {"value":16}
  v1154:u64 = call(v1118,v1152,v1153) {"function":"qmodulef0_f21"}
  v1155:u64 = const() {"value":1}
  v1156:u32 = int.cast(v1155) {"mode":"wrap"}
  ret(v1156)
block b68(v1134:readbuf,v1135:mutbuf,v1136:mutbuf,v1137:u64,v1138:u64,v1140:u64,v1142:u64,v1143:u64,v1144:bool,v1145:bool,v1146:u64,v1147:u64,v1151:bool)
  v1157:u64 = call(v1134,v1136) {"function":"qmodulef0_f15"}
  v1158:u64 = const() {"value":0}
  v1159:bool = compare.ne(v1157,v1158)
  branch v1159 b69(v1134,v1135,v1136) b70(v1134,v1135,v1136,v1137,v1138,v1140,v1142,v1143,v1144,v1145,v1146,v1147,v1151)
block b69(v1160:readbuf,v1161:mutbuf,v1162:mutbuf)
  v1198:u64 = const() {"value":1}
  v1199:u32 = int.cast(v1198) {"mode":"wrap"}
  ret(v1199)
block b70(v1179:readbuf,v1180:mutbuf,v1181:mutbuf,v1182:u64,v1183:u64,v1185:u64,v1187:u64,v1188:u64,v1189:bool,v1190:bool,v1191:u64,v1192:u64,v1196:bool)
  v1200:u64 = const() {"value":16}
  v1201:u64 = int.add.wrap(v1192,v1200)
  v1202:u64 = call(v1181,v1201) {"function":"qmodulef0_f20"}
  v1203:u64 = const() {"value":1}
  v1204:u64 = int.add.wrap(v1191,v1203)
  v1205:u64 = call(v1179,v1180,v1181,v1185,v1202,v1204) {"function":"qmodulef0_f16"}
  v1206:u64 = const() {"value":0}
  v1207:bool = compare.ne(v1205,v1206)
  branch v1207 b71(v1179,v1180,v1181,v1205) b72(v1179,v1180,v1181,v1182,v1183,v1185,v1187,v1188,v1189,v1190,v1191,v1192,v1196)
block b71(v1208:readbuf,v1209:mutbuf,v1210:mutbuf,v1226:u64)
  v1246:u32 = int.cast(v1226) {"mode":"wrap"}
  ret(v1246)
block b72(v1227:readbuf,v1228:mutbuf,v1229:mutbuf,v1230:u64,v1231:u64,v1233:u64,v1235:u64,v1236:u64,v1237:bool,v1238:bool,v1239:u64,v1240:u64,v1244:bool)
  v1247:u64 = const() {"value":8}
  v1248:u64 = int.add.wrap(v1240,v1247)
  v1249:u64 = const() {"value":2}
  v1250:u64 = call(v1229,v1248,v1249) {"function":"qmodulef0_f21"}
  jump b90(v1227,v1228,v1229,v1230,v1231,v1233,v1235,v1236,v1237,v1238,v1239,v1244)
block b74(v1271:readbuf,v1272:mutbuf,v1273:mutbuf,v1274:u64,v1275:u64,v1277:u64,v1279:u64,v1280:u64,v1281:bool,v1282:bool,v1283:u64,v1284:u64,v1287:u64,v1288:bool)
  v1307:u64 = const() {"value":58}
  v1308:bool = compare.ne(v1287,v1307)
  branch v1308 b76(v1271,v1272,v1273) b77(v1271,v1272,v1273,v1274,v1275,v1277,v1279,v1280,v1281,v1282,v1283,v1284,v1288)
block b75(v1289:readbuf,v1290:mutbuf,v1291:mutbuf,v1292:u64,v1293:u64,v1295:u64,v1297:u64,v1298:u64,v1299:bool,v1300:bool,v1301:u64,v1302:u64,v1304:u64,v1305:u64,v1306:bool)
  v1358:u64 = const() {"value":3}
  v1359:bool = compare.eq(v1304,v1358)
  branch v1359 b78(v1289,v1290,v1291,v1292,v1293,v1295,v1297,v1298,v1300,v1301,v1302,v1306) b79(v1289,v1290,v1291,v1292,v1293,v1295,v1297,v1298,v1299,v1300,v1301,v1302,v1304,v1305,v1306)
block b76(v1309:readbuf,v1310:mutbuf,v1311:mutbuf)
  v1345:u64 = const() {"value":32}
  v1346:u64 = const() {"value":17}
  v1347:u64 = call(v1311,v1345,v1346) {"function":"qmodulef0_f21"}
  v1348:u64 = const() {"value":1}
  v1349:u32 = int.cast(v1348) {"mode":"wrap"}
  ret(v1349)
block b77(v1327:readbuf,v1328:mutbuf,v1329:mutbuf,v1330:u64,v1331:u64,v1333:u64,v1335:u64,v1336:u64,v1337:bool,v1338:bool,v1339:u64,v1340:u64,v1344:bool)
  v1350:u64 = const() {"value":0}
  v1351:u64 = const() {"value":1}
  v1352:u64 = int.add.wrap(v1339,v1351)
  v1353:u64 = call(v1329,v1350,v1352) {"function":"qmodulef0_f21"}
  v1354:u64 = const() {"value":8}
  v1355:u64 = int.add.wrap(v1340,v1354)
  v1356:u64 = const() {"value":3}
  v1357:u64 = call(v1329,v1355,v1356) {"function":"qmodulef0_f21"}
  jump b90(v1327,v1328,v1329,v1330,v1331,v1333,v1335,v1336,v1337,v1338,v1339,v1344)
block b78(v1360:readbuf,v1361:mutbuf,v1362:mutbuf,v1363:u64,v1364:u64,v1366:u64,v1368:u64,v1369:u64,v1371:bool,v1372:u64,v1373:u64,v1377:bool)
  v1396:u64 = const() {"value":8}
  v1397:u64 = int.add.wrap(v1373,v1396)
  v1398:u64 = const() {"value":4}
  v1399:u64 = call(v1362,v1397,v1398) {"function":"qmodulef0_f21"}
  v1400:bool = const() {"value":true}
  jump b90(v1360,v1361,v1362,v1363,v1364,v1366,v1368,v1369,v1400,v1371,v1372,v1377)
block b79(v1378:readbuf,v1379:mutbuf,v1380:mutbuf,v1381:u64,v1382:u64,v1384:u64,v1386:u64,v1387:u64,v1388:bool,v1389:bool,v1390:u64,v1391:u64,v1393:u64,v1394:u64,v1395:bool)
  v1401:u64 = const() {"value":5}
  v1402:bool = compare.ne(v1393,v1401)
  branch v1402 b80(v1378,v1379,v1380) b81(v1378,v1379,v1380,v1381,v1382,v1384,v1386,v1387,v1388,v1389,v1390,v1391,v1394,v1395)
block b80(v1403:readbuf,v1404:mutbuf,v1405:mutbuf)
  v1439:u64 = const() {"value":32}
  v1440:u64 = const() {"value":19}
  v1441:u64 = call(v1405,v1439,v1440) {"function":"qmodulef0_f21"}
  v1442:u64 = const() {"value":1}
  v1443:u32 = int.cast(v1442) {"mode":"wrap"}
  ret(v1443)
block b81(v1421:readbuf,v1422:mutbuf,v1423:mutbuf,v1424:u64,v1425:u64,v1427:u64,v1429:u64,v1430:u64,v1431:bool,v1432:bool,v1433:u64,v1434:u64,v1437:u64,v1438:bool)
  v1444:u64 = const() {"value":44}
  v1445:bool = compare.eq(v1437,v1444)
  branch v1445 b82(v1421,v1422,v1423,v1424,v1425,v1427,v1429,v1430,v1431,v1432,v1433,v1434,v1438) b83(v1421,v1422,v1423,v1424,v1425,v1427,v1429,v1430,v1431,v1432,v1433,v1437)
block b82(v1446:readbuf,v1447:mutbuf,v1448:mutbuf,v1449:u64,v1450:u64,v1452:u64,v1454:u64,v1455:u64,v1456:bool,v1457:bool,v1458:u64,v1459:u64,v1463:bool)
  v1482:u64 = const() {"value":0}
  v1483:u64 = const() {"value":1}
  v1484:u64 = int.add.wrap(v1458,v1483)
  v1485:u64 = call(v1448,v1482,v1484) {"function":"qmodulef0_f21"}
  v1486:u64 = const() {"value":8}
  v1487:u64 = int.add.wrap(v1459,v1486)
  v1488:u64 = call(v1448,v1487,v1483) {"function":"qmodulef0_f21"}
  jump b90(v1446,v1447,v1448,v1449,v1450,v1452,v1454,v1455,v1456,v1457,v1458,v1463)
block b83(v1464:readbuf,v1465:mutbuf,v1466:mutbuf,v1467:u64,v1468:u64,v1470:u64,v1472:u64,v1473:u64,v1474:bool,v1475:bool,v1476:u64,v1480:u64)
  v1489:u64 = const() {"value":125}
  v1490:bool = compare.eq(v1480,v1489)
  branch v1490 b84(v1464,v1465,v1466,v1467,v1468,v1470,v1472,v1473,v1474,v1475,v1476) b85(v1464,v1465,v1466)
block b84(v1491:readbuf,v1492:mutbuf,v1493:mutbuf,v1494:u64,v1495:u64,v1497:u64,v1499:u64,v1500:u64,v1501:bool,v1502:bool,v1503:u64)
  v1527:bool = const() {"value":true}
  jump b90(v1491,v1492,v1493,v1494,v1495,v1497,v1499,v1500,v1501,v1502,v1503,v1527)
block b85(v1509:readbuf,v1510:mutbuf,v1511:mutbuf)
  v1528:u64 = const() {"value":32}
  v1529:u64 = const() {"value":18}
  v1530:u64 = call(v1511,v1528,v1529) {"function":"qmodulef0_f21"}
  v1531:u64 = const() {"value":1}
  v1532:u32 = int.cast(v1531) {"mode":"wrap"}
  ret(v1532)
block b90(v1605:readbuf,v1606:mutbuf,v1607:mutbuf,v1608:u64,v1609:u64,v1611:u64,v1613:u64,v1614:u64,v1615:bool,v1616:bool,v1617:u64,v1622:bool)
  branch v1622 b91(v1605,v1606,v1607,v1608,v1609,v1611,v1613,v1614,v1615,v1616,v1617) b17(v1605,v1606,v1607,v1608,v1609,v1611,v1613,v1614,v1615,v1616)
block b91(v1623:readbuf,v1624:mutbuf,v1625:mutbuf,v1626:u64,v1627:u64,v1629:u64,v1631:u64,v1632:u64,v1633:bool,v1634:bool,v1635:u64)
  v1659:u64 = const() {"value":0}
  v1660:u64 = const() {"value":1}
  v1661:u64 = int.add.wrap(v1635,v1660)
  v1662:u64 = call(v1625,v1659,v1661) {"function":"qmodulef0_f21"}
  v1663:u64 = int.sub.wrap(v1632,v1660)
  v1664:bool = compare.eq(v1663,v1659)
  branch v1664 b93(v1623,v1624,v1625,v1626,v1627,v1629,v1631,v1663,v1633) b94(v1623,v1624,v1625,v1626,v1627,v1629,v1631,v1663,v1633,v1634)
block b93(v1665:readbuf,v1666:mutbuf,v1667:mutbuf,v1668:u64,v1669:u64,v1671:u64,v1673:u64,v1674:u64,v1675:bool)
  v1701:bool = const() {"value":true}
  jump b17(v1665,v1666,v1667,v1668,v1669,v1671,v1673,v1674,v1675,v1701)
block b94(v1683:readbuf,v1684:mutbuf,v1685:mutbuf,v1686:u64,v1687:u64,v1689:u64,v1691:u64,v1692:u64,v1693:bool,v1694:bool)
  v1702:u64 = const() {"value":128}
  v1703:u64 = const() {"value":1}
  v1704:u64 = int.sub.wrap(v1692,v1703)
  v1705:u64 = const() {"value":32}
  v1706:u64 = int.mul.wrap(v1704,v1705)
  v1707:u64 = int.add.wrap(v1702,v1706)
  v1708:u64 = const() {"value":8}
  v1709:u64 = int.add.wrap(v1707,v1708)
  v1710:u64 = const() {"value":5}
  v1711:u64 = call(v1685,v1709,v1710) {"function":"qmodulef0_f21"}
  jump b17(v1683,v1684,v1685,v1686,v1687,v1689,v1691,v1692,v1693,v1694)
end
fn qmodulef0_f13(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:bool = const() {"value":true}
  jump b1(v0,v1,v2)
block b1(v3:readbuf,v4:u64,v5:bool)
  branch v5 b2(v3,v4,v5) b3(v3,v4,v5,v5)
block b2(v6:readbuf,v7:u64,v8:bool)
  v14:usize = buffer.len(v6)
  v15:u64 = int.cast(v14) {"mode":"wrap"}
  v16:bool = compare.lt(v7,v15)
  jump b3(v6,v7,v8,v16)
block b3(v10:readbuf,v11:u64,v12:bool,v13:bool)
  branch v13 b4(v10,v11,v12) b5(v10,v11)
block b4(v17:readbuf,v18:u64,v19:bool)
  v23:usize = int.cast(v18) {"mode":"wrap"}
  v24:u8 = buffer.load(v17,v23)
  v25:u64 = int.cast(v24) {"mode":"wrap"}
  v26:u64 = const() {"value":32}
  v27:bool = compare.eq(v25,v26)
  v28:u64 = const() {"value":9}
  v29:bool = compare.eq(v25,v28)
  v30:bool = bool.or(v27,v29)
  v31:u64 = const() {"value":10}
  v32:bool = compare.eq(v25,v31)
  v33:bool = bool.or(v30,v32)
  v34:u64 = const() {"value":13}
  v35:bool = compare.eq(v25,v34)
  v36:bool = bool.or(v33,v35)
  branch v36 b6(v17,v18,v19) b7(v17,v18)
block b5(v20:readbuf,v21:u64)
  ret(v21)
block b6(v37:readbuf,v38:u64,v39:bool)
  v45:u64 = const() {"value":1}
  v46:u64 = int.add.wrap(v38,v45)
  jump b1(v37,v46,v39)
block b7(v41:readbuf,v42:u64)
  v47:bool = const() {"value":false}
  jump b1(v41,v42,v47)
end
fn qmodulef0_f14(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:usize = buffer.len(v0)
  v3:u64 = int.cast(v2) {"mode":"wrap"}
  v4:u64 = int.sub.wrap(v3,v1)
  v5:u64 = const() {"value":4}
  v6:bool = compare.ge(v4,v5)
  branch v6 b1(v0,v1,v3) b19(v0,v1,v3)
block b1(v7:readbuf,v8:u64,v9:u64)
  v13:usize = int.cast(v8) {"mode":"wrap"}
  v14:u8 = buffer.load(v7,v13)
  v15:u64 = int.cast(v14) {"mode":"wrap"}
  v16:u64 = const() {"value":116}
  v17:bool = compare.eq(v15,v16)
  branch v17 b3(v7,v8,v9) b4(v7,v8,v9,v17)
block b3(v18:readbuf,v19:u64,v20:u64)
  v26:u64 = const() {"value":1}
  v27:u64 = int.add.wrap(v19,v26)
  v28:usize = int.cast(v27) {"mode":"wrap"}
  v29:u8 = buffer.load(v18,v28)
  v30:u64 = int.cast(v29) {"mode":"wrap"}
  v31:u64 = const() {"value":114}
  v32:bool = compare.eq(v30,v31)
  jump b4(v18,v19,v20,v32)
block b4(v22:readbuf,v23:u64,v24:u64,v25:bool)
  branch v25 b5(v22,v23,v24) b6(v22,v23,v24,v25)
block b5(v33:readbuf,v34:u64,v35:u64)
  v41:u64 = const() {"value":2}
  v42:u64 = int.add.wrap(v34,v41)
  v43:usize = int.cast(v42) {"mode":"wrap"}
  v44:u8 = buffer.load(v33,v43)
  v45:u64 = int.cast(v44) {"mode":"wrap"}
  v46:u64 = const() {"value":117}
  v47:bool = compare.eq(v45,v46)
  jump b6(v33,v34,v35,v47)
block b6(v37:readbuf,v38:u64,v39:u64,v40:bool)
  branch v40 b7(v37,v38,v39) b8(v37,v38,v39,v40)
block b7(v48:readbuf,v49:u64,v50:u64)
  v56:u64 = const() {"value":3}
  v57:u64 = int.add.wrap(v49,v56)
  v58:usize = int.cast(v57) {"mode":"wrap"}
  v59:u8 = buffer.load(v48,v58)
  v60:u64 = int.cast(v59) {"mode":"wrap"}
  v61:u64 = const() {"value":101}
  v62:bool = compare.eq(v60,v61)
  jump b8(v48,v49,v50,v62)
block b8(v52:readbuf,v53:u64,v54:u64,v55:bool)
  branch v55 b9(v52,v53) b10(v52,v53,v54)
block b9(v63:readbuf,v64:u64)
  v69:u64 = const() {"value":4}
  v70:u64 = int.add.wrap(v64,v69)
  ret(v70)
block b10(v66:readbuf,v67:u64,v68:u64)
  v71:usize = int.cast(v67) {"mode":"wrap"}
  v72:u8 = buffer.load(v66,v71)
  v73:u64 = int.cast(v72) {"mode":"wrap"}
  v74:u64 = const() {"value":110}
  v75:bool = compare.eq(v73,v74)
  branch v75 b11(v66,v67,v68) b12(v66,v67,v68,v75)
block b11(v76:readbuf,v77:u64,v78:u64)
  v84:u64 = const() {"value":1}
  v85:u64 = int.add.wrap(v77,v84)
  v86:usize = int.cast(v85) {"mode":"wrap"}
  v87:u8 = buffer.load(v76,v86)
  v88:u64 = int.cast(v87) {"mode":"wrap"}
  v89:u64 = const() {"value":117}
  v90:bool = compare.eq(v88,v89)
  jump b12(v76,v77,v78,v90)
block b12(v80:readbuf,v81:u64,v82:u64,v83:bool)
  branch v83 b13(v80,v81,v82) b14(v80,v81,v82,v83)
block b13(v91:readbuf,v92:u64,v93:u64)
  v99:u64 = const() {"value":2}
  v100:u64 = int.add.wrap(v92,v99)
  v101:usize = int.cast(v100) {"mode":"wrap"}
  v102:u8 = buffer.load(v91,v101)
  v103:u64 = int.cast(v102) {"mode":"wrap"}
  v104:u64 = const() {"value":108}
  v105:bool = compare.eq(v103,v104)
  jump b14(v91,v92,v93,v105)
block b14(v95:readbuf,v96:u64,v97:u64,v98:bool)
  branch v98 b15(v95,v96,v97) b16(v95,v96,v97,v98)
block b15(v106:readbuf,v107:u64,v108:u64)
  v114:u64 = const() {"value":3}
  v115:u64 = int.add.wrap(v107,v114)
  v116:usize = int.cast(v115) {"mode":"wrap"}
  v117:u8 = buffer.load(v106,v116)
  v118:u64 = int.cast(v117) {"mode":"wrap"}
  v119:u64 = const() {"value":108}
  v120:bool = compare.eq(v118,v119)
  jump b16(v106,v107,v108,v120)
block b16(v110:readbuf,v111:u64,v112:u64,v113:bool)
  branch v113 b17(v110,v111) b19(v110,v111,v112)
block b17(v121:readbuf,v122:u64)
  v127:u64 = const() {"value":4}
  v128:u64 = int.add.wrap(v122,v127)
  ret(v128)
block b19(v129:readbuf,v130:u64,v131:u64)
  v132:u64 = int.sub.wrap(v131,v130)
  v133:u64 = const() {"value":5}
  v134:bool = compare.ge(v132,v133)
  branch v134 b20(v129,v130,v131) b32(v129,v130,v131)
block b20(v135:readbuf,v136:u64,v137:u64)
  v141:usize = int.cast(v136) {"mode":"wrap"}
  v142:u8 = buffer.load(v135,v141)
  v143:u64 = int.cast(v142) {"mode":"wrap"}
  v144:u64 = const() {"value":102}
  v145:bool = compare.eq(v143,v144)
  branch v145 b22(v135,v136,v137) b23(v135,v136,v137,v145)
block b22(v146:readbuf,v147:u64,v148:u64)
  v154:u64 = const() {"value":1}
  v155:u64 = int.add.wrap(v147,v154)
  v156:usize = int.cast(v155) {"mode":"wrap"}
  v157:u8 = buffer.load(v146,v156)
  v158:u64 = int.cast(v157) {"mode":"wrap"}
  v159:u64 = const() {"value":97}
  v160:bool = compare.eq(v158,v159)
  jump b23(v146,v147,v148,v160)
block b23(v150:readbuf,v151:u64,v152:u64,v153:bool)
  branch v153 b24(v150,v151,v152) b25(v150,v151,v152,v153)
block b24(v161:readbuf,v162:u64,v163:u64)
  v169:u64 = const() {"value":2}
  v170:u64 = int.add.wrap(v162,v169)
  v171:usize = int.cast(v170) {"mode":"wrap"}
  v172:u8 = buffer.load(v161,v171)
  v173:u64 = int.cast(v172) {"mode":"wrap"}
  v174:u64 = const() {"value":108}
  v175:bool = compare.eq(v173,v174)
  jump b25(v161,v162,v163,v175)
block b25(v165:readbuf,v166:u64,v167:u64,v168:bool)
  branch v168 b26(v165,v166,v167) b27(v165,v166,v167,v168)
block b26(v176:readbuf,v177:u64,v178:u64)
  v184:u64 = const() {"value":3}
  v185:u64 = int.add.wrap(v177,v184)
  v186:usize = int.cast(v185) {"mode":"wrap"}
  v187:u8 = buffer.load(v176,v186)
  v188:u64 = int.cast(v187) {"mode":"wrap"}
  v189:u64 = const() {"value":115}
  v190:bool = compare.eq(v188,v189)
  jump b27(v176,v177,v178,v190)
block b27(v180:readbuf,v181:u64,v182:u64,v183:bool)
  branch v183 b28(v180,v181,v182) b29(v180,v181,v182,v183)
block b28(v191:readbuf,v192:u64,v193:u64)
  v199:u64 = const() {"value":4}
  v200:u64 = int.add.wrap(v192,v199)
  v201:usize = int.cast(v200) {"mode":"wrap"}
  v202:u8 = buffer.load(v191,v201)
  v203:u64 = int.cast(v202) {"mode":"wrap"}
  v204:u64 = const() {"value":101}
  v205:bool = compare.eq(v203,v204)
  jump b29(v191,v192,v193,v205)
block b29(v195:readbuf,v196:u64,v197:u64,v198:bool)
  branch v198 b30(v195,v196) b32(v195,v196,v197)
block b30(v206:readbuf,v207:u64)
  v212:u64 = const() {"value":5}
  v213:u64 = int.add.wrap(v207,v212)
  ret(v213)
block b32(v214:readbuf,v215:u64,v216:u64)
  v217:usize = int.cast(v215) {"mode":"wrap"}
  v218:u8 = buffer.load(v214,v217)
  v219:u64 = int.cast(v218) {"mode":"wrap"}
  v220:u64 = const() {"value":45}
  v221:bool = compare.eq(v219,v220)
  v222:u64 = const() {"value":1}
  v223:u64 = int.add.wrap(v215,v222)
  v224:u64 = select(v221,v223,v215)
  v225:bool = compare.ge(v224,v216)
  branch v225 b33(v214) b34(v214,v224,v216)
block b33(v226:readbuf)
  v232:u64 = const() {"value":4294967295}
  ret(v232)
block b34(v229:readbuf,v230:u64,v231:u64)
  v233:usize = int.cast(v230) {"mode":"wrap"}
  v234:u8 = buffer.load(v229,v233)
  v235:u64 = int.cast(v234) {"mode":"wrap"}
  v236:u64 = const() {"value":48}
  v237:bool = compare.lt(v235,v236)
  v238:u64 = const() {"value":57}
  v239:bool = compare.gt(v235,v238)
  v240:bool = bool.or(v237,v239)
  branch v240 b35(v229) b36(v229,v230,v231,v235)
block b35(v241:readbuf)
  v249:u64 = const() {"value":4294967295}
  ret(v249)
block b36(v245:readbuf,v246:u64,v247:u64,v248:u64)
  v250:u64 = const() {"value":48}
  v251:bool = compare.eq(v248,v250)
  branch v251 b37(v245,v246) b38(v245,v246,v247)
block b37(v252:readbuf,v253:u64)
  v260:u64 = const() {"value":1}
  v261:u64 = int.add.wrap(v253,v260)
  ret(v261)
block b38(v256:readbuf,v257:u64,v258:u64)
  v262:bool = const() {"value":true}
  jump b39(v256,v257,v258,v262)
block b39(v263:readbuf,v264:u64,v265:u64,v267:bool)
  v268:bool = compare.lt(v264,v265)
  v269:bool = bool.and(v267,v268)
  branch v269 b40(v263,v264,v265,v267) b41(v263,v264)
block b40(v270:readbuf,v271:u64,v272:u64,v274:bool)
  v280:usize = int.cast(v271) {"mode":"wrap"}
  v281:u8 = buffer.load(v270,v280)
  v282:u64 = int.cast(v281) {"mode":"wrap"}
  v283:u64 = const() {"value":48}
  v284:bool = compare.ge(v282,v283)
  v285:u64 = const() {"value":57}
  v286:bool = compare.le(v282,v285)
  v287:bool = bool.and(v284,v286)
  branch v287 b42(v270,v271,v272,v274) b43(v270,v271,v272)
block b41(v275:readbuf,v276:u64)
  ret(v276)
block b42(v288:readbuf,v289:u64,v290:u64,v292:bool)
  v298:u64 = const() {"value":1}
  v299:u64 = int.add.wrap(v289,v298)
  jump b39(v288,v299,v290,v292)
block b43(v293:readbuf,v294:u64,v295:u64)
  v300:bool = const() {"value":false}
  jump b39(v293,v294,v295,v300)
end
fn qmodulef0_f15(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  v3:u64 = call(v1,v2) {"function":"qmodulef0_f20"}
  v4:u64 = const() {"value":1}
  v5:u64 = int.add.wrap(v3,v4)
  v6:u64 = const() {"value":14695981039346656037}
  v7:bool = const() {"value":true}
  jump b1(v0,v1,v5,v6,v7)
block b1(v8:readbuf,v9:mutbuf,v10:u64,v11:u64,v12:bool)
  branch v12 b2(v8,v9,v10,v11,v12) b3(v8,v9,v10,v11)
block b2(v13:readbuf,v14:mutbuf,v15:u64,v16:u64,v17:bool)
  v23:u64 = call(v13,v15) {"function":"qmodulef0_f19"}
  v24:u64 = const() {"value":4294967295}
  v25:u64 = bit.and(v23,v24)
  v26:u64 = const() {"value":1114113}
  v27:bool = compare.eq(v25,v26)
  branch v27 b4(v13,v14,v23) b5(v13,v14,v16,v17,v23,v25)
block b3(v18:readbuf,v19:mutbuf,v20:u64,v21:u64)
  v75:u64 = const() {"value":0}
  v76:u64 = call(v19,v75,v20) {"function":"qmodulef0_f21"}
  v77:u64 = const() {"value":40}
  v78:u64 = call(v19,v77,v21) {"function":"qmodulef0_f21"}
  ret(v75)
block b4(v28:readbuf,v29:mutbuf,v33:u64)
  v42:u64 = const() {"value":32}
  v43:u64 = int.shr.checked(v33,v42)
  v44:u64 = call(v29,v42,v43) {"function":"qmodulef0_f21"}
  v45:u64 = const() {"value":1}
  ret(v45)
block b5(v35:readbuf,v36:mutbuf,v38:u64,v39:bool,v40:u64,v41:u64)
  v46:u64 = const() {"value":32}
  v47:u64 = int.shr.checked(v40,v46)
  v48:u64 = const() {"value":1114112}
  v49:bool = compare.eq(v41,v48)
  branch v49 b6(v35,v36,v47,v38) b7(v35,v36,v47,v38,v39,v41)
block b6(v50:readbuf,v51:mutbuf,v52:u64,v53:u64)
  v64:bool = const() {"value":false}
  jump b1(v50,v51,v52,v53,v64)
block b7(v57:readbuf,v58:mutbuf,v59:u64,v60:u64,v61:bool,v63:u64)
  v65:u64 = bit.xor(v60,v63)
  v66:u64 = const() {"value":1099511628211}
  v67:u64 = int.mul.wrap(v65,v66)
  jump b1(v57,v58,v59,v67,v61)
end
fn qmodulef0_f16(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":40}
  v7:u64 = call(v2,v6) {"function":"qmodulef0_f20"}
  v8:u64 = const() {"value":1099511628211}
  v9:u64 = int.mul.wrap(v4,v8)
  v10:u64 = bit.xor(v7,v9)
  v11:u64 = const() {"value":1}
  v12:u64 = int.sub.wrap(v3,v11)
  v13:u64 = bit.and(v10,v12)
  v14:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4,v5,v13,v14)
block b1(v15:readbuf,v16:mutbuf,v17:mutbuf,v18:u64,v19:u64,v20:u64,v21:u64,v22:u64)
  v23:bool = compare.lt(v22,v18)
  branch v23 b2(v15,v16,v17,v18,v19,v20,v21,v22) b3(v15,v16,v17)
block b2(v24:readbuf,v25:mutbuf,v26:mutbuf,v27:u64,v28:u64,v29:u64,v30:u64,v31:u64)
  v40:u64 = const() {"value":8}
  v41:u64 = int.mul.wrap(v30,v40)
  v42:u64 = call(v25,v41) {"function":"qmodulef0_f20"}
  v43:u64 = const() {"value":0}
  v44:bool = compare.eq(v42,v43)
  branch v44 b4(v24,v25,v26,v28,v29,v30) b5(v24,v25,v26,v27,v28,v29,v30,v31,v42)
block b3(v32:readbuf,v33:mutbuf,v34:mutbuf)
  v129:u64 = const() {"value":3}
  ret(v129)
block b4(v45:readbuf,v46:mutbuf,v47:mutbuf,v49:u64,v50:u64,v51:u64)
  v63:u64 = const() {"value":8}
  v64:u64 = int.mul.wrap(v51,v63)
  v65:u64 = const() {"value":32}
  v66:u64 = int.shl.checked(v49,v65)
  v67:u64 = bit.or(v66,v50)
  v68:u64 = call(v46,v64,v67) {"function":"qmodulef0_f21"}
  v69:u64 = const() {"value":0}
  ret(v69)
block b5(v54:readbuf,v55:mutbuf,v56:mutbuf,v57:u64,v58:u64,v59:u64,v60:u64,v61:u64,v62:u64)
  v70:u64 = const() {"value":32}
  v71:u64 = int.shr.checked(v62,v70)
  v72:bool = compare.eq(v71,v58)
  branch v72 b6(v54,v55,v56,v57,v58,v59,v60,v61,v62) b10(v54,v55,v56,v57,v58,v59,v60,v61)
block b6(v73:readbuf,v74:mutbuf,v75:mutbuf,v76:u64,v77:u64,v78:u64,v79:u64,v80:u64,v81:u64)
  v91:u64 = const() {"value":4294967295}
  v92:u64 = bit.and(v81,v91)
  v93:u64 = call(v73,v92,v78) {"function":"qmodulef0_f17"}
  v94:u64 = const() {"value":1}
  v95:bool = compare.eq(v93,v94)
  branch v95 b8(v73,v74,v75) b10(v73,v74,v75,v76,v77,v78,v79,v80)
block b8(v96:readbuf,v97:mutbuf,v98:mutbuf)
  v114:u64 = const() {"value":4}
  ret(v114)
block b10(v115:readbuf,v116:mutbuf,v117:mutbuf,v118:u64,v119:u64,v120:u64,v121:u64,v122:u64)
  v124:u64 = const() {"value":1}
  v125:u64 = int.add.wrap(v121,v124)
  v126:u64 = int.sub.wrap(v118,v124)
  v127:u64 = bit.and(v125,v126)
  v128:u64 = int.add.wrap(v122,v124)
  jump b1(v115,v116,v117,v118,v119,v120,v127,v128)
end
fn qmodulef0_f17(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:bool = const() {"value":true}
  jump b1(v0,v1,v2,v3)
block b1(v4:readbuf,v5:u64,v6:u64,v7:bool)
  branch v7 b2(v4,v5,v6,v7) b3(v4)
block b2(v8:readbuf,v9:u64,v10:u64,v11:bool)
  v16:u64 = call(v8,v9) {"function":"qmodulef0_f19"}
  v17:u64 = call(v8,v10) {"function":"qmodulef0_f19"}
  v18:u64 = const() {"value":4294967295}
  v19:u64 = bit.and(v16,v18)
  v20:u64 = bit.and(v17,v18)
  v21:bool = compare.ne(v19,v20)
  branch v21 b4(v8) b5(v8,v11,v16,v17,v19)
block b3(v12:readbuf)
  v74:u64 = const() {"value":0}
  ret(v74)
block b4(v22:readbuf)
  v36:u64 = const() {"value":0}
  ret(v36)
block b5(v29:readbuf,v32:bool,v33:u64,v34:u64,v35:u64)
  v37:u64 = const() {"value":1114112}
  v38:bool = compare.eq(v35,v37)
  branch v38 b6(v29) b7(v29,v32,v33,v34,v35)
block b6(v39:readbuf)
  v53:u64 = const() {"value":1}
  ret(v53)
block b7(v46:readbuf,v49:bool,v50:u64,v51:u64,v52:u64)
  v54:u64 = const() {"value":1114113}
  v55:bool = compare.eq(v52,v54)
  branch v55 b8(v46) b9(v46,v49,v50,v51)
block b8(v56:readbuf)
  v70:u64 = const() {"value":0}
  ret(v70)
block b9(v63:readbuf,v66:bool,v67:u64,v68:u64)
  v71:u64 = const() {"value":32}
  v72:u64 = int.shr.checked(v67,v71)
  v73:u64 = int.shr.checked(v68,v71)
  jump b1(v63,v72,v73,v66)
end
fn qmodulef0_f18(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = const() {"value":4}
  v3:u64 = int.add.wrap(v1,v2)
  v4:usize = buffer.len(v0)
  v5:u64 = int.cast(v4) {"mode":"wrap"}
  v6:bool = compare.gt(v3,v5)
  branch v6 b1(v0) b2(v0,v1)
block b1(v7:readbuf)
  v11:u64 = const() {"value":4294967295}
  ret(v11)
block b2(v9:readbuf,v10:u64)
  v12:u64 = const() {"value":0}
  jump b3(v9,v10,v12,v12)
block b3(v13:readbuf,v14:u64,v15:u64,v16:u64)
  v17:u64 = const() {"value":4}
  v18:bool = compare.lt(v15,v17)
  branch v18 b4(v13,v14,v15,v16) b5(v13,v16)
block b4(v19:readbuf,v20:u64,v21:u64,v22:u64)
  v27:u64 = int.add.wrap(v20,v21)
  v28:usize = int.cast(v27) {"mode":"wrap"}
  v29:u8 = buffer.load(v19,v28)
  v30:u64 = int.cast(v29) {"mode":"wrap"}
  v31:u64 = const() {"value":16}
  v32:u64 = const() {"value":48}
  v33:bool = compare.ge(v30,v32)
  v34:u64 = const() {"value":57}
  v35:bool = compare.le(v30,v34)
  v36:bool = bool.and(v33,v35)
  v37:u64 = int.sub.wrap(v30,v32)
  v38:u64 = select(v36,v37,v31)
  v39:u64 = const() {"value":65}
  v40:bool = compare.ge(v30,v39)
  v41:u64 = const() {"value":70}
  v42:bool = compare.le(v30,v41)
  v43:bool = bool.and(v40,v42)
  v44:u64 = const() {"value":55}
  v45:u64 = int.sub.wrap(v30,v44)
  v46:u64 = select(v43,v45,v38)
  v47:u64 = const() {"value":97}
  v48:bool = compare.ge(v30,v47)
  v49:u64 = const() {"value":102}
  v50:bool = compare.le(v30,v49)
  v51:bool = bool.and(v48,v50)
  v52:u64 = const() {"value":87}
  v53:u64 = int.sub.wrap(v30,v52)
  v54:u64 = select(v51,v53,v46)
  v55:bool = compare.eq(v54,v31)
  branch v55 b6(v19) b7(v19,v20,v21,v22,v54)
block b5(v23:readbuf,v26:u64)
  ret(v26)
block b6(v56:readbuf)
  v68:u64 = const() {"value":4294967295}
  ret(v68)
block b7(v62:readbuf,v63:u64,v64:u64,v65:u64,v67:u64)
  v69:u64 = const() {"value":16}
  v70:u64 = int.mul.wrap(v65,v69)
  v71:u64 = int.add.wrap(v70,v67)
  v72:u64 = const() {"value":1}
  v73:u64 = int.add.wrap(v64,v72)
  jump b3(v62,v63,v73,v71)
end
fn qmodulef0_f19(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:usize = buffer.len(v0)
  v3:u64 = int.cast(v2) {"mode":"wrap"}
  v4:bool = compare.ge(v1,v3)
  branch v4 b1(v0) b2(v0,v1,v3)
block b1(v5:readbuf)
  v11:u64 = const() {"value":8}
  v12:u64 = const() {"value":32}
  v13:u64 = int.shl.checked(v11,v12)
  v14:u64 = const() {"value":1114113}
  v15:u64 = bit.or(v13,v14)
  ret(v15)
block b2(v8:readbuf,v9:u64,v10:u64)
  v16:usize = int.cast(v9) {"mode":"wrap"}
  v17:u8 = buffer.load(v8,v16)
  v18:u64 = int.cast(v17) {"mode":"wrap"}
  v19:u64 = const() {"value":1}
  v20:u64 = int.add.wrap(v9,v19)
  v21:u64 = const() {"value":34}
  v22:bool = compare.eq(v18,v21)
  branch v22 b3(v8,v20) b4(v8,v20,v10,v18)
block b3(v23:readbuf,v24:u64)
  v31:u64 = const() {"value":32}
  v32:u64 = int.shl.checked(v24,v31)
  v33:u64 = const() {"value":1114112}
  v34:u64 = bit.or(v32,v33)
  ret(v34)
block b4(v27:readbuf,v28:u64,v29:u64,v30:u64)
  v35:u64 = const() {"value":32}
  v36:bool = compare.lt(v30,v35)
  branch v36 b5(v27) b6(v27,v28,v29,v30)
block b5(v37:readbuf)
  v45:u64 = const() {"value":2}
  v46:u64 = const() {"value":32}
  v47:u64 = int.shl.checked(v45,v46)
  v48:u64 = const() {"value":1114113}
  v49:u64 = bit.or(v47,v48)
  ret(v49)
block b6(v41:readbuf,v42:u64,v43:u64,v44:u64)
  v50:u64 = const() {"value":92}
  v51:bool = compare.eq(v44,v50)
  branch v51 b7(v41,v42,v43) b8(v41,v42,v43,v44)
block b7(v52:readbuf,v53:u64,v54:u64)
  v60:bool = compare.ge(v53,v54)
  branch v60 b9(v52) b10(v52,v53,v54)
block b8(v56:readbuf,v57:u64,v58:u64,v59:u64)
  v461:u64 = const() {"value":128}
  v462:bool = compare.lt(v59,v461)
  branch v462 b45(v56,v57,v59) b46(v56,v57,v58,v59)
block b9(v61:readbuf)
  v69:u64 = const() {"value":3}
  v70:u64 = const() {"value":32}
  v71:u64 = int.shl.checked(v69,v70)
  v72:u64 = const() {"value":1114113}
  v73:u64 = bit.or(v71,v72)
  ret(v73)
block b10(v65:readbuf,v66:u64,v67:u64)
  v74:usize = int.cast(v66) {"mode":"wrap"}
  v75:u8 = buffer.load(v65,v74)
  v76:u64 = int.cast(v75) {"mode":"wrap"}
  v77:u64 = const() {"value":1}
  v78:u64 = int.add.wrap(v66,v77)
  v79:u64 = const() {"value":34}
  v80:bool = compare.eq(v76,v79)
  v81:u64 = const() {"value":92}
  v82:bool = compare.eq(v76,v81)
  v83:bool = bool.or(v80,v82)
  v84:u64 = const() {"value":47}
  v85:bool = compare.eq(v76,v84)
  v86:bool = bool.or(v83,v85)
  branch v86 b11(v65,v78,v76) b12(v65,v78,v67,v76)
block b11(v87:readbuf,v88:u64,v91:u64)
  v97:u64 = const() {"value":32}
  v98:u64 = int.shl.checked(v88,v97)
  v99:u64 = bit.or(v98,v91)
  ret(v99)
block b12(v92:readbuf,v93:u64,v94:u64,v96:u64)
  v100:u64 = const() {"value":98}
  v101:bool = compare.eq(v96,v100)
  branch v101 b13(v92,v93) b14(v92,v93,v94,v96)
block b13(v102:readbuf,v103:u64)
  v112:u64 = const() {"value":32}
  v113:u64 = int.shl.checked(v103,v112)
  v114:u64 = const() {"value":8}
  v115:u64 = bit.or(v113,v114)
  ret(v115)
block b14(v107:readbuf,v108:u64,v109:u64,v111:u64)
  v116:u64 = const() {"value":102}
  v117:bool = compare.eq(v111,v116)
  branch v117 b15(v107,v108) b16(v107,v108,v109,v111)
block b15(v118:readbuf,v119:u64)
  v128:u64 = const() {"value":32}
  v129:u64 = int.shl.checked(v119,v128)
  v130:u64 = const() {"value":12}
  v131:u64 = bit.or(v129,v130)
  ret(v131)
block b16(v123:readbuf,v124:u64,v125:u64,v127:u64)
  v132:u64 = const() {"value":110}
  v133:bool = compare.eq(v127,v132)
  branch v133 b17(v123,v124) b18(v123,v124,v125,v127)
block b17(v134:readbuf,v135:u64)
  v144:u64 = const() {"value":32}
  v145:u64 = int.shl.checked(v135,v144)
  v146:u64 = const() {"value":10}
  v147:u64 = bit.or(v145,v146)
  ret(v147)
block b18(v139:readbuf,v140:u64,v141:u64,v143:u64)
  v148:u64 = const() {"value":114}
  v149:bool = compare.eq(v143,v148)
  branch v149 b19(v139,v140) b20(v139,v140,v141,v143)
block b19(v150:readbuf,v151:u64)
  v160:u64 = const() {"value":32}
  v161:u64 = int.shl.checked(v151,v160)
  v162:u64 = const() {"value":13}
  v163:u64 = bit.or(v161,v162)
  ret(v163)
block b20(v155:readbuf,v156:u64,v157:u64,v159:u64)
  v164:u64 = const() {"value":116}
  v165:bool = compare.eq(v159,v164)
  branch v165 b21(v155,v156) b22(v155,v156,v157,v159)
block b21(v166:readbuf,v167:u64)
  v176:u64 = const() {"value":32}
  v177:u64 = int.shl.checked(v167,v176)
  v178:u64 = const() {"value":9}
  v179:u64 = bit.or(v177,v178)
  ret(v179)
block b22(v171:readbuf,v172:u64,v173:u64,v175:u64)
  v180:u64 = const() {"value":117}
  v181:bool = compare.ne(v175,v180)
  v182:u64 = const() {"value":4}
  v183:u64 = int.add.wrap(v172,v182)
  v184:bool = compare.gt(v183,v173)
  v185:bool = bool.or(v181,v184)
  branch v185 b23(v171) b24(v171,v172,v173)
block b23(v186:readbuf)
  v196:u64 = const() {"value":4}
  v197:u64 = const() {"value":32}
  v198:u64 = int.shl.checked(v196,v197)
  v199:u64 = const() {"value":1114113}
  v200:u64 = bit.or(v198,v199)
  ret(v200)
block b24(v191:readbuf,v192:u64,v193:u64)
  v201:u64 = const() {"value":0}
  jump b25(v191,v192,v193,v192,v201)
block b25(v202:readbuf,v203:u64,v204:u64,v207:u64,v208:u64)
  v209:bool = compare.lt(v207,v204)
  v210:u64 = const() {"value":4}
  v211:bool = compare.lt(v208,v210)
  v212:bool = bool.and(v209,v211)
  branch v212 b26(v202,v203,v204,v207,v208) b27(v202,v203,v204,v208)
block b26(v213:readbuf,v214:u64,v215:u64,v218:u64,v219:u64)
  v227:usize = int.cast(v218) {"mode":"wrap"}
  v228:u8 = buffer.load(v213,v227)
  v229:u64 = int.cast(v228) {"mode":"wrap"}
  v230:u64 = const() {"value":128}
  v231:bool = compare.lt(v229,v230)
  v232:u64 = const() {"value":192}
  v233:bool = compare.ge(v229,v232)
  v234:bool = bool.or(v231,v233)
  v235:u64 = const() {"value":1}
  v236:u64 = int.add.wrap(v219,v235)
  v237:u64 = select(v234,v236,v219)
  v238:u64 = int.add.wrap(v218,v235)
  jump b25(v213,v214,v215,v238,v237)
block b27(v220:readbuf,v221:u64,v222:u64,v226:u64)
  v239:u64 = const() {"value":4}
  v240:bool = compare.lt(v226,v239)
  branch v240 b28(v220) b29(v220,v221,v222)
block b28(v241:readbuf)
  v255:u64 = const() {"value":4}
  v256:u64 = const() {"value":32}
  v257:u64 = int.shl.checked(v255,v256)
  v258:u64 = const() {"value":1114113}
  v259:u64 = bit.or(v257,v258)
  ret(v259)
block b29(v248:readbuf,v249:u64,v250:u64)
  v260:u64 = call(v248,v249) {"function":"qmodulef0_f18"}
  v261:u64 = const() {"value":4294967295}
  v262:bool = compare.eq(v260,v261)
  branch v262 b30(v248) b31(v248,v249,v250,v260)
block b30(v263:readbuf)
  v279:u64 = const() {"value":5}
  v280:u64 = const() {"value":32}
  v281:u64 = int.shl.checked(v279,v280)
  v282:u64 = const() {"value":1114113}
  v283:u64 = bit.or(v281,v282)
  ret(v283)
block b31(v271:readbuf,v272:u64,v273:u64,v278:u64)
  v284:u64 = const() {"value":4}
  v285:u64 = int.add.wrap(v272,v284)
  v286:u64 = const() {"value":55296}
  v287:bool = compare.ge(v278,v286)
  v288:u64 = const() {"value":56319}
  v289:bool = compare.le(v278,v288)
  v290:bool = bool.and(v287,v289)
  branch v290 b32(v271,v285,v273,v278) b33(v271,v285,v278)
block b32(v291:readbuf,v292:u64,v293:u64,v298:u64)
  v307:u64 = const() {"value":6}
  v308:u64 = int.add.wrap(v292,v307)
  v309:bool = compare.gt(v308,v293)
  branch v309 b34(v291) b35(v291,v292,v298)
block b33(v299:readbuf,v300:u64,v306:u64)
  v424:u64 = const() {"value":56320}
  v425:bool = compare.ge(v306,v424)
  v426:u64 = const() {"value":57343}
  v427:bool = compare.le(v306,v426)
  v428:bool = bool.and(v425,v427)
  branch v428 b42(v299) b44(v299,v300,v306)
block b34(v310:readbuf)
  v326:u64 = const() {"value":6}
  v327:u64 = const() {"value":32}
  v328:u64 = int.shl.checked(v326,v327)
  v329:u64 = const() {"value":1114113}
  v330:u64 = bit.or(v328,v329)
  ret(v330)
block b35(v318:readbuf,v319:u64,v325:u64)
  v331:usize = int.cast(v319) {"mode":"wrap"}
  v332:u8 = buffer.load(v318,v331)
  v333:u64 = int.cast(v332) {"mode":"wrap"}
  v334:u64 = const() {"value":92}
  v335:bool = compare.ne(v333,v334)
  branch v335 b37(v318,v319,v325,v335) b36(v318,v319,v325)
block b36(v336:readbuf,v337:u64,v343:u64)
  v354:u64 = const() {"value":1}
  v355:u64 = int.add.wrap(v337,v354)
  v356:usize = int.cast(v355) {"mode":"wrap"}
  v357:u8 = buffer.load(v336,v356)
  v358:u64 = int.cast(v357) {"mode":"wrap"}
  v359:u64 = const() {"value":117}
  v360:bool = compare.ne(v358,v359)
  jump b37(v336,v337,v343,v360)
block b37(v345:readbuf,v346:u64,v352:u64,v353:bool)
  branch v353 b38(v345) b39(v345,v346,v352)
block b38(v361:readbuf)
  v377:u64 = const() {"value":6}
  v378:u64 = const() {"value":32}
  v379:u64 = int.shl.checked(v377,v378)
  v380:u64 = const() {"value":1114113}
  v381:u64 = bit.or(v379,v380)
  ret(v381)
block b39(v369:readbuf,v370:u64,v376:u64)
  v382:u64 = const() {"value":2}
  v383:u64 = int.add.wrap(v370,v382)
  v384:u64 = call(v369,v383) {"function":"qmodulef0_f18"}
  v385:u64 = const() {"value":56320}
  v386:bool = compare.lt(v384,v385)
  v387:u64 = const() {"value":57343}
  v388:bool = compare.gt(v384,v387)
  v389:bool = bool.or(v386,v388)
  branch v389 b40(v369) b41(v369,v370,v376,v384)
block b40(v390:readbuf)
  v408:u64 = const() {"value":6}
  v409:u64 = const() {"value":32}
  v410:u64 = int.shl.checked(v408,v409)
  v411:u64 = const() {"value":1114113}
  v412:u64 = bit.or(v410,v411)
  ret(v412)
block b41(v399:readbuf,v400:u64,v406:u64,v407:u64)
  v413:u64 = const() {"value":65536}
  v414:u64 = const() {"value":55296}
  v415:u64 = int.sub.wrap(v406,v414)
  v416:u64 = const() {"value":1024}
  v417:u64 = int.mul.wrap(v415,v416)
  v418:u64 = int.add.wrap(v413,v417)
  v419:u64 = int.add.wrap(v418,v407)
  v420:u64 = const() {"value":56320}
  v421:u64 = int.sub.wrap(v419,v420)
  v422:u64 = const() {"value":6}
  v423:u64 = int.add.wrap(v400,v422)
  jump b44(v399,v423,v421)
block b42(v429:readbuf)
  v445:u64 = const() {"value":7}
  v446:u64 = const() {"value":32}
  v447:u64 = int.shl.checked(v445,v446)
  v448:u64 = const() {"value":1114113}
  v449:u64 = bit.or(v447,v448)
  ret(v449)
block b44(v450:readbuf,v451:u64,v457:u64)
  v458:u64 = const() {"value":32}
  v459:u64 = int.shl.checked(v451,v458)
  v460:u64 = bit.or(v459,v457)
  ret(v460)
block b45(v463:readbuf,v464:u64,v466:u64)
  v471:u64 = const() {"value":32}
  v472:u64 = int.shl.checked(v464,v471)
  v473:u64 = bit.or(v472,v466)
  ret(v473)
block b46(v467:readbuf,v468:u64,v469:u64,v470:u64)
  v474:u64 = const() {"value":0}
  v475:u64 = const() {"value":194}
  v476:bool = compare.ge(v470,v475)
  v477:u64 = const() {"value":223}
  v478:bool = compare.le(v470,v477)
  v479:bool = bool.and(v476,v478)
  branch v479 b47(v467,v468,v469,v470) b49(v467,v468,v469,v470,v474,v474,v474)
block b47(v480:readbuf,v481:u64,v482:u64,v483:u64)
  v494:u64 = const() {"value":1}
  v495:u64 = const() {"value":128}
  v496:u64 = const() {"value":31}
  v497:u64 = bit.and(v483,v496)
  jump b49(v480,v481,v482,v483,v494,v495,v497)
block b49(v498:readbuf,v499:u64,v500:u64,v501:u64,v502:u64,v503:u64,v504:u64)
  v505:u64 = const() {"value":224}
  v506:bool = compare.ge(v501,v505)
  v507:u64 = const() {"value":239}
  v508:bool = compare.le(v501,v507)
  v509:bool = bool.and(v506,v508)
  branch v509 b50(v498,v499,v500,v501) b52(v498,v499,v500,v501,v502,v503,v504)
block b50(v510:readbuf,v511:u64,v512:u64,v513:u64)
  v524:u64 = const() {"value":2}
  v525:u64 = const() {"value":2048}
  v526:u64 = const() {"value":15}
  v527:u64 = bit.and(v513,v526)
  jump b52(v510,v511,v512,v513,v524,v525,v527)
block b52(v528:readbuf,v529:u64,v530:u64,v531:u64,v532:u64,v533:u64,v534:u64)
  v535:u64 = const() {"value":240}
  v536:bool = compare.ge(v531,v535)
  v537:u64 = const() {"value":244}
  v538:bool = compare.le(v531,v537)
  v539:bool = bool.and(v536,v538)
  branch v539 b53(v528,v529,v530,v531) b55(v528,v529,v530,v532,v533,v534)
block b53(v540:readbuf,v541:u64,v542:u64,v543:u64)
  v554:u64 = const() {"value":3}
  v555:u64 = const() {"value":65536}
  v556:u64 = const() {"value":7}
  v557:u64 = bit.and(v543,v556)
  jump b55(v540,v541,v542,v554,v555,v557)
block b55(v558:readbuf,v559:u64,v560:u64,v562:u64,v563:u64,v564:u64)
  v565:u64 = const() {"value":0}
  v566:bool = compare.eq(v562,v565)
  v567:u64 = int.add.wrap(v559,v562)
  v568:bool = compare.gt(v567,v560)
  v569:bool = bool.or(v566,v568)
  branch v569 b56(v558) b57(v558,v559,v562,v563,v564)
block b56(v570:readbuf)
  v584:u64 = const() {"value":20}
  v585:u64 = const() {"value":32}
  v586:u64 = int.shl.checked(v584,v585)
  v587:u64 = const() {"value":1114113}
  v588:u64 = bit.or(v586,v587)
  ret(v588)
block b57(v577:readbuf,v578:u64,v581:u64,v582:u64,v583:u64)
  v589:u64 = const() {"value":0}
  jump b58(v577,v578,v581,v582,v583,v589)
block b58(v590:readbuf,v591:u64,v594:u64,v595:u64,v596:u64,v597:u64)
  v598:bool = compare.lt(v597,v594)
  branch v598 b59(v590,v591,v594,v595,v596,v597) b60(v590,v591,v595,v596)
block b59(v599:readbuf,v600:u64,v603:u64,v604:u64,v605:u64,v606:u64)
  v615:usize = int.cast(v600) {"mode":"wrap"}
  v616:u8 = buffer.load(v599,v615)
  v617:u64 = int.cast(v616) {"mode":"wrap"}
  v618:u64 = const() {"value":128}
  v619:bool = compare.lt(v617,v618)
  v620:u64 = const() {"value":191}
  v621:bool = compare.gt(v617,v620)
  v622:bool = bool.or(v619,v621)
  branch v622 b61(v599) b62(v599,v600,v617,v603,v604,v605,v606)
block b60(v607:readbuf,v608:u64,v612:u64,v613:u64)
  v652:bool = compare.lt(v613,v612)
  v653:u64 = const() {"value":1114111}
  v654:bool = compare.gt(v613,v653)
  v655:bool = bool.or(v652,v654)
  branch v655 b63(v607) b64(v607,v608,v613)
block b61(v623:readbuf)
  v639:u64 = const() {"value":20}
  v640:u64 = const() {"value":32}
  v641:u64 = int.shl.checked(v639,v640)
  v642:u64 = const() {"value":1114113}
  v643:u64 = bit.or(v641,v642)
  ret(v643)
block b62(v631:readbuf,v632:u64,v634:u64,v635:u64,v636:u64,v637:u64,v638:u64)
  v644:u64 = const() {"value":64}
  v645:u64 = int.mul.wrap(v637,v644)
  v646:u64 = const() {"value":63}
  v647:u64 = bit.and(v634,v646)
  v648:u64 = int.add.wrap(v645,v647)
  v649:u64 = const() {"value":1}
  v650:u64 = int.add.wrap(v632,v649)
  v651:u64 = int.add.wrap(v638,v649)
  jump b58(v631,v650,v635,v636,v648,v651)
block b63(v656:readbuf)
  v672:u64 = const() {"value":20}
  v673:u64 = const() {"value":32}
  v674:u64 = int.shl.checked(v672,v673)
  v675:u64 = const() {"value":1114113}
  v676:u64 = bit.or(v674,v675)
  ret(v676)
block b64(v664:readbuf,v665:u64,v670:u64)
  v677:u64 = const() {"value":55296}
  v678:bool = compare.ge(v670,v677)
  v679:u64 = const() {"value":57343}
  v680:bool = compare.le(v670,v679)
  v681:bool = bool.and(v678,v680)
  branch v681 b65(v664) b66(v664,v665,v670)
block b65(v682:readbuf)
  v698:u64 = const() {"value":20}
  v699:u64 = const() {"value":32}
  v700:u64 = int.shl.checked(v698,v699)
  v701:u64 = const() {"value":1114113}
  v702:u64 = bit.or(v700,v701)
  ret(v702)
block b66(v690:readbuf,v691:u64,v696:u64)
  v703:u64 = const() {"value":32}
  v704:u64 = int.shl.checked(v691,v703)
  v705:u64 = bit.or(v704,v696)
  ret(v705)
end
fn qmodulef0_f20(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:usize = int.cast(v1) {"mode":"wrap"}
  v3:u8 = buffer.load(v0,v2)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":1}
  v6:u64 = int.add.wrap(v1,v5)
  v7:usize = int.cast(v6) {"mode":"wrap"}
  v8:u8 = buffer.load(v0,v7)
  v9:u64 = int.cast(v8) {"mode":"wrap"}
  v10:u64 = const() {"value":8}
  v11:u64 = int.shl.checked(v9,v10)
  v12:u64 = bit.or(v4,v11)
  v13:u64 = const() {"value":2}
  v14:u64 = int.add.wrap(v1,v13)
  v15:usize = int.cast(v14) {"mode":"wrap"}
  v16:u8 = buffer.load(v0,v15)
  v17:u64 = int.cast(v16) {"mode":"wrap"}
  v18:u64 = const() {"value":16}
  v19:u64 = int.shl.checked(v17,v18)
  v20:u64 = bit.or(v12,v19)
  v21:u64 = const() {"value":3}
  v22:u64 = int.add.wrap(v1,v21)
  v23:usize = int.cast(v22) {"mode":"wrap"}
  v24:u8 = buffer.load(v0,v23)
  v25:u64 = int.cast(v24) {"mode":"wrap"}
  v26:u64 = const() {"value":24}
  v27:u64 = int.shl.checked(v25,v26)
  v28:u64 = bit.or(v20,v27)
  v29:u64 = const() {"value":4}
  v30:u64 = int.add.wrap(v1,v29)
  v31:usize = int.cast(v30) {"mode":"wrap"}
  v32:u8 = buffer.load(v0,v31)
  v33:u64 = int.cast(v32) {"mode":"wrap"}
  v34:u64 = const() {"value":32}
  v35:u64 = int.shl.checked(v33,v34)
  v36:u64 = bit.or(v28,v35)
  v37:u64 = const() {"value":5}
  v38:u64 = int.add.wrap(v1,v37)
  v39:usize = int.cast(v38) {"mode":"wrap"}
  v40:u8 = buffer.load(v0,v39)
  v41:u64 = int.cast(v40) {"mode":"wrap"}
  v42:u64 = const() {"value":40}
  v43:u64 = int.shl.checked(v41,v42)
  v44:u64 = bit.or(v36,v43)
  v45:u64 = const() {"value":6}
  v46:u64 = int.add.wrap(v1,v45)
  v47:usize = int.cast(v46) {"mode":"wrap"}
  v48:u8 = buffer.load(v0,v47)
  v49:u64 = int.cast(v48) {"mode":"wrap"}
  v50:u64 = const() {"value":48}
  v51:u64 = int.shl.checked(v49,v50)
  v52:u64 = bit.or(v44,v51)
  v53:u64 = const() {"value":7}
  v54:u64 = int.add.wrap(v1,v53)
  v55:usize = int.cast(v54) {"mode":"wrap"}
  v56:u8 = buffer.load(v0,v55)
  v57:u64 = int.cast(v56) {"mode":"wrap"}
  v58:u64 = const() {"value":56}
  v59:u64 = int.shl.checked(v57,v58)
  v60:u64 = bit.or(v52,v59)
  ret(v60)
end
fn qmodulef0_f21(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:usize = int.cast(v1) {"mode":"wrap"}
  v4:u8 = int.cast(v2) {"mode":"wrap"}
  _ = buffer.store(v0,v3,v4)
  v5:u64 = const() {"value":1}
  v6:u64 = int.add.wrap(v1,v5)
  v7:u64 = const() {"value":8}
  v8:u64 = int.shr.checked(v2,v7)
  v9:usize = int.cast(v6) {"mode":"wrap"}
  v10:u8 = int.cast(v8) {"mode":"wrap"}
  _ = buffer.store(v0,v9,v10)
  v11:u64 = const() {"value":2}
  v12:u64 = int.add.wrap(v1,v11)
  v13:u64 = const() {"value":16}
  v14:u64 = int.shr.checked(v2,v13)
  v15:usize = int.cast(v12) {"mode":"wrap"}
  v16:u8 = int.cast(v14) {"mode":"wrap"}
  _ = buffer.store(v0,v15,v16)
  v17:u64 = const() {"value":3}
  v18:u64 = int.add.wrap(v1,v17)
  v19:u64 = const() {"value":24}
  v20:u64 = int.shr.checked(v2,v19)
  v21:usize = int.cast(v18) {"mode":"wrap"}
  v22:u8 = int.cast(v20) {"mode":"wrap"}
  _ = buffer.store(v0,v21,v22)
  v23:u64 = const() {"value":4}
  v24:u64 = int.add.wrap(v1,v23)
  v25:u64 = const() {"value":32}
  v26:u64 = int.shr.checked(v2,v25)
  v27:usize = int.cast(v24) {"mode":"wrap"}
  v28:u8 = int.cast(v26) {"mode":"wrap"}
  _ = buffer.store(v0,v27,v28)
  v29:u64 = const() {"value":5}
  v30:u64 = int.add.wrap(v1,v29)
  v31:u64 = const() {"value":40}
  v32:u64 = int.shr.checked(v2,v31)
  v33:usize = int.cast(v30) {"mode":"wrap"}
  v34:u8 = int.cast(v32) {"mode":"wrap"}
  _ = buffer.store(v0,v33,v34)
  v35:u64 = const() {"value":6}
  v36:u64 = int.add.wrap(v1,v35)
  v37:u64 = const() {"value":48}
  v38:u64 = int.shr.checked(v2,v37)
  v39:usize = int.cast(v36) {"mode":"wrap"}
  v40:u8 = int.cast(v38) {"mode":"wrap"}
  _ = buffer.store(v0,v39,v40)
  v41:u64 = const() {"value":7}
  v42:u64 = int.add.wrap(v1,v41)
  v43:u64 = const() {"value":56}
  v44:u64 = int.shr.checked(v2,v43)
  v45:usize = int.cast(v42) {"mode":"wrap"}
  v46:u8 = int.cast(v44) {"mode":"wrap"}
  _ = buffer.store(v0,v45,v46)
  ret(v2)
end
fn qc0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v2)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":201326592}
  v6:bool = compare.lt(v4,v5)
  branch v6 b1(v0,v1,v2) b2(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v13:u64 = const() {"value":4294967281}
  v14:u32 = int.cast(v13) {"mode":"wrap"}
  ret(v14)
block b2(v10:readbuf,v11:mutbuf,v12:mutbuf)
  v15:usize = buffer.len(v11)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":64}
  v18:bool = compare.lt(v16,v17)
  branch v18 b4(v10,v11,v12,v18) b3(v10,v11,v12)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf)
  v27:u64 = const() {"value":4096}
  v28:u64 = const() {"value":96}
  v29:u64 = int.add.wrap(v27,v28)
  v30:u64 = call(v21,v29) {"function":"qmodulec0_f41"}
  v31:u64 = const() {"value":0}
  v32:bool = compare.ne(v30,v31)
  jump b4(v19,v20,v21,v32)
block b4(v23:readbuf,v24:mutbuf,v25:mutbuf,v26:bool)
  branch v26 b5(v23,v24,v25) b6(v23,v24,v25)
block b5(v33:readbuf,v34:mutbuf,v35:mutbuf)
  v39:u64 = call(v35) {"function":"qmodulec0_f38"}
  v40:u32 = int.cast(v39) {"mode":"wrap"}
  ret(v40)
block b6(v36:readbuf,v37:mutbuf,v38:mutbuf)
  v41:usize = buffer.len(v36)
  v42:u64 = int.cast(v41) {"mode":"wrap"}
  v43:u64 = const() {"value":64}
  v44:bool = compare.ge(v42,v43)
  branch v44 b7(v36,v37,v38) b8(v36,v37,v38,v44)
block b7(v45:readbuf,v46:mutbuf,v47:mutbuf)
  v53:u64 = const() {"value":0}
  v54:u64 = call(v45,v53) {"function":"qmodulec0_f39"}
  v55:u64 = const() {"value":3544421229576407368}
  v56:bool = compare.eq(v54,v55)
  jump b8(v45,v46,v47,v56)
block b8(v49:readbuf,v50:mutbuf,v51:mutbuf,v52:bool)
  branch v52 b9(v49,v50,v51) b10(v49,v50,v51)
block b9(v57:readbuf,v58:mutbuf,v59:mutbuf)
  v63:u64 = const() {"value":4096}
  v64:u64 = call(v59,v63) {"function":"qmodulec0_f41"}
  v65:u64 = const() {"value":3544424528111290696}
  v66:bool = compare.ne(v64,v65)
  branch v66 b12(v57,v58,v59,v66) b11(v57,v58,v59)
block b10(v60:readbuf,v61:mutbuf,v62:mutbuf)
  v104:usize = buffer.len(v60)
  v105:u64 = int.cast(v104) {"mode":"wrap"}
  v106:u64 = const() {"value":134217728}
  v107:bool = compare.eq(v105,v106)
  branch v107 b17(v60,v61,v62) b18(v60,v61,v62)
block b11(v67:readbuf,v68:mutbuf,v69:mutbuf)
  v75:u64 = const() {"value":4096}
  v76:u64 = const() {"value":128}
  v77:u64 = int.add.wrap(v75,v76)
  v78:u64 = call(v69,v77) {"function":"qmodulec0_f41"}
  v79:u64 = const() {"value":0}
  v80:bool = compare.eq(v78,v79)
  jump b12(v67,v68,v69,v80)
block b12(v71:readbuf,v72:mutbuf,v73:mutbuf,v74:bool)
  branch v74 b14(v71,v72,v73,v74) b13(v71,v72,v73)
block b13(v81:readbuf,v82:mutbuf,v83:mutbuf)
  v89:u64 = const() {"value":4096}
  v90:u64 = const() {"value":48}
  v91:u64 = int.add.wrap(v89,v90)
  v92:u64 = call(v83,v91) {"function":"qmodulec0_f41"}
  v93:u64 = const() {"value":1}
  v94:bool = compare.ne(v92,v93)
  jump b14(v81,v82,v83,v94)
block b14(v85:readbuf,v86:mutbuf,v87:mutbuf,v88:bool)
  branch v88 b15(v85,v86,v87) b16(v85,v86,v87)
block b15(v95:readbuf,v96:mutbuf,v97:mutbuf)
  v101:u64 = call(v97) {"function":"qmodulec0_f38"}
  v102:u32 = int.cast(v101) {"mode":"wrap"}
  ret(v102)
block b16(v98:readbuf,v99:mutbuf,v100:mutbuf)
  v103:u32 = call(v98,v99,v100) {"function":"qmodulec0_f6"}
  ret(v103)
block b17(v108:readbuf,v109:mutbuf,v110:mutbuf)
  v114:u64 = const() {"value":4096}
  v115:u64 = call(v110,v114) {"function":"qmodulec0_f41"}
  v116:u64 = const() {"value":3544424528111290696}
  v117:bool = compare.ne(v115,v116)
  branch v117 b20(v108,v109,v110,v117) b19(v108,v109,v110)
block b18(v111:readbuf,v112:mutbuf,v113:mutbuf)
  v196:u64 = const() {"value":4096}
  v197:u64 = call(v113,v196) {"function":"qmodulec0_f41"}
  v198:u64 = const() {"value":0}
  v199:bool = compare.ne(v197,v198)
  branch v199 b32(v111,v112,v113,v199) b31(v111,v112,v113)
block b19(v118:readbuf,v119:mutbuf,v120:mutbuf)
  v126:u64 = const() {"value":100663296}
  v127:u64 = call(v118,v126) {"function":"qmodulec0_f39"}
  v128:u64 = const() {"value":3544424549871339848}
  v129:bool = compare.ne(v127,v128)
  jump b20(v118,v119,v120,v129)
block b20(v122:readbuf,v123:mutbuf,v124:mutbuf,v125:bool)
  branch v125 b22(v122,v123,v124,v125) b21(v122,v123,v124)
block b21(v130:readbuf,v131:mutbuf,v132:mutbuf)
  v138:u64 = const() {"value":100663296}
  v139:u64 = const() {"value":48}
  v140:u64 = int.add.wrap(v138,v139)
  v141:u64 = call(v130,v140) {"function":"qmodulec0_f39"}
  v142:u64 = const() {"value":1}
  v143:bool = compare.ne(v141,v142)
  jump b22(v130,v131,v132,v143)
block b22(v134:readbuf,v135:mutbuf,v136:mutbuf,v137:bool)
  branch v137 b23(v134,v135,v136) b24(v134,v135,v136)
block b23(v144:readbuf,v145:mutbuf,v146:mutbuf)
  v150:u64 = call(v146) {"function":"qmodulec0_f38"}
  v151:u32 = int.cast(v150) {"mode":"wrap"}
  ret(v151)
block b24(v147:readbuf,v148:mutbuf,v149:mutbuf)
  v152:u64 = const() {"value":4096}
  v153:u64 = const() {"value":128}
  v154:u64 = int.add.wrap(v152,v153)
  v155:u64 = call(v149,v154) {"function":"qmodulec0_f41"}
  v156:u64 = const() {"value":0}
  v157:bool = compare.ne(v155,v156)
  branch v157 b26(v147,v148,v149,v157) b25(v147,v148,v149)
block b25(v158:readbuf,v159:mutbuf,v160:mutbuf)
  v166:u64 = const() {"value":4096}
  v167:u64 = const() {"value":112}
  v168:u64 = int.add.wrap(v166,v167)
  v169:u64 = call(v160,v168) {"function":"qmodulec0_f41"}
  v170:u64 = const() {"value":0}
  v171:bool = compare.ne(v169,v170)
  jump b26(v158,v159,v160,v171)
block b26(v162:readbuf,v163:mutbuf,v164:mutbuf,v165:bool)
  branch v165 b28(v162,v163,v164,v165) b27(v162,v163,v164)
block b27(v172:readbuf,v173:mutbuf,v174:mutbuf)
  v180:u64 = const() {"value":4096}
  v181:u64 = const() {"value":120}
  v182:u64 = int.add.wrap(v180,v181)
  v183:u64 = call(v174,v182) {"function":"qmodulec0_f41"}
  v184:u64 = const() {"value":2000}
  v185:bool = compare.ge(v183,v184)
  jump b28(v172,v173,v174,v185)
block b28(v176:readbuf,v177:mutbuf,v178:mutbuf,v179:bool)
  branch v179 b29(v176,v177,v178) b30(v176,v177,v178)
block b29(v186:readbuf,v187:mutbuf,v188:mutbuf)
  v192:u64 = call(v188) {"function":"qmodulec0_f38"}
  v193:u32 = int.cast(v192) {"mode":"wrap"}
  ret(v193)
block b30(v189:readbuf,v190:mutbuf,v191:mutbuf)
  v194:u64 = call(v189,v191) {"function":"qmodulec0_f8"}
  v195:u32 = call(v190,v191,v194) {"function":"qmodulec0_f1"}
  ret(v195)
block b31(v200:readbuf,v201:mutbuf,v202:mutbuf)
  v208:usize = buffer.len(v200)
  v209:u64 = int.cast(v208) {"mode":"wrap"}
  v210:u64 = const() {"value":67108864}
  v211:bool = compare.gt(v209,v210)
  jump b32(v200,v201,v202,v211)
block b32(v204:readbuf,v205:mutbuf,v206:mutbuf,v207:bool)
  branch v207 b34(v204,v205,v206,v207) b33(v204,v205,v206)
block b33(v212:readbuf,v213:mutbuf,v214:mutbuf)
  v220:u64 = call(v212,v214) {"function":"qmodulec0_f37"}
  v221:u64 = const() {"value":0}
  v222:bool = compare.eq(v220,v221)
  jump b34(v212,v213,v214,v222)
block b34(v216:readbuf,v217:mutbuf,v218:mutbuf,v219:bool)
  branch v219 b35(v216,v217,v218) b36(v216,v217,v218)
block b35(v223:readbuf,v224:mutbuf,v225:mutbuf)
  v229:u64 = call(v225) {"function":"qmodulec0_f38"}
  v230:u32 = int.cast(v229) {"mode":"wrap"}
  ret(v230)
block b36(v226:readbuf,v227:mutbuf,v228:mutbuf)
  v231:u64 = const() {"value":0}
  jump b37(v226,v227,v228,v231)
block b37(v232:readbuf,v233:mutbuf,v234:mutbuf,v235:u64)
  v236:u64 = const() {"value":384}
  v237:bool = compare.lt(v235,v236)
  branch v237 b38(v232,v233,v234,v235) b39(v232,v233,v234)
block b38(v238:readbuf,v239:mutbuf,v240:mutbuf,v241:u64)
  v246:u64 = const() {"value":4096}
  v247:u64 = int.add.wrap(v246,v241)
  v248:u64 = const() {"value":0}
  v249:u64 = call(v240,v247,v248) {"function":"qmodulec0_f40"}
  v250:u64 = const() {"value":8}
  v251:u64 = int.add.wrap(v241,v250)
  jump b37(v238,v239,v240,v251)
block b39(v242:readbuf,v243:mutbuf,v244:mutbuf)
  v252:u64 = const() {"value":0}
  jump b40(v242,v243,v244,v252)
block b40(v253:readbuf,v254:mutbuf,v255:mutbuf,v256:u64)
  v257:usize = buffer.len(v253)
  v258:u64 = int.cast(v257) {"mode":"wrap"}
  v259:bool = compare.lt(v256,v258)
  branch v259 b41(v253,v254,v255,v256) b42(v253,v254,v255)
block b41(v260:readbuf,v261:mutbuf,v262:mutbuf,v263:u64)
  v268:u64 = const() {"value":65536}
  v269:u64 = int.add.wrap(v268,v263)
  v270:usize = int.cast(v263) {"mode":"wrap"}
  v271:u8 = buffer.load(v260,v270)
  v272:u64 = int.cast(v271) {"mode":"wrap"}
  v273:usize = int.cast(v269) {"mode":"wrap"}
  v274:u8 = int.cast(v272) {"mode":"wrap"}
  _ = buffer.store(v262,v273,v274)
  v275:u64 = const() {"value":1}
  v276:u64 = int.add.wrap(v263,v275)
  jump b40(v260,v261,v262,v276)
block b42(v264:readbuf,v265:mutbuf,v266:mutbuf)
  v277:u64 = const() {"value":4096}
  v278:u64 = const() {"value":3544424528111290696}
  v279:u64 = call(v266,v277,v278) {"function":"qmodulec0_f40"}
  v280:u64 = const() {"value":8}
  v281:u64 = int.add.wrap(v277,v280)
  v282:u64 = const() {"value":67174400}
  v283:u64 = call(v266,v281,v282) {"function":"qmodulec0_f40"}
  v284:u64 = const() {"value":16}
  v285:u64 = int.add.wrap(v277,v284)
  v286:usize = buffer.len(v264)
  v287:u64 = int.cast(v286) {"mode":"wrap"}
  v288:u64 = call(v266,v285,v287) {"function":"qmodulec0_f40"}
  v289:u64 = const() {"value":24}
  v290:u64 = int.add.wrap(v277,v289)
  v291:u64 = const() {"value":65536}
  v292:u64 = call(v266,v290,v291) {"function":"qmodulec0_f40"}
  v293:u64 = call(v266,v291) {"function":"qmodulec0_f19"}
  v294:u64 = const() {"value":5}
  v295:bool = compare.ne(v293,v294)
  branch v295 b44(v264,v265,v266,v295) b43(v264,v265,v266)
block b43(v296:readbuf,v297:mutbuf,v298:mutbuf)
  v306:u64 = const() {"value":65536}
  v307:u64 = call(v298,v306) {"function":"qmodulec0_f21"}
  v308:u64 = const() {"value":2}
  v309:bool = compare.ne(v307,v308)
  jump b44(v296,v297,v298,v309)
block b44(v301:readbuf,v302:mutbuf,v303:mutbuf,v305:bool)
  branch v305 b45(v301,v302,v303) b46(v301,v302,v303)
block b45(v310:readbuf,v311:mutbuf,v312:mutbuf)
  v318:u64 = call(v312) {"function":"qmodulec0_f38"}
  v319:u32 = int.cast(v318) {"mode":"wrap"}
  ret(v319)
block b46(v314:readbuf,v315:mutbuf,v316:mutbuf)
  v320:u64 = const() {"value":65536}
  v321:u64 = const() {"value":1}
  v322:u64 = call(v316,v320,v321) {"function":"qmodulec0_f23"}
  v323:u64 = call(v316,v322) {"function":"qmodulec0_f19"}
  v324:bool = compare.ne(v323,v321)
  branch v324 b47(v314,v315,v316) b48(v314,v315,v316,v322)
block b47(v325:readbuf,v326:mutbuf,v327:mutbuf)
  v335:u64 = call(v327) {"function":"qmodulec0_f38"}
  v336:u32 = int.cast(v335) {"mode":"wrap"}
  ret(v336)
block b48(v330:readbuf,v331:mutbuf,v332:mutbuf,v334:u64)
  v337:u64 = const() {"value":4096}
  v338:u64 = const() {"value":144}
  v339:u64 = int.add.wrap(v337,v338)
  v340:u64 = const() {"value":65536}
  v341:u64 = const() {"value":0}
  v342:u64 = call(v332,v340,v341) {"function":"qmodulec0_f23"}
  v343:u64 = call(v332,v339,v342) {"function":"qmodulec0_f40"}
  v344:u64 = const() {"value":152}
  v345:u64 = int.add.wrap(v337,v344)
  v346:u64 = const() {"value":16}
  v347:u64 = int.add.wrap(v334,v346)
  v348:usize = int.cast(v347) {"mode":"wrap"}
  v349:u8 = buffer.load(v332,v348)
  v350:u64 = int.cast(v349) {"mode":"wrap"}
  v351:u64 = call(v332,v345,v350) {"function":"qmodulec0_f40"}
  v352:u64 = call(v332) {"function":"qmodulec0_f5"}
  v353:u32 = call(v331,v332,v352) {"function":"qmodulec0_f1"}
  ret(v353)
end
fn qmodulec0_f1(v0:mutbuf,v1:mutbuf,v2:u64) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":4096}
  v4:u64 = const() {"value":96}
  v5:u64 = int.add.wrap(v3,v4)
  v6:u64 = call(v1,v5) {"function":"qmodulec0_f41"}
  v7:u64 = const() {"value":0}
  v8:bool = compare.ne(v6,v7)
  branch v8 b1(v0,v1) b2(v0,v1,v2)
block b1(v9:mutbuf,v10:mutbuf)
  v15:u64 = const() {"value":4294967281}
  v16:u32 = int.cast(v15) {"mode":"wrap"}
  ret(v16)
block b2(v12:mutbuf,v13:mutbuf,v14:u64)
  v17:u64 = const() {"value":0}
  v18:u64 = const() {"value":3544423428599662920}
  v19:u64 = call(v12,v17,v18) {"function":"qmodulec0_f40"}
  v20:u64 = const() {"value":8}
  v21:u64 = call(v12,v20,v14) {"function":"qmodulec0_f40"}
  v22:u64 = const() {"value":16}
  v23:u64 = const() {"value":4096}
  v24:u64 = const() {"value":112}
  v25:u64 = int.add.wrap(v23,v24)
  v26:u64 = call(v13,v25) {"function":"qmodulec0_f41"}
  v27:u64 = call(v12,v22,v26) {"function":"qmodulec0_f40"}
  v28:u64 = const() {"value":24}
  v29:u64 = const() {"value":120}
  v30:u64 = int.add.wrap(v23,v29)
  v31:u64 = call(v13,v30) {"function":"qmodulec0_f41"}
  v32:u64 = call(v12,v28,v31) {"function":"qmodulec0_f40"}
  v33:u64 = const() {"value":32}
  v34:u64 = const() {"value":136}
  v35:u64 = int.add.wrap(v23,v34)
  v36:u64 = call(v13,v35) {"function":"qmodulec0_f41"}
  v37:u64 = call(v12,v33,v36) {"function":"qmodulec0_f40"}
  v38:u64 = const() {"value":40}
  v39:u64 = const() {"value":160}
  v40:u64 = int.add.wrap(v23,v39)
  v41:u64 = call(v13,v40) {"function":"qmodulec0_f41"}
  v42:u64 = call(v12,v38,v41) {"function":"qmodulec0_f40"}
  v43:u64 = const() {"value":48}
  v44:u64 = const() {"value":88}
  v45:u64 = int.add.wrap(v23,v44)
  v46:u64 = call(v13,v45) {"function":"qmodulec0_f41"}
  v47:u64 = call(v12,v43,v46) {"function":"qmodulec0_f40"}
  v48:u64 = const() {"value":56}
  v49:u64 = const() {"value":128}
  v50:u64 = int.add.wrap(v23,v49)
  v51:u64 = call(v13,v50) {"function":"qmodulec0_f41"}
  v52:u64 = call(v12,v48,v51) {"function":"qmodulec0_f40"}
  v53:u64 = const() {"value":64}
  v54:u32 = int.cast(v53) {"mode":"wrap"}
  ret(v54)
end
fn qmodulec0_f2(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":4096}
  v3:u64 = const() {"value":112}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = call(v0,v4,v1) {"function":"qmodulec0_f40"}
  v6:u64 = const() {"value":120}
  v7:u64 = int.add.wrap(v2,v6)
  v8:u64 = const() {"value":2000}
  v9:u64 = call(v0,v7,v8) {"function":"qmodulec0_f40"}
  v10:u64 = const() {"value":128}
  v11:u64 = int.add.wrap(v2,v10)
  v12:u64 = const() {"value":0}
  v13:u64 = call(v0,v11,v12) {"function":"qmodulec0_f40"}
  v14:u64 = call(v0) {"function":"qmodulec0_f48"}
  v15:u64 = const() {"value":136}
  v16:u64 = int.add.wrap(v2,v15)
  v17:u64 = call(v0,v16) {"function":"qmodulec0_f41"}
  v18:u64 = call(v0,v17) {"function":"qmodulec0_f45"}
  v19:u64 = call(v0,v14,v18) {"function":"qmodulec0_f50"}
  v20:u64 = const() {"value":160}
  v21:u64 = int.add.wrap(v2,v20)
  v22:u64 = call(v0,v21) {"function":"qmodulec0_f41"}
  v23:u64 = call(v0,v22) {"function":"qmodulec0_f45"}
  v24:u64 = call(v0,v14,v23) {"function":"qmodulec0_f50"}
  v25:u64 = const() {"value":152}
  v26:u64 = int.add.wrap(v2,v25)
  v27:u64 = call(v0,v26) {"function":"qmodulec0_f41"}
  v28:u64 = call(v0,v27) {"function":"qmodulec0_f46"}
  v29:u64 = call(v0,v14,v28) {"function":"qmodulec0_f50"}
  v30:u64 = call(v0,v16) {"function":"qmodulec0_f41"}
  v31:bool = compare.eq(v30,v12)
  branch v31 b1(v0,v14) b2(v0,v14)
block b1(v32:mutbuf,v34:u64)
  v38:u64 = call(v32) {"function":"qmodulec0_f47"}
  v39:u64 = call(v32,v34,v38) {"function":"qmodulec0_f50"}
  jump b3(v32,v34)
block b2(v35:mutbuf,v37:u64)
  v40:u64 = const() {"value":4096}
  v41:u64 = const() {"value":144}
  v42:u64 = int.add.wrap(v40,v41)
  v43:u64 = call(v35,v42) {"function":"qmodulec0_f41"}
  v44:u64 = call(v35,v43) {"function":"qmodulec0_f44"}
  v45:u64 = call(v35,v37,v44) {"function":"qmodulec0_f50"}
  jump b3(v35,v37)
block b3(v46:mutbuf,v48:u64)
  v49:u64 = const() {"value":4096}
  v50:u64 = const() {"value":136}
  v51:u64 = int.add.wrap(v49,v50)
  v52:u64 = call(v46,v51) {"function":"qmodulec0_f41"}
  v53:u64 = const() {"value":3}
  v54:bool = compare.lt(v52,v53)
  branch v54 b4(v46,v48) b5(v46,v48)
block b4(v55:mutbuf,v57:u64)
  v61:u64 = call(v55) {"function":"qmodulec0_f47"}
  v62:u64 = call(v55,v57,v61) {"function":"qmodulec0_f50"}
  v63:u64 = call(v55) {"function":"qmodulec0_f47"}
  v64:u64 = call(v55,v57,v63) {"function":"qmodulec0_f50"}
  jump b6(v55,v57)
block b5(v58:mutbuf,v60:u64)
  v65:u64 = const() {"value":4096}
  v66:u64 = const() {"value":208}
  v67:u64 = int.add.wrap(v65,v66)
  v68:u64 = call(v58,v67) {"function":"qmodulec0_f41"}
  v69:u64 = call(v58,v60,v68) {"function":"qmodulec0_f50"}
  v70:u64 = const() {"value":216}
  v71:u64 = int.add.wrap(v65,v70)
  v72:u64 = call(v58,v71) {"function":"qmodulec0_f41"}
  v73:u64 = call(v58,v60,v72) {"function":"qmodulec0_f50"}
  jump b6(v58,v60)
block b6(v74:mutbuf,v76:u64)
  v77:u64 = const() {"value":0}
  v78:u64 = call(v74,v76,v77) {"function":"qmodulec0_f51"}
  v79:u64 = const() {"value":2}
  ret(v79)
end
fn qmodulec0_f3(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = const() {"value":4096}
  v5:u64 = const() {"value":128}
  v6:u64 = int.add.wrap(v4,v5)
  v7:u64 = call(v0,v6,v1) {"function":"qmodulec0_f40"}
  v8:u64 = const() {"value":120}
  v9:u64 = int.add.wrap(v4,v8)
  v10:u64 = call(v0,v9,v3) {"function":"qmodulec0_f40"}
  v11:u64 = const() {"value":88}
  v12:u64 = int.add.wrap(v4,v11)
  v13:u64 = call(v0,v12) {"function":"qmodulec0_f41"}
  v14:u64 = const() {"value":1}
  v15:u64 = int.add.wrap(v13,v14)
  v16:u64 = call(v0,v12,v15) {"function":"qmodulec0_f40"}
  v17:u64 = call(v0,v2,v1) {"function":"qmodulec0_f51"}
  v18:u64 = const() {"value":2}
  ret(v18)
end
fn qmodulec0_f4(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = call(v0) {"function":"qmodulec0_f48"}
  v5:u64 = call(v0,v1) {"function":"qmodulec0_f45"}
  v6:u64 = call(v0,v4,v5) {"function":"qmodulec0_f50"}
  v7:u64 = call(v0,v2) {"function":"qmodulec0_f44"}
  v8:u64 = call(v0,v4,v7) {"function":"qmodulec0_f50"}
  v9:u64 = call(v0,v1,v4,v3) {"function":"qmodulec0_f3"}
  ret(v9)
end
fn qmodulec0_f5(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":4096}
  v2:u64 = const() {"value":144}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = call(v0,v3) {"function":"qmodulec0_f41"}
  v5:u64 = const() {"value":1}
  v6:u64 = const() {"value":2}
  v7:u64 = bit.or(v5,v6)
  v8:u64 = const() {"value":4}
  v9:u64 = bit.or(v7,v8)
  v10:u64 = const() {"value":8}
  v11:u64 = bit.or(v9,v10)
  v12:u64 = call(v0,v4,v11) {"function":"qmodulec0_f25"}
  v13:u64 = const() {"value":0}
  v14:bool = compare.eq(v12,v13)
  branch v14 b1(v0) b2(v0,v4)
block b1(v15:mutbuf)
  v19:u64 = const() {"value":1}
  v20:u64 = call(v15,v19) {"function":"qmodulec0_f2"}
  ret(v20)
block b2(v17:mutbuf,v18:u64)
  v21:u64 = const() {"value":1}
  v22:u64 = call(v17,v18,v21) {"function":"qmodulec0_f24"}
  v23:u64 = call(v17,v22) {"function":"qmodulec0_f35"}
  v24:u64 = const() {"value":0}
  v25:bool = compare.eq(v23,v24)
  branch v25 b3(v17) b4(v17,v18,v23)
block b3(v26:mutbuf)
  v32:u64 = const() {"value":2}
  v33:u64 = call(v26,v32) {"function":"qmodulec0_f2"}
  ret(v33)
block b4(v29:mutbuf,v30:u64,v31:u64)
  v34:u64 = const() {"value":4096}
  v35:u64 = const() {"value":152}
  v36:u64 = int.add.wrap(v34,v35)
  v37:u64 = call(v29,v36) {"function":"qmodulec0_f41"}
  v38:u64 = const() {"value":0}
  v39:bool = compare.ne(v37,v38)
  branch v39 b5(v29,v30,v31) b6(v29,v30,v31,v39)
block b5(v40:mutbuf,v41:u64,v42:u64)
  v48:u64 = const() {"value":1}
  v49:bool = compare.ne(v42,v48)
  jump b6(v40,v41,v42,v49)
block b6(v44:mutbuf,v45:u64,v46:u64,v47:bool)
  branch v47 b7(v44) b8(v44,v45,v46)
block b7(v50:mutbuf)
  v56:u64 = const() {"value":3}
  v57:u64 = call(v50,v56) {"function":"qmodulec0_f2"}
  ret(v57)
block b8(v53:mutbuf,v54:u64,v55:u64)
  v58:u64 = const() {"value":2}
  v59:u64 = call(v53,v54,v58) {"function":"qmodulec0_f24"}
  v60:u64 = call(v53,v59) {"function":"qmodulec0_f29"}
  v61:u64 = const() {"value":0}
  v62:bool = compare.ne(v60,v61)
  branch v62 b9(v53,v60) b10(v53,v54,v55)
block b9(v63:mutbuf,v66:u64)
  v71:u64 = const() {"value":3}
  v72:u64 = int.add.wrap(v71,v66)
  v73:u64 = call(v63,v72) {"function":"qmodulec0_f2"}
  ret(v73)
block b10(v67:mutbuf,v68:u64,v69:u64)
  v74:u64 = const() {"value":4096}
  v75:u64 = const() {"value":160}
  v76:u64 = int.add.wrap(v74,v75)
  v77:u64 = call(v67,v76,v69) {"function":"qmodulec0_f40"}
  v78:u64 = const() {"value":136}
  v79:u64 = int.add.wrap(v74,v78)
  v80:u64 = const() {"value":1}
  v81:u64 = call(v67,v79,v80) {"function":"qmodulec0_f40"}
  v82:u64 = call(v67) {"function":"qmodulec0_f48"}
  v83:u64 = call(v67,v80) {"function":"qmodulec0_f45"}
  v84:u64 = call(v67,v82,v83) {"function":"qmodulec0_f50"}
  v85:u64 = const() {"value":4}
  v86:u64 = call(v67,v68,v85) {"function":"qmodulec0_f24"}
  v87:u64 = call(v67,v86) {"function":"qmodulec0_f44"}
  v88:u64 = call(v67,v82,v87) {"function":"qmodulec0_f50"}
  v89:bool = compare.ne(v69,v80)
  v90:u64 = const() {"value":0}
  v91:u64 = select(v89,v80,v90)
  v92:u64 = call(v67,v91) {"function":"qmodulec0_f46"}
  v93:u64 = call(v67,v82,v92) {"function":"qmodulec0_f50"}
  v94:u64 = const() {"value":3}
  v95:bool = compare.ge(v69,v94)
  v96:u64 = select(v95,v80,v90)
  v97:u64 = call(v67,v96) {"function":"qmodulec0_f46"}
  v98:u64 = call(v67,v82,v97) {"function":"qmodulec0_f50"}
  v99:u64 = const() {"value":10}
  v100:u64 = call(v67,v80,v82,v99) {"function":"qmodulec0_f3"}
  ret(v100)
end
fn qmodulec0_f6(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:u64 = const() {"value":4096}
  v4:u64 = const() {"value":128}
  v5:u64 = int.add.wrap(v3,v4)
  v6:u64 = call(v2,v5) {"function":"qmodulec0_f41"}
  v7:u64 = const() {"value":32}
  v8:u64 = call(v0,v7) {"function":"qmodulec0_f39"}
  v9:u64 = const() {"value":40}
  v10:u64 = call(v0,v9) {"function":"qmodulec0_f39"}
  v11:u64 = const() {"value":8}
  v12:u64 = call(v0,v11) {"function":"qmodulec0_f39"}
  v13:u64 = const() {"value":88}
  v14:u64 = int.add.wrap(v3,v13)
  v15:u64 = call(v2,v14) {"function":"qmodulec0_f41"}
  v16:bool = compare.ne(v12,v15)
  branch v16 b2(v0,v1,v2,v6,v8,v10,v16) b1(v0,v1,v2,v6,v8,v10)
block b1(v17:readbuf,v18:mutbuf,v19:mutbuf,v20:u64,v21:u64,v22:u64)
  v31:u64 = const() {"value":16}
  v32:u64 = call(v17,v31) {"function":"qmodulec0_f39"}
  v33:bool = compare.ne(v32,v20)
  jump b2(v17,v18,v19,v20,v21,v22,v33)
block b2(v24:readbuf,v25:mutbuf,v26:mutbuf,v27:u64,v28:u64,v29:u64,v30:bool)
  branch v30 b4(v24,v25,v26,v27,v28,v29,v30) b3(v24,v25,v26,v27,v28,v29)
block b3(v34:readbuf,v35:mutbuf,v36:mutbuf,v37:u64,v38:u64,v39:u64)
  v48:u64 = const() {"value":24}
  v49:u64 = call(v34,v48) {"function":"qmodulec0_f39"}
  v50:u64 = const() {"value":1}
  v51:bool = compare.gt(v49,v50)
  jump b4(v34,v35,v36,v37,v38,v39,v51)
block b4(v41:readbuf,v42:mutbuf,v43:mutbuf,v44:u64,v45:u64,v46:u64,v47:bool)
  branch v47 b5(v41,v42,v43) b6(v41,v42,v43,v44,v45,v46)
block b5(v52:readbuf,v53:mutbuf,v54:mutbuf)
  v64:u64 = call(v54) {"function":"qmodulec0_f38"}
  v65:u32 = int.cast(v64) {"mode":"wrap"}
  ret(v65)
block b6(v58:readbuf,v59:mutbuf,v60:mutbuf,v61:u64,v62:u64,v63:u64)
  v66:u64 = const() {"value":48}
  v67:u64 = call(v58,v66) {"function":"qmodulec0_f39"}
  v68:u64 = const() {"value":0}
  v69:bool = compare.ne(v67,v68)
  branch v69 b8(v58,v59,v60,v61,v62,v63,v69) b7(v58,v59,v60,v61,v62,v63)
block b7(v70:readbuf,v71:mutbuf,v72:mutbuf,v73:u64,v74:u64,v75:u64)
  v84:u64 = const() {"value":56}
  v85:u64 = call(v70,v84) {"function":"qmodulec0_f39"}
  v86:u64 = const() {"value":0}
  v87:bool = compare.ne(v85,v86)
  jump b8(v70,v71,v72,v73,v74,v75,v87)
block b8(v77:readbuf,v78:mutbuf,v79:mutbuf,v80:u64,v81:u64,v82:u64,v83:bool)
  branch v83 b10(v77,v78,v79,v80,v81,v82,v83) b9(v77,v78,v79,v80,v81,v82)
block b9(v88:readbuf,v89:mutbuf,v90:mutbuf,v91:u64,v92:u64,v93:u64)
  v102:usize = buffer.len(v88)
  v103:u64 = int.cast(v102) {"mode":"wrap"}
  v104:u64 = const() {"value":64}
  v105:u64 = int.sub.wrap(v103,v104)
  v106:bool = compare.ne(v93,v105)
  jump b10(v88,v89,v90,v91,v92,v93,v106)
block b10(v95:readbuf,v96:mutbuf,v97:mutbuf,v98:u64,v99:u64,v100:u64,v101:bool)
  branch v101 b12(v95,v96,v97,v98,v99,v100,v101) b11(v95,v96,v97,v98,v99,v100)
block b11(v107:readbuf,v108:mutbuf,v109:mutbuf,v110:u64,v111:u64,v112:u64)
  v121:u64 = const() {"value":262144}
  v122:bool = compare.gt(v111,v121)
  jump b12(v107,v108,v109,v110,v111,v112,v122)
block b12(v114:readbuf,v115:mutbuf,v116:mutbuf,v117:u64,v118:u64,v119:u64,v120:bool)
  branch v120 b13(v114,v115,v116) b14(v114,v115,v116,v117,v118,v119)
block b13(v123:readbuf,v124:mutbuf,v125:mutbuf)
  v135:u64 = call(v125) {"function":"qmodulec0_f38"}
  v136:u32 = int.cast(v135) {"mode":"wrap"}
  ret(v136)
block b14(v129:readbuf,v130:mutbuf,v131:mutbuf,v132:u64,v133:u64,v134:u64)
  v137:u64 = const() {"value":24}
  v138:u64 = call(v129,v137) {"function":"qmodulec0_f39"}
  v139:u64 = const() {"value":1}
  v140:bool = compare.eq(v138,v139)
  branch v140 b15(v129,v130,v131,v133,v134) b16(v129,v130,v131,v132,v133,v134)
block b15(v141:readbuf,v142:mutbuf,v143:mutbuf,v145:u64,v146:u64)
  v153:u64 = const() {"value":0}
  v154:bool = compare.ne(v145,v153)
  v155:bool = compare.ne(v146,v153)
  v156:bool = bool.or(v154,v155)
  branch v156 b17(v141,v142,v143) b18(v141,v142,v143)
block b16(v147:readbuf,v148:mutbuf,v149:mutbuf,v150:u64,v151:u64,v152:u64)
  v174:u64 = const() {"value":4}
  v175:bool = compare.eq(v150,v174)
  branch v175 b19(v147,v148,v149,v151) b20(v147,v148,v149,v150,v151,v152)
block b17(v157:readbuf,v158:mutbuf,v159:mutbuf)
  v169:u64 = call(v159) {"function":"qmodulec0_f38"}
  v170:u32 = int.cast(v169) {"mode":"wrap"}
  ret(v170)
block b18(v163:readbuf,v164:mutbuf,v165:mutbuf)
  v171:u64 = const() {"value":999}
  v172:u64 = call(v165,v171) {"function":"qmodulec0_f2"}
  v173:u32 = call(v164,v165,v172) {"function":"qmodulec0_f1"}
  ret(v173)
block b19(v176:readbuf,v177:mutbuf,v178:mutbuf,v180:u64)
  v188:u64 = call(v176,v178,v180) {"function":"qmodulec0_f7"}
  v189:u64 = const() {"value":0}
  v190:bool = compare.eq(v188,v189)
  branch v190 b21(v176,v177,v178) b43(v176,v177,v178)
block b20(v182:readbuf,v183:mutbuf,v184:mutbuf,v185:u64,v186:u64,v187:u64)
  v205:u64 = const() {"value":8}
  v206:u64 = int.mul.wrap(v186,v205)
  v207:bool = compare.ne(v187,v206)
  branch v207 b23(v182,v183,v184) b24(v182,v183,v184,v185,v186)
block b21(v191:readbuf,v192:mutbuf,v193:mutbuf)
  v203:u64 = call(v193) {"function":"qmodulec0_f38"}
  v204:u32 = int.cast(v203) {"mode":"wrap"}
  ret(v204)
block b23(v208:readbuf,v209:mutbuf,v210:mutbuf)
  v220:u64 = call(v210) {"function":"qmodulec0_f38"}
  v221:u32 = int.cast(v220) {"mode":"wrap"}
  ret(v221)
block b24(v214:readbuf,v215:mutbuf,v216:mutbuf,v217:u64,v218:u64)
  v222:u64 = const() {"value":1}
  v223:bool = compare.eq(v217,v222)
  v224:u64 = const() {"value":0}
  v225:u64 = select(v223,v224,v222)
  v226:u64 = const() {"value":2}
  v227:bool = compare.eq(v217,v226)
  branch v227 b25(v214,v215,v216,v217,v218) b29(v214,v215,v216,v217,v218,v225)
block b25(v228:readbuf,v229:mutbuf,v230:mutbuf,v231:u64,v232:u64)
  v242:u64 = const() {"value":4096}
  v243:u64 = const() {"value":200}
  v244:u64 = int.add.wrap(v242,v243)
  v245:u64 = call(v230,v244) {"function":"qmodulec0_f41"}
  v246:u64 = const() {"value":32}
  v247:u64 = call(v230,v245,v246) {"function":"qmodulec0_f24"}
  v248:u64 = call(v230,v247) {"function":"qmodulec0_f19"}
  v249:u64 = const() {"value":5}
  v250:bool = compare.ne(v248,v249)
  branch v250 b27(v228,v229,v230) b28(v228,v229,v230,v231,v232,v247)
block b27(v251:readbuf,v252:mutbuf,v253:mutbuf)
  v267:u64 = call(v253) {"function":"qmodulec0_f38"}
  v268:u32 = int.cast(v267) {"mode":"wrap"}
  ret(v268)
block b28(v259:readbuf,v260:mutbuf,v261:mutbuf,v262:u64,v263:u64,v266:u64)
  v269:u64 = call(v261,v266) {"function":"qmodulec0_f21"}
  jump b29(v259,v260,v261,v262,v263,v269)
block b29(v270:readbuf,v271:mutbuf,v272:mutbuf,v273:u64,v274:u64,v276:u64)
  v277:bool = compare.ne(v274,v276)
  branch v277 b30(v270,v271,v272) b31(v270,v271,v272,v273,v274)
block b30(v278:readbuf,v279:mutbuf,v280:mutbuf)
  v292:u64 = call(v280) {"function":"qmodulec0_f38"}
  v293:u32 = int.cast(v292) {"mode":"wrap"}
  ret(v293)
block b31(v285:readbuf,v286:mutbuf,v287:mutbuf,v288:u64,v289:u64)
  v294:u64 = const() {"value":8}
  v295:u64 = int.mul.wrap(v289,v294)
  v296:u64 = call(v287,v295) {"function":"qmodulec0_f42"}
  v297:u64 = const() {"value":0}
  jump b32(v285,v286,v287,v288,v289,v296,v297)
block b32(v298:readbuf,v299:mutbuf,v300:mutbuf,v301:u64,v302:u64,v305:u64,v306:u64)
  v307:bool = compare.lt(v306,v302)
  branch v307 b33(v298,v299,v300,v301,v302,v305,v306) b34(v298,v299,v300,v301,v302,v305)
block b33(v308:readbuf,v309:mutbuf,v310:mutbuf,v311:u64,v312:u64,v315:u64,v316:u64)
  v326:u64 = const() {"value":64}
  v327:u64 = const() {"value":8}
  v328:u64 = int.mul.wrap(v316,v327)
  v329:u64 = int.add.wrap(v326,v328)
  v330:u64 = call(v308,v329) {"function":"qmodulec0_f39"}
  v331:u64 = const() {"value":0}
  v332:bool = compare.eq(v330,v331)
  v333:u64 = const() {"value":144}
  v334:bool = compare.gt(v330,v333)
  v335:bool = bool.or(v332,v334)
  branch v335 b35(v308,v309,v310) b36(v308,v309,v310,v311,v312,v315,v316,v330)
block b34(v317:readbuf,v318:mutbuf,v319:mutbuf,v320:u64,v321:u64,v324:u64)
  v364:u64 = const() {"value":1}
  v365:bool = compare.eq(v320,v364)
  branch v365 b37(v317,v318,v319) b38(v317,v318,v319,v320,v321,v324)
block b35(v336:readbuf,v337:mutbuf,v338:mutbuf)
  v356:u64 = call(v338) {"function":"qmodulec0_f38"}
  v357:u32 = int.cast(v356) {"mode":"wrap"}
  ret(v357)
block b36(v346:readbuf,v347:mutbuf,v348:mutbuf,v349:u64,v350:u64,v353:u64,v354:u64,v355:u64)
  v358:u64 = const() {"value":8}
  v359:u64 = int.mul.wrap(v354,v358)
  v360:u64 = int.add.wrap(v353,v359)
  v361:u64 = call(v348,v360,v355) {"function":"qmodulec0_f40"}
  v362:u64 = const() {"value":1}
  v363:u64 = int.add.wrap(v354,v362)
  jump b32(v346,v347,v348,v349,v350,v353,v363)
block b37(v366:readbuf,v367:mutbuf,v368:mutbuf)
  v384:u64 = const() {"value":4096}
  v385:u64 = const() {"value":136}
  v386:u64 = int.add.wrap(v384,v385)
  v387:u64 = const() {"value":2}
  v388:u64 = call(v368,v386,v387) {"function":"qmodulec0_f40"}
  jump b43(v366,v367,v368)
block b38(v375:readbuf,v376:mutbuf,v377:mutbuf,v378:u64,v379:u64,v382:u64)
  v389:u64 = const() {"value":2}
  v390:bool = compare.eq(v378,v389)
  branch v390 b39(v375,v376,v377,v379,v382) b40(v375,v376,v377,v382)
block b39(v391:readbuf,v392:mutbuf,v393:mutbuf,v395:u64,v398:u64)
  v409:u64 = const() {"value":4096}
  v410:u64 = const() {"value":240}
  v411:u64 = int.add.wrap(v409,v410)
  v412:u64 = call(v393,v411,v398) {"function":"qmodulec0_f40"}
  v413:u64 = const() {"value":248}
  v414:u64 = int.add.wrap(v409,v413)
  v415:u64 = call(v393,v414,v395) {"function":"qmodulec0_f40"}
  jump b43(v391,v392,v393)
block b40(v400:readbuf,v401:mutbuf,v402:mutbuf,v407:u64)
  v416:u64 = const() {"value":4096}
  v417:u64 = const() {"value":288}
  v418:u64 = int.add.wrap(v416,v417)
  v419:u64 = call(v402,v407) {"function":"qmodulec0_f41"}
  v420:u64 = call(v402,v418,v419) {"function":"qmodulec0_f40"}
  jump b43(v400,v401,v402)
block b43(v439:readbuf,v440:mutbuf,v441:mutbuf)
  v445:u64 = const() {"value":4096}
  v446:u64 = const() {"value":128}
  v447:u64 = int.add.wrap(v445,v446)
  v448:u64 = const() {"value":0}
  v449:u64 = call(v441,v447,v448) {"function":"qmodulec0_f40"}
  v450:u32 = call(v440,v441,v448) {"function":"qmodulec0_f1"}
  ret(v450)
end
fn qmodulec0_f7(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":4096}
  v4:u64 = const() {"value":264}
  v5:u64 = int.add.wrap(v3,v4)
  v6:u64 = call(v1,v5) {"function":"qmodulec0_f41"}
  v7:bool = compare.ne(v2,v6)
  branch v7 b1(v0,v1) b2(v0,v1,v2)
block b1(v8:readbuf,v9:mutbuf)
  v14:u64 = const() {"value":0}
  ret(v14)
block b2(v11:readbuf,v12:mutbuf,v13:u64)
  v15:u64 = call(v12) {"function":"qmodulec0_f48"}
  v16:u64 = const() {"value":16}
  v17:u64 = int.mul.wrap(v13,v16)
  v18:u64 = call(v12,v17) {"function":"qmodulec0_f42"}
  v19:u64 = const() {"value":4096}
  v20:u64 = const() {"value":336}
  v21:u64 = int.add.wrap(v19,v20)
  v22:u64 = call(v12,v21,v18) {"function":"qmodulec0_f40"}
  v23:u64 = const() {"value":64}
  v24:u64 = const() {"value":0}
  jump b3(v11,v12,v13,v15,v18,v23,v24)
block b3(v25:readbuf,v26:mutbuf,v27:u64,v28:u64,v29:u64,v30:u64,v31:u64)
  v32:bool = compare.lt(v31,v27)
  branch v32 b4(v25,v26,v27,v28,v29,v30,v31) b5(v25,v26,v28,v30)
block b4(v33:readbuf,v34:mutbuf,v35:u64,v36:u64,v37:u64,v38:u64,v39:u64)
  v47:usize = buffer.len(v33)
  v48:u64 = int.cast(v47) {"mode":"wrap"}
  v49:bool = compare.gt(v38,v48)
  branch v49 b7(v33,v34,v35,v36,v37,v38,v39,v49) b6(v33,v34,v35,v36,v37,v38,v39)
block b5(v40:readbuf,v41:mutbuf,v43:u64,v45:u64)
  v416:usize = buffer.len(v40)
  v417:u64 = int.cast(v416) {"mode":"wrap"}
  v418:bool = compare.ne(v45,v417)
  branch v418 b32(v40,v41) b33(v40,v41,v43)
block b6(v50:readbuf,v51:mutbuf,v52:u64,v53:u64,v54:u64,v55:u64,v56:u64)
  v66:usize = buffer.len(v50)
  v67:u64 = int.cast(v66) {"mode":"wrap"}
  v68:u64 = int.sub.wrap(v67,v55)
  v69:u64 = const() {"value":24}
  v70:bool = compare.lt(v68,v69)
  jump b7(v50,v51,v52,v53,v54,v55,v56,v70)
block b7(v58:readbuf,v59:mutbuf,v60:u64,v61:u64,v62:u64,v63:u64,v64:u64,v65:bool)
  branch v65 b8(v58,v59) b9(v58,v59,v60,v61,v62,v63,v64)
block b8(v71:readbuf,v72:mutbuf)
  v85:u64 = const() {"value":0}
  ret(v85)
block b9(v78:readbuf,v79:mutbuf,v80:u64,v81:u64,v82:u64,v83:u64,v84:u64)
  v86:u64 = call(v78,v83) {"function":"qmodulec0_f39"}
  v87:u64 = const() {"value":8}
  v88:u64 = int.add.wrap(v83,v87)
  v89:u64 = call(v78,v88) {"function":"qmodulec0_f39"}
  v90:u64 = const() {"value":16}
  v91:u64 = int.add.wrap(v83,v90)
  v92:u64 = call(v78,v91) {"function":"qmodulec0_f39"}
  v93:u64 = const() {"value":24}
  v94:u64 = int.add.wrap(v83,v93)
  v95:u64 = const() {"value":0}
  v96:bool = compare.eq(v86,v95)
  branch v96 b10(v78,v79,v80,v81,v82,v94,v84,v89,v92) b11(v78,v79,v80,v81,v82,v94,v84,v86,v89,v92)
block b10(v97:readbuf,v98:mutbuf,v99:u64,v100:u64,v101:u64,v102:u64,v103:u64,v105:u64,v106:u64)
  v117:u64 = const() {"value":0}
  v118:bool = compare.ne(v105,v117)
  v119:bool = compare.ne(v106,v117)
  v120:bool = bool.or(v118,v119)
  branch v120 b12(v97,v98) b13(v97,v98,v99,v100,v101,v102,v103)
block b11(v107:readbuf,v108:mutbuf,v109:u64,v110:u64,v111:u64,v112:u64,v113:u64,v114:u64,v115:u64,v116:u64)
  v144:u64 = const() {"value":1}
  v145:bool = compare.ne(v114,v144)
  branch v145 b15(v107,v108,v109,v110,v111,v112,v113,v115,v116,v145) b14(v107,v108,v109,v110,v111,v112,v113,v115,v116)
block b12(v121:readbuf,v122:mutbuf)
  v141:u64 = const() {"value":0}
  ret(v141)
block b13(v131:readbuf,v132:mutbuf,v133:u64,v134:u64,v135:u64,v136:u64,v137:u64)
  v142:u64 = call(v132) {"function":"qmodulec0_f47"}
  v143:u64 = call(v132,v134,v142) {"function":"qmodulec0_f50"}
  jump b31(v131,v132,v133,v134,v135,v136,v137)
block b14(v146:readbuf,v147:mutbuf,v148:u64,v149:u64,v150:u64,v151:u64,v152:u64,v154:u64,v155:u64)
  v168:u64 = const() {"value":0}
  v169:bool = compare.eq(v154,v168)
  jump b15(v146,v147,v148,v149,v150,v151,v152,v154,v155,v169)
block b15(v157:readbuf,v158:mutbuf,v159:u64,v160:u64,v161:u64,v162:u64,v163:u64,v165:u64,v166:u64,v167:bool)
  branch v167 b17(v157,v158,v159,v160,v161,v162,v163,v165,v166,v167) b16(v157,v158,v159,v160,v161,v162,v163,v165,v166)
block b16(v170:readbuf,v171:mutbuf,v172:u64,v173:u64,v174:u64,v175:u64,v176:u64,v178:u64,v179:u64)
  v192:u64 = const() {"value":128}
  v193:bool = compare.gt(v178,v192)
  jump b17(v170,v171,v172,v173,v174,v175,v176,v178,v179,v193)
block b17(v181:readbuf,v182:mutbuf,v183:u64,v184:u64,v185:u64,v186:u64,v187:u64,v189:u64,v190:u64,v191:bool)
  branch v191 b19(v181,v182,v183,v184,v185,v186,v187,v189,v190,v191) b18(v181,v182,v183,v184,v185,v186,v187,v189,v190)
block b18(v194:readbuf,v195:mutbuf,v196:u64,v197:u64,v198:u64,v199:u64,v200:u64,v202:u64,v203:u64)
  v216:u64 = const() {"value":512}
  v217:bool = compare.ge(v203,v216)
  jump b19(v194,v195,v196,v197,v198,v199,v200,v202,v203,v217)
block b19(v205:readbuf,v206:mutbuf,v207:u64,v208:u64,v209:u64,v210:u64,v211:u64,v213:u64,v214:u64,v215:bool)
  branch v215 b21(v205,v206,v207,v208,v209,v210,v211,v213,v214,v215) b20(v205,v206,v207,v208,v209,v210,v211,v213,v214)
block b20(v218:readbuf,v219:mutbuf,v220:u64,v221:u64,v222:u64,v223:u64,v224:u64,v226:u64,v227:u64)
  v240:usize = buffer.len(v218)
  v241:u64 = int.cast(v240) {"mode":"wrap"}
  v242:u64 = int.sub.wrap(v241,v223)
  v243:bool = compare.gt(v226,v242)
  jump b21(v218,v219,v220,v221,v222,v223,v224,v226,v227,v243)
block b21(v229:readbuf,v230:mutbuf,v231:u64,v232:u64,v233:u64,v234:u64,v235:u64,v237:u64,v238:u64,v239:bool)
  branch v239 b22(v229,v230) b23(v229,v230,v231,v232,v233,v234,v235,v237,v238)
block b22(v244:readbuf,v245:mutbuf)
  v264:u64 = const() {"value":0}
  ret(v264)
block b23(v254:readbuf,v255:mutbuf,v256:u64,v257:u64,v258:u64,v259:u64,v260:u64,v262:u64,v263:u64)
  v265:u64 = const() {"value":16}
  v266:u64 = int.add.wrap(v262,v265)
  v267:u64 = call(v255,v266) {"function":"qmodulec0_f42"}
  v268:u64 = const() {"value":4}
  v269:u64 = call(v255,v267,v268) {"function":"qmodulec0_f40"}
  v270:u64 = const() {"value":8}
  v271:u64 = int.add.wrap(v267,v270)
  v272:u64 = call(v255,v271,v262) {"function":"qmodulec0_f40"}
  v273:u64 = const() {"value":0}
  jump b24(v254,v255,v256,v257,v258,v259,v260,v262,v263,v267,v273)
block b24(v274:readbuf,v275:mutbuf,v276:u64,v277:u64,v278:u64,v279:u64,v280:u64,v282:u64,v283:u64,v284:u64,v285:u64)
  v286:bool = compare.lt(v285,v282)
  branch v286 b25(v274,v275,v276,v277,v278,v279,v280,v282,v283,v284,v285) b26(v274,v275,v276,v277,v278,v279,v280,v282,v283,v284)
block b25(v287:readbuf,v288:mutbuf,v289:u64,v290:u64,v291:u64,v292:u64,v293:u64,v295:u64,v296:u64,v297:u64,v298:u64)
  v311:u64 = const() {"value":16}
  v312:u64 = int.add.wrap(v297,v311)
  v313:u64 = int.add.wrap(v312,v298)
  v314:u64 = int.add.wrap(v292,v298)
  v315:usize = int.cast(v314) {"mode":"wrap"}
  v316:u8 = buffer.load(v287,v315)
  v317:u64 = int.cast(v316) {"mode":"wrap"}
  v318:usize = int.cast(v313) {"mode":"wrap"}
  v319:u8 = int.cast(v317) {"mode":"wrap"}
  _ = buffer.store(v288,v318,v319)
  v320:u64 = const() {"value":1}
  v321:u64 = int.add.wrap(v298,v320)
  jump b24(v287,v288,v289,v290,v291,v292,v293,v295,v296,v297,v321)
block b26(v299:readbuf,v300:mutbuf,v301:u64,v302:u64,v303:u64,v304:u64,v305:u64,v307:u64,v308:u64,v309:u64)
  v322:u64 = int.add.wrap(v304,v307)
  v323:u64 = call(v300,v309) {"function":"qmodulec0_f29"}
  v324:u64 = const() {"value":0}
  v325:bool = compare.ne(v323,v324)
  branch v325 b27(v299,v300) b28(v299,v300,v301,v302,v303,v322,v305,v307,v308,v309)
block b27(v326:readbuf,v327:mutbuf)
  v350:u64 = const() {"value":0}
  ret(v350)
block b28(v338:readbuf,v339:mutbuf,v340:u64,v341:u64,v342:u64,v343:u64,v344:u64,v346:u64,v347:u64,v348:u64)
  v351:u64 = const() {"value":4096}
  v352:u64 = const() {"value":360}
  v353:u64 = int.add.wrap(v351,v352)
  v354:u64 = call(v339,v353) {"function":"qmodulec0_f41"}
  v355:u64 = const() {"value":368}
  v356:u64 = int.add.wrap(v351,v355)
  v357:u64 = call(v339,v356) {"function":"qmodulec0_f41"}
  v358:u64 = call(v339,v354,v357,v348) {"function":"qmodulec0_f32"}
  v359:u64 = const() {"value":0}
  v360:bool = compare.eq(v358,v359)
  branch v360 b29(v338,v339) b30(v338,v339,v340,v341,v342,v343,v344,v346,v347,v348,v358)
block b29(v361:readbuf,v362:mutbuf)
  v387:u64 = const() {"value":0}
  ret(v387)
block b30(v374:readbuf,v375:mutbuf,v376:u64,v377:u64,v378:u64,v379:u64,v380:u64,v382:u64,v383:u64,v384:u64,v386:u64)
  v388:u64 = const() {"value":16}
  v389:u64 = int.mul.wrap(v380,v388)
  v390:u64 = int.add.wrap(v378,v389)
  v391:u64 = call(v375,v390,v386) {"function":"qmodulec0_f40"}
  v392:u64 = const() {"value":8}
  v393:u64 = int.add.wrap(v390,v392)
  v394:u64 = call(v375,v393,v383) {"function":"qmodulec0_f40"}
  v395:u64 = call(v375) {"function":"qmodulec0_f48"}
  v396:u64 = const() {"value":1}
  v397:u64 = int.add.wrap(v384,v388)
  v398:u64 = const() {"value":0}
  v399:u64 = call(v375,v396,v397,v382,v398) {"function":"qmodulec0_f43"}
  v400:u64 = call(v375,v395,v399) {"function":"qmodulec0_f50"}
  v401:u64 = call(v375,v383) {"function":"qmodulec0_f45"}
  v402:u64 = call(v375,v395,v401) {"function":"qmodulec0_f50"}
  v403:u64 = call(v375,v377,v395) {"function":"qmodulec0_f50"}
  jump b31(v374,v375,v376,v377,v378,v379,v380)
block b31(v404:readbuf,v405:mutbuf,v406:u64,v407:u64,v408:u64,v409:u64,v410:u64)
  v414:u64 = const() {"value":1}
  v415:u64 = int.add.wrap(v410,v414)
  jump b3(v404,v405,v406,v407,v408,v409,v415)
block b32(v419:readbuf,v420:mutbuf)
  v433:u64 = const() {"value":0}
  ret(v433)
block b33(v426:readbuf,v427:mutbuf,v429:u64)
  v434:u64 = const() {"value":4096}
  v435:u64 = const() {"value":312}
  v436:u64 = int.add.wrap(v434,v435)
  v437:u64 = call(v427,v436,v429) {"function":"qmodulec0_f40"}
  v438:u64 = const() {"value":1}
  ret(v438)
end
fn qmodulec0_f8(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  jump b1(v0,v1)
block b1(v2:readbuf,v3:mutbuf)
  v4:u64 = const() {"value":4096}
  v5:u64 = const() {"value":96}
  v6:u64 = int.add.wrap(v4,v5)
  v7:u64 = call(v3,v6) {"function":"qmodulec0_f41"}
  v8:u64 = const() {"value":0}
  v9:bool = compare.eq(v7,v8)
  branch v9 b2(v2,v3) b3(v2,v3)
block b2(v10:readbuf,v11:mutbuf)
  v14:u64 = const() {"value":4096}
  v15:u64 = const() {"value":120}
  v16:u64 = int.add.wrap(v14,v15)
  v17:u64 = call(v11,v16) {"function":"qmodulec0_f41"}
  v18:u64 = const() {"value":10}
  v19:bool = compare.eq(v17,v18)
  branch v19 b4(v10,v11) b5(v10,v11,v17)
block b3(v12:readbuf,v13:mutbuf)
  v545:u64 = const() {"value":0}
  ret(v545)
block b4(v20:readbuf,v21:mutbuf)
  v26:u64 = const() {"value":4096}
  v27:u64 = const() {"value":144}
  v28:u64 = int.add.wrap(v26,v27)
  v29:u64 = call(v21,v28) {"function":"qmodulec0_f41"}
  v30:u64 = const() {"value":8}
  v31:u64 = call(v21,v29,v30) {"function":"qmodulec0_f24"}
  v32:u64 = call(v21,v31) {"function":"qmodulec0_f19"}
  v33:u64 = const() {"value":5}
  v34:bool = compare.ne(v32,v33)
  branch v34 b7(v20,v21,v31,v34) b6(v20,v21,v31)
block b5(v23:readbuf,v24:mutbuf,v25:u64)
  v107:u64 = const() {"value":20}
  v108:bool = compare.eq(v25,v107)
  branch v108 b12(v23,v24) b13(v23,v24,v25)
block b6(v35:readbuf,v36:mutbuf,v38:u64)
  v45:u64 = call(v36,v38) {"function":"qmodulec0_f21"}
  v46:u64 = const() {"value":0}
  v47:bool = compare.eq(v45,v46)
  jump b7(v35,v36,v38,v47)
block b7(v40:readbuf,v41:mutbuf,v43:u64,v44:bool)
  branch v44 b9(v40,v41,v43,v44) b8(v40,v41,v43)
block b8(v48:readbuf,v49:mutbuf,v51:u64)
  v58:u64 = call(v49,v51) {"function":"qmodulec0_f21"}
  v59:u64 = const() {"value":1024}
  v60:bool = compare.gt(v58,v59)
  jump b9(v48,v49,v51,v60)
block b9(v53:readbuf,v54:mutbuf,v56:u64,v57:bool)
  branch v57 b10(v53,v54) b11(v53,v54,v56)
block b10(v61:readbuf,v62:mutbuf)
  v69:u64 = const() {"value":6}
  v70:u64 = call(v62,v69) {"function":"qmodulec0_f2"}
  ret(v70)
block b11(v65:readbuf,v66:mutbuf,v68:u64)
  v71:u64 = const() {"value":4096}
  v72:u64 = const() {"value":176}
  v73:u64 = int.add.wrap(v71,v72)
  v74:u64 = call(v66,v73,v68) {"function":"qmodulec0_f40"}
  v75:u64 = const() {"value":184}
  v76:u64 = int.add.wrap(v71,v75)
  v77:u64 = const() {"value":24}
  v78:u64 = int.add.wrap(v68,v77)
  v79:u64 = call(v66,v76,v78) {"function":"qmodulec0_f40"}
  v80:u64 = const() {"value":192}
  v81:u64 = int.add.wrap(v71,v80)
  v82:u64 = call(v66,v68) {"function":"qmodulec0_f21"}
  v83:u64 = call(v66,v81,v82) {"function":"qmodulec0_f40"}
  v84:u64 = const() {"value":208}
  v85:u64 = int.add.wrap(v71,v84)
  v86:u64 = call(v66) {"function":"qmodulec0_f48"}
  v87:u64 = call(v66,v85,v86) {"function":"qmodulec0_f40"}
  v88:u64 = const() {"value":216}
  v89:u64 = int.add.wrap(v71,v88)
  v90:u64 = call(v66) {"function":"qmodulec0_f48"}
  v91:u64 = call(v66,v89,v90) {"function":"qmodulec0_f40"}
  v92:u64 = const() {"value":224}
  v93:u64 = int.add.wrap(v71,v92)
  v94:u64 = const() {"value":2048}
  v95:u64 = const() {"value":16}
  v96:u64 = int.mul.wrap(v94,v95)
  v97:u64 = call(v66,v96) {"function":"qmodulec0_f42"}
  v98:u64 = call(v66,v93,v97) {"function":"qmodulec0_f40"}
  v99:u64 = const() {"value":136}
  v100:u64 = int.add.wrap(v71,v99)
  v101:u64 = const() {"value":3}
  v102:u64 = call(v66,v100,v101) {"function":"qmodulec0_f40"}
  v103:u64 = const() {"value":120}
  v104:u64 = int.add.wrap(v71,v103)
  v105:u64 = const() {"value":20}
  v106:u64 = call(v66,v104,v105) {"function":"qmodulec0_f40"}
  jump b1(v65,v66)
block b12(v109:readbuf,v110:mutbuf)
  v115:u64 = const() {"value":4096}
  v116:u64 = const() {"value":192}
  v117:u64 = int.add.wrap(v115,v116)
  v118:u64 = call(v110,v117) {"function":"qmodulec0_f41"}
  v119:u64 = const() {"value":0}
  v120:bool = compare.eq(v118,v119)
  branch v120 b14(v109,v110) b15(v109,v110)
block b13(v112:readbuf,v113:mutbuf,v114:u64)
  v147:u64 = const() {"value":30}
  v148:bool = compare.eq(v114,v147)
  branch v148 b16(v112,v113) b17(v112,v113,v114)
block b14(v121:readbuf,v122:mutbuf)
  v127:u64 = const() {"value":4096}
  v128:u64 = const() {"value":144}
  v129:u64 = int.add.wrap(v127,v128)
  v130:u64 = call(v122,v129) {"function":"qmodulec0_f41"}
  v131:u64 = const() {"value":4}
  v132:u64 = call(v122,v130,v131) {"function":"qmodulec0_f24"}
  v133:u64 = const() {"value":320}
  v134:u64 = int.add.wrap(v127,v133)
  v135:u64 = const() {"value":24}
  v136:u64 = int.add.wrap(v132,v135)
  v137:u64 = call(v122,v134,v136) {"function":"qmodulec0_f40"}
  v138:u64 = const() {"value":328}
  v139:u64 = int.add.wrap(v127,v138)
  v140:u64 = call(v122,v132) {"function":"qmodulec0_f21"}
  v141:u64 = call(v122,v139,v140) {"function":"qmodulec0_f40"}
  v142:u64 = const() {"value":120}
  v143:u64 = int.add.wrap(v127,v142)
  v144:u64 = const() {"value":80}
  v145:u64 = call(v122,v143,v144) {"function":"qmodulec0_f40"}
  jump b1(v121,v122)
block b15(v124:readbuf,v125:mutbuf)
  v146:u64 = call(v125) {"function":"qmodulec0_f9"}
  ret(v146)
block b16(v149:readbuf,v150:mutbuf)
  v155:u64 = call(v149,v150) {"function":"qmodulec0_f10"}
  v156:u64 = const() {"value":0}
  v157:bool = compare.eq(v155,v156)
  branch v157 b18(v149,v150) b19(v149,v150)
block b17(v152:readbuf,v153:mutbuf,v154:u64)
  v213:u64 = const() {"value":40}
  v214:bool = compare.eq(v154,v213)
  branch v214 b22(v152,v153) b23(v152,v153,v154)
block b18(v158:readbuf,v159:mutbuf)
  v164:u64 = const() {"value":0}
  ret(v164)
block b19(v161:readbuf,v162:mutbuf)
  v165:u64 = const() {"value":4096}
  v166:u64 = const() {"value":200}
  v167:u64 = int.add.wrap(v165,v166)
  v168:u64 = call(v162,v167) {"function":"qmodulec0_f41"}
  v169:u64 = const() {"value":64}
  v170:u64 = call(v162,v168,v169) {"function":"qmodulec0_f24"}
  v171:u64 = call(v162,v170) {"function":"qmodulec0_f19"}
  v172:u64 = const() {"value":5}
  v173:bool = compare.ne(v171,v172)
  branch v173 b20(v161,v162) b21(v161,v162,v170)
block b20(v174:readbuf,v175:mutbuf)
  v182:u64 = const() {"value":12}
  v183:u64 = call(v175,v182) {"function":"qmodulec0_f2"}
  ret(v183)
block b21(v178:readbuf,v179:mutbuf,v181:u64)
  v184:u64 = const() {"value":4096}
  v185:u64 = const() {"value":256}
  v186:u64 = int.add.wrap(v184,v185)
  v187:u64 = call(v179,v181) {"function":"qmodulec0_f21"}
  v188:u64 = const() {"value":8}
  v189:u64 = int.mul.wrap(v187,v188)
  v190:u64 = call(v179,v189) {"function":"qmodulec0_f42"}
  v191:u64 = call(v179,v186,v190) {"function":"qmodulec0_f40"}
  v192:u64 = const() {"value":264}
  v193:u64 = int.add.wrap(v184,v192)
  v194:u64 = call(v179,v181) {"function":"qmodulec0_f21"}
  v195:u64 = call(v179,v193,v194) {"function":"qmodulec0_f40"}
  v196:u64 = const() {"value":272}
  v197:u64 = int.add.wrap(v184,v196)
  v198:u64 = const() {"value":24}
  v199:u64 = int.add.wrap(v181,v198)
  v200:u64 = call(v179,v197,v199) {"function":"qmodulec0_f40"}
  v201:u64 = const() {"value":280}
  v202:u64 = int.add.wrap(v184,v201)
  v203:u64 = call(v179,v181) {"function":"qmodulec0_f21"}
  v204:u64 = call(v179,v202,v203) {"function":"qmodulec0_f40"}
  v205:u64 = const() {"value":304}
  v206:u64 = int.add.wrap(v184,v205)
  v207:u64 = call(v179) {"function":"qmodulec0_f48"}
  v208:u64 = call(v179,v206,v207) {"function":"qmodulec0_f40"}
  v209:u64 = const() {"value":120}
  v210:u64 = int.add.wrap(v184,v209)
  v211:u64 = const() {"value":40}
  v212:u64 = call(v179,v210,v211) {"function":"qmodulec0_f40"}
  jump b1(v178,v179)
block b22(v215:readbuf,v216:mutbuf)
  v221:u64 = const() {"value":4096}
  v222:u64 = const() {"value":280}
  v223:u64 = int.add.wrap(v221,v222)
  v224:u64 = call(v216,v223) {"function":"qmodulec0_f41"}
  v225:u64 = const() {"value":0}
  v226:bool = compare.ne(v224,v225)
  branch v226 b24(v215,v216) b25(v215,v216)
block b23(v218:readbuf,v219:mutbuf,v220:u64)
  v273:u64 = const() {"value":41}
  v274:bool = compare.eq(v220,v273)
  branch v274 b30(v218,v219) b31(v218,v219,v220)
block b24(v227:readbuf,v228:mutbuf)
  v233:u64 = const() {"value":3}
  v234:u64 = const() {"value":4096}
  v235:u64 = const() {"value":272}
  v236:u64 = int.add.wrap(v234,v235)
  v237:u64 = call(v228,v236) {"function":"qmodulec0_f41"}
  v238:u64 = const() {"value":41}
  v239:u64 = call(v228,v233,v237,v238) {"function":"qmodulec0_f4"}
  ret(v239)
block b25(v230:readbuf,v231:mutbuf)
  v240:u64 = call(v230,v231) {"function":"qmodulec0_f11"}
  v241:u64 = const() {"value":0}
  v242:bool = compare.eq(v240,v241)
  branch v242 b26(v230,v231) b27(v230,v231)
block b26(v243:readbuf,v244:mutbuf)
  v251:u64 = const() {"value":13}
  v252:u64 = call(v244,v251) {"function":"qmodulec0_f2"}
  ret(v252)
block b27(v247:readbuf,v248:mutbuf)
  v253:u64 = const() {"value":4096}
  v254:u64 = const() {"value":160}
  v255:u64 = int.add.wrap(v253,v254)
  v256:u64 = call(v248,v255) {"function":"qmodulec0_f41"}
  v257:u64 = const() {"value":4}
  v258:bool = compare.eq(v256,v257)
  branch v258 b28(v247,v248) b29(v247,v248)
block b28(v259:readbuf,v260:mutbuf)
  v267:u64 = call(v260) {"function":"qmodulec0_f12"}
  ret(v267)
block b29(v263:readbuf,v264:mutbuf)
  v268:u64 = const() {"value":4096}
  v269:u64 = const() {"value":120}
  v270:u64 = int.add.wrap(v268,v269)
  v271:u64 = const() {"value":60}
  v272:u64 = call(v264,v270,v271) {"function":"qmodulec0_f40"}
  jump b1(v263,v264)
block b30(v275:readbuf,v276:mutbuf)
  v281:u64 = const() {"value":4096}
  v282:u64 = const() {"value":288}
  v283:u64 = int.add.wrap(v281,v282)
  v284:u64 = call(v276,v283) {"function":"qmodulec0_f41"}
  v285:u64 = call(v275,v284) {"function":"qmodulec0_f18"}
  v286:u64 = const() {"value":0}
  v287:bool = compare.eq(v285,v286)
  branch v287 b32(v275,v276) b33(v275,v276,v284)
block b31(v278:readbuf,v279:mutbuf,v280:u64)
  v331:u64 = const() {"value":50}
  v332:bool = compare.eq(v280,v331)
  branch v332 b34(v278,v279) b35(v278,v279,v280)
block b32(v288:readbuf,v289:mutbuf)
  v296:u64 = call(v289) {"function":"qmodulec0_f38"}
  v297:u64 = const() {"value":0}
  ret(v297)
block b33(v292:readbuf,v293:mutbuf,v295:u64)
  v298:u64 = const() {"value":4096}
  v299:u64 = const() {"value":264}
  v300:u64 = int.add.wrap(v298,v299)
  v301:u64 = call(v293,v300) {"function":"qmodulec0_f41"}
  v302:u64 = const() {"value":280}
  v303:u64 = int.add.wrap(v298,v302)
  v304:u64 = call(v293,v303) {"function":"qmodulec0_f41"}
  v305:u64 = int.sub.wrap(v301,v304)
  v306:u64 = const() {"value":256}
  v307:u64 = int.add.wrap(v298,v306)
  v308:u64 = call(v293,v307) {"function":"qmodulec0_f41"}
  v309:u64 = const() {"value":8}
  v310:u64 = int.mul.wrap(v305,v309)
  v311:u64 = int.add.wrap(v308,v310)
  v312:u64 = call(v293,v311,v295) {"function":"qmodulec0_f40"}
  v313:u64 = const() {"value":304}
  v314:u64 = int.add.wrap(v298,v313)
  v315:u64 = call(v293,v314) {"function":"qmodulec0_f41"}
  v316:u64 = call(v293,v295) {"function":"qmodulec0_f45"}
  v317:u64 = call(v293,v315,v316) {"function":"qmodulec0_f50"}
  v318:u64 = const() {"value":272}
  v319:u64 = int.add.wrap(v298,v318)
  v320:u64 = call(v293,v319) {"function":"qmodulec0_f41"}
  v321:u64 = call(v293,v320) {"function":"qmodulec0_f22"}
  v322:u64 = call(v293,v319,v321) {"function":"qmodulec0_f40"}
  v323:u64 = call(v293,v303) {"function":"qmodulec0_f41"}
  v324:u64 = const() {"value":1}
  v325:u64 = int.sub.wrap(v323,v324)
  v326:u64 = call(v293,v303,v325) {"function":"qmodulec0_f40"}
  v327:u64 = const() {"value":120}
  v328:u64 = int.add.wrap(v298,v327)
  v329:u64 = const() {"value":40}
  v330:u64 = call(v293,v328,v329) {"function":"qmodulec0_f40"}
  jump b1(v292,v293)
block b34(v333:readbuf,v334:mutbuf)
  v339:u64 = call(v333,v334) {"function":"qmodulec0_f13"}
  v340:u64 = const() {"value":0}
  v341:bool = compare.eq(v339,v340)
  branch v341 b36(v333,v334) b37(v333,v334)
block b35(v336:readbuf,v337:mutbuf,v338:u64)
  v368:u64 = const() {"value":60}
  v369:bool = compare.eq(v338,v368)
  branch v369 b38(v336,v337) b39(v336,v337,v338)
block b36(v342:readbuf,v343:mutbuf)
  v348:u64 = const() {"value":0}
  ret(v348)
block b37(v345:readbuf,v346:mutbuf)
  v349:u64 = call(v346) {"function":"qmodulec0_f48"}
  v350:u64 = const() {"value":4096}
  v351:u64 = const() {"value":232}
  v352:u64 = int.add.wrap(v350,v351)
  v353:u64 = call(v346,v352) {"function":"qmodulec0_f41"}
  v354:u64 = call(v346,v353) {"function":"qmodulec0_f44"}
  v355:u64 = call(v346,v349,v354) {"function":"qmodulec0_f50"}
  v356:u64 = const() {"value":312}
  v357:u64 = int.add.wrap(v350,v356)
  v358:u64 = call(v346,v357) {"function":"qmodulec0_f41"}
  v359:u64 = call(v346,v349,v358) {"function":"qmodulec0_f50"}
  v360:u64 = const() {"value":216}
  v361:u64 = int.add.wrap(v350,v360)
  v362:u64 = call(v346,v361) {"function":"qmodulec0_f41"}
  v363:u64 = call(v346,v362,v349) {"function":"qmodulec0_f50"}
  v364:u64 = const() {"value":120}
  v365:u64 = int.add.wrap(v350,v364)
  v366:u64 = const() {"value":60}
  v367:u64 = call(v346,v365,v366) {"function":"qmodulec0_f40"}
  jump b1(v345,v346)
block b38(v370:readbuf,v371:mutbuf)
  v376:u64 = const() {"value":4096}
  v377:u64 = const() {"value":200}
  v378:u64 = int.add.wrap(v376,v377)
  v379:u64 = call(v371,v378) {"function":"qmodulec0_f41"}
  v380:u64 = const() {"value":128}
  v381:u64 = call(v371,v379,v380) {"function":"qmodulec0_f24"}
  v382:u64 = call(v371,v381) {"function":"qmodulec0_f14"}
  v383:u64 = const() {"value":0}
  v384:bool = compare.eq(v382,v383)
  branch v384 b40(v370,v371) b41(v370,v371)
block b39(v373:readbuf,v374:mutbuf,v375:u64)
  v410:u64 = const() {"value":80}
  v411:bool = compare.eq(v375,v410)
  branch v411 b42(v373,v374) b43(v373,v374,v375)
block b40(v385:readbuf,v386:mutbuf)
  v391:u64 = const() {"value":14}
  v392:u64 = call(v386,v391) {"function":"qmodulec0_f2"}
  ret(v392)
block b41(v388:readbuf,v389:mutbuf)
  v393:u64 = call(v389) {"function":"qmodulec0_f15"}
  v394:u64 = const() {"value":4096}
  v395:u64 = const() {"value":184}
  v396:u64 = int.add.wrap(v394,v395)
  v397:u64 = call(v389,v396) {"function":"qmodulec0_f41"}
  v398:u64 = call(v389,v397) {"function":"qmodulec0_f22"}
  v399:u64 = call(v389,v396,v398) {"function":"qmodulec0_f40"}
  v400:u64 = const() {"value":192}
  v401:u64 = int.add.wrap(v394,v400)
  v402:u64 = call(v389,v401) {"function":"qmodulec0_f41"}
  v403:u64 = const() {"value":1}
  v404:u64 = int.sub.wrap(v402,v403)
  v405:u64 = call(v389,v401,v404) {"function":"qmodulec0_f40"}
  v406:u64 = const() {"value":120}
  v407:u64 = int.add.wrap(v394,v406)
  v408:u64 = const() {"value":20}
  v409:u64 = call(v389,v407,v408) {"function":"qmodulec0_f40"}
  jump b1(v388,v389)
block b42(v412:readbuf,v413:mutbuf)
  v418:u64 = const() {"value":4096}
  v419:u64 = const() {"value":328}
  v420:u64 = int.add.wrap(v418,v419)
  v421:u64 = call(v413,v420) {"function":"qmodulec0_f41"}
  v422:u64 = const() {"value":0}
  v423:bool = compare.eq(v421,v422)
  branch v423 b44(v412,v413) b45(v412,v413)
block b43(v415:readbuf,v416:mutbuf,v417:u64)
  v457:u64 = const() {"value":81}
  v458:bool = compare.eq(v417,v457)
  branch v458 b48(v415,v416) b49(v415,v416,v417)
block b44(v424:readbuf,v425:mutbuf)
  v430:u64 = const() {"value":0}
  v431:u64 = call(v425,v430) {"function":"qmodulec0_f2"}
  ret(v431)
block b45(v427:readbuf,v428:mutbuf)
  v432:u64 = const() {"value":4096}
  v433:u64 = const() {"value":320}
  v434:u64 = int.add.wrap(v432,v433)
  v435:u64 = call(v428,v434) {"function":"qmodulec0_f41"}
  v436:u64 = const() {"value":2048}
  v437:u64 = call(v428,v435,v436) {"function":"qmodulec0_f24"}
  v438:u64 = const() {"value":4}
  v439:u64 = const() {"value":1802723700}
  v440:u64 = const() {"value":0}
  v441:u64 = call(v428,v437,v438,v439,v440,v440) {"function":"qmodulec0_f26"}
  v442:bool = compare.ne(v441,v440)
  branch v442 b46(v427,v428,v435) b47(v427,v428)
block b46(v443:readbuf,v444:mutbuf,v446:u64)
  v451:u64 = const() {"value":3}
  v452:u64 = const() {"value":16}
  v453:u64 = call(v444,v446,v452) {"function":"qmodulec0_f24"}
  v454:u64 = const() {"value":81}
  v455:u64 = call(v444,v451,v453,v454) {"function":"qmodulec0_f4"}
  ret(v455)
block b47(v447:readbuf,v448:mutbuf)
  v456:u64 = call(v448) {"function":"qmodulec0_f16"}
  jump b1(v447,v448)
block b48(v459:readbuf,v460:mutbuf)
  v465:u64 = const() {"value":4096}
  v466:u64 = const() {"value":288}
  v467:u64 = int.add.wrap(v465,v466)
  v468:u64 = call(v460,v467) {"function":"qmodulec0_f41"}
  v469:u64 = call(v459,v468) {"function":"qmodulec0_f18"}
  v470:u64 = const() {"value":0}
  v471:bool = compare.eq(v469,v470)
  branch v471 b50(v459,v460) b51(v459,v460,v468)
block b49(v462:readbuf,v463:mutbuf,v464:u64)
  v495:u64 = const() {"value":82}
  v496:bool = compare.eq(v464,v495)
  branch v496 b52(v462,v463) b53(v462,v463)
block b50(v472:readbuf,v473:mutbuf)
  v480:u64 = call(v473) {"function":"qmodulec0_f38"}
  v481:u64 = const() {"value":0}
  ret(v481)
block b51(v476:readbuf,v477:mutbuf,v479:u64)
  v482:u64 = call(v477) {"function":"qmodulec0_f48"}
  v483:u64 = const() {"value":5}
  v484:u64 = call(v477,v483) {"function":"qmodulec0_f45"}
  v485:u64 = call(v477,v482,v484) {"function":"qmodulec0_f50"}
  v486:u64 = call(v477,v479) {"function":"qmodulec0_f45"}
  v487:u64 = call(v477,v482,v486) {"function":"qmodulec0_f50"}
  v488:u64 = const() {"value":4096}
  v489:u64 = const() {"value":208}
  v490:u64 = int.add.wrap(v488,v489)
  v491:u64 = call(v477,v490) {"function":"qmodulec0_f41"}
  v492:u64 = call(v477,v482,v491) {"function":"qmodulec0_f50"}
  v493:u64 = const() {"value":82}
  v494:u64 = call(v477,v483,v482,v493) {"function":"qmodulec0_f3"}
  ret(v494)
block b52(v497:readbuf,v498:mutbuf)
  v503:u64 = const() {"value":4096}
  v504:u64 = const() {"value":288}
  v505:u64 = int.add.wrap(v503,v504)
  v506:u64 = call(v498,v505) {"function":"qmodulec0_f41"}
  v507:u64 = call(v497,v506) {"function":"qmodulec0_f18"}
  v508:u64 = const() {"value":0}
  v509:bool = compare.eq(v507,v508)
  branch v509 b54(v497,v498) b55(v497,v498)
block b53(v500:readbuf,v501:mutbuf)
  v519:u64 = call(v501) {"function":"qmodulec0_f38"}
  v520:u64 = const() {"value":0}
  ret(v520)
block b54(v510:readbuf,v511:mutbuf)
  v516:u64 = call(v511) {"function":"qmodulec0_f38"}
  v517:u64 = const() {"value":0}
  ret(v517)
block b55(v513:readbuf,v514:mutbuf)
  v518:u64 = call(v514) {"function":"qmodulec0_f16"}
  jump b1(v513,v514)
end
fn qmodulec0_f9(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":4096}
  v2:u64 = const() {"value":184}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = call(v0,v3) {"function":"qmodulec0_f41"}
  v5:u64 = const() {"value":200}
  v6:u64 = int.add.wrap(v1,v5)
  v7:u64 = call(v0,v6,v4) {"function":"qmodulec0_f40"}
  v8:u64 = const() {"value":16}
  v9:u64 = const() {"value":32}
  v10:u64 = bit.or(v8,v9)
  v11:u64 = const() {"value":64}
  v12:u64 = bit.or(v10,v11)
  v13:u64 = const() {"value":128}
  v14:u64 = bit.or(v12,v13)
  v15:u64 = const() {"value":256}
  v16:u64 = bit.or(v14,v15)
  v17:u64 = const() {"value":512}
  v18:u64 = bit.or(v16,v17)
  v19:u64 = const() {"value":7}
  v20:u64 = const() {"value":160}
  v21:u64 = int.add.wrap(v1,v20)
  v22:u64 = call(v0,v21) {"function":"qmodulec0_f41"}
  v23:u64 = const() {"value":4}
  v24:bool = compare.eq(v22,v23)
  branch v24 b1(v0,v4,v18,v19) b2(v0,v4,v18,v19,v24)
block b1(v25:mutbuf,v26:u64,v27:u64,v28:u64)
  v35:u64 = const() {"value":1024}
  v36:u64 = call(v25,v26,v35) {"function":"qmodulec0_f24"}
  v37:u64 = const() {"value":18446744073709551615}
  v38:bool = compare.ne(v36,v37)
  jump b2(v25,v26,v27,v28,v38)
block b2(v30:mutbuf,v31:u64,v32:u64,v33:u64,v34:bool)
  branch v34 b3(v30,v31,v32) b5(v30,v31,v32,v33)
block b3(v39:mutbuf,v40:u64,v41:u64)
  v47:u64 = const() {"value":1024}
  v48:u64 = bit.or(v41,v47)
  v49:u64 = const() {"value":8}
  jump b5(v39,v40,v48,v49)
block b5(v50:mutbuf,v51:u64,v52:u64,v53:u64)
  v54:u64 = call(v50,v51,v52) {"function":"qmodulec0_f25"}
  v55:u64 = const() {"value":0}
  v56:bool = compare.eq(v54,v55)
  branch v56 b6(v50,v53) b7(v50,v51)
block b6(v57:mutbuf,v60:u64)
  v65:u64 = call(v57,v60) {"function":"qmodulec0_f2"}
  ret(v65)
block b7(v61:mutbuf,v62:u64)
  v66:u64 = const() {"value":16}
  v67:u64 = call(v61,v62,v66) {"function":"qmodulec0_f24"}
  v68:u64 = call(v61,v67) {"function":"qmodulec0_f29"}
  v69:u64 = const() {"value":0}
  v70:bool = compare.ne(v68,v69)
  branch v70 b8(v61,v68) b9(v61,v62,v67)
block b8(v71:mutbuf,v76:u64)
  v83:u64 = const() {"value":8}
  v84:u64 = int.add.wrap(v83,v76)
  v85:u64 = call(v71,v84) {"function":"qmodulec0_f2"}
  ret(v85)
block b9(v77:mutbuf,v78:u64,v81:u64)
  v86:u64 = const() {"value":4096}
  v87:u64 = const() {"value":224}
  v88:u64 = int.add.wrap(v86,v87)
  v89:u64 = call(v77,v88) {"function":"qmodulec0_f41"}
  v90:u64 = const() {"value":2047}
  v91:u64 = call(v77,v89,v90,v81) {"function":"qmodulec0_f32"}
  v92:u64 = const() {"value":0}
  v93:bool = compare.ne(v91,v92)
  branch v93 b10(v77) b11(v77,v78,v81)
block b10(v94:mutbuf)
  v106:u64 = const() {"value":11}
  v107:u64 = call(v94,v106) {"function":"qmodulec0_f2"}
  ret(v107)
block b11(v100:mutbuf,v101:u64,v104:u64)
  v108:u64 = const() {"value":4096}
  v109:u64 = const() {"value":232}
  v110:u64 = int.add.wrap(v108,v109)
  v111:u64 = call(v100,v110,v104) {"function":"qmodulec0_f40"}
  v112:u64 = const() {"value":2}
  v113:u64 = const() {"value":32}
  v114:u64 = call(v100,v101,v113) {"function":"qmodulec0_f24"}
  v115:u64 = const() {"value":30}
  v116:u64 = call(v100,v112,v114,v115) {"function":"qmodulec0_f4"}
  ret(v116)
end
fn qmodulec0_f10(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = call(v1) {"function":"qmodulec0_f48"}
  v3:u64 = const() {"value":4096}
  v4:u64 = const() {"value":248}
  v5:u64 = int.add.wrap(v3,v4)
  v6:u64 = call(v1,v5) {"function":"qmodulec0_f41"}
  v7:u64 = const() {"value":2}
  jump b1(v0,v1,v2,v6,v7)
block b1(v8:readbuf,v9:mutbuf,v10:u64,v11:u64,v12:u64)
  v13:u64 = const() {"value":2}
  v14:u64 = int.mul.wrap(v11,v13)
  v15:bool = compare.lt(v12,v14)
  branch v15 b2(v8,v9,v10,v11,v12) b3(v8,v9,v10,v11,v12)
block b2(v16:readbuf,v17:mutbuf,v18:u64,v19:u64,v20:u64)
  v26:u64 = const() {"value":2}
  v27:u64 = int.mul.wrap(v20,v26)
  jump b1(v16,v17,v18,v19,v27)
block b3(v21:readbuf,v22:mutbuf,v23:u64,v24:u64,v25:u64)
  v28:u64 = const() {"value":16}
  v29:u64 = int.mul.wrap(v25,v28)
  v30:u64 = call(v22,v29) {"function":"qmodulec0_f42"}
  v31:u64 = const() {"value":4096}
  v32:u64 = const() {"value":360}
  v33:u64 = int.add.wrap(v31,v32)
  v34:u64 = call(v22,v33,v30) {"function":"qmodulec0_f40"}
  v35:u64 = const() {"value":368}
  v36:u64 = int.add.wrap(v31,v35)
  v37:u64 = const() {"value":1}
  v38:u64 = int.sub.wrap(v25,v37)
  v39:u64 = call(v22,v36,v38) {"function":"qmodulec0_f40"}
  v40:u64 = const() {"value":200}
  v41:u64 = int.add.wrap(v31,v40)
  v42:u64 = call(v22,v41) {"function":"qmodulec0_f41"}
  v43:u64 = const() {"value":32}
  v44:u64 = call(v22,v42,v43) {"function":"qmodulec0_f24"}
  v45:u64 = const() {"value":24}
  v46:u64 = int.add.wrap(v44,v45)
  v47:u64 = const() {"value":0}
  jump b4(v21,v22,v23,v24,v25,v30,v46,v47)
block b4(v48:readbuf,v49:mutbuf,v50:u64,v51:u64,v52:u64,v53:u64,v54:u64,v55:u64)
  v56:bool = compare.lt(v55,v51)
  branch v56 b5(v48,v49,v50,v51,v52,v53,v54,v55) b6(v48,v49,v50)
block b5(v57:readbuf,v58:mutbuf,v59:u64,v60:u64,v61:u64,v62:u64,v63:u64,v64:u64)
  v73:u64 = const() {"value":4096}
  v74:u64 = const() {"value":240}
  v75:u64 = int.add.wrap(v73,v74)
  v76:u64 = call(v58,v75) {"function":"qmodulec0_f41"}
  v77:u64 = const() {"value":8}
  v78:u64 = int.mul.wrap(v64,v77)
  v79:u64 = int.add.wrap(v76,v78)
  v80:u64 = call(v58,v79) {"function":"qmodulec0_f41"}
  v81:u64 = call(v57,v80) {"function":"qmodulec0_f18"}
  v82:u64 = const() {"value":0}
  v83:bool = compare.eq(v81,v82)
  branch v83 b7(v57,v58) b8(v57,v58,v59,v60,v61,v62,v63,v64,v80)
block b6(v65:readbuf,v66:mutbuf,v67:u64)
  v169:u64 = const() {"value":4096}
  v170:u64 = const() {"value":296}
  v171:u64 = int.add.wrap(v169,v170)
  v172:u64 = call(v66,v171,v67) {"function":"qmodulec0_f40"}
  v173:u64 = const() {"value":1}
  ret(v173)
block b7(v84:readbuf,v85:mutbuf)
  v102:u64 = call(v85) {"function":"qmodulec0_f38"}
  v103:u64 = const() {"value":0}
  ret(v103)
block b8(v93:readbuf,v94:mutbuf,v95:u64,v96:u64,v97:u64,v98:u64,v99:u64,v100:u64,v101:u64)
  v104:u64 = const() {"value":16}
  v105:u64 = call(v94,v99,v104) {"function":"qmodulec0_f24"}
  v106:u64 = call(v94,v105) {"function":"qmodulec0_f29"}
  v107:u64 = const() {"value":0}
  v108:bool = compare.ne(v106,v107)
  branch v108 b10(v93,v94,v95,v96,v97,v98,v99,v100,v101,v105,v108) b9(v93,v94,v95,v96,v97,v98,v99,v100,v101,v105)
block b9(v109:readbuf,v110:mutbuf,v111:u64,v112:u64,v113:u64,v114:u64,v115:u64,v116:u64,v117:u64,v118:u64)
  v131:u64 = const() {"value":1}
  v132:u64 = int.sub.wrap(v113,v131)
  v133:u64 = call(v110,v114,v132,v118) {"function":"qmodulec0_f32"}
  v134:u64 = const() {"value":0}
  v135:bool = compare.ne(v133,v134)
  jump b10(v109,v110,v111,v112,v113,v114,v115,v116,v117,v118,v135)
block b10(v120:readbuf,v121:mutbuf,v122:u64,v123:u64,v124:u64,v125:u64,v126:u64,v127:u64,v128:u64,v129:u64,v130:bool)
  branch v130 b11(v120,v121) b12(v120,v121,v122,v123,v124,v125,v126,v127,v128,v129)
block b11(v136:readbuf,v137:mutbuf)
  v156:u64 = call(v137) {"function":"qmodulec0_f38"}
  v157:u64 = const() {"value":0}
  ret(v157)
block b12(v146:readbuf,v147:mutbuf,v148:u64,v149:u64,v150:u64,v151:u64,v152:u64,v153:u64,v154:u64,v155:u64)
  v158:u64 = const() {"value":1}
  v159:u64 = int.sub.wrap(v150,v158)
  v160:u64 = call(v147,v151,v159,v155,v154) {"function":"qmodulec0_f33"}
  v161:u64 = call(v147) {"function":"qmodulec0_f48"}
  v162:u64 = call(v147,v155) {"function":"qmodulec0_f44"}
  v163:u64 = call(v147,v161,v162) {"function":"qmodulec0_f50"}
  v164:u64 = call(v147,v154) {"function":"qmodulec0_f45"}
  v165:u64 = call(v147,v161,v164) {"function":"qmodulec0_f50"}
  v166:u64 = call(v147,v148,v161) {"function":"qmodulec0_f50"}
  v167:u64 = call(v147,v152) {"function":"qmodulec0_f22"}
  v168:u64 = int.add.wrap(v153,v158)
  jump b4(v146,v147,v148,v149,v150,v151,v167,v168)
end
fn qmodulec0_f11(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  jump b1(v0,v1,v2)
block b1(v3:readbuf,v4:mutbuf,v5:u64)
  v6:u64 = const() {"value":4096}
  v7:u64 = const() {"value":264}
  v8:u64 = int.add.wrap(v6,v7)
  v9:u64 = call(v4,v8) {"function":"qmodulec0_f41"}
  v10:bool = compare.lt(v5,v9)
  branch v10 b2(v3,v4,v5) b3(v3,v4)
block b2(v11:readbuf,v12:mutbuf,v13:u64)
  v17:u64 = const() {"value":4096}
  v18:u64 = const() {"value":256}
  v19:u64 = int.add.wrap(v17,v18)
  v20:u64 = call(v12,v19) {"function":"qmodulec0_f41"}
  v21:u64 = const() {"value":8}
  v22:u64 = int.mul.wrap(v13,v21)
  v23:u64 = int.add.wrap(v20,v22)
  v24:u64 = call(v12,v23) {"function":"qmodulec0_f41"}
  v25:u64 = call(v24) {"function":"qmodulec0_f17"}
  v26:u64 = const() {"value":37848}
  v27:u64 = int.add.wrap(v25,v26)
  v28:u64 = call(v11,v27) {"function":"qmodulec0_f39"}
  v29:u64 = const() {"value":0}
  v30:bool = compare.ne(v28,v29)
  branch v30 b4(v11,v12,v13,v25) b10(v11,v12,v13)
block b3(v14:readbuf,v15:mutbuf)
  v73:u64 = const() {"value":1}
  ret(v73)
block b4(v31:readbuf,v32:mutbuf,v33:u64,v34:u64)
  v39:u64 = const() {"value":4096}
  v40:u64 = const() {"value":160}
  v41:u64 = int.add.wrap(v39,v40)
  v42:u64 = call(v32,v41) {"function":"qmodulec0_f41"}
  v43:u64 = const() {"value":4}
  v44:bool = compare.ne(v42,v43)
  branch v44 b7(v31,v32,v33,v44) b6(v31,v32,v33,v34)
block b6(v45:readbuf,v46:mutbuf,v47:u64,v48:u64)
  v55:u64 = call(v45,v48) {"function":"qmodulec0_f39"}
  v56:u64 = const() {"value":0}
  v57:bool = compare.ne(v55,v56)
  jump b7(v45,v46,v47,v57)
block b7(v50:readbuf,v51:mutbuf,v52:u64,v54:bool)
  branch v54 b8(v50,v51) b10(v50,v51,v52)
block b8(v58:readbuf,v59:mutbuf)
  v66:u64 = const() {"value":0}
  ret(v66)
block b10(v67:readbuf,v68:mutbuf,v69:u64)
  v71:u64 = const() {"value":1}
  v72:u64 = int.add.wrap(v69,v71)
  jump b1(v67,v68,v72)
end
fn qmodulec0_f12(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = call(v0) {"function":"qmodulec0_f48"}
  v2:u64 = const() {"value":4}
  v3:u64 = call(v0,v2) {"function":"qmodulec0_f45"}
  v4:u64 = call(v0,v1,v3) {"function":"qmodulec0_f50"}
  v5:u64 = const() {"value":4096}
  v6:u64 = const() {"value":200}
  v7:u64 = int.add.wrap(v5,v6)
  v8:u64 = call(v0,v7) {"function":"qmodulec0_f41"}
  v9:u64 = call(v0,v8) {"function":"qmodulec0_f44"}
  v10:u64 = call(v0,v1,v9) {"function":"qmodulec0_f50"}
  v11:u64 = const() {"value":296}
  v12:u64 = int.add.wrap(v5,v11)
  v13:u64 = call(v0,v12) {"function":"qmodulec0_f41"}
  v14:u64 = call(v0,v1,v13) {"function":"qmodulec0_f50"}
  v15:u64 = const() {"value":304}
  v16:u64 = int.add.wrap(v5,v15)
  v17:u64 = call(v0,v16) {"function":"qmodulec0_f41"}
  v18:u64 = call(v0,v1,v17) {"function":"qmodulec0_f50"}
  v19:u64 = const() {"value":50}
  v20:u64 = call(v0,v2,v1,v19) {"function":"qmodulec0_f3"}
  ret(v20)
end
fn qmodulec0_f13(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  jump b1(v0,v1,v2)
block b1(v3:readbuf,v4:mutbuf,v5:u64)
  v6:u64 = const() {"value":4096}
  v7:u64 = const() {"value":264}
  v8:u64 = int.add.wrap(v6,v7)
  v9:u64 = call(v4,v8) {"function":"qmodulec0_f41"}
  v10:bool = compare.lt(v5,v9)
  branch v10 b2(v3,v4,v5) b3(v3,v4)
block b2(v11:readbuf,v12:mutbuf,v13:u64)
  v17:u64 = const() {"value":4096}
  v18:u64 = const() {"value":336}
  v19:u64 = int.add.wrap(v17,v18)
  v20:u64 = call(v12,v19) {"function":"qmodulec0_f41"}
  v21:u64 = const() {"value":16}
  v22:u64 = int.mul.wrap(v13,v21)
  v23:u64 = int.add.wrap(v20,v22)
  v24:u64 = call(v12,v23) {"function":"qmodulec0_f41"}
  v25:u64 = const() {"value":0}
  v26:bool = compare.ne(v24,v25)
  branch v26 b4(v11,v12,v13,v23,v24) b10(v11,v12,v13)
block b3(v14:readbuf,v15:mutbuf)
  v79:u64 = const() {"value":1}
  ret(v79)
block b4(v27:readbuf,v28:mutbuf,v29:u64,v30:u64,v31:u64)
  v37:u64 = call(v27,v31) {"function":"qmodulec0_f18"}
  v38:u64 = const() {"value":0}
  v39:bool = compare.eq(v37,v38)
  branch v39 b7(v27,v28,v29,v39) b6(v27,v28,v29,v30,v31)
block b6(v40:readbuf,v41:mutbuf,v42:u64,v43:u64,v44:u64)
  v52:u64 = const() {"value":8}
  v53:u64 = int.add.wrap(v43,v52)
  v54:u64 = call(v41,v53) {"function":"qmodulec0_f41"}
  v55:u64 = call(v44) {"function":"qmodulec0_f17"}
  v56:u64 = const() {"value":152}
  v57:u64 = int.add.wrap(v55,v56)
  v58:u64 = call(v40,v57) {"function":"qmodulec0_f39"}
  v59:bool = compare.ge(v54,v58)
  jump b7(v40,v41,v42,v59)
block b7(v46:readbuf,v47:mutbuf,v48:u64,v51:bool)
  branch v51 b8(v46,v47) b10(v46,v47,v48)
block b8(v60:readbuf,v61:mutbuf)
  v70:u64 = call(v61) {"function":"qmodulec0_f38"}
  v71:u64 = const() {"value":0}
  ret(v71)
block b10(v72:readbuf,v73:mutbuf,v74:u64)
  v77:u64 = const() {"value":1}
  v78:u64 = int.add.wrap(v74,v77)
  jump b1(v72,v73,v78)
end
fn qmodulec0_f14(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"qmodulec0_f19"}
  v3:u64 = const() {"value":5}
  v4:bool = compare.ne(v2,v3)
  branch v4 b1(v0) b2(v0,v1)
block b1(v5:mutbuf)
  v9:u64 = const() {"value":0}
  ret(v9)
block b2(v7:mutbuf,v8:u64)
  v10:u64 = const() {"value":0}
  v11:u64 = const() {"value":24}
  v12:u64 = int.add.wrap(v8,v11)
  jump b3(v7,v8,v10,v12,v10,v10)
block b3(v13:mutbuf,v14:u64,v15:u64,v16:u64,v17:u64,v18:u64)
  v19:u64 = call(v13,v14) {"function":"qmodulec0_f21"}
  v20:bool = compare.lt(v15,v19)
  branch v20 b4(v13,v14,v15,v16,v17,v18) b5(v13,v18)
block b4(v21:mutbuf,v22:u64,v23:u64,v24:u64,v25:u64,v26:u64)
  v33:u64 = call(v21,v24) {"function":"qmodulec0_f36"}
  v34:u64 = const() {"value":0}
  v35:bool = compare.eq(v33,v34)
  branch v35 b6(v21) b7(v21,v22,v23,v24,v25,v26,v33)
block b5(v27:mutbuf,v32:u64)
  v59:u64 = const() {"value":0}
  v60:bool = compare.eq(v32,v59)
  v61:u64 = const() {"value":1}
  v62:u64 = select(v60,v61,v59)
  ret(v62)
block b6(v36:mutbuf)
  v50:u64 = const() {"value":0}
  ret(v50)
block b7(v43:mutbuf,v44:u64,v45:u64,v46:u64,v47:u64,v48:u64,v49:u64)
  v51:u64 = bit.and(v47,v49)
  v52:u64 = const() {"value":0}
  v53:bool = compare.ne(v51,v52)
  v54:u64 = const() {"value":1}
  v55:u64 = select(v53,v54,v48)
  v56:u64 = bit.or(v47,v49)
  v57:u64 = call(v43,v46) {"function":"qmodulec0_f22"}
  v58:u64 = int.add.wrap(v45,v54)
  jump b3(v43,v44,v58,v57,v56,v55)
end
fn qmodulec0_f15(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = call(v0) {"function":"qmodulec0_f48"}
  v2:u64 = const() {"value":4096}
  v3:u64 = const() {"value":232}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = call(v0,v4) {"function":"qmodulec0_f41"}
  v6:u64 = call(v0,v5) {"function":"qmodulec0_f44"}
  v7:u64 = call(v0,v1,v6) {"function":"qmodulec0_f50"}
  v8:u64 = const() {"value":296}
  v9:u64 = int.add.wrap(v2,v8)
  v10:u64 = call(v0,v9) {"function":"qmodulec0_f41"}
  v11:u64 = call(v0,v1,v10) {"function":"qmodulec0_f50"}
  v12:u64 = const() {"value":304}
  v13:u64 = int.add.wrap(v2,v12)
  v14:u64 = call(v0,v13) {"function":"qmodulec0_f41"}
  v15:u64 = call(v0,v1,v14) {"function":"qmodulec0_f50"}
  v16:u64 = const() {"value":200}
  v17:u64 = int.add.wrap(v2,v16)
  v18:u64 = call(v0,v17) {"function":"qmodulec0_f41"}
  v19:u64 = call(v0,v18) {"function":"qmodulec0_f44"}
  v20:u64 = call(v0,v1,v19) {"function":"qmodulec0_f50"}
  v21:u64 = const() {"value":208}
  v22:u64 = int.add.wrap(v2,v21)
  v23:u64 = call(v0,v22) {"function":"qmodulec0_f41"}
  v24:u64 = call(v0,v23,v1) {"function":"qmodulec0_f50"}
  v25:u64 = const() {"value":224}
  v26:u64 = int.add.wrap(v2,v25)
  v27:u64 = call(v0,v26) {"function":"qmodulec0_f41"}
  v28:u64 = const() {"value":2047}
  v29:u64 = const() {"value":1}
  v30:u64 = call(v0,v27,v28,v5,v29) {"function":"qmodulec0_f33"}
  v31:u64 = const() {"value":0}
  ret(v31)
end
fn qmodulec0_f16(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":4096}
  v2:u64 = const() {"value":320}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = call(v0,v3) {"function":"qmodulec0_f41"}
  v5:u64 = call(v0,v4) {"function":"qmodulec0_f22"}
  v6:u64 = call(v0,v3,v5) {"function":"qmodulec0_f40"}
  v7:u64 = const() {"value":328}
  v8:u64 = int.add.wrap(v1,v7)
  v9:u64 = call(v0,v8) {"function":"qmodulec0_f41"}
  v10:u64 = const() {"value":1}
  v11:u64 = int.sub.wrap(v9,v10)
  v12:u64 = call(v0,v8,v11) {"function":"qmodulec0_f40"}
  v13:u64 = const() {"value":120}
  v14:u64 = int.add.wrap(v1,v13)
  v15:u64 = const() {"value":80}
  v16:u64 = call(v0,v14,v15) {"function":"qmodulec0_f40"}
  v17:u64 = const() {"value":0}
  ret(v17)
end
fn qmodulec0_f17(v0:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  v1:u64 = const() {"value":100728832}
  v2:u64 = const() {"value":1}
  v3:u64 = int.sub.wrap(v0,v2)
  v4:u64 = const() {"value":40960}
  v5:u64 = int.mul.wrap(v3,v4)
  v6:u64 = int.add.wrap(v1,v5)
  ret(v6)
end
fn qmodulec0_f18(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:bool = compare.eq(v1,v2)
  branch v3 b2(v0,v1,v3) b1(v0,v1)
block b1(v4:readbuf,v5:u64)
  v10:u64 = const() {"value":100663296}
  v11:u64 = const() {"value":16}
  v12:u64 = int.add.wrap(v10,v11)
  v13:u64 = call(v4,v12) {"function":"qmodulec0_f39"}
  v14:bool = compare.gt(v5,v13)
  jump b2(v4,v5,v14)
block b2(v7:readbuf,v8:u64,v9:bool)
  branch v9 b4(v7,v8,v9) b3(v7,v8)
block b3(v15:readbuf,v16:u64)
  v21:u64 = const() {"value":144}
  v22:bool = compare.gt(v16,v21)
  jump b4(v15,v16,v22)
block b4(v18:readbuf,v19:u64,v20:bool)
  branch v20 b5(v18) b6(v18,v19)
block b5(v23:readbuf)
  v27:u64 = const() {"value":0}
  ret(v27)
block b6(v25:readbuf,v26:u64)
  v28:u64 = call(v26) {"function":"qmodulec0_f17"}
  v29:u64 = const() {"value":37872}
  v30:u64 = int.add.wrap(v28,v29)
  v31:u64 = call(v25,v30) {"function":"qmodulec0_f39"}
  v32:u64 = const() {"value":1}
  v33:bool = compare.eq(v31,v32)
  v34:u64 = const() {"value":0}
  v35:u64 = select(v33,v32,v34)
  ret(v35)
end
fn qmodulec0_f19(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":18446744073709551615}
  v3:bool = compare.eq(v1,v2)
  branch v3 b1(v0) b2(v0,v1)
block b1(v4:mutbuf)
  v8:u64 = const() {"value":18446744073709551615}
  ret(v8)
block b2(v6:mutbuf,v7:u64)
  v9:u64 = call(v6,v7) {"function":"qmodulec0_f41"}
  ret(v9)
end
fn qmodulec0_f20(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":18446744073709551615}
  v3:bool = compare.eq(v1,v2)
  branch v3 b1(v0) b2(v0,v1)
block b1(v4:mutbuf)
  v8:u64 = const() {"value":0}
  ret(v8)
block b2(v6:mutbuf,v7:u64)
  v9:u64 = const() {"value":8}
  v10:u64 = int.add.wrap(v7,v9)
  v11:u64 = call(v6,v10) {"function":"qmodulec0_f41"}
  ret(v11)
end
fn qmodulec0_f21(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"qmodulec0_f19"}
  v3:u64 = const() {"value":5}
  v4:bool = compare.ne(v2,v3)
  branch v4 b1(v0,v1) b2(v0,v1,v4)
block b1(v5:mutbuf,v6:u64)
  v11:u64 = call(v5,v6) {"function":"qmodulec0_f19"}
  v12:u64 = const() {"value":6}
  v13:bool = compare.ne(v11,v12)
  jump b2(v5,v6,v13)
block b2(v8:mutbuf,v9:u64,v10:bool)
  branch v10 b3(v8) b4(v8,v9)
block b3(v14:mutbuf)
  v18:u64 = const() {"value":0}
  ret(v18)
block b4(v16:mutbuf,v17:u64)
  v19:u64 = const() {"value":16}
  v20:u64 = int.add.wrap(v17,v19)
  v21:u64 = call(v16,v20) {"function":"qmodulec0_f41"}
  ret(v21)
end
fn qmodulec0_f22(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":16}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = call(v0,v1) {"function":"qmodulec0_f20"}
  v5:u64 = int.add.wrap(v3,v4)
  ret(v5)
end
fn qmodulec0_f23(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0,v1) {"function":"qmodulec0_f21"}
  v4:bool = compare.ge(v2,v3)
  branch v4 b1(v0) b2(v0,v1,v2)
block b1(v5:mutbuf)
  v11:u64 = const() {"value":18446744073709551615}
  ret(v11)
block b2(v8:mutbuf,v9:u64,v10:u64)
  v12:u64 = const() {"value":24}
  v13:u64 = int.add.wrap(v9,v12)
  v14:u64 = const() {"value":0}
  jump b3(v8,v10,v13,v14)
block b3(v15:mutbuf,v17:u64,v18:u64,v19:u64)
  v20:bool = compare.lt(v19,v17)
  branch v20 b4(v15,v17,v18,v19) b5(v15,v18)
block b4(v21:mutbuf,v23:u64,v24:u64,v25:u64)
  v31:u64 = call(v21,v24) {"function":"qmodulec0_f22"}
  v32:u64 = const() {"value":1}
  v33:u64 = int.add.wrap(v25,v32)
  jump b3(v21,v23,v31,v33)
block b5(v26:mutbuf,v29:u64)
  ret(v29)
end
fn qmodulec0_f24(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0,v1) {"function":"qmodulec0_f19"}
  v4:u64 = const() {"value":6}
  v5:bool = compare.ne(v3,v4)
  branch v5 b1(v0) b2(v0,v1,v2)
block b1(v6:mutbuf)
  v12:u64 = const() {"value":18446744073709551615}
  ret(v12)
block b2(v9:mutbuf,v10:u64,v11:u64)
  v13:u64 = const() {"value":24}
  v14:u64 = int.add.wrap(v10,v13)
  v15:u64 = const() {"value":0}
  jump b3(v9,v10,v11,v14,v15)
block b3(v16:mutbuf,v17:u64,v18:u64,v19:u64,v20:u64)
  v21:u64 = call(v16,v17) {"function":"qmodulec0_f21"}
  v22:bool = compare.lt(v20,v21)
  branch v22 b4(v16,v17,v18,v19,v20) b5(v16)
block b4(v23:mutbuf,v24:u64,v25:u64,v26:u64,v27:u64)
  v33:u64 = call(v23,v26) {"function":"qmodulec0_f22"}
  v34:u64 = call(v23,v26) {"function":"qmodulec0_f34"}
  v35:bool = compare.eq(v34,v25)
  branch v35 b6(v23,v33) b7(v23,v24,v25,v27,v33)
block b5(v28:mutbuf)
  v51:u64 = const() {"value":18446744073709551615}
  ret(v51)
block b6(v36:mutbuf,v41:u64)
  ret(v41)
block b7(v42:mutbuf,v43:u64,v44:u64,v46:u64,v47:u64)
  v48:u64 = call(v42,v47) {"function":"qmodulec0_f22"}
  v49:u64 = const() {"value":1}
  v50:u64 = int.add.wrap(v46,v49)
  jump b3(v42,v43,v44,v48,v50)
end
fn qmodulec0_f25(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0,v1) {"function":"qmodulec0_f19"}
  v4:u64 = const() {"value":6}
  v5:bool = compare.ne(v3,v4)
  branch v5 b1(v0) b2(v0,v1,v2)
block b1(v6:mutbuf)
  v12:u64 = const() {"value":0}
  ret(v12)
block b2(v9:mutbuf,v10:u64,v11:u64)
  v13:u64 = const() {"value":24}
  v14:u64 = int.add.wrap(v10,v13)
  v15:u64 = const() {"value":0}
  jump b3(v9,v10,v11,v14,v15,v15)
block b3(v16:mutbuf,v17:u64,v18:u64,v19:u64,v20:u64,v21:u64)
  v22:u64 = call(v16,v17) {"function":"qmodulec0_f21"}
  v23:bool = compare.lt(v20,v22)
  branch v23 b4(v16,v17,v18,v19,v20,v21) b5(v16,v18,v21)
block b4(v24:mutbuf,v25:u64,v26:u64,v27:u64,v28:u64,v29:u64)
  v36:u64 = call(v24,v27) {"function":"qmodulec0_f34"}
  v37:u64 = const() {"value":0}
  v38:bool = compare.eq(v36,v37)
  v39:u64 = bit.and(v36,v26)
  v40:bool = compare.eq(v39,v37)
  v41:bool = bool.or(v38,v40)
  v42:u64 = bit.and(v36,v29)
  v43:bool = compare.ne(v42,v37)
  v44:bool = bool.or(v41,v43)
  branch v44 b6(v24) b7(v24,v25,v26,v27,v28,v29,v36)
block b5(v30:mutbuf,v32:u64,v35:u64)
  v65:bool = compare.eq(v35,v32)
  v66:u64 = const() {"value":1}
  v67:u64 = const() {"value":0}
  v68:u64 = select(v65,v66,v67)
  ret(v68)
block b6(v45:mutbuf)
  v59:u64 = const() {"value":0}
  ret(v59)
block b7(v52:mutbuf,v53:u64,v54:u64,v55:u64,v56:u64,v57:u64,v58:u64)
  v60:u64 = bit.or(v57,v58)
  v61:u64 = call(v52,v55) {"function":"qmodulec0_f22"}
  v62:u64 = call(v52,v61) {"function":"qmodulec0_f22"}
  v63:u64 = const() {"value":1}
  v64:u64 = int.add.wrap(v56,v63)
  jump b3(v52,v53,v54,v62,v64,v60)
end
fn qmodulec0_f26(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64)
  v6:u64 = call(v0,v1) {"function":"qmodulec0_f19"}
  v7:u64 = const() {"value":4}
  v8:bool = compare.ne(v6,v7)
  branch v8 b2(v0,v1,v2,v3,v4,v5,v8) b1(v0,v1,v2,v3,v4,v5)
block b1(v9:mutbuf,v10:u64,v11:u64,v12:u64,v13:u64,v14:u64)
  v23:u64 = call(v9,v10) {"function":"qmodulec0_f20"}
  v24:bool = compare.ne(v23,v11)
  jump b2(v9,v10,v11,v12,v13,v14,v24)
block b2(v16:mutbuf,v17:u64,v18:u64,v19:u64,v20:u64,v21:u64,v22:bool)
  branch v22 b3(v16) b4(v16,v17,v18,v19,v20,v21)
block b3(v25:mutbuf)
  v37:u64 = const() {"value":0}
  ret(v37)
block b4(v31:mutbuf,v32:u64,v33:u64,v34:u64,v35:u64,v36:u64)
  v38:u64 = call(v31,v32,v33,v34,v35,v36) {"function":"qmodulec0_f27"}
  ret(v38)
end
fn qmodulec0_f27(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64)
  v6:u64 = call(v0,v1) {"function":"qmodulec0_f19"}
  v7:u64 = const() {"value":4}
  v8:bool = compare.ne(v6,v7)
  branch v8 b2(v0,v1,v2,v3,v4,v5,v8) b1(v0,v1,v2,v3,v4,v5)
block b1(v9:mutbuf,v10:u64,v11:u64,v12:u64,v13:u64,v14:u64)
  v23:u64 = call(v9,v10) {"function":"qmodulec0_f20"}
  v24:bool = compare.lt(v23,v11)
  jump b2(v9,v10,v11,v12,v13,v14,v24)
block b2(v16:mutbuf,v17:u64,v18:u64,v19:u64,v20:u64,v21:u64,v22:bool)
  branch v22 b3(v16) b4(v16,v17,v18,v19,v20,v21)
block b3(v25:mutbuf)
  v37:u64 = const() {"value":0}
  ret(v37)
block b4(v31:mutbuf,v32:u64,v33:u64,v34:u64,v35:u64,v36:u64)
  v38:u64 = const() {"value":0}
  jump b5(v31,v32,v33,v34,v35,v36,v38)
block b5(v39:mutbuf,v40:u64,v41:u64,v42:u64,v43:u64,v44:u64,v45:u64)
  v46:bool = compare.lt(v45,v41)
  branch v46 b6(v39,v40,v41,v42,v43,v44,v45) b7(v39)
block b6(v47:mutbuf,v48:u64,v49:u64,v50:u64,v51:u64,v52:u64,v53:u64)
  v61:u64 = const() {"value":8}
  v62:u64 = int.mul.wrap(v53,v61)
  v63:bool = compare.ge(v53,v61)
  branch v63 b8(v47,v48,v49,v50,v51,v52,v53) b10(v47,v48,v49,v50,v51,v52,v53,v50,v62)
block b7(v54:mutbuf)
  v158:u64 = const() {"value":1}
  ret(v158)
block b8(v64:mutbuf,v65:u64,v66:u64,v67:u64,v68:u64,v69:u64,v70:u64)
  v82:u64 = const() {"value":8}
  v83:u64 = int.sub.wrap(v70,v82)
  v84:u64 = int.mul.wrap(v83,v82)
  jump b10(v64,v65,v66,v67,v68,v69,v70,v68,v84)
block b10(v85:mutbuf,v86:u64,v87:u64,v88:u64,v89:u64,v90:u64,v91:u64,v92:u64,v93:u64)
  v94:u64 = const() {"value":16}
  v95:bool = compare.ge(v91,v94)
  branch v95 b11(v85,v86,v87,v88,v89,v90,v91) b13(v85,v86,v87,v88,v89,v90,v91,v92,v93)
block b11(v96:mutbuf,v97:u64,v98:u64,v99:u64,v100:u64,v101:u64,v102:u64)
  v114:u64 = const() {"value":16}
  v115:u64 = int.sub.wrap(v102,v114)
  v116:u64 = const() {"value":8}
  v117:u64 = int.mul.wrap(v115,v116)
  jump b13(v96,v97,v98,v99,v100,v101,v102,v101,v117)
block b13(v118:mutbuf,v119:u64,v120:u64,v121:u64,v122:u64,v123:u64,v124:u64,v125:u64,v126:u64)
  v127:u64 = const() {"value":16}
  v128:u64 = int.add.wrap(v119,v127)
  v129:u64 = int.add.wrap(v128,v124)
  v130:usize = int.cast(v129) {"mode":"wrap"}
  v131:u8 = buffer.load(v118,v130)
  v132:u64 = int.cast(v131) {"mode":"wrap"}
  v133:u64 = int.shr.checked(v125,v126)
  v134:u64 = const() {"value":255}
  v135:u64 = bit.and(v133,v134)
  v136:bool = compare.ne(v132,v135)
  branch v136 b14(v118) b15(v118,v119,v120,v121,v122,v123,v124)
block b14(v137:mutbuf)
  v155:u64 = const() {"value":0}
  ret(v155)
block b15(v146:mutbuf,v147:u64,v148:u64,v149:u64,v150:u64,v151:u64,v152:u64)
  v156:u64 = const() {"value":1}
  v157:u64 = int.add.wrap(v152,v156)
  jump b5(v146,v147,v148,v149,v150,v151,v157)
end
fn qmodulec0_f28(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0,v1) {"function":"qmodulec0_f19"}
  v4:u64 = const() {"value":4}
  v5:bool = compare.ne(v3,v4)
  branch v5 b2(v0,v1,v2,v5) b1(v0,v1,v2)
block b1(v6:mutbuf,v7:u64,v8:u64)
  v14:u64 = call(v6,v8) {"function":"qmodulec0_f19"}
  v15:u64 = const() {"value":4}
  v16:bool = compare.ne(v14,v15)
  jump b2(v6,v7,v8,v16)
block b2(v10:mutbuf,v11:u64,v12:u64,v13:bool)
  branch v13 b4(v10,v11,v12,v13) b3(v10,v11,v12)
block b3(v17:mutbuf,v18:u64,v19:u64)
  v25:u64 = call(v17,v18) {"function":"qmodulec0_f20"}
  v26:u64 = call(v17,v19) {"function":"qmodulec0_f20"}
  v27:bool = compare.ne(v25,v26)
  jump b4(v17,v18,v19,v27)
block b4(v21:mutbuf,v22:u64,v23:u64,v24:bool)
  branch v24 b5(v21) b6(v21,v22,v23)
block b5(v28:mutbuf)
  v34:u64 = const() {"value":0}
  ret(v34)
block b6(v31:mutbuf,v32:u64,v33:u64)
  v35:u64 = const() {"value":0}
  jump b7(v31,v32,v33,v35)
block b7(v36:mutbuf,v37:u64,v38:u64,v39:u64)
  v40:u64 = call(v36,v37) {"function":"qmodulec0_f20"}
  v41:bool = compare.lt(v39,v40)
  branch v41 b8(v36,v37,v38,v39) b9(v36)
block b8(v42:mutbuf,v43:u64,v44:u64,v45:u64)
  v50:u64 = const() {"value":16}
  v51:u64 = int.add.wrap(v43,v50)
  v52:u64 = int.add.wrap(v51,v45)
  v53:usize = int.cast(v52) {"mode":"wrap"}
  v54:u8 = buffer.load(v42,v53)
  v55:u64 = int.cast(v54) {"mode":"wrap"}
  v56:u64 = int.add.wrap(v44,v50)
  v57:u64 = int.add.wrap(v56,v45)
  v58:usize = int.cast(v57) {"mode":"wrap"}
  v59:u8 = buffer.load(v42,v58)
  v60:u64 = int.cast(v59) {"mode":"wrap"}
  v61:bool = compare.ne(v55,v60)
  branch v61 b10(v42) b11(v42,v43,v44,v45)
block b9(v46:mutbuf)
  v73:u64 = const() {"value":1}
  ret(v73)
block b10(v62:mutbuf)
  v70:u64 = const() {"value":0}
  ret(v70)
block b11(v66:mutbuf,v67:u64,v68:u64,v69:u64)
  v71:u64 = const() {"value":1}
  v72:u64 = int.add.wrap(v69,v71)
  jump b7(v66,v67,v68,v72)
end
fn qmodulec0_f29(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"qmodulec0_f19"}
  v3:u64 = const() {"value":4}
  v4:bool = compare.ne(v2,v3)
  branch v4 b2(v0,v1,v4) b1(v0,v1)
block b1(v5:mutbuf,v6:u64)
  v11:u64 = call(v5,v6) {"function":"qmodulec0_f20"}
  v12:u64 = const() {"value":0}
  v13:bool = compare.eq(v11,v12)
  jump b2(v5,v6,v13)
block b2(v8:mutbuf,v9:u64,v10:bool)
  branch v10 b4(v8,v9,v10) b3(v8,v9)
block b3(v14:mutbuf,v15:u64)
  v20:u64 = call(v14,v15) {"function":"qmodulec0_f20"}
  v21:u64 = const() {"value":128}
  v22:bool = compare.gt(v20,v21)
  jump b4(v14,v15,v22)
block b4(v17:mutbuf,v18:u64,v19:bool)
  branch v19 b5(v17) b6(v17,v18)
block b5(v23:mutbuf)
  v27:u64 = const() {"value":1}
  ret(v27)
block b6(v25:mutbuf,v26:u64)
  v28:u64 = const() {"value":0}
  jump b7(v25,v26,v28)
block b7(v29:mutbuf,v30:u64,v31:u64)
  v32:u64 = call(v29,v30) {"function":"qmodulec0_f20"}
  v33:bool = compare.lt(v31,v32)
  branch v33 b8(v29,v30,v31) b9(v29,v30)
block b8(v34:mutbuf,v35:u64,v36:u64)
  v40:u64 = const() {"value":16}
  v41:u64 = int.add.wrap(v35,v40)
  v42:u64 = int.add.wrap(v41,v36)
  v43:usize = int.cast(v42) {"mode":"wrap"}
  v44:u8 = buffer.load(v34,v43)
  v45:u64 = int.cast(v44) {"mode":"wrap"}
  v46:u64 = const() {"value":65}
  v47:bool = compare.lt(v45,v46)
  v48:u64 = const() {"value":90}
  v49:bool = compare.gt(v45,v48)
  v50:bool = bool.or(v47,v49)
  v51:u64 = const() {"value":97}
  v52:bool = compare.lt(v45,v51)
  v53:u64 = const() {"value":122}
  v54:bool = compare.gt(v45,v53)
  v55:bool = bool.or(v52,v54)
  v56:bool = bool.and(v50,v55)
  v57:u64 = const() {"value":95}
  v58:bool = compare.ne(v45,v57)
  v59:bool = bool.and(v56,v58)
  branch v59 b10(v34,v35,v36,v45) b14(v34,v35,v36)
block b9(v37:mutbuf,v38:u64)
  v91:u64 = const() {"value":6}
  v92:u64 = const() {"value":104871984914271}
  v93:u64 = const() {"value":0}
  v94:u64 = call(v37,v38,v91,v92,v93,v93) {"function":"qmodulec0_f27"}
  v95:bool = compare.ne(v94,v93)
  branch v95 b15(v37) b16(v37,v38)
block b10(v60:mutbuf,v61:u64,v62:u64,v63:u64)
  v68:u64 = const() {"value":0}
  v69:bool = compare.eq(v62,v68)
  v70:u64 = const() {"value":48}
  v71:bool = compare.lt(v63,v70)
  v72:bool = bool.or(v69,v71)
  v73:u64 = const() {"value":57}
  v74:bool = compare.gt(v63,v73)
  v75:bool = bool.or(v72,v74)
  branch v75 b12(v60) b14(v60,v61,v62)
block b12(v76:mutbuf)
  v84:u64 = const() {"value":1}
  ret(v84)
block b14(v85:mutbuf,v86:u64,v87:u64)
  v89:u64 = const() {"value":1}
  v90:u64 = int.add.wrap(v87,v89)
  jump b7(v85,v86,v90)
block b15(v96:mutbuf)
  v102:u64 = const() {"value":1}
  ret(v102)
block b16(v99:mutbuf,v100:u64)
  v103:u64 = const() {"value":11}
  v104:u64 = const() {"value":7958535042260087400}
  v105:u64 = const() {"value":6253665}
  v106:u64 = const() {"value":0}
  v107:u64 = call(v99,v100,v103,v104,v105,v106) {"function":"qmodulec0_f27"}
  v108:bool = compare.ne(v107,v106)
  v109:u64 = const() {"value":2}
  v110:u64 = select(v108,v109,v106)
  ret(v110)
end
fn qmodulec0_f30(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":14695981039346656037}
  v3:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3)
block b1(v4:mutbuf,v5:u64,v6:u64,v7:u64)
  v8:u64 = call(v4,v5) {"function":"qmodulec0_f20"}
  v9:bool = compare.lt(v7,v8)
  branch v9 b2(v4,v5,v6,v7) b3(v4,v6)
block b2(v10:mutbuf,v11:u64,v12:u64,v13:u64)
  v18:u64 = const() {"value":16}
  v19:u64 = int.add.wrap(v11,v18)
  v20:u64 = int.add.wrap(v19,v13)
  v21:usize = int.cast(v20) {"mode":"wrap"}
  v22:u8 = buffer.load(v10,v21)
  v23:u64 = int.cast(v22) {"mode":"wrap"}
  v24:u64 = bit.xor(v12,v23)
  v25:u64 = const() {"value":1099511628211}
  v26:u64 = int.mul.wrap(v24,v25)
  v27:u64 = const() {"value":1}
  v28:u64 = int.add.wrap(v13,v27)
  jump b1(v10,v11,v26,v28)
block b3(v14:mutbuf,v16:u64)
  ret(v16)
end
fn qmodulec0_f31(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = call(v0,v3) {"function":"qmodulec0_f30"}
  v5:u64 = bit.and(v4,v2)
  jump b1(v0,v1,v2,v3,v5)
block b1(v6:mutbuf,v7:u64,v8:u64,v9:u64,v10:u64)
  v11:u64 = const() {"value":16}
  v12:u64 = int.mul.wrap(v10,v11)
  v13:u64 = int.add.wrap(v7,v12)
  v14:u64 = call(v6,v13) {"function":"qmodulec0_f41"}
  v15:u64 = const() {"value":0}
  v16:bool = compare.ne(v14,v15)
  branch v16 b2(v6,v7,v8,v9,v10) b3(v6,v7,v10)
block b2(v17:mutbuf,v18:u64,v19:u64,v20:u64,v21:u64)
  v27:u64 = const() {"value":16}
  v28:u64 = int.mul.wrap(v21,v27)
  v29:u64 = int.add.wrap(v18,v28)
  v30:u64 = call(v17,v29) {"function":"qmodulec0_f41"}
  v31:u64 = call(v17,v30,v20) {"function":"qmodulec0_f28"}
  v32:u64 = const() {"value":0}
  v33:bool = compare.ne(v31,v32)
  branch v33 b4(v17,v18,v21) b5(v17,v18,v19,v20,v21)
block b3(v22:mutbuf,v23:u64,v26:u64)
  v50:u64 = const() {"value":16}
  v51:u64 = int.mul.wrap(v26,v50)
  v52:u64 = int.add.wrap(v23,v51)
  ret(v52)
block b4(v34:mutbuf,v35:u64,v38:u64)
  v44:u64 = const() {"value":16}
  v45:u64 = int.mul.wrap(v38,v44)
  v46:u64 = int.add.wrap(v35,v45)
  ret(v46)
block b5(v39:mutbuf,v40:u64,v41:u64,v42:u64,v43:u64)
  v47:u64 = const() {"value":1}
  v48:u64 = int.add.wrap(v43,v47)
  v49:u64 = bit.and(v48,v41)
  jump b1(v39,v40,v41,v42,v49)
end
fn qmodulec0_f32(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = call(v0,v1,v2,v3) {"function":"qmodulec0_f31"}
  v5:u64 = const() {"value":8}
  v6:u64 = int.add.wrap(v4,v5)
  v7:u64 = call(v0,v6) {"function":"qmodulec0_f41"}
  ret(v7)
end
fn qmodulec0_f33(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64)
  v5:u64 = call(v0,v1,v2,v3) {"function":"qmodulec0_f31"}
  v6:u64 = call(v0,v5,v3) {"function":"qmodulec0_f40"}
  v7:u64 = const() {"value":8}
  v8:u64 = int.add.wrap(v5,v7)
  v9:u64 = call(v0,v8,v4) {"function":"qmodulec0_f40"}
  v10:u64 = const() {"value":0}
  ret(v10)
end
fn qmodulec0_f34(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":6}
  v3:u64 = const() {"value":107122480669555}
  v4:u64 = const() {"value":0}
  v5:u64 = call(v0,v1,v2,v3,v4,v4) {"function":"qmodulec0_f26"}
  v6:bool = compare.ne(v5,v4)
  branch v6 b1(v0) b2(v0,v1)
block b1(v7:mutbuf)
  v11:u64 = const() {"value":1}
  ret(v11)
block b2(v9:mutbuf,v10:u64)
  v12:u64 = const() {"value":6}
  v13:u64 = const() {"value":111516500389741}
  v14:u64 = const() {"value":0}
  v15:u64 = call(v9,v10,v12,v13,v14,v14) {"function":"qmodulec0_f26"}
  v16:bool = compare.ne(v15,v14)
  branch v16 b3(v9) b4(v9,v10)
block b3(v17:mutbuf)
  v21:u64 = const() {"value":2}
  ret(v21)
block b4(v19:mutbuf,v20:u64)
  v22:u64 = const() {"value":5}
  v23:u64 = const() {"value":495623108980}
  v24:u64 = const() {"value":0}
  v25:u64 = call(v19,v20,v22,v23,v24,v24) {"function":"qmodulec0_f26"}
  v26:bool = compare.ne(v25,v24)
  branch v26 b5(v19) b6(v19,v20)
block b5(v27:mutbuf)
  v31:u64 = const() {"value":4}
  ret(v31)
block b6(v29:mutbuf,v30:u64)
  v32:u64 = const() {"value":9}
  v33:u64 = const() {"value":7957695015192261990}
  v34:u64 = const() {"value":115}
  v35:u64 = const() {"value":0}
  v36:u64 = call(v29,v30,v32,v33,v34,v35) {"function":"qmodulec0_f26"}
  v37:bool = compare.ne(v36,v35)
  branch v37 b7(v29) b8(v29,v30)
block b7(v38:mutbuf)
  v42:u64 = const() {"value":8}
  ret(v42)
block b8(v40:mutbuf,v41:u64)
  v43:u64 = const() {"value":4}
  v44:u64 = const() {"value":1701667182}
  v45:u64 = const() {"value":0}
  v46:u64 = call(v40,v41,v43,v44,v45,v45) {"function":"qmodulec0_f26"}
  v47:bool = compare.ne(v46,v45)
  branch v47 b9(v40) b10(v40,v41)
block b9(v48:mutbuf)
  v52:u64 = const() {"value":16}
  ret(v52)
block b10(v50:mutbuf,v51:u64)
  v53:u64 = const() {"value":6}
  v54:u64 = const() {"value":126913623515504}
  v55:u64 = const() {"value":0}
  v56:u64 = call(v50,v51,v53,v54,v55,v55) {"function":"qmodulec0_f26"}
  v57:bool = compare.ne(v56,v55)
  branch v57 b11(v50) b12(v50,v51)
block b11(v58:mutbuf)
  v62:u64 = const() {"value":32}
  ret(v62)
block b12(v60:mutbuf,v61:u64)
  v63:u64 = const() {"value":7}
  v64:u64 = const() {"value":32491060197614962}
  v65:u64 = const() {"value":0}
  v66:u64 = call(v60,v61,v63,v64,v65,v65) {"function":"qmodulec0_f26"}
  v67:bool = compare.ne(v66,v65)
  branch v67 b13(v60) b14(v60,v61)
block b13(v68:mutbuf)
  v72:u64 = const() {"value":64}
  ret(v72)
block b14(v70:mutbuf,v71:u64)
  v73:u64 = const() {"value":7}
  v74:u64 = const() {"value":32497592573519461}
  v75:u64 = const() {"value":0}
  v76:u64 = call(v70,v71,v73,v74,v75,v75) {"function":"qmodulec0_f26"}
  v77:bool = compare.ne(v76,v75)
  branch v77 b15(v70) b16(v70,v71)
block b15(v78:mutbuf)
  v82:u64 = const() {"value":128}
  ret(v82)
block b16(v80:mutbuf,v81:u64)
  v83:u64 = const() {"value":5}
  v84:u64 = const() {"value":521611275877}
  v85:u64 = const() {"value":0}
  v86:u64 = call(v80,v81,v83,v84,v85,v85) {"function":"qmodulec0_f26"}
  v87:bool = compare.ne(v86,v85)
  branch v87 b17(v80) b18(v80,v81)
block b17(v88:mutbuf)
  v92:u64 = const() {"value":256}
  ret(v92)
block b18(v90:mutbuf,v91:u64)
  v93:u64 = const() {"value":6}
  v94:u64 = const() {"value":126905066941538}
  v95:u64 = const() {"value":0}
  v96:u64 = call(v90,v91,v93,v94,v95,v95) {"function":"qmodulec0_f26"}
  v97:bool = compare.ne(v96,v95)
  branch v97 b19(v90) b20(v90,v91)
block b19(v98:mutbuf)
  v102:u64 = const() {"value":512}
  ret(v102)
block b20(v100:mutbuf,v101:u64)
  v103:u64 = const() {"value":12}
  v104:u64 = const() {"value":7809081716759618930}
  v105:u64 = const() {"value":1936613743}
  v106:u64 = const() {"value":0}
  v107:u64 = call(v100,v101,v103,v104,v105,v106) {"function":"qmodulec0_f26"}
  v108:bool = compare.ne(v107,v106)
  branch v108 b21(v100) b22(v100,v101)
block b21(v109:mutbuf)
  v113:u64 = const() {"value":1024}
  ret(v113)
block b22(v111:mutbuf,v112:u64)
  v114:u64 = const() {"value":4}
  v115:u64 = const() {"value":1684957547}
  v116:u64 = const() {"value":0}
  v117:u64 = call(v111,v112,v114,v115,v116,v116) {"function":"qmodulec0_f26"}
  v118:bool = compare.ne(v117,v116)
  v119:u64 = const() {"value":2048}
  v120:u64 = select(v118,v119,v116)
  ret(v120)
end
fn qmodulec0_f35(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":22}
  v3:u64 = const() {"value":7595371767660569960}
  v4:u64 = const() {"value":8317990652099112545}
  v5:u64 = const() {"value":54383654302825}
  v6:u64 = call(v0,v1,v2,v3,v4,v5) {"function":"qmodulec0_f26"}
  v7:u64 = const() {"value":0}
  v8:bool = compare.ne(v6,v7)
  branch v8 b1(v0) b2(v0,v1)
block b1(v9:mutbuf)
  v13:u64 = const() {"value":1}
  ret(v13)
block b2(v11:mutbuf,v12:u64)
  v14:u64 = const() {"value":22}
  v15:u64 = const() {"value":7595371767660569960}
  v16:u64 = const() {"value":8317990652099112545}
  v17:u64 = const() {"value":55483165930601}
  v18:u64 = call(v11,v12,v14,v15,v16,v17) {"function":"qmodulec0_f26"}
  v19:u64 = const() {"value":0}
  v20:bool = compare.ne(v18,v19)
  branch v20 b3(v11) b4(v11,v12)
block b3(v21:mutbuf)
  v25:u64 = const() {"value":2}
  ret(v25)
block b4(v23:mutbuf,v24:u64)
  v26:u64 = const() {"value":22}
  v27:u64 = const() {"value":7595371767660569960}
  v28:u64 = const() {"value":8317990652099112545}
  v29:u64 = const() {"value":56582677558377}
  v30:u64 = call(v23,v24,v26,v27,v28,v29) {"function":"qmodulec0_f26"}
  v31:u64 = const() {"value":0}
  v32:bool = compare.ne(v30,v31)
  branch v32 b5(v23) b6(v23,v24)
block b5(v33:mutbuf)
  v37:u64 = const() {"value":3}
  ret(v37)
block b6(v35:mutbuf,v36:u64)
  v38:u64 = const() {"value":22}
  v39:u64 = const() {"value":7595371767660569960}
  v40:u64 = const() {"value":8317990652099112545}
  v41:u64 = const() {"value":57682189186153}
  v42:u64 = call(v35,v36,v38,v39,v40,v41) {"function":"qmodulec0_f26"}
  v43:u64 = const() {"value":0}
  v44:bool = compare.ne(v42,v43)
  v45:u64 = const() {"value":4}
  v46:u64 = select(v44,v45,v43)
  ret(v46)
end
fn qmodulec0_f36(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":5}
  v3:u64 = const() {"value":427071138913}
  v4:u64 = const() {"value":0}
  v5:u64 = call(v0,v1,v2,v3,v4,v4) {"function":"qmodulec0_f26"}
  v6:bool = compare.ne(v5,v4)
  branch v6 b1(v0) b2(v0,v1)
block b1(v7:mutbuf)
  v11:u64 = const() {"value":1}
  ret(v11)
block b2(v9:mutbuf,v10:u64)
  v12:u64 = const() {"value":4}
  v13:u64 = const() {"value":1684104562}
  v14:u64 = const() {"value":0}
  v15:u64 = call(v9,v10,v12,v13,v14,v14) {"function":"qmodulec0_f26"}
  v16:bool = compare.ne(v15,v14)
  branch v16 b3(v9) b4(v9,v10)
block b3(v17:mutbuf)
  v21:u64 = const() {"value":2}
  ret(v21)
block b4(v19:mutbuf,v20:u64)
  v22:u64 = const() {"value":5}
  v23:u64 = const() {"value":435744764535}
  v24:u64 = const() {"value":0}
  v25:u64 = call(v19,v20,v22,v23,v24,v24) {"function":"qmodulec0_f26"}
  v26:bool = compare.ne(v25,v24)
  branch v26 b5(v19) b6(v19,v20)
block b5(v27:mutbuf)
  v31:u64 = const() {"value":4}
  ret(v31)
block b6(v29:mutbuf,v30:u64)
  v32:u64 = const() {"value":4}
  v33:u64 = const() {"value":1885434484}
  v34:u64 = const() {"value":0}
  v35:u64 = call(v29,v30,v32,v33,v34,v34) {"function":"qmodulec0_f26"}
  v36:bool = compare.ne(v35,v34)
  v37:u64 = const() {"value":8}
  v38:u64 = select(v36,v37,v34)
  ret(v38)
end
fn qmodulec0_f37(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:usize = buffer.len(v0)
  v3:u64 = int.cast(v2) {"mode":"wrap"}
  v4:u64 = const() {"value":16}
  v5:bool = compare.lt(v3,v4)
  branch v5 b1(v0,v1) b2(v0,v1)
block b1(v6:readbuf,v7:mutbuf)
  v10:u64 = const() {"value":0}
  ret(v10)
block b2(v8:readbuf,v9:mutbuf)
  v11:u64 = const() {"value":0}
  v12:u64 = const() {"value":128}
  v13:usize = buffer.len(v8)
  v14:u64 = int.cast(v13) {"mode":"wrap"}
  v15:u64 = call(v9,v12,v14) {"function":"qmodulec0_f40"}
  v16:u64 = const() {"value":136}
  v17:u64 = const() {"value":1}
  v18:u64 = call(v9,v16,v17) {"function":"qmodulec0_f40"}
  v19:bool = const() {"value":true}
  jump b3(v8,v9,v11,v11,v11,v19)
block b3(v20:readbuf,v21:mutbuf,v22:u64,v23:u64,v24:u64,v25:bool)
  branch v25 b4(v20,v21,v22,v23,v24,v25) b5(v20,v21,v23)
block b4(v26:readbuf,v27:mutbuf,v28:u64,v29:u64,v30:u64,v31:bool)
  v38:u64 = const() {"value":128}
  v39:u64 = const() {"value":24}
  v40:u64 = int.mul.wrap(v28,v39)
  v41:u64 = int.add.wrap(v38,v40)
  v42:u64 = call(v27,v41) {"function":"qmodulec0_f41"}
  v43:u64 = const() {"value":8}
  v44:u64 = int.add.wrap(v41,v43)
  v45:u64 = call(v27,v44) {"function":"qmodulec0_f41"}
  v46:u64 = const() {"value":0}
  v47:bool = compare.eq(v45,v46)
  branch v47 b6(v26,v27,v28,v29,v30,v31,v42) b7(v26,v27,v28,v29,v30,v31,v41,v42,v45)
block b5(v32:readbuf,v33:mutbuf,v35:u64)
  v488:usize = buffer.len(v32)
  v489:u64 = int.cast(v488) {"mode":"wrap"}
  v490:bool = compare.eq(v35,v489)
  v491:u64 = const() {"value":1}
  v492:u64 = const() {"value":0}
  v493:u64 = select(v490,v491,v492)
  ret(v493)
block b6(v48:readbuf,v49:mutbuf,v50:u64,v51:u64,v52:u64,v53:bool,v55:u64)
  v66:bool = compare.ne(v51,v55)
  branch v66 b8(v48,v49) b9(v48,v49,v50,v51,v52,v53)
block b7(v57:readbuf,v58:mutbuf,v59:u64,v60:u64,v61:u64,v62:bool,v63:u64,v64:u64,v65:u64)
  v118:bool = compare.gt(v60,v64)
  v119:u64 = int.sub.wrap(v64,v60)
  v120:u64 = const() {"value":16}
  v121:bool = compare.lt(v119,v120)
  v122:bool = bool.or(v118,v121)
  branch v122 b13(v57,v58) b14(v57,v58,v59,v60,v61,v62,v63,v64,v65)
block b8(v67:readbuf,v68:mutbuf)
  v85:u64 = const() {"value":0}
  ret(v85)
block b9(v76:readbuf,v77:mutbuf,v78:u64,v79:u64,v80:u64,v81:bool)
  v86:u64 = const() {"value":0}
  v87:bool = compare.eq(v78,v86)
  branch v87 b10(v76,v77,v78,v79,v80) b11(v76,v77,v78,v79,v80,v81)
block b10(v88:readbuf,v89:mutbuf,v90:u64,v91:u64,v92:u64)
  v106:bool = const() {"value":false}
  jump b3(v88,v89,v90,v91,v92,v106)
block b11(v97:readbuf,v98:mutbuf,v99:u64,v100:u64,v101:u64,v102:bool)
  v107:u64 = const() {"value":1}
  v108:u64 = int.sub.wrap(v99,v107)
  jump b3(v97,v98,v108,v100,v101,v102)
block b13(v123:readbuf,v124:mutbuf)
  v141:u64 = const() {"value":0}
  ret(v141)
block b14(v132:readbuf,v133:mutbuf,v134:u64,v135:u64,v136:u64,v137:bool,v138:u64,v139:u64,v140:u64)
  v142:u64 = const() {"value":8}
  v143:u64 = int.add.wrap(v135,v142)
  v144:u64 = call(v132,v143) {"function":"qmodulec0_f39"}
  v145:u64 = int.sub.wrap(v139,v135)
  v146:u64 = const() {"value":16}
  v147:u64 = int.sub.wrap(v145,v146)
  v148:bool = compare.gt(v144,v147)
  branch v148 b15(v132,v133) b16(v132,v133,v134,v135,v136,v137,v138,v140,v144)
block b15(v149:readbuf,v150:mutbuf)
  v169:u64 = const() {"value":0}
  ret(v169)
block b16(v159:readbuf,v160:mutbuf,v161:u64,v162:u64,v163:u64,v164:bool,v165:u64,v167:u64,v168:u64)
  v170:u64 = const() {"value":16}
  v171:u64 = int.add.wrap(v162,v170)
  v172:u64 = int.add.wrap(v171,v168)
  v173:u64 = call(v159,v162) {"function":"qmodulec0_f39"}
  v174:u64 = const() {"value":7}
  v175:bool = compare.gt(v173,v174)
  branch v175 b17(v159,v160) b18(v159,v160,v161,v162,v163,v164,v165,v167,v168,v172,v173)
block b17(v176:readbuf,v177:mutbuf)
  v200:u64 = const() {"value":0}
  ret(v200)
block b18(v188:readbuf,v189:mutbuf,v190:u64,v191:u64,v192:u64,v193:bool,v194:u64,v196:u64,v197:u64,v198:u64,v199:u64)
  v201:u64 = const() {"value":8}
  v202:u64 = int.add.wrap(v194,v201)
  v203:u64 = const() {"value":1}
  v204:u64 = int.sub.wrap(v196,v203)
  v205:u64 = call(v189,v202,v204) {"function":"qmodulec0_f40"}
  v206:u64 = int.add.wrap(v192,v203)
  v207:u64 = const() {"value":1048576}
  v208:bool = compare.gt(v206,v207)
  branch v208 b19(v188,v189) b20(v188,v189,v190,v191,v206,v193,v197,v198,v199)
block b19(v209:readbuf,v210:mutbuf)
  v233:u64 = const() {"value":0}
  ret(v233)
block b20(v221:readbuf,v222:mutbuf,v223:u64,v224:u64,v225:u64,v226:bool,v230:u64,v231:u64,v232:u64)
  v234:u64 = const() {"value":5}
  v235:bool = compare.eq(v232,v234)
  v236:u64 = const() {"value":6}
  v237:bool = compare.eq(v232,v236)
  v238:bool = bool.or(v235,v237)
  branch v238 b21(v221,v222,v223,v224,v225,v226,v230,v231,v232) b22(v221,v222,v223,v224,v225,v226,v230,v231,v232)
block b21(v239:readbuf,v240:mutbuf,v241:u64,v242:u64,v243:u64,v244:bool,v248:u64,v249:u64,v250:u64)
  v263:u64 = const() {"value":8}
  v264:bool = compare.lt(v248,v263)
  v265:u64 = const() {"value":128}
  v266:bool = compare.eq(v241,v265)
  v267:bool = bool.or(v264,v266)
  branch v267 b23(v239,v240) b24(v239,v240,v241,v242,v243,v244,v249,v250)
block b22(v251:readbuf,v252:mutbuf,v253:u64,v254:u64,v255:u64,v256:bool,v260:u64,v261:u64,v262:u64)
  v341:u64 = const() {"value":0}
  v342:bool = compare.eq(v262,v341)
  v343:bool = compare.ne(v260,v341)
  v344:bool = bool.and(v342,v343)
  branch v344 b27(v251,v252) b28(v251,v252,v253,v254,v255,v256,v260,v261,v262)
block b23(v268:readbuf,v269:mutbuf)
  v292:u64 = const() {"value":0}
  ret(v292)
block b24(v280:readbuf,v281:mutbuf,v282:u64,v283:u64,v284:u64,v285:bool,v290:u64,v291:u64)
  v293:u64 = const() {"value":16}
  v294:u64 = int.add.wrap(v283,v293)
  v295:u64 = call(v280,v294) {"function":"qmodulec0_f39"}
  v296:u64 = const() {"value":1048576}
  v297:bool = compare.gt(v295,v296)
  branch v297 b25(v280,v281) b26(v280,v281,v282,v283,v284,v285,v290,v291,v295)
block b25(v298:readbuf,v299:mutbuf)
  v324:u64 = const() {"value":0}
  ret(v324)
block b26(v311:readbuf,v312:mutbuf,v313:u64,v314:u64,v315:u64,v316:bool,v321:u64,v322:u64,v323:u64)
  v325:u64 = const() {"value":6}
  v326:bool = compare.eq(v322,v325)
  v327:u64 = const() {"value":2}
  v328:u64 = int.mul.wrap(v323,v327)
  v329:u64 = select(v326,v328,v323)
  v330:u64 = const() {"value":1}
  v331:u64 = int.add.wrap(v313,v330)
  v332:u64 = const() {"value":128}
  v333:u64 = const() {"value":24}
  v334:u64 = int.mul.wrap(v331,v333)
  v335:u64 = int.add.wrap(v332,v334)
  v336:u64 = call(v312,v335,v321) {"function":"qmodulec0_f40"}
  v337:u64 = const() {"value":8}
  v338:u64 = int.add.wrap(v335,v337)
  v339:u64 = call(v312,v338,v329) {"function":"qmodulec0_f40"}
  v340:u64 = int.add.wrap(v314,v333)
  jump b3(v311,v312,v331,v340,v315,v316)
block b27(v345:readbuf,v346:mutbuf)
  v369:u64 = const() {"value":0}
  ret(v369)
block b28(v357:readbuf,v358:mutbuf,v359:u64,v360:u64,v361:u64,v362:bool,v366:u64,v367:u64,v368:u64)
  v370:u64 = const() {"value":1}
  v371:bool = compare.eq(v368,v370)
  branch v371 b29(v357,v358,v359,v360,v361,v362,v366,v367) b3(v357,v358,v359,v367,v361,v362)
block b29(v372:readbuf,v373:mutbuf,v374:u64,v375:u64,v376:u64,v377:bool,v381:u64,v382:u64)
  v396:u64 = const() {"value":1}
  v397:bool = compare.ne(v381,v396)
  branch v397 b31(v372,v373) b32(v372,v373,v374,v375,v376,v377,v382)
block b31(v398:readbuf,v399:mutbuf)
  v422:u64 = const() {"value":0}
  ret(v422)
block b32(v410:readbuf,v411:mutbuf,v412:u64,v413:u64,v414:u64,v415:bool,v420:u64)
  v423:u64 = const() {"value":16}
  v424:u64 = int.add.wrap(v413,v423)
  v425:usize = int.cast(v424) {"mode":"wrap"}
  v426:u8 = buffer.load(v410,v425)
  v427:u64 = int.cast(v426) {"mode":"wrap"}
  v428:u64 = const() {"value":1}
  v429:bool = compare.gt(v427,v428)
  branch v429 b33(v410,v411) b3(v410,v411,v412,v420,v414,v415)
block b33(v430:readbuf,v431:mutbuf)
  v454:u64 = const() {"value":0}
  ret(v454)
end
fn qmodulec0_f38(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":4096}
  v2:u64 = const() {"value":96}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = const() {"value":1}
  v5:u64 = call(v0,v3,v4) {"function":"qmodulec0_f40"}
  v6:u64 = const() {"value":4294967281}
  ret(v6)
end
fn qmodulec0_f39(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v2)
block b1(v3:readbuf,v4:u64,v5:u64,v6:u64)
  v7:u64 = const() {"value":8}
  v8:bool = compare.lt(v5,v7)
  branch v8 b2(v3,v4,v5,v6) b3(v3,v6)
block b2(v9:readbuf,v10:u64,v11:u64,v12:u64)
  v17:u64 = int.add.wrap(v10,v11)
  v18:usize = int.cast(v17) {"mode":"wrap"}
  v19:u8 = buffer.load(v9,v18)
  v20:u64 = int.cast(v19) {"mode":"wrap"}
  v21:u64 = const() {"value":8}
  v22:u64 = int.mul.wrap(v11,v21)
  v23:u64 = int.shl.checked(v20,v22)
  v24:u64 = bit.or(v12,v23)
  v25:u64 = const() {"value":1}
  v26:u64 = int.add.wrap(v11,v25)
  jump b1(v9,v10,v26,v24)
block b3(v13:readbuf,v16:u64)
  ret(v16)
end
fn qmodulec0_f40(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3)
block b1(v4:mutbuf,v5:u64,v6:u64,v7:u64)
  v8:u64 = const() {"value":8}
  v9:bool = compare.lt(v7,v8)
  branch v9 b2(v4,v5,v6,v7) b3(v4)
block b2(v10:mutbuf,v11:u64,v12:u64,v13:u64)
  v18:u64 = int.add.wrap(v11,v13)
  v19:u64 = const() {"value":8}
  v20:u64 = int.mul.wrap(v13,v19)
  v21:u64 = int.shr.checked(v12,v20)
  v22:u64 = const() {"value":255}
  v23:u64 = bit.and(v21,v22)
  v24:usize = int.cast(v18) {"mode":"wrap"}
  v25:u8 = int.cast(v23) {"mode":"wrap"}
  _ = buffer.store(v10,v24,v25)
  v26:u64 = const() {"value":1}
  v27:u64 = int.add.wrap(v13,v26)
  jump b1(v10,v11,v12,v27)
block b3(v14:mutbuf)
  v28:u64 = const() {"value":0}
  ret(v28)
end
fn qmodulec0_f41(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v2)
block b1(v3:mutbuf,v4:u64,v5:u64,v6:u64)
  v7:u64 = const() {"value":8}
  v8:bool = compare.lt(v5,v7)
  branch v8 b2(v3,v4,v5,v6) b3(v3,v6)
block b2(v9:mutbuf,v10:u64,v11:u64,v12:u64)
  v17:u64 = int.add.wrap(v10,v11)
  v18:usize = int.cast(v17) {"mode":"wrap"}
  v19:u8 = buffer.load(v9,v18)
  v20:u64 = int.cast(v19) {"mode":"wrap"}
  v21:u64 = const() {"value":8}
  v22:u64 = int.mul.wrap(v11,v21)
  v23:u64 = int.shl.checked(v20,v22)
  v24:u64 = bit.or(v12,v23)
  v25:u64 = const() {"value":1}
  v26:u64 = int.add.wrap(v11,v25)
  jump b1(v9,v10,v26,v24)
block b3(v13:mutbuf,v16:u64)
  ret(v16)
end
fn qmodulec0_f42(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":4096}
  v3:u64 = const() {"value":8}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = call(v0,v4) {"function":"qmodulec0_f41"}
  v6:u64 = const() {"value":7}
  v7:u64 = int.add.wrap(v1,v6)
  v8:u64 = const() {"value":18446744073709551608}
  v9:u64 = bit.and(v7,v8)
  v10:u64 = const() {"value":67174400}
  v11:bool = compare.lt(v5,v10)
  v12:u64 = const() {"value":201326592}
  v13:bool = compare.gt(v5,v12)
  v14:bool = bool.or(v11,v13)
  v15:u64 = int.sub.wrap(v12,v5)
  v16:bool = compare.gt(v9,v15)
  v17:bool = bool.or(v14,v16)
  branch v17 b1(v0) b2(v0,v5,v9)
block b1(v18:mutbuf)
  v26:u64 = const() {"value":4096}
  v27:u64 = const() {"value":96}
  v28:u64 = int.add.wrap(v26,v27)
  v29:u64 = const() {"value":1}
  v30:u64 = call(v18,v28,v29) {"function":"qmodulec0_f40"}
  v31:u64 = const() {"value":67174400}
  ret(v31)
block b2(v22:mutbuf,v24:u64,v25:u64)
  v32:u64 = const() {"value":4096}
  v33:u64 = const() {"value":8}
  v34:u64 = int.add.wrap(v32,v33)
  v35:u64 = int.add.wrap(v24,v25)
  v36:u64 = call(v22,v34,v35) {"function":"qmodulec0_f40"}
  v37:u64 = const() {"value":0}
  jump b3(v22,v24,v25,v37)
block b3(v38:mutbuf,v40:u64,v41:u64,v42:u64)
  v43:bool = compare.lt(v42,v41)
  branch v43 b4(v38,v40,v41,v42) b5(v38,v40)
block b4(v44:mutbuf,v46:u64,v47:u64,v48:u64)
  v54:u64 = int.add.wrap(v46,v48)
  v55:u64 = const() {"value":0}
  v56:u64 = call(v44,v54,v55) {"function":"qmodulec0_f40"}
  v57:u64 = const() {"value":8}
  v58:u64 = int.add.wrap(v48,v57)
  jump b3(v44,v46,v47,v58)
block b5(v49:mutbuf,v51:u64)
  ret(v51)
end
fn qmodulec0_f43(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":32}
  v6:u64 = call(v0,v5) {"function":"qmodulec0_f42"}
  v7:u64 = call(v0,v6,v1) {"function":"qmodulec0_f40"}
  v8:u64 = const() {"value":8}
  v9:u64 = int.add.wrap(v6,v8)
  v10:u64 = call(v0,v9,v2) {"function":"qmodulec0_f40"}
  v11:u64 = const() {"value":16}
  v12:u64 = int.add.wrap(v6,v11)
  v13:u64 = call(v0,v12,v3) {"function":"qmodulec0_f40"}
  v14:u64 = const() {"value":24}
  v15:u64 = int.add.wrap(v6,v14)
  v16:u64 = call(v0,v15,v4) {"function":"qmodulec0_f40"}
  ret(v6)
end
fn qmodulec0_f44(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = const() {"value":65536}
  v4:u64 = int.sub.wrap(v1,v3)
  v5:u64 = call(v0,v2,v4,v2,v2) {"function":"qmodulec0_f43"}
  ret(v5)
end
fn qmodulec0_f45(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":2}
  v3:u64 = const() {"value":0}
  v4:u64 = call(v0,v2,v1,v3,v3) {"function":"qmodulec0_f43"}
  ret(v4)
end
fn qmodulec0_f46(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":3}
  v3:u64 = const() {"value":0}
  v4:u64 = call(v0,v2,v1,v3,v3) {"function":"qmodulec0_f43"}
  ret(v4)
end
fn qmodulec0_f47(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":4}
  v2:u64 = const() {"value":0}
  v3:u64 = call(v0,v1,v2,v2,v2) {"function":"qmodulec0_f43"}
  ret(v3)
end
fn qmodulec0_f48(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":5}
  v2:u64 = const() {"value":0}
  v3:u64 = call(v0,v1,v2,v2,v2) {"function":"qmodulec0_f43"}
  ret(v3)
end
fn qmodulec0_f49(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":0}
  v6:bool = compare.eq(v4,v5)
  branch v6 b1(v0) b2(v0,v1,v2,v3,v4)
block b1(v7:mutbuf)
  v17:u64 = const() {"value":0}
  ret(v17)
block b2(v12:mutbuf,v13:u64,v14:u64,v15:u64,v16:u64)
  v18:u64 = const() {"value":32}
  v19:u64 = call(v12,v18) {"function":"qmodulec0_f42"}
  v20:u64 = const() {"value":8}
  v21:u64 = int.add.wrap(v19,v20)
  v22:u64 = call(v12,v21,v14) {"function":"qmodulec0_f40"}
  v23:u64 = const() {"value":16}
  v24:u64 = int.add.wrap(v19,v23)
  v25:u64 = call(v12,v24,v15) {"function":"qmodulec0_f40"}
  v26:u64 = const() {"value":24}
  v27:u64 = int.add.wrap(v19,v26)
  v28:u64 = call(v12,v27,v16) {"function":"qmodulec0_f40"}
  v29:u64 = int.add.wrap(v13,v23)
  v30:u64 = call(v12,v29) {"function":"qmodulec0_f41"}
  v31:u64 = const() {"value":0}
  v32:bool = compare.eq(v30,v31)
  branch v32 b3(v12,v13,v16,v19) b4(v12,v13,v16,v19,v30)
block b3(v33:mutbuf,v34:u64,v37:u64,v38:u64)
  v47:u64 = const() {"value":8}
  v48:u64 = int.add.wrap(v34,v47)
  v49:u64 = call(v33,v48,v38) {"function":"qmodulec0_f40"}
  jump b5(v33,v34,v37,v38)
block b4(v40:mutbuf,v41:u64,v44:u64,v45:u64,v46:u64)
  v50:u64 = call(v40,v46,v45) {"function":"qmodulec0_f40"}
  jump b5(v40,v41,v44,v45)
block b5(v51:mutbuf,v52:u64,v55:u64,v56:u64)
  v58:u64 = const() {"value":16}
  v59:u64 = int.add.wrap(v52,v58)
  v60:u64 = call(v51,v59,v56) {"function":"qmodulec0_f40"}
  v61:u64 = const() {"value":24}
  v62:u64 = int.add.wrap(v52,v61)
  v63:u64 = call(v51,v62) {"function":"qmodulec0_f41"}
  v64:u64 = int.add.wrap(v63,v55)
  v65:u64 = call(v51,v62,v64) {"function":"qmodulec0_f40"}
  v66:u64 = const() {"value":0}
  ret(v66)
end
fn qmodulec0_f50(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":0}
  v4:u64 = const() {"value":1}
  v5:u64 = call(v0,v1,v3,v2,v4) {"function":"qmodulec0_f49"}
  ret(v5)
end
fn qmodulec0_f51(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":4096}
  v4:u64 = const() {"value":32}
  v5:u64 = int.add.wrap(v3,v4)
  v6:u64 = call(v0,v5,v1) {"function":"qmodulec0_f40"}
  v7:u64 = const() {"value":40}
  v8:u64 = int.add.wrap(v3,v7)
  v9:u64 = const() {"value":0}
  v10:u64 = call(v0,v8,v9) {"function":"qmodulec0_f40"}
  v11:u64 = const() {"value":48}
  v12:u64 = int.add.wrap(v3,v11)
  v13:u64 = call(v0,v12,v9) {"function":"qmodulec0_f40"}
  v14:u64 = const() {"value":56}
  v15:u64 = int.add.wrap(v3,v14)
  v16:u64 = call(v0,v15,v9) {"function":"qmodulec0_f40"}
  v17:u64 = const() {"value":64}
  v18:u64 = int.add.wrap(v3,v17)
  v19:u64 = call(v0,v18,v2) {"function":"qmodulec0_f40"}
  v20:u64 = const() {"value":8192}
  v21:u64 = call(v0,v20,v1) {"function":"qmodulec0_f40"}
  v22:u64 = const() {"value":8}
  v23:u64 = int.add.wrap(v20,v22)
  v24:u64 = call(v0,v23,v9) {"function":"qmodulec0_f40"}
  v25:u64 = const() {"value":16}
  v26:u64 = int.add.wrap(v20,v25)
  v27:u64 = call(v0,v26,v9) {"function":"qmodulec0_f40"}
  v28:u64 = const() {"value":24}
  v29:u64 = int.add.wrap(v20,v28)
  v30:u64 = call(v0,v29,v9) {"function":"qmodulec0_f40"}
  v31:u64 = int.add.wrap(v20,v4)
  v32:u64 = call(v0,v31,v9) {"function":"qmodulec0_f40"}
  ret(v9)
end
fn qr0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v2)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":201326592}
  v6:bool = compare.lt(v4,v5)
  branch v6 b1(v0,v1,v2) b2(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v13:u64 = const() {"value":4294967281}
  v14:u32 = int.cast(v13) {"mode":"wrap"}
  ret(v14)
block b2(v10:readbuf,v11:mutbuf,v12:mutbuf)
  v15:usize = buffer.len(v11)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":65536}
  v18:bool = compare.lt(v16,v17)
  branch v18 b4(v10,v11,v12,v18) b3(v10,v11,v12)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf)
  v27:u64 = const() {"value":4096}
  v28:u64 = call(v21,v27) {"function":"qmodulec0_f41"}
  v29:u64 = const() {"value":3544424528111290696}
  v30:bool = compare.ne(v28,v29)
  jump b4(v19,v20,v21,v30)
block b4(v23:readbuf,v24:mutbuf,v25:mutbuf,v26:bool)
  branch v26 b5(v23,v24,v25) b6(v23,v24,v25)
block b5(v31:readbuf,v32:mutbuf,v33:mutbuf)
  v37:u64 = call(v33) {"function":"qmodulec0_f38"}
  v38:u32 = int.cast(v37) {"mode":"wrap"}
  ret(v38)
block b6(v34:readbuf,v35:mutbuf,v36:mutbuf)
  v39:u64 = const() {"value":4096}
  v40:u64 = const() {"value":96}
  v41:u64 = int.add.wrap(v39,v40)
  v42:u64 = call(v36,v41) {"function":"qmodulec0_f41"}
  v43:u64 = const() {"value":0}
  v44:bool = compare.ne(v42,v43)
  branch v44 b8(v34,v35,v36,v44) b7(v34,v35,v36)
block b7(v45:readbuf,v46:mutbuf,v47:mutbuf)
  v53:u64 = const() {"value":4096}
  v54:u64 = const() {"value":32}
  v55:u64 = int.add.wrap(v53,v54)
  v56:u64 = call(v47,v55) {"function":"qmodulec0_f41"}
  v57:u64 = const() {"value":0}
  v58:bool = compare.eq(v56,v57)
  jump b8(v45,v46,v47,v58)
block b8(v49:readbuf,v50:mutbuf,v51:mutbuf,v52:bool)
  branch v52 b10(v49,v50,v51,v52) b9(v49,v50,v51)
block b9(v59:readbuf,v60:mutbuf,v61:mutbuf)
  v67:u64 = const() {"value":4096}
  v68:u64 = const() {"value":48}
  v69:u64 = int.add.wrap(v67,v68)
  v70:u64 = call(v61,v69) {"function":"qmodulec0_f41"}
  v71:u64 = const() {"value":0}
  v72:bool = compare.ne(v70,v71)
  jump b10(v59,v60,v61,v72)
block b10(v63:readbuf,v64:mutbuf,v65:mutbuf,v66:bool)
  branch v66 b11(v63,v64,v65) b12(v63,v64,v65)
block b11(v73:readbuf,v74:mutbuf,v75:mutbuf)
  v79:u64 = call(v75) {"function":"qmodulec0_f38"}
  v80:u32 = int.cast(v79) {"mode":"wrap"}
  ret(v80)
block b12(v76:readbuf,v77:mutbuf,v78:mutbuf)
  v81:u64 = const() {"value":4096}
  v82:u64 = const() {"value":104}
  v83:u64 = int.add.wrap(v81,v82)
  v84:u64 = const() {"value":64}
  v85:u64 = call(v78,v83,v84) {"function":"qmodulec0_f40"}
  jump b13(v76,v77,v78)
block b13(v86:readbuf,v87:mutbuf,v88:mutbuf)
  v89:u64 = const() {"value":4096}
  v90:u64 = const() {"value":48}
  v91:u64 = int.add.wrap(v89,v90)
  v92:u64 = call(v88,v91) {"function":"qmodulec0_f41"}
  v93:u64 = const() {"value":0}
  v94:bool = compare.eq(v92,v93)
  branch v94 b14(v86,v87,v88) b15(v86,v87,v88,v94)
block b14(v95:readbuf,v96:mutbuf,v97:mutbuf)
  v103:u64 = const() {"value":4096}
  v104:u64 = const() {"value":96}
  v105:u64 = int.add.wrap(v103,v104)
  v106:u64 = call(v97,v105) {"function":"qmodulec0_f41"}
  v107:u64 = const() {"value":0}
  v108:bool = compare.eq(v106,v107)
  jump b15(v95,v96,v97,v108)
block b15(v99:readbuf,v100:mutbuf,v101:mutbuf,v102:bool)
  branch v102 b16(v99,v100,v101) b17(v99,v100,v101,v102)
block b16(v109:readbuf,v110:mutbuf,v111:mutbuf)
  v117:u64 = const() {"value":4096}
  v118:u64 = const() {"value":104}
  v119:u64 = int.add.wrap(v117,v118)
  v120:u64 = call(v111,v119) {"function":"qmodulec0_f41"}
  v121:u64 = const() {"value":144}
  v122:u64 = int.add.wrap(v120,v121)
  v123:u64 = const() {"value":65536}
  v124:bool = compare.le(v122,v123)
  jump b17(v109,v110,v111,v124)
block b17(v113:readbuf,v114:mutbuf,v115:mutbuf,v116:bool)
  branch v116 b18(v113,v114,v115) b19(v113,v114,v115)
block b18(v125:readbuf,v126:mutbuf,v127:mutbuf)
  v131:u64 = call(v126,v127) {"function":"qmoduler0_f7"}
  jump b13(v125,v126,v127)
block b19(v128:readbuf,v129:mutbuf,v130:mutbuf)
  v132:u64 = const() {"value":4096}
  v133:u64 = const() {"value":96}
  v134:u64 = int.add.wrap(v132,v133)
  v135:u64 = call(v130,v134) {"function":"qmodulec0_f41"}
  v136:u64 = const() {"value":0}
  v137:bool = compare.ne(v135,v136)
  branch v137 b20(v128,v129,v130) b21(v128,v129,v130)
block b20(v138:readbuf,v139:mutbuf,v140:mutbuf)
  v144:u64 = call(v140) {"function":"qmodulec0_f38"}
  v145:u32 = int.cast(v144) {"mode":"wrap"}
  ret(v145)
block b21(v141:readbuf,v142:mutbuf,v143:mutbuf)
  v146:u64 = const() {"value":0}
  v147:u64 = const() {"value":3544415732018268488}
  v148:u64 = call(v142,v146,v147) {"function":"qmodulec0_f40"}
  v149:u64 = const() {"value":8}
  v150:u64 = const() {"value":4096}
  v151:u64 = const() {"value":64}
  v152:u64 = int.add.wrap(v150,v151)
  v153:u64 = call(v143,v152) {"function":"qmodulec0_f41"}
  v154:u64 = call(v142,v149,v153) {"function":"qmodulec0_f40"}
  v155:u64 = const() {"value":16}
  v156:u64 = const() {"value":56}
  v157:u64 = int.add.wrap(v150,v156)
  v158:u64 = call(v143,v157) {"function":"qmodulec0_f41"}
  v159:u64 = call(v142,v155,v158) {"function":"qmodulec0_f40"}
  v160:u64 = const() {"value":24}
  v161:u64 = const() {"value":48}
  v162:u64 = int.add.wrap(v150,v161)
  v163:u64 = call(v143,v162) {"function":"qmodulec0_f41"}
  v164:u64 = call(v142,v160,v163) {"function":"qmodulec0_f40"}
  v165:u64 = const() {"value":32}
  v166:u64 = const() {"value":72}
  v167:u64 = int.add.wrap(v150,v166)
  v168:u64 = call(v143,v167) {"function":"qmodulec0_f41"}
  v169:u64 = call(v142,v165,v168) {"function":"qmodulec0_f40"}
  v170:u64 = const() {"value":40}
  v171:u64 = const() {"value":80}
  v172:u64 = int.add.wrap(v150,v171)
  v173:u64 = call(v143,v172) {"function":"qmodulec0_f41"}
  v174:u64 = call(v142,v170,v173) {"function":"qmodulec0_f40"}
  v175:u64 = const() {"value":88}
  v176:u64 = int.add.wrap(v150,v175)
  v177:u64 = call(v143,v176) {"function":"qmodulec0_f41"}
  v178:u64 = call(v142,v161,v177) {"function":"qmodulec0_f40"}
  v179:u64 = const() {"value":104}
  v180:u64 = int.add.wrap(v150,v179)
  v181:u64 = call(v143,v180) {"function":"qmodulec0_f41"}
  v182:u64 = int.sub.wrap(v181,v151)
  v183:u64 = call(v142,v156,v182) {"function":"qmodulec0_f40"}
  v184:u64 = call(v143,v157) {"function":"qmodulec0_f41"}
  v185:u64 = const() {"value":1}
  v186:u64 = int.add.wrap(v184,v185)
  v187:u64 = call(v143,v157,v186) {"function":"qmodulec0_f40"}
  v188:u64 = call(v143,v180) {"function":"qmodulec0_f41"}
  v189:u32 = int.cast(v188) {"mode":"wrap"}
  ret(v189)
end
fn qmoduler0_f4(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":4096}
  v3:u64 = const() {"value":40}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = call(v0,v4) {"function":"qmodulec0_f41"}
  v6:u64 = const() {"value":127}
  v7:bool = compare.ge(v5,v6)
  branch v7 b1(v0) b2(v0,v1,v5)
block b1(v8:mutbuf)
  v14:u64 = const() {"value":4096}
  v15:u64 = const() {"value":96}
  v16:u64 = int.add.wrap(v14,v15)
  v17:u64 = const() {"value":1}
  v18:u64 = call(v8,v16,v17) {"function":"qmodulec0_f40"}
  v19:u64 = const() {"value":0}
  ret(v19)
block b2(v11:mutbuf,v12:u64,v13:u64)
  v20:u64 = const() {"value":1}
  v21:u64 = int.add.wrap(v13,v20)
  v22:u64 = const() {"value":4096}
  v23:u64 = const() {"value":40}
  v24:u64 = int.add.wrap(v22,v23)
  v25:u64 = call(v11,v24,v21) {"function":"qmodulec0_f40"}
  v26:u64 = const() {"value":8192}
  v27:u64 = int.mul.wrap(v21,v23)
  v28:u64 = int.add.wrap(v26,v27)
  v29:u64 = call(v11,v28,v12) {"function":"qmodulec0_f40"}
  v30:u64 = const() {"value":8}
  v31:u64 = int.add.wrap(v28,v30)
  v32:u64 = const() {"value":0}
  v33:u64 = call(v11,v31,v32) {"function":"qmodulec0_f40"}
  v34:u64 = const() {"value":16}
  v35:u64 = int.add.wrap(v28,v34)
  v36:u64 = call(v11,v35,v32) {"function":"qmodulec0_f40"}
  v37:u64 = const() {"value":24}
  v38:u64 = int.add.wrap(v28,v37)
  v39:u64 = call(v11,v38,v32) {"function":"qmodulec0_f40"}
  v40:u64 = const() {"value":32}
  v41:u64 = int.add.wrap(v28,v40)
  v42:u64 = call(v11,v41,v32) {"function":"qmodulec0_f40"}
  ret(v32)
end
fn qmoduler0_f5(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":4096}
  v2:u64 = const() {"value":40}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = call(v0,v3) {"function":"qmodulec0_f41"}
  v5:u64 = const() {"value":0}
  v6:bool = compare.eq(v4,v5)
  branch v6 b1(v0) b2(v0,v4)
block b1(v7:mutbuf)
  v11:u64 = const() {"value":4096}
  v12:u64 = const() {"value":48}
  v13:u64 = int.add.wrap(v11,v12)
  v14:u64 = const() {"value":1}
  v15:u64 = call(v7,v13,v14) {"function":"qmodulec0_f40"}
  jump b3(v7)
block b2(v9:mutbuf,v10:u64)
  v16:u64 = const() {"value":4096}
  v17:u64 = const() {"value":40}
  v18:u64 = int.add.wrap(v16,v17)
  v19:u64 = const() {"value":1}
  v20:u64 = int.sub.wrap(v10,v19)
  v21:u64 = call(v9,v18,v20) {"function":"qmodulec0_f40"}
  jump b3(v9)
block b3(v22:mutbuf)
  v24:u64 = const() {"value":0}
  ret(v24)
end
fn qmoduler0_f6(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = call(v1,v2) {"function":"qmodulec0_f41"}
  v4:u64 = const() {"value":4096}
  v5:u64 = const() {"value":104}
  v6:u64 = int.add.wrap(v4,v5)
  v7:u64 = call(v1,v6) {"function":"qmodulec0_f41"}
  v8:u64 = call(v0,v7,v3) {"function":"qmodulec0_f40"}
  v9:u64 = const() {"value":1}
  v10:bool = compare.eq(v3,v9)
  branch v10 b1(v0,v1,v2,v7) b2(v0,v1,v2,v7)
block b1(v11:mutbuf,v12:mutbuf,v13:u64,v15:u64)
  v21:u64 = const() {"value":16}
  v22:u64 = int.add.wrap(v13,v21)
  v23:u64 = call(v12,v22) {"function":"qmodulec0_f41"}
  v24:u64 = const() {"value":128}
  v25:bool = compare.gt(v23,v24)
  branch v25 b3(v11,v12) b4(v11,v12,v13,v15,v23)
block b2(v16:mutbuf,v17:mutbuf,v18:u64,v20:u64)
  v91:u64 = const() {"value":8}
  v92:u64 = int.add.wrap(v20,v91)
  v93:u64 = int.add.wrap(v18,v91)
  v94:u64 = call(v17,v93) {"function":"qmodulec0_f41"}
  v95:u64 = call(v16,v92,v94) {"function":"qmodulec0_f40"}
  v96:u64 = const() {"value":4096}
  v97:u64 = const() {"value":104}
  v98:u64 = int.add.wrap(v96,v97)
  v99:u64 = const() {"value":16}
  v100:u64 = int.add.wrap(v20,v99)
  v101:u64 = call(v17,v98,v100) {"function":"qmodulec0_f40"}
  jump b8(v16,v17)
block b3(v26:mutbuf,v27:mutbuf)
  v38:u64 = const() {"value":4096}
  v39:u64 = const() {"value":96}
  v40:u64 = int.add.wrap(v38,v39)
  v41:u64 = const() {"value":1}
  v42:u64 = call(v27,v40,v41) {"function":"qmodulec0_f40"}
  v43:u64 = const() {"value":0}
  ret(v43)
block b4(v32:mutbuf,v33:mutbuf,v34:u64,v36:u64,v37:u64)
  v44:u64 = const() {"value":8}
  v45:u64 = int.add.wrap(v36,v44)
  v46:u64 = call(v32,v45,v37) {"function":"qmodulec0_f40"}
  v47:u64 = const() {"value":0}
  jump b5(v32,v33,v34,v36,v37,v47)
block b5(v48:mutbuf,v49:mutbuf,v50:u64,v52:u64,v53:u64,v54:u64)
  v55:bool = compare.lt(v54,v53)
  branch v55 b6(v48,v49,v50,v52,v53,v54) b7(v48,v49,v52,v53)
block b6(v56:mutbuf,v57:mutbuf,v58:u64,v60:u64,v61:u64,v62:u64)
  v70:u64 = const() {"value":16}
  v71:u64 = int.add.wrap(v60,v70)
  v72:u64 = int.add.wrap(v71,v62)
  v73:u64 = const() {"value":8}
  v74:u64 = int.add.wrap(v58,v73)
  v75:u64 = call(v57,v74) {"function":"qmodulec0_f41"}
  v76:u64 = int.add.wrap(v75,v62)
  v77:usize = int.cast(v76) {"mode":"wrap"}
  v78:u8 = buffer.load(v57,v77)
  v79:u64 = int.cast(v78) {"mode":"wrap"}
  v80:usize = int.cast(v72) {"mode":"wrap"}
  v81:u8 = int.cast(v79) {"mode":"wrap"}
  _ = buffer.store(v56,v80,v81)
  v82:u64 = const() {"value":1}
  v83:u64 = int.add.wrap(v62,v82)
  jump b5(v56,v57,v58,v60,v61,v83)
block b7(v63:mutbuf,v64:mutbuf,v67:u64,v68:u64)
  v84:u64 = const() {"value":4096}
  v85:u64 = const() {"value":104}
  v86:u64 = int.add.wrap(v84,v85)
  v87:u64 = const() {"value":16}
  v88:u64 = int.add.wrap(v67,v87)
  v89:u64 = int.add.wrap(v88,v68)
  v90:u64 = call(v64,v86,v89) {"function":"qmodulec0_f40"}
  jump b8(v63,v64)
block b8(v102:mutbuf,v103:mutbuf)
  v107:u64 = const() {"value":0}
  ret(v107)
end
fn qmoduler0_f7(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":8192}
  v3:u64 = const() {"value":4096}
  v4:u64 = const() {"value":40}
  v5:u64 = int.add.wrap(v3,v4)
  v6:u64 = call(v1,v5) {"function":"qmodulec0_f41"}
  v7:u64 = int.mul.wrap(v6,v4)
  v8:u64 = int.add.wrap(v2,v7)
  v9:u64 = call(v1,v8) {"function":"qmodulec0_f41"}
  v10:u64 = const() {"value":67174400}
  v11:bool = compare.lt(v9,v10)
  branch v11 b2(v0,v1,v8,v9,v11) b1(v0,v1,v8,v9)
block b1(v12:mutbuf,v13:mutbuf,v14:u64,v15:u64)
  v22:u64 = const() {"value":32}
  v23:u64 = int.add.wrap(v15,v22)
  v24:u64 = const() {"value":4096}
  v25:u64 = const() {"value":8}
  v26:u64 = int.add.wrap(v24,v25)
  v27:u64 = call(v13,v26) {"function":"qmodulec0_f41"}
  v28:bool = compare.gt(v23,v27)
  jump b2(v12,v13,v14,v15,v28)
block b2(v17:mutbuf,v18:mutbuf,v19:u64,v20:u64,v21:bool)
  branch v21 b3(v17,v18) b4(v17,v18,v19,v20)
block b3(v29:mutbuf,v30:mutbuf)
  v37:u64 = const() {"value":4096}
  v38:u64 = const() {"value":96}
  v39:u64 = int.add.wrap(v37,v38)
  v40:u64 = const() {"value":1}
  v41:u64 = call(v30,v39,v40) {"function":"qmodulec0_f40"}
  v42:u64 = const() {"value":0}
  ret(v42)
block b4(v33:mutbuf,v34:mutbuf,v35:u64,v36:u64)
  v43:u64 = call(v34,v36) {"function":"qmodulec0_f41"}
  v44:u64 = const() {"value":8}
  v45:u64 = int.add.wrap(v35,v44)
  v46:u64 = call(v34,v45) {"function":"qmodulec0_f41"}
  v47:u64 = const() {"value":0}
  v48:bool = compare.eq(v46,v47)
  branch v48 b5(v33,v34,v35,v36,v43) b6(v33,v34,v35,v43,v46)
block b5(v49:mutbuf,v50:mutbuf,v51:u64,v52:u64,v53:u64)
  v61:u64 = const() {"value":5}
  v62:bool = compare.lt(v53,v61)
  branch v62 b7(v49,v50,v52) b8(v49,v50,v51,v52,v53)
block b6(v55:mutbuf,v56:mutbuf,v57:u64,v59:u64,v60:u64)
  v122:u64 = const() {"value":16}
  v123:u64 = int.add.wrap(v57,v122)
  v124:u64 = call(v56,v123) {"function":"qmodulec0_f41"}
  v125:u64 = const() {"value":0}
  v126:bool = compare.eq(v124,v125)
  branch v126 b11(v55,v56) b12(v55,v56,v57,v59,v60,v124)
block b7(v63:mutbuf,v64:mutbuf,v66:u64)
  v75:u64 = call(v63,v64,v66) {"function":"qmoduler0_f6"}
  v76:u64 = call(v64) {"function":"qmoduler0_f5"}
  v77:u64 = const() {"value":0}
  ret(v77)
block b8(v69:mutbuf,v70:mutbuf,v71:u64,v72:u64,v73:u64)
  v78:u64 = const() {"value":6}
  v79:bool = compare.gt(v73,v78)
  branch v79 b9(v69,v70) b10(v69,v70,v71,v72,v73)
block b9(v80:mutbuf,v81:mutbuf)
  v92:u64 = const() {"value":4096}
  v93:u64 = const() {"value":96}
  v94:u64 = int.add.wrap(v92,v93)
  v95:u64 = const() {"value":1}
  v96:u64 = call(v81,v94,v95) {"function":"qmodulec0_f40"}
  v97:u64 = const() {"value":0}
  ret(v97)
block b10(v86:mutbuf,v87:mutbuf,v88:u64,v89:u64,v90:u64)
  v98:u64 = const() {"value":4096}
  v99:u64 = const() {"value":104}
  v100:u64 = int.add.wrap(v98,v99)
  v101:u64 = call(v87,v100) {"function":"qmodulec0_f41"}
  v102:u64 = call(v86,v101,v90) {"function":"qmodulec0_f40"}
  v103:u64 = const() {"value":8}
  v104:u64 = int.add.wrap(v101,v103)
  v105:u64 = const() {"value":24}
  v106:u64 = int.add.wrap(v89,v105)
  v107:u64 = call(v87,v106) {"function":"qmodulec0_f41"}
  v108:u64 = call(v86,v104,v107) {"function":"qmodulec0_f40"}
  v109:u64 = const() {"value":16}
  v110:u64 = int.add.wrap(v101,v109)
  v111:u64 = call(v87,v100,v110) {"function":"qmodulec0_f40"}
  v112:u64 = int.add.wrap(v88,v103)
  v113:u64 = const() {"value":1}
  v114:u64 = call(v87,v112,v113) {"function":"qmodulec0_f40"}
  v115:u64 = int.add.wrap(v88,v109)
  v116:u64 = int.add.wrap(v89,v103)
  v117:u64 = call(v87,v116) {"function":"qmodulec0_f41"}
  v118:u64 = call(v87,v115,v117) {"function":"qmodulec0_f40"}
  v119:u64 = int.add.wrap(v88,v105)
  v120:u64 = const() {"value":0}
  v121:u64 = call(v87,v119,v120) {"function":"qmodulec0_f40"}
  ret(v120)
block b11(v127:mutbuf,v128:mutbuf)
  v141:u64 = call(v128) {"function":"qmoduler0_f5"}
  v142:u64 = const() {"value":0}
  ret(v142)
block b12(v134:mutbuf,v135:mutbuf,v136:u64,v138:u64,v139:u64,v140:u64)
  v143:u64 = const() {"value":6}
  v144:bool = compare.eq(v138,v143)
  branch v144 b13(v134,v135,v136,v139,v140) b14(v134,v135,v136,v140)
block b13(v145:mutbuf,v146:mutbuf,v147:u64,v150:u64,v151:u64)
  v159:u64 = const() {"value":1}
  v160:bool = compare.eq(v150,v159)
  branch v160 b15(v145,v146,v147,v151) b16(v145,v146,v147,v151)
block b14(v152:mutbuf,v153:mutbuf,v154:u64,v158:u64)
  v201:u64 = const() {"value":24}
  v202:u64 = int.add.wrap(v154,v201)
  v203:u64 = call(v153,v202) {"function":"qmodulec0_f41"}
  v204:u64 = int.add.wrap(v158,v201)
  v205:u64 = call(v153,v204) {"function":"qmodulec0_f41"}
  v206:bool = compare.eq(v203,v205)
  branch v206 b18(v152,v153,v154,v158) b19(v152,v153,v154,v158,v203)
block b15(v161:mutbuf,v162:mutbuf,v163:u64,v167:u64)
  v175:u64 = const() {"value":8}
  v176:u64 = int.add.wrap(v163,v175)
  v177:u64 = const() {"value":2}
  v178:u64 = call(v162,v176,v177) {"function":"qmodulec0_f40"}
  v179:u64 = int.add.wrap(v167,v175)
  v180:u64 = call(v162,v179) {"function":"qmodulec0_f41"}
  v181:u64 = call(v162,v180) {"function":"qmoduler0_f4"}
  jump b17(v161,v162)
block b16(v168:mutbuf,v169:mutbuf,v170:u64,v174:u64)
  v182:u64 = const() {"value":8}
  v183:u64 = int.add.wrap(v170,v182)
  v184:u64 = const() {"value":1}
  v185:u64 = call(v169,v183,v184) {"function":"qmodulec0_f40"}
  v186:u64 = const() {"value":16}
  v187:u64 = int.add.wrap(v170,v186)
  v188:u64 = call(v169,v174) {"function":"qmodulec0_f41"}
  v189:u64 = call(v169,v187,v188) {"function":"qmodulec0_f40"}
  v190:u64 = int.add.wrap(v174,v186)
  v191:u64 = call(v169,v190) {"function":"qmodulec0_f41"}
  v192:u64 = call(v169,v191) {"function":"qmoduler0_f4"}
  jump b17(v168,v169)
block b17(v193:mutbuf,v194:mutbuf)
  v200:u64 = const() {"value":0}
  ret(v200)
block b18(v207:mutbuf,v208:mutbuf,v209:u64,v213:u64)
  v223:u64 = const() {"value":16}
  v224:u64 = int.add.wrap(v209,v223)
  v225:u64 = call(v208,v213) {"function":"qmodulec0_f41"}
  v226:u64 = call(v208,v224,v225) {"function":"qmodulec0_f40"}
  v227:u64 = const() {"value":24}
  v228:u64 = int.add.wrap(v209,v227)
  v229:u64 = const() {"value":0}
  v230:u64 = call(v208,v228,v229) {"function":"qmodulec0_f40"}
  ret(v229)
block b19(v215:mutbuf,v216:mutbuf,v217:u64,v221:u64,v222:u64)
  v231:u64 = const() {"value":16}
  v232:u64 = int.add.wrap(v221,v231)
  v233:u64 = call(v216,v232) {"function":"qmodulec0_f41"}
  v234:u64 = const() {"value":8}
  v235:u64 = int.add.wrap(v221,v234)
  v236:u64 = call(v216,v235) {"function":"qmodulec0_f41"}
  v237:u64 = const() {"value":1}
  v238:bool = compare.eq(v236,v237)
  branch v238 b20(v215,v216,v217,v222,v233) b21(v215,v216,v217,v222,v233,v236)
block b20(v239:mutbuf,v240:mutbuf,v241:u64,v246:u64,v247:u64)
  v259:u64 = const() {"value":8}
  v260:u64 = int.mul.wrap(v246,v259)
  v261:u64 = int.add.wrap(v247,v260)
  v262:u64 = call(v240,v261) {"function":"qmodulec0_f41"}
  jump b24(v239,v240,v241,v246,v262)
block b21(v249:mutbuf,v250:mutbuf,v251:u64,v256:u64,v257:u64,v258:u64)
  v263:u64 = const() {"value":0}
  v264:bool = compare.ne(v258,v263)
  v265:bool = compare.ne(v256,v263)
  v266:bool = bool.or(v264,v265)
  branch v266 b22(v249,v250) b24(v249,v250,v251,v256,v257)
block b22(v267:mutbuf,v268:mutbuf)
  v287:u64 = const() {"value":4096}
  v288:u64 = const() {"value":96}
  v289:u64 = int.add.wrap(v287,v288)
  v290:u64 = const() {"value":1}
  v291:u64 = call(v268,v289,v290) {"function":"qmodulec0_f40"}
  v292:u64 = const() {"value":0}
  ret(v292)
block b24(v293:mutbuf,v294:mutbuf,v295:u64,v300:u64,v301:u64)
  v303:u64 = const() {"value":24}
  v304:u64 = int.add.wrap(v295,v303)
  v305:u64 = const() {"value":1}
  v306:u64 = int.add.wrap(v300,v305)
  v307:u64 = call(v294,v304,v306) {"function":"qmodulec0_f40"}
  v308:u64 = call(v294,v301) {"function":"qmoduler0_f4"}
  v309:u64 = const() {"value":0}
  ret(v309)
end
