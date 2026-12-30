hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":8}
  v6:bool = compare.lt(v4,v5)
  branch v6 b2(v0,v1,v2,v6) b1(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v15:usize = buffer.len(v7)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":32776}
  v18:bool = compare.gt(v16,v17)
  jump b2(v7,v8,v9,v18)
block b2(v11:readbuf,v12:mutbuf,v13:mutbuf,v14:bool)
  branch v14 b4(v11,v12,v13,v14) b3(v11,v12,v13)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf)
  v27:usize = buffer.len(v19)
  v28:u64 = int.cast(v27) {"mode":"wrap"}
  v29:u64 = const() {"value":15}
  v30:u64 = bit.and(v28,v29)
  v31:u64 = const() {"value":8}
  v32:bool = compare.ne(v30,v31)
  jump b4(v19,v20,v21,v32)
block b4(v23:readbuf,v24:mutbuf,v25:mutbuf,v26:bool)
  branch v26 b5(v23,v24,v25) b6(v23,v24,v25)
block b5(v33:readbuf,v34:mutbuf,v35:mutbuf)
  v39:u64 = const() {"value":4294967295}
  v40:u32 = int.cast(v39) {"mode":"wrap"}
  ret(v40)
block b6(v36:readbuf,v37:mutbuf,v38:mutbuf)
  v41:usize = buffer.len(v38)
  v42:u64 = int.cast(v41) {"mode":"wrap"}
  v43:u64 = const() {"value":49152}
  v44:bool = compare.lt(v42,v43)
  branch v44 b8(v36,v37,v38,v44) b7(v36,v37,v38)
block b7(v45:readbuf,v46:mutbuf,v47:mutbuf)
  v53:usize = buffer.len(v46)
  v54:u64 = int.cast(v53) {"mode":"wrap"}
  v55:u64 = const() {"value":72}
  v56:bool = compare.lt(v54,v55)
  jump b8(v45,v46,v47,v56)
block b8(v49:readbuf,v50:mutbuf,v51:mutbuf,v52:bool)
  branch v52 b9(v49,v50,v51) b10(v49,v50,v51)
block b9(v57:readbuf,v58:mutbuf,v59:mutbuf)
  v63:u64 = const() {"value":4294967295}
  v64:u32 = int.cast(v63) {"mode":"wrap"}
  ret(v64)
block b10(v60:readbuf,v61:mutbuf,v62:mutbuf)
  v65:u64 = const() {"value":0}
  v66:usize = int.cast(v65) {"mode":"wrap"}
  v67:u64 = buffer.load.u64.le(v60,v66)
  v68:u64 = const() {"value":4194288}
  v69:bool = compare.gt(v67,v68)
  branch v69 b11(v60,v61,v62) b12(v60,v61,v62,v67)
block b11(v70:readbuf,v71:mutbuf,v72:mutbuf)
  v78:u64 = const() {"value":4294967295}
  v79:u32 = int.cast(v78) {"mode":"wrap"}
  ret(v79)
block b12(v74:readbuf,v75:mutbuf,v76:mutbuf,v77:u64)
  v80:u64 = const() {"value":8}
  v81:u64 = const() {"value":0}
  jump b13(v74,v75,v76,v77,v80,v81,v81,v81,v81,v81,v81,v81,v81,v81)
block b13(v82:readbuf,v83:mutbuf,v84:mutbuf,v85:u64,v86:u64,v87:u64,v88:u64,v89:u64,v90:u64,v91:u64,v92:u64,v93:u64,v94:u64,v95:u64)
  v96:usize = buffer.len(v82)
  v97:u64 = int.cast(v96) {"mode":"wrap"}
  v98:bool = compare.lt(v86,v97)
  branch v98 b14(v82,v83,v84,v85,v86,v87,v88,v89,v90,v91,v92,v93,v94,v95) b15(v82,v83,v84,v87,v88,v89,v90,v91,v92,v93,v94,v95)
block b14(v99:readbuf,v100:mutbuf,v101:mutbuf,v102:u64,v103:u64,v104:u64,v105:u64,v106:u64,v107:u64,v108:u64,v109:u64,v110:u64,v111:u64,v112:u64)
  v127:usize = int.cast(v103) {"mode":"wrap"}
  v128:u64 = buffer.load.u64.le(v99,v127)
  v129:u64 = const() {"value":8}
  v130:u64 = int.add.wrap(v103,v129)
  v131:usize = int.cast(v130) {"mode":"wrap"}
  v132:u64 = buffer.load.u64.le(v99,v131)
  v133:u64 = const() {"value":0}
  v134:bool = compare.eq(v128,v133)
  branch v134 b16(v99,v100,v101,v102,v103,v104,v105,v106,v107,v108,v109,v110,v111,v112,v132) b17(v99,v100,v101,v102,v103,v104,v105,v106,v107,v108,v109,v110,v111,v112,v128,v132)
block b15(v113:readbuf,v114:mutbuf,v115:mutbuf,v118:u64,v119:u64,v120:u64,v121:u64,v122:u64,v123:u64,v124:u64,v125:u64,v126:u64)
  v544:u64 = const() {"value":0}
  jump b35(v113,v114,v115,v118,v119,v120,v121,v122,v123,v124,v125,v126,v544)
block b16(v135:readbuf,v136:mutbuf,v137:mutbuf,v138:u64,v139:u64,v140:u64,v141:u64,v142:u64,v143:u64,v144:u64,v145:u64,v146:u64,v147:u64,v148:u64,v150:u64)
  v167:u64 = int.sub.wrap(v138,v143)
  v168:bool = compare.gt(v150,v167)
  branch v168 b18(v135,v136,v137,v140,v141,v142,v143,v144,v146,v147,v148) b19(v135,v136,v137,v138,v139,v140,v141,v142,v143,v144,v145,v146,v147,v148,v150)
block b17(v151:readbuf,v152:mutbuf,v153:mutbuf,v154:u64,v155:u64,v156:u64,v157:u64,v158:u64,v159:u64,v160:u64,v161:u64,v162:u64,v163:u64,v164:u64,v165:u64,v166:u64)
  v233:u64 = const() {"value":1}
  v234:bool = compare.eq(v165,v233)
  branch v234 b20(v151,v152,v153,v154,v155,v156,v157,v158,v159,v160,v161,v162,v163,v164,v166) b21(v151,v152,v153)
block b18(v169:readbuf,v170:mutbuf,v171:mutbuf,v174:u64,v175:u64,v176:u64,v177:u64,v178:u64,v180:u64,v181:u64,v182:u64)
  v201:u64 = const() {"value":48}
  v202:usize = int.cast(v201) {"mode":"wrap"}
  _ = buffer.store.u64.le(v170,v202,v180)
  v203:u64 = const() {"value":56}
  v204:usize = int.cast(v203) {"mode":"wrap"}
  _ = buffer.store.u64.le(v170,v204,v181)
  v205:u64 = const() {"value":64}
  v206:usize = int.cast(v205) {"mode":"wrap"}
  _ = buffer.store.u64.le(v170,v206,v182)
  v207:u64 = const() {"value":1}
  v208:u64 = int.add.wrap(v176,v207)
  v209:u64 = call(v170,v177,v175,v176,v178,v174,v208) {"function":"f1"}
  v210:u32 = int.cast(v209) {"mode":"wrap"}
  ret(v210)
block b19(v185:readbuf,v186:mutbuf,v187:mutbuf,v188:u64,v189:u64,v190:u64,v191:u64,v192:u64,v193:u64,v194:u64,v195:u64,v196:u64,v197:u64,v198:u64,v200:u64)
  v211:u64 = const() {"value":24}
  v212:u64 = int.mul.wrap(v192,v211)
  v213:usize = int.cast(v212) {"mode":"wrap"}
  _ = buffer.store.u64.le(v187,v213,v200)
  v214:u64 = const() {"value":8}
  v215:u64 = int.add.wrap(v212,v214)
  v216:usize = int.cast(v215) {"mode":"wrap"}
  _ = buffer.store.u64.le(v187,v216,v195)
  v217:u64 = const() {"value":16}
  v218:u64 = int.add.wrap(v212,v217)
  v219:u64 = const() {"value":1}
  v220:usize = int.cast(v218) {"mode":"wrap"}
  _ = buffer.store.u64.le(v187,v220,v219)
  v221:u64 = int.add.wrap(v192,v219)
  v222:u64 = int.add.wrap(v196,v200)
  v223:bool = compare.gt(v222,v197)
  v224:u64 = select(v223,v222,v197)
  v225:u64 = const() {"value":0}
  v226:bool = compare.ne(v200,v225)
  v227:u64 = int.add.wrap(v194,v219)
  v228:u64 = select(v226,v227,v194)
  v229:u64 = int.add.wrap(v193,v200)
  v230:u64 = int.add.wrap(v190,v200)
  v231:bool = compare.gt(v230,v191)
  v232:u64 = select(v231,v230,v191)
  jump b32(v185,v186,v187,v188,v189,v230,v232,v221,v229,v228,v221,v222,v224,v198)
block b20(v235:readbuf,v236:mutbuf,v237:mutbuf,v238:u64,v239:u64,v240:u64,v241:u64,v242:u64,v243:u64,v244:u64,v245:u64,v246:u64,v247:u64,v248:u64,v250:u64)
  v267:u64 = const() {"value":0}
  v268:bool = compare.eq(v250,v267)
  v269:bool = compare.gt(v250,v242)
  v270:bool = bool.or(v268,v269)
  branch v270 b22(v235,v236,v237) b23(v235,v236,v237,v238,v239,v240,v241,v242,v243,v244,v245,v246,v247,v248,v250)
block b21(v251:readbuf,v252:mutbuf,v253:mutbuf)
  v484:u64 = const() {"value":4294967295}
  v485:u32 = int.cast(v484) {"mode":"wrap"}
  ret(v485)
block b22(v271:readbuf,v272:mutbuf,v273:mutbuf)
  v303:u64 = const() {"value":4294967295}
  v304:u32 = int.cast(v303) {"mode":"wrap"}
  ret(v304)
block b23(v287:readbuf,v288:mutbuf,v289:mutbuf,v290:u64,v291:u64,v292:u64,v293:u64,v294:u64,v295:u64,v296:u64,v297:u64,v298:u64,v299:u64,v300:u64,v302:u64)
  v305:u64 = const() {"value":1}
  v306:u64 = int.sub.wrap(v302,v305)
  v307:u64 = const() {"value":24}
  v308:u64 = int.mul.wrap(v306,v307)
  v309:u64 = const() {"value":16}
  v310:u64 = int.add.wrap(v308,v309)
  v311:usize = int.cast(v310) {"mode":"wrap"}
  v312:u64 = buffer.load.u64.le(v289,v311)
  v313:bool = compare.ne(v312,v305)
  branch v313 b24(v287,v288,v289) b25(v287,v288,v289,v290,v291,v292,v293,v294,v295,v296,v297,v298,v299,v300,v302)
block b24(v314:readbuf,v315:mutbuf,v316:mutbuf)
  v346:u64 = const() {"value":4294967295}
  v347:u32 = int.cast(v346) {"mode":"wrap"}
  ret(v347)
block b25(v330:readbuf,v331:mutbuf,v332:mutbuf,v333:u64,v334:u64,v335:u64,v336:u64,v337:u64,v338:u64,v339:u64,v340:u64,v341:u64,v342:u64,v343:u64,v345:u64)
  v348:u64 = const() {"value":1}
  v349:u64 = int.sub.wrap(v345,v348)
  v350:u64 = const() {"value":24}
  v351:u64 = int.mul.wrap(v349,v350)
  v352:usize = int.cast(v351) {"mode":"wrap"}
  v353:u64 = buffer.load.u64.le(v332,v352)
  v354:u64 = int.sub.wrap(v335,v353)
  v355:u64 = const() {"value":16}
  v356:u64 = int.add.wrap(v351,v355)
  v357:u64 = const() {"value":0}
  v358:usize = int.cast(v356) {"mode":"wrap"}
  _ = buffer.store.u64.le(v332,v358,v357)
  jump b26(v330,v331,v332,v333,v334,v354,v336,v337,v338,v339,v340,v341,v342,v343,v340)
block b26(v359:readbuf,v360:mutbuf,v361:mutbuf,v362:u64,v363:u64,v364:u64,v365:u64,v366:u64,v367:u64,v368:u64,v369:u64,v370:u64,v371:u64,v372:u64,v375:u64)
  v376:u64 = const() {"value":0}
  v377:bool = compare.ne(v375,v376)
  branch v377 b27(v359,v360,v361,v362,v363,v364,v365,v366,v367,v368,v369,v370,v371,v372) b32(v359,v360,v361,v362,v363,v364,v365,v366,v367,v368,v369,v370,v371,v372)
block b27(v378:readbuf,v379:mutbuf,v380:mutbuf,v381:u64,v382:u64,v383:u64,v384:u64,v385:u64,v386:u64,v387:u64,v388:u64,v389:u64,v390:u64,v391:u64)
  v412:u64 = const() {"value":1}
  v413:u64 = int.sub.wrap(v388,v412)
  v414:u64 = const() {"value":24}
  v415:u64 = int.mul.wrap(v413,v414)
  v416:u64 = const() {"value":16}
  v417:u64 = int.add.wrap(v415,v416)
  v418:usize = int.cast(v417) {"mode":"wrap"}
  v419:u64 = buffer.load.u64.le(v380,v418)
  v420:bool = compare.eq(v419,v412)
  branch v420 b29(v378,v379,v380,v381,v382,v383,v384,v385,v386,v387,v388,v389,v390,v391) b30(v378,v379,v380,v381,v382,v383,v384,v385,v386,v387,v389,v390,v391,v415)
block b29(v421:readbuf,v422:mutbuf,v423:mutbuf,v424:u64,v425:u64,v426:u64,v427:u64,v428:u64,v429:u64,v430:u64,v431:u64,v432:u64,v433:u64,v434:u64)
  v457:u64 = const() {"value":0}
  jump b26(v421,v422,v423,v424,v425,v426,v427,v428,v429,v430,v431,v432,v433,v434,v457)
block b30(v439:readbuf,v440:mutbuf,v441:mutbuf,v442:u64,v443:u64,v444:u64,v445:u64,v446:u64,v447:u64,v448:u64,v450:u64,v451:u64,v452:u64,v456:u64)
  v458:usize = int.cast(v456) {"mode":"wrap"}
  v459:u64 = buffer.load.u64.le(v441,v458)
  v460:u64 = int.sub.wrap(v450,v459)
  v461:u64 = int.add.wrap(v452,v459)
  v462:u64 = const() {"value":8}
  v463:u64 = int.add.wrap(v456,v462)
  v464:usize = int.cast(v463) {"mode":"wrap"}
  v465:u64 = buffer.load.u64.le(v441,v464)
  jump b26(v439,v440,v441,v442,v443,v444,v445,v446,v447,v448,v465,v460,v451,v461,v465)
block b32(v486:readbuf,v487:mutbuf,v488:mutbuf,v489:u64,v490:u64,v491:u64,v492:u64,v493:u64,v494:u64,v495:u64,v496:u64,v497:u64,v498:u64,v499:u64)
  v502:bool = compare.gt(v491,v497)
  v503:bool = compare.gt(v497,v494)
  v504:bool = bool.or(v502,v503)
  v505:u64 = int.add.wrap(v497,v499)
  v506:bool = compare.ne(v505,v494)
  v507:bool = bool.or(v504,v506)
  branch v507 b33(v486,v487,v488) b34(v486,v487,v488,v489,v490,v491,v492,v493,v494,v495,v496,v497,v498,v499)
block b33(v508:readbuf,v509:mutbuf,v510:mutbuf)
  v540:u64 = const() {"value":4294967295}
  v541:u32 = int.cast(v540) {"mode":"wrap"}
  ret(v541)
block b34(v524:readbuf,v525:mutbuf,v526:mutbuf,v527:u64,v528:u64,v529:u64,v530:u64,v531:u64,v532:u64,v533:u64,v534:u64,v535:u64,v536:u64,v537:u64)
  v542:u64 = const() {"value":16}
  v543:u64 = int.add.wrap(v528,v542)
  jump b13(v524,v525,v526,v527,v543,v529,v530,v531,v532,v533,v534,v535,v536,v537)
block b35(v545:readbuf,v546:mutbuf,v547:mutbuf,v550:u64,v551:u64,v552:u64,v553:u64,v554:u64,v555:u64,v556:u64,v557:u64,v558:u64,v559:u64)
  v560:bool = compare.lt(v559,v552)
  branch v560 b36(v545,v546,v547,v550,v551,v552,v553,v554,v555,v556,v557,v558,v559) b37(v545,v546,v547,v550,v551,v552,v553,v554,v555,v556,v557,v558)
block b36(v561:readbuf,v562:mutbuf,v563:mutbuf,v566:u64,v567:u64,v568:u64,v569:u64,v570:u64,v571:u64,v572:u64,v573:u64,v574:u64,v575:u64)
  v591:u64 = const() {"value":24}
  v592:u64 = int.mul.wrap(v591,v575)
  v593:u64 = const() {"value":16}
  v594:u64 = int.add.wrap(v592,v593)
  v595:usize = int.cast(v594) {"mode":"wrap"}
  v596:u64 = buffer.load.u64.le(v563,v595)
  v597:u64 = const() {"value":0}
  v598:bool = compare.ne(v596,v597)
  branch v598 b38(v561,v562,v563) b39(v561,v562,v563,v566,v567,v568,v569,v570,v571,v572,v573,v574,v575)
block b37(v576:readbuf,v577:mutbuf,v578:mutbuf,v581:u64,v582:u64,v583:u64,v584:u64,v585:u64,v586:u64,v587:u64,v588:u64,v589:u64)
  v633:u64 = const() {"value":0}
  v634:bool = compare.ne(v586,v633)
  v635:bool = compare.ne(v587,v633)
  v636:bool = bool.or(v634,v635)
  branch v636 b40(v576,v577,v578) b41(v576,v577,v578,v581,v582,v583,v584,v585,v587,v588,v589)
block b38(v599:readbuf,v600:mutbuf,v601:mutbuf)
  v629:u64 = const() {"value":4294967295}
  v630:u32 = int.cast(v629) {"mode":"wrap"}
  ret(v630)
block b39(v614:readbuf,v615:mutbuf,v616:mutbuf,v619:u64,v620:u64,v621:u64,v622:u64,v623:u64,v624:u64,v625:u64,v626:u64,v627:u64,v628:u64)
  v631:u64 = const() {"value":1}
  v632:u64 = int.add.wrap(v628,v631)
  jump b35(v614,v615,v616,v619,v620,v621,v622,v623,v624,v625,v626,v627,v632)
block b40(v637:readbuf,v638:mutbuf,v639:mutbuf)
  v667:u64 = const() {"value":4294967295}
  v668:u32 = int.cast(v667) {"mode":"wrap"}
  ret(v668)
block b41(v652:readbuf,v653:mutbuf,v654:mutbuf,v657:u64,v658:u64,v659:u64,v660:u64,v661:u64,v663:u64,v664:u64,v665:u64)
  v669:u64 = const() {"value":48}
  v670:usize = int.cast(v669) {"mode":"wrap"}
  _ = buffer.store.u64.le(v653,v670,v663)
  v671:u64 = const() {"value":56}
  v672:usize = int.cast(v671) {"mode":"wrap"}
  _ = buffer.store.u64.le(v653,v672,v664)
  v673:u64 = const() {"value":64}
  v674:usize = int.cast(v673) {"mode":"wrap"}
  _ = buffer.store.u64.le(v653,v674,v665)
  v675:u64 = const() {"value":0}
  v676:u64 = call(v653,v660,v658,v659,v661,v657,v675) {"function":"f1"}
  v677:u32 = int.cast(v676) {"mode":"wrap"}
  ret(v677)
end
fn f1(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64)
  v7:u64 = const() {"value":0}
  v8:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v8,v1)
  v9:u64 = const() {"value":8}
  v10:usize = int.cast(v9) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v10,v2)
  v11:u64 = const() {"value":16}
  v12:usize = int.cast(v11) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v12,v3)
  v13:u64 = const() {"value":24}
  v14:usize = int.cast(v13) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v14,v4)
  v15:u64 = const() {"value":32}
  v16:usize = int.cast(v15) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v16,v5)
  v17:u64 = const() {"value":40}
  v18:usize = int.cast(v17) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v18,v6)
  v19:u64 = const() {"value":72}
  ret(v19)
end
