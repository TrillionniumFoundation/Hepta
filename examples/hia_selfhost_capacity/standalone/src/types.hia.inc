fn qt0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v1)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":67108864}
  v6:bool = compare.lt(v4,v5)
  branch v6 b2(v0,v1,v2,v6) b1(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v15:usize = buffer.len(v9)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":134217728}
  v18:bool = compare.lt(v16,v17)
  jump b2(v7,v8,v9,v18)
block b2(v11:readbuf,v12:mutbuf,v13:mutbuf,v14:bool)
  branch v14 b4(v11,v12,v13,v14) b3(v11,v12,v13)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf)
  v27:usize = buffer.len(v19)
  v28:u64 = int.cast(v27) {"mode":"wrap"}
  v29:u64 = const() {"value":8388736}
  v30:bool = compare.gt(v28,v29)
  jump b4(v19,v20,v21,v30)
block b4(v23:readbuf,v24:mutbuf,v25:mutbuf,v26:bool)
  branch v26 b5(v23,v24,v25) b6(v23,v24,v25)
block b5(v31:readbuf,v32:mutbuf,v33:mutbuf)
  v37:u64 = const() {"value":4294967280}
  v38:u32 = int.cast(v37) {"mode":"wrap"}
  ret(v38)
block b6(v34:readbuf,v35:mutbuf,v36:mutbuf)
  v39:u64 = const() {"value":48}
  v40:u64 = const() {"value":262144}
  v41:u64 = call(v36,v39,v40) {"function":"qmodulef0_f21"}
  v42:u64 = const() {"value":56}
  v43:u64 = const() {"value":128}
  v44:u64 = call(v36,v42,v43) {"function":"qmodulef0_f21"}
  v45:u32 = call(v34,v35,v36) {"function":"qmodulet0_f78"}
  v46:u64 = int.cast(v45) {"mode":"wrap"}
  v47:u64 = call(v46) {"function":"qmodulef0_f8"}
  v48:u64 = const() {"value":4294967292}
  v49:bool = compare.ge(v47,v48)
  branch v49 b7(v34,v35,v36,v47) b8(v34,v35,v36,v47)
block b7(v50:readbuf,v51:mutbuf,v52:mutbuf,v53:u64)
  v58:u32 = int.cast(v53) {"mode":"wrap"}
  ret(v58)
block b8(v54:readbuf,v55:mutbuf,v56:mutbuf,v57:u64)
  v59:u64 = const() {"value":33554432}
  v60:u64 = call(v55,v56,v59,v57) {"function":"qmodulet0_f1"}
  v61:u64 = const() {"value":64}
  v62:u64 = int.add.wrap(v59,v61)
  v63:u64 = const() {"value":1}
  v64:u64 = call(v56,v62,v63) {"function":"qmodulet0_f11"}
  v65:u64 = const() {"value":0}
  v66:u64 = const() {"value":4}
  v67:u64 = const() {"value":1953066601}
  v68:u64 = call(v56,v64,v66,v67,v65,v65) {"function":"qmodulet0_f14"}
  v69:bool = compare.eq(v68,v63)
  branch v69 b9(v54,v55,v56,v57,v62,v65) b10(v54,v55,v56,v62,v64)
block b9(v70:readbuf,v71:mutbuf,v72:mutbuf,v73:u64,v74:u64,v76:u64)
  v84:u64 = const() {"value":1}
  v85:u64 = const() {"value":2}
  v86:u64 = bit.or(v84,v85)
  v87:u64 = const() {"value":4}
  v88:u64 = bit.or(v86,v87)
  v89:u64 = const() {"value":8}
  v90:u64 = bit.or(v88,v89)
  v91:u64 = call(v72,v74,v90) {"function":"qmodulet0_f12"}
  v92:u64 = const() {"value":0}
  v93:bool = compare.eq(v91,v92)
  branch v93 b11(v70,v71,v72) b12(v70,v71,v72,v73,v74,v76)
block b10(v77:readbuf,v78:mutbuf,v79:mutbuf,v81:u64,v82:u64)
  v281:u64 = const() {"value":100663296}
  v282:u64 = call(v79,v281) {"function":"qmodulef0_f20"}
  v283:u64 = const() {"value":3544424549871339848}
  v284:bool = compare.ne(v282,v283)
  branch v284 b25(v77,v78,v79,v81,v82,v284) b24(v77,v78,v79,v81,v82)
block b11(v94:readbuf,v95:mutbuf,v96:mutbuf)
  v108:u64 = const() {"value":4294967281}
  v109:u32 = int.cast(v108) {"mode":"wrap"}
  ret(v109)
block b12(v101:readbuf,v102:mutbuf,v103:mutbuf,v104:u64,v105:u64,v107:u64)
  v110:u64 = const() {"value":4}
  v111:u64 = call(v103,v105,v110) {"function":"qmodulet0_f11"}
  v112:u64 = const() {"value":8}
  v113:u64 = call(v103,v105,v112) {"function":"qmodulet0_f11"}
  v114:u64 = call(v103,v111) {"function":"qmodulet0_f5"}
  v115:u64 = const() {"value":1}
  v116:bool = compare.ne(v114,v115)
  branch v116 b13(v101,v102,v103,v104,v107,v111,v113) b14(v101,v102,v103,v104,v107,v111,v113,v116)
block b13(v117:readbuf,v118:mutbuf,v119:mutbuf,v120:u64,v123:u64,v124:u64,v125:u64)
  v137:u64 = call(v119,v124) {"function":"qmodulet0_f5"}
  v138:u64 = const() {"value":2}
  v139:bool = compare.ne(v137,v138)
  jump b14(v117,v118,v119,v120,v123,v124,v125,v139)
block b14(v127:readbuf,v128:mutbuf,v129:mutbuf,v130:u64,v133:u64,v134:u64,v135:u64,v136:bool)
  branch v136 b16(v127,v128,v129,v130,v133,v134,v135,v136) b15(v127,v128,v129,v130,v133,v134,v135)
block b15(v140:readbuf,v141:mutbuf,v142:mutbuf,v143:u64,v146:u64,v147:u64,v148:u64)
  v160:u64 = call(v142,v148) {"function":"qmodulet0_f5"}
  v161:u64 = const() {"value":1}
  v162:bool = compare.ne(v160,v161)
  branch v162 b17(v140,v141,v142,v143,v146,v147,v148) b16(v140,v141,v142,v143,v146,v147,v148,v162)
block b16(v150:readbuf,v151:mutbuf,v152:mutbuf,v153:u64,v156:u64,v157:u64,v158:u64,v159:bool)
  branch v159 b19(v150,v151,v152) b20(v150,v151,v152,v153,v156,v157,v158)
block b17(v163:readbuf,v164:mutbuf,v165:mutbuf,v166:u64,v169:u64,v170:u64,v171:u64)
  v185:u64 = call(v165,v171) {"function":"qmodulet0_f5"}
  v186:u64 = const() {"value":2}
  v187:bool = compare.ne(v185,v186)
  jump b16(v163,v164,v165,v166,v169,v170,v171,v187)
block b19(v188:readbuf,v189:mutbuf,v190:mutbuf)
  v206:u64 = const() {"value":4294967281}
  v207:u32 = int.cast(v206) {"mode":"wrap"}
  ret(v207)
block b20(v197:readbuf,v198:mutbuf,v199:mutbuf,v200:u64,v203:u64,v204:u64,v205:u64)
  v208:u64 = const() {"value":100663296}
  v209:u64 = const() {"value":33554432}
  v210:u64 = const() {"value":0}
  v211:usize = int.cast(v208) {"mode":"wrap"}
  v212:usize = int.cast(v209) {"mode":"wrap"}
  v213:u8 = int.cast(v210) {"mode":"wrap"}
  _ = buffer.fill_range(v199,v211,v212,v213)
  v214:u64 = const() {"value":3544424549871339848}
  v215:u64 = call(v199,v208,v214) {"function":"qmodulef0_f21"}
  v216:u64 = const() {"value":56}
  v217:u64 = int.add.wrap(v208,v216)
  v218:u64 = call(v199,v204) {"function":"qmodulet0_f5"}
  v219:u64 = const() {"value":2}
  v220:bool = compare.eq(v218,v219)
  v221:u64 = const() {"value":1}
  v222:u64 = select(v220,v221,v210)
  v223:u64 = call(v199,v217,v222) {"function":"qmodulef0_f21"}
  v224:u64 = const() {"value":64}
  v225:u64 = int.add.wrap(v208,v224)
  v226:u64 = call(v199,v205) {"function":"qmodulet0_f5"}
  v227:bool = compare.eq(v226,v219)
  v228:u64 = select(v227,v221,v210)
  v229:u64 = call(v199,v225,v228) {"function":"qmodulef0_f21"}
  v230:u64 = const() {"value":67108864}
  v231:u64 = call(v198,v199,v230,v200) {"function":"qmodulet0_f1"}
  v232:u64 = const() {"value":80}
  v233:u64 = int.add.wrap(v208,v232)
  v234:u64 = call(v199,v233,v221) {"function":"qmodulef0_f21"}
  v235:u64 = const() {"value":96}
  v236:u64 = int.add.wrap(v208,v235)
  v237:u64 = const() {"value":113246208}
  v238:u64 = call(v199,v236,v237) {"function":"qmodulef0_f21"}
  v239:u64 = const() {"value":160}
  v240:u64 = int.add.wrap(v208,v239)
  v241:u64 = const() {"value":132120576}
  v242:u64 = call(v199,v240,v241) {"function":"qmodulef0_f21"}
  v243:u64 = call(v199) {"function":"qmodulet0_f21"}
  v244:u64 = int.add.wrap(v230,v224)
  v245:u64 = call(v199,v244,v219) {"function":"qmodulet0_f11"}
  v246:u64 = call(v199,v245) {"function":"qmodulet0_f22"}
  v247:u64 = call(v199) {"function":"qmodulet0_f2"}
  v248:bool = compare.eq(v247,v210)
  branch v248 b21(v197,v198,v199,v203) b56(v197,v198,v199,v203)
block b21(v249:readbuf,v250:mutbuf,v251:mutbuf,v255:u64)
  v267:u64 = const() {"value":100663296}
  v268:u64 = const() {"value":48}
  v269:u64 = int.add.wrap(v267,v268)
  v270:u64 = const() {"value":1}
  v271:u64 = call(v251,v269,v270) {"function":"qmodulef0_f21"}
  jump b56(v249,v250,v251,v255)
block b24(v285:readbuf,v286:mutbuf,v287:mutbuf,v289:u64,v290:u64)
  v301:u64 = const() {"value":100663296}
  v302:u64 = const() {"value":48}
  v303:u64 = int.add.wrap(v301,v302)
  v304:u64 = call(v287,v303) {"function":"qmodulef0_f20"}
  v305:u64 = const() {"value":1}
  v306:bool = compare.ne(v304,v305)
  jump b25(v285,v286,v287,v289,v290,v306)
block b25(v293:readbuf,v294:mutbuf,v295:mutbuf,v297:u64,v298:u64,v300:bool)
  branch v300 b26(v293,v294,v295) b27(v293,v294,v295,v297,v298)
block b26(v307:readbuf,v308:mutbuf,v309:mutbuf)
  v321:u64 = const() {"value":4294967282}
  v322:u32 = int.cast(v321) {"mode":"wrap"}
  ret(v322)
block b27(v314:readbuf,v315:mutbuf,v316:mutbuf,v318:u64,v319:u64)
  v323:u64 = const() {"value":100663296}
  v324:u64 = const() {"value":8}
  v325:u64 = int.add.wrap(v323,v324)
  v326:u64 = const() {"value":0}
  v327:u64 = call(v316,v325,v326) {"function":"qmodulef0_f21"}
  v328:u64 = const() {"value":7}
  v329:u64 = const() {"value":28559180746155378}
  v330:u64 = call(v316,v319,v328,v329,v326,v326) {"function":"qmodulet0_f14"}
  v331:u64 = const() {"value":1}
  v332:bool = compare.eq(v330,v331)
  branch v332 b28(v314,v315,v316,v318) b29(v314,v315,v316,v318,v319)
block b28(v333:readbuf,v334:mutbuf,v335:mutbuf,v337:u64)
  v347:u64 = const() {"value":1}
  v348:u64 = const() {"value":16}
  v349:u64 = bit.or(v347,v348)
  v350:u64 = call(v335,v337,v349) {"function":"qmodulet0_f12"}
  v351:u64 = const() {"value":0}
  v352:bool = compare.eq(v350,v351)
  branch v352 b30(v333,v334,v335) b31(v333,v334,v335,v337)
block b29(v340:readbuf,v341:mutbuf,v342:mutbuf,v344:u64,v345:u64)
  v372:u64 = const() {"value":7}
  v373:u64 = const() {"value":30506403037864304}
  v374:u64 = const() {"value":0}
  v375:u64 = call(v342,v345,v372,v373,v374,v374) {"function":"qmodulet0_f14"}
  v376:u64 = const() {"value":1}
  v377:bool = compare.eq(v375,v376)
  branch v377 b32(v340,v341,v342,v344) b33(v340,v341,v342,v344,v345)
block b30(v353:readbuf,v354:mutbuf,v355:mutbuf)
  v367:u64 = const() {"value":4294967281}
  v368:u32 = int.cast(v367) {"mode":"wrap"}
  ret(v368)
block b31(v360:readbuf,v361:mutbuf,v362:mutbuf,v364:u64)
  v369:u64 = const() {"value":16}
  v370:u64 = call(v362,v364,v369) {"function":"qmodulet0_f11"}
  v371:u64 = call(v362,v370) {"function":"qmodulet0_f33"}
  jump b56(v360,v361,v362,v371)
block b32(v378:readbuf,v379:mutbuf,v380:mutbuf,v382:u64)
  v392:u64 = const() {"value":1}
  v393:u64 = const() {"value":32}
  v394:u64 = bit.or(v392,v393)
  v395:u64 = const() {"value":64}
  v396:u64 = bit.or(v394,v395)
  v397:u64 = call(v380,v382,v396) {"function":"qmodulet0_f12"}
  v398:u64 = const() {"value":0}
  v399:bool = compare.eq(v397,v398)
  branch v399 b34(v378,v379,v380) b35(v378,v379,v380,v382)
block b33(v385:readbuf,v386:mutbuf,v387:mutbuf,v389:u64,v390:u64)
  v489:u64 = const() {"value":7}
  v490:u64 = const() {"value":32491021307310703}
  v491:u64 = const() {"value":0}
  v492:u64 = call(v387,v390,v489,v490,v491,v491) {"function":"qmodulet0_f14"}
  v493:u64 = const() {"value":1}
  v494:bool = compare.eq(v492,v493)
  branch v494 b42(v385,v386,v387,v389) b43(v385,v386,v387,v389,v390)
block b34(v400:readbuf,v401:mutbuf,v402:mutbuf)
  v414:u64 = const() {"value":4294967281}
  v415:u32 = int.cast(v414) {"mode":"wrap"}
  ret(v415)
block b35(v407:readbuf,v408:mutbuf,v409:mutbuf,v411:u64)
  v416:u64 = const() {"value":32}
  v417:u64 = call(v409,v411,v416) {"function":"qmodulet0_f11"}
  v418:u64 = call(v407,v409,v417) {"function":"qmodulet0_f42"}
  v419:u64 = const() {"value":0}
  v420:bool = compare.eq(v418,v419)
  branch v420 b37(v407,v408,v409,v411,v418,v420) b36(v407,v408,v409,v411,v418)
block b36(v421:readbuf,v422:mutbuf,v423:mutbuf,v425:u64,v428:u64)
  v439:u64 = const() {"value":100663296}
  v440:u64 = const() {"value":16}
  v441:u64 = int.add.wrap(v439,v440)
  v442:u64 = call(v423,v441) {"function":"qmodulef0_f20"}
  v443:bool = compare.gt(v428,v442)
  jump b37(v421,v422,v423,v425,v428,v443)
block b37(v430:readbuf,v431:mutbuf,v432:mutbuf,v434:u64,v437:u64,v438:bool)
  branch v438 b39(v430,v431,v432,v434,v437,v438) b38(v430,v431,v432,v434,v437)
block b38(v444:readbuf,v445:mutbuf,v446:mutbuf,v448:u64,v451:u64)
  v462:u64 = call(v451) {"function":"qmodulec0_f17"}
  v463:u64 = const() {"value":37872}
  v464:u64 = int.add.wrap(v462,v463)
  v465:u64 = call(v446,v464) {"function":"qmodulef0_f20"}
  v466:u64 = const() {"value":0}
  v467:bool = compare.eq(v465,v466)
  jump b39(v444,v445,v446,v448,v451,v467)
block b39(v453:readbuf,v454:mutbuf,v455:mutbuf,v457:u64,v460:u64,v461:bool)
  branch v461 b40(v453,v454,v455) b41(v453,v454,v455,v457,v460)
block b40(v468:readbuf,v469:mutbuf,v470:mutbuf)
  v484:u64 = const() {"value":4294967281}
  v485:u32 = int.cast(v484) {"mode":"wrap"}
  ret(v485)
block b41(v476:readbuf,v477:mutbuf,v478:mutbuf,v480:u64,v483:u64)
  v486:u64 = const() {"value":64}
  v487:u64 = call(v478,v480,v486) {"function":"qmodulet0_f11"}
  v488:u64 = call(v478,v483,v487) {"function":"qmodulet0_f41"}
  jump b56(v476,v477,v478,v488)
block b42(v495:readbuf,v496:mutbuf,v497:mutbuf,v499:u64)
  v509:u64 = call(v495,v497,v499) {"function":"qmodulet0_f47"}
  v510:u64 = const() {"value":0}
  v511:bool = compare.eq(v509,v510)
  branch v511 b44(v495,v496,v497) b45(v495,v496,v497,v499)
block b43(v502:readbuf,v503:mutbuf,v504:mutbuf,v506:u64,v507:u64)
  v529:u64 = const() {"value":10}
  v530:u64 = const() {"value":7310579615589884272}
  v531:u64 = const() {"value":29554}
  v532:u64 = const() {"value":0}
  v533:u64 = call(v504,v507,v529,v530,v531,v532) {"function":"qmodulet0_f14"}
  v534:u64 = const() {"value":1}
  v535:bool = compare.eq(v533,v534)
  branch v535 b46(v502,v503,v504,v506) b47(v502,v503,v504,v506,v507)
block b44(v512:readbuf,v513:mutbuf,v514:mutbuf)
  v526:u64 = const() {"value":4294967281}
  v527:u32 = int.cast(v526) {"mode":"wrap"}
  ret(v527)
block b45(v519:readbuf,v520:mutbuf,v521:mutbuf,v523:u64)
  v528:u32 = call(v519,v520,v521,v523) {"function":"qmodulet0_f50"}
  ret(v528)
block b46(v536:readbuf,v537:mutbuf,v538:mutbuf,v540:u64)
  v550:u64 = const() {"value":1}
  v551:u64 = const() {"value":512}
  v552:u64 = bit.or(v550,v551)
  v553:u64 = call(v538,v540,v552) {"function":"qmodulet0_f12"}
  v554:u64 = const() {"value":0}
  v555:bool = compare.eq(v553,v554)
  branch v555 b48(v536,v537,v538) b49(v536,v537,v538,v540)
block b47(v543:readbuf,v544:mutbuf,v545:mutbuf,v547:u64,v548:u64)
  v576:u64 = const() {"value":13}
  v577:u64 = const() {"value":8030604640681943412}
  v578:u64 = const() {"value":465725255540}
  v579:u64 = const() {"value":0}
  v580:u64 = call(v545,v548,v576,v577,v578,v579) {"function":"qmodulet0_f14"}
  v581:u64 = const() {"value":1}
  v582:bool = compare.eq(v580,v581)
  branch v582 b50(v543,v544,v545,v547) b51(v543,v544,v545)
block b48(v556:readbuf,v557:mutbuf,v558:mutbuf)
  v570:u64 = const() {"value":4294967281}
  v571:u32 = int.cast(v570) {"mode":"wrap"}
  ret(v571)
block b49(v563:readbuf,v564:mutbuf,v565:mutbuf,v567:u64)
  v572:u64 = const() {"value":512}
  v573:u64 = call(v565,v567,v572) {"function":"qmodulet0_f11"}
  v574:u64 = call(v565,v573) {"function":"qmodulet0_f44"}
  v575:u32 = call(v564,v565,v573) {"function":"qmodulet0_f45"}
  ret(v575)
block b50(v583:readbuf,v584:mutbuf,v585:mutbuf,v587:u64)
  v597:u64 = call(v583,v585,v587) {"function":"qmodulet0_f46"}
  v598:u64 = const() {"value":18446744073709551615}
  v599:bool = compare.eq(v597,v598)
  branch v599 b52(v583,v584,v585) b56(v583,v584,v585,v597)
block b51(v590:readbuf,v591:mutbuf,v592:mutbuf)
  v616:u64 = const() {"value":4294967281}
  v617:u32 = int.cast(v616) {"mode":"wrap"}
  ret(v617)
block b52(v600:readbuf,v601:mutbuf,v602:mutbuf)
  v614:u64 = const() {"value":4294967281}
  v615:u32 = int.cast(v614) {"mode":"wrap"}
  ret(v615)
block b56(v632:readbuf,v633:mutbuf,v634:mutbuf,v638:u64)
  v639:u64 = call(v634) {"function":"qmodulet0_f2"}
  v640:u64 = const() {"value":0}
  v641:bool = compare.ne(v639,v640)
  v642:u64 = select(v641,v640,v638)
  v643:u32 = call(v633,v634,v642) {"function":"qmodulet0_f72"}
  ret(v643)
end
fn qmodulet0_f1(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4)
block b1(v5:mutbuf,v6:mutbuf,v7:u64,v8:u64,v9:u64)
  v10:u64 = const() {"value":8}
  v11:u64 = int.add.wrap(v9,v10)
  v12:bool = compare.le(v11,v8)
  branch v12 b2(v5,v6,v7,v8,v9) b4(v5,v6,v7,v8,v9)
block b2(v13:mutbuf,v14:mutbuf,v15:u64,v16:u64,v17:u64)
  v23:u64 = int.add.wrap(v15,v17)
  v24:u64 = call(v13,v17) {"function":"qmodulef0_f20"}
  v25:u64 = call(v14,v23,v24) {"function":"qmodulef0_f21"}
  v26:u64 = const() {"value":8}
  v27:u64 = int.add.wrap(v17,v26)
  jump b1(v13,v14,v15,v16,v27)
block b4(v28:mutbuf,v29:mutbuf,v30:u64,v31:u64,v32:u64)
  v33:bool = compare.lt(v32,v31)
  branch v33 b5(v28,v29,v30,v31,v32) b6(v28,v29)
block b5(v34:mutbuf,v35:mutbuf,v36:u64,v37:u64,v38:u64)
  v44:u64 = int.add.wrap(v36,v38)
  v45:usize = int.cast(v38) {"mode":"wrap"}
  v46:u8 = buffer.load(v34,v45)
  v47:u64 = int.cast(v46) {"mode":"wrap"}
  v48:usize = int.cast(v44) {"mode":"wrap"}
  v49:u8 = int.cast(v47) {"mode":"wrap"}
  _ = buffer.store(v35,v48,v49)
  v50:u64 = const() {"value":1}
  v51:u64 = int.add.wrap(v38,v50)
  jump b4(v34,v35,v36,v37,v51)
block b6(v39:mutbuf,v40:mutbuf)
  v52:u64 = const() {"value":0}
  ret(v52)
end
fn qmodulet0_f2(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":100663296}
  v2:u64 = const() {"value":8}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = call(v0,v3) {"function":"qmodulef0_f20"}
  ret(v4)
end
fn qmodulet0_f3(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0) {"function":"qmodulet0_f2"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.eq(v2,v3)
  branch v4 b1(v0,v1) b3(v0)
block b1(v5:mutbuf,v6:u64)
  v9:u64 = const() {"value":100663296}
  v10:u64 = const() {"value":8}
  v11:u64 = int.add.wrap(v9,v10)
  v12:u64 = call(v5,v11,v6) {"function":"qmodulef0_f21"}
  jump b3(v5)
block b3(v13:mutbuf)
  v15:u64 = const() {"value":0}
  ret(v15)
end
fn qmodulet0_f4(v0:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  v1:u64 = const() {"value":67108864}
  v2:bool = compare.lt(v0,v1)
  v3:u64 = const() {"value":33554432}
  v4:u64 = select(v2,v3,v1)
  ret(v4)
end
fn qmodulet0_f5(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":18446744073709551615}
  v3:bool = compare.eq(v1,v2)
  branch v3 b1(v0) b2(v0,v1)
block b1(v4:mutbuf)
  v8:u64 = const() {"value":18446744073709551615}
  ret(v8)
block b2(v6:mutbuf,v7:u64)
  v9:u64 = call(v6,v7) {"function":"qmodulef0_f20"}
  ret(v9)
end
fn qmodulet0_f6(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":18446744073709551615}
  v3:bool = compare.eq(v1,v2)
  branch v3 b1(v0) b2(v0,v1)
block b1(v4:mutbuf)
  v8:u64 = const() {"value":0}
  ret(v8)
block b2(v6:mutbuf,v7:u64)
  v9:u64 = const() {"value":32}
  v10:u64 = int.add.wrap(v7,v9)
  v11:u64 = call(v6,v10) {"function":"qmodulef0_f20"}
  ret(v11)
end
fn qmodulet0_f7(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v1) {"function":"qmodulet0_f4"}
  v3:u64 = const() {"value":24}
  v4:u64 = int.add.wrap(v1,v3)
  v5:u64 = call(v0,v4) {"function":"qmodulef0_f20"}
  v6:u64 = int.add.wrap(v2,v5)
  ret(v6)
end
fn qmodulet0_f8(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"qmodulet0_f5"}
  v3:u64 = const() {"value":5}
  v4:bool = compare.ne(v2,v3)
  branch v4 b1(v0,v1) b2(v0,v1,v4)
block b1(v5:mutbuf,v6:u64)
  v11:u64 = call(v5,v6) {"function":"qmodulet0_f5"}
  v12:u64 = const() {"value":6}
  v13:bool = compare.ne(v11,v12)
  jump b2(v5,v6,v13)
block b2(v8:mutbuf,v9:u64,v10:bool)
  branch v10 b3(v8) b4(v8,v9)
block b3(v14:mutbuf)
  v18:u64 = const() {"value":18446744073709551615}
  ret(v18)
block b4(v16:mutbuf,v17:u64)
  v19:u64 = const() {"value":24}
  v20:u64 = int.add.wrap(v17,v19)
  v21:u64 = call(v16,v20) {"function":"qmodulef0_f20"}
  v22:u64 = const() {"value":18446744073709551615}
  v23:bool = compare.eq(v21,v22)
  v24:u64 = call(v17) {"function":"qmodulet0_f4"}
  v25:u64 = const() {"value":64}
  v26:u64 = int.add.wrap(v24,v25)
  v27:u64 = const() {"value":56}
  v28:u64 = int.mul.wrap(v21,v27)
  v29:u64 = int.add.wrap(v26,v28)
  v30:u64 = select(v23,v22,v29)
  ret(v30)
end
fn qmodulet0_f9(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":18446744073709551615}
  v3:bool = compare.eq(v1,v2)
  branch v3 b1(v0) b2(v0,v1)
block b1(v4:mutbuf)
  v8:u64 = const() {"value":18446744073709551615}
  ret(v8)
block b2(v6:mutbuf,v7:u64)
  v9:u64 = const() {"value":16}
  v10:u64 = int.add.wrap(v7,v9)
  v11:u64 = call(v6,v10) {"function":"qmodulef0_f20"}
  v12:u64 = const() {"value":18446744073709551615}
  v13:bool = compare.eq(v11,v12)
  v14:u64 = call(v7) {"function":"qmodulet0_f4"}
  v15:u64 = const() {"value":64}
  v16:u64 = int.add.wrap(v14,v15)
  v17:u64 = const() {"value":56}
  v18:u64 = int.mul.wrap(v11,v17)
  v19:u64 = int.add.wrap(v16,v18)
  v20:u64 = select(v13,v12,v19)
  ret(v20)
end
fn qmodulet0_f10(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0,v1) {"function":"qmodulet0_f8"}
  v4:u64 = const() {"value":0}
  jump b1(v0,v2,v3,v4)
block b1(v5:mutbuf,v7:u64,v8:u64,v9:u64)
  v10:bool = compare.lt(v9,v7)
  v11:u64 = const() {"value":18446744073709551615}
  v12:bool = compare.ne(v8,v11)
  v13:bool = bool.and(v10,v12)
  branch v13 b2(v5,v7,v8,v9) b3(v5,v8)
block b2(v14:mutbuf,v16:u64,v17:u64,v18:u64)
  v24:u64 = call(v14,v17) {"function":"qmodulet0_f9"}
  v25:u64 = const() {"value":1}
  v26:u64 = int.add.wrap(v18,v25)
  jump b1(v14,v16,v24,v26)
block b3(v19:mutbuf,v22:u64)
  ret(v22)
end
fn qmodulet0_f11(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0,v1) {"function":"qmodulet0_f5"}
  v4:u64 = const() {"value":6}
  v5:bool = compare.ne(v3,v4)
  branch v5 b1(v0) b2(v0,v1,v2)
block b1(v6:mutbuf)
  v12:u64 = const() {"value":18446744073709551615}
  ret(v12)
block b2(v9:mutbuf,v10:u64,v11:u64)
  v13:u64 = call(v9,v10) {"function":"qmodulet0_f8"}
  jump b3(v9,v11,v13)
block b3(v14:mutbuf,v16:u64,v17:u64)
  v18:u64 = const() {"value":18446744073709551615}
  v19:bool = compare.ne(v17,v18)
  branch v19 b4(v14,v16,v17) b5(v14)
block b4(v20:mutbuf,v22:u64,v23:u64)
  v28:u64 = call(v20,v23) {"function":"qmodulet0_f75"}
  v29:bool = compare.eq(v28,v22)
  branch v29 b6(v20,v23) b7(v20,v22,v23)
block b5(v24:mutbuf)
  v39:u64 = const() {"value":18446744073709551615}
  ret(v39)
block b6(v30:mutbuf,v33:u64)
  ret(v33)
block b7(v34:mutbuf,v36:u64,v37:u64)
  v38:u64 = call(v34,v37) {"function":"qmodulet0_f9"}
  jump b3(v34,v36,v38)
end
fn qmodulet0_f12(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0,v1) {"function":"qmodulet0_f5"}
  v4:u64 = const() {"value":6}
  v5:bool = compare.ne(v3,v4)
  branch v5 b1(v0) b2(v0,v1,v2)
block b1(v6:mutbuf)
  v12:u64 = const() {"value":0}
  ret(v12)
block b2(v9:mutbuf,v10:u64,v11:u64)
  v13:u64 = const() {"value":0}
  v14:u64 = call(v9,v10) {"function":"qmodulet0_f8"}
  jump b3(v9,v11,v13,v14)
block b3(v15:mutbuf,v17:u64,v18:u64,v19:u64)
  v20:u64 = const() {"value":18446744073709551615}
  v21:bool = compare.ne(v19,v20)
  branch v21 b4(v15,v17,v18,v19) b5(v15,v17,v18)
block b4(v22:mutbuf,v24:u64,v25:u64,v26:u64)
  v32:u64 = call(v22,v26) {"function":"qmodulet0_f75"}
  v33:u64 = const() {"value":0}
  v34:bool = compare.eq(v32,v33)
  branch v34 b6(v22) b7(v22,v24,v25,v26,v32)
block b5(v27:mutbuf,v29:u64,v30:u64)
  v50:bool = compare.eq(v30,v29)
  v51:u64 = const() {"value":1}
  v52:u64 = const() {"value":0}
  v53:u64 = select(v50,v51,v52)
  ret(v53)
block b6(v35:mutbuf)
  v47:u64 = const() {"value":0}
  ret(v47)
block b7(v41:mutbuf,v43:u64,v44:u64,v45:u64,v46:u64)
  v48:u64 = bit.or(v44,v46)
  v49:u64 = call(v41,v45) {"function":"qmodulet0_f9"}
  jump b3(v41,v43,v48,v49)
end
fn qmodulet0_f13(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64)
  v7:bool = compare.ne(v2,v3)
  branch v7 b1(v0) b2(v0,v1,v3,v4,v5,v6)
block b1(v8:mutbuf)
  v22:u64 = const() {"value":0}
  ret(v22)
block b2(v15:mutbuf,v16:u64,v18:u64,v19:u64,v20:u64,v21:u64)
  v23:u64 = const() {"value":0}
  jump b3(v15,v16,v18,v19,v20,v21,v23)
block b3(v24:mutbuf,v25:u64,v27:u64,v28:u64,v29:u64,v30:u64,v31:u64)
  v32:bool = compare.lt(v31,v27)
  branch v32 b4(v24,v25,v27,v28,v29,v30,v31) b5(v24)
block b4(v33:mutbuf,v34:u64,v36:u64,v37:u64,v38:u64,v39:u64,v40:u64)
  v49:u64 = const() {"value":8}
  v50:u64 = int.mul.wrap(v40,v49)
  v51:bool = compare.ge(v40,v49)
  branch v51 b6(v33,v34,v36,v37,v38,v39,v40) b8(v33,v34,v36,v37,v38,v39,v40,v37,v50)
block b5(v41:mutbuf)
  v152:u64 = const() {"value":1}
  ret(v152)
block b6(v52:mutbuf,v53:u64,v55:u64,v56:u64,v57:u64,v58:u64,v59:u64)
  v72:u64 = const() {"value":8}
  v73:u64 = int.sub.wrap(v59,v72)
  v74:u64 = int.mul.wrap(v73,v72)
  jump b8(v52,v53,v55,v56,v57,v58,v59,v57,v74)
block b8(v75:mutbuf,v76:u64,v78:u64,v79:u64,v80:u64,v81:u64,v82:u64,v83:u64,v84:u64)
  v85:u64 = const() {"value":16}
  v86:bool = compare.ge(v82,v85)
  branch v86 b9(v75,v76,v78,v79,v80,v81,v82) b11(v75,v76,v78,v79,v80,v81,v82,v83,v84)
block b9(v87:mutbuf,v88:u64,v90:u64,v91:u64,v92:u64,v93:u64,v94:u64)
  v107:u64 = const() {"value":16}
  v108:u64 = int.sub.wrap(v94,v107)
  v109:u64 = const() {"value":8}
  v110:u64 = int.mul.wrap(v108,v109)
  jump b11(v87,v88,v90,v91,v92,v93,v94,v93,v110)
block b11(v111:mutbuf,v112:u64,v114:u64,v115:u64,v116:u64,v117:u64,v118:u64,v119:u64,v120:u64)
  v121:u64 = int.add.wrap(v112,v118)
  v122:usize = int.cast(v121) {"mode":"wrap"}
  v123:u8 = buffer.load(v111,v122)
  v124:u64 = int.cast(v123) {"mode":"wrap"}
  v125:u64 = int.shr.checked(v119,v120)
  v126:u64 = const() {"value":255}
  v127:u64 = bit.and(v125,v126)
  v128:bool = compare.ne(v124,v127)
  branch v128 b12(v111) b13(v111,v112,v114,v115,v116,v117,v118)
block b12(v129:mutbuf)
  v149:u64 = const() {"value":0}
  ret(v149)
block b13(v139:mutbuf,v140:u64,v142:u64,v143:u64,v144:u64,v145:u64,v146:u64)
  v150:u64 = const() {"value":1}
  v151:u64 = int.add.wrap(v146,v150)
  jump b3(v139,v140,v142,v143,v144,v145,v151)
end
fn qmodulet0_f14(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64)
  v6:u64 = call(v0,v1) {"function":"qmodulet0_f5"}
  v7:u64 = const() {"value":4}
  v8:bool = compare.ne(v6,v7)
  branch v8 b1(v0) b2(v0,v1,v2,v3,v4,v5)
block b1(v9:mutbuf)
  v21:u64 = const() {"value":0}
  ret(v21)
block b2(v15:mutbuf,v16:u64,v17:u64,v18:u64,v19:u64,v20:u64)
  v22:u64 = call(v15,v16) {"function":"qmodulet0_f7"}
  v23:u64 = call(v15,v16) {"function":"qmodulet0_f6"}
  v24:u64 = call(v15,v22,v23,v17,v18,v19,v20) {"function":"qmodulet0_f13"}
  ret(v24)
end
fn qmodulet0_f15(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:bool = compare.eq(v1,v2)
  branch v3 b1(v0) b2(v0,v1,v2)
block b1(v4:mutbuf)
  v10:u64 = const() {"value":1}
  ret(v10)
block b2(v7:mutbuf,v8:u64,v9:u64)
  v11:u64 = call(v7,v8) {"function":"qmodulet0_f5"}
  v12:u64 = const() {"value":4}
  v13:bool = compare.ne(v11,v12)
  branch v13 b4(v7,v8,v9,v13) b3(v7,v8,v9)
block b3(v14:mutbuf,v15:u64,v16:u64)
  v22:u64 = call(v14,v16) {"function":"qmodulet0_f5"}
  v23:u64 = const() {"value":4}
  v24:bool = compare.ne(v22,v23)
  jump b4(v14,v15,v16,v24)
block b4(v18:mutbuf,v19:u64,v20:u64,v21:bool)
  branch v21 b6(v18,v19,v20,v21) b5(v18,v19,v20)
block b5(v25:mutbuf,v26:u64,v27:u64)
  v33:u64 = call(v25,v26) {"function":"qmodulet0_f6"}
  v34:u64 = call(v25,v27) {"function":"qmodulet0_f6"}
  v35:bool = compare.ne(v33,v34)
  jump b6(v25,v26,v27,v35)
block b6(v29:mutbuf,v30:u64,v31:u64,v32:bool)
  branch v32 b7(v29) b8(v29,v30,v31)
block b7(v36:mutbuf)
  v42:u64 = const() {"value":0}
  ret(v42)
block b8(v39:mutbuf,v40:u64,v41:u64)
  v43:u64 = const() {"value":0}
  jump b9(v39,v40,v41,v43)
block b9(v44:mutbuf,v45:u64,v46:u64,v47:u64)
  v48:u64 = call(v44,v45) {"function":"qmodulet0_f6"}
  v49:bool = compare.lt(v47,v48)
  branch v49 b10(v44,v45,v46,v47) b11(v44)
block b10(v50:mutbuf,v51:u64,v52:u64,v53:u64)
  v58:u64 = call(v50,v51) {"function":"qmodulet0_f7"}
  v59:u64 = int.add.wrap(v58,v53)
  v60:usize = int.cast(v59) {"mode":"wrap"}
  v61:u8 = buffer.load(v50,v60)
  v62:u64 = int.cast(v61) {"mode":"wrap"}
  v63:u64 = call(v50,v52) {"function":"qmodulet0_f7"}
  v64:u64 = int.add.wrap(v63,v53)
  v65:usize = int.cast(v64) {"mode":"wrap"}
  v66:u8 = buffer.load(v50,v65)
  v67:u64 = int.cast(v66) {"mode":"wrap"}
  v68:bool = compare.ne(v62,v67)
  branch v68 b12(v50) b13(v50,v51,v52,v53)
block b11(v54:mutbuf)
  v80:u64 = const() {"value":1}
  ret(v80)
block b12(v69:mutbuf)
  v77:u64 = const() {"value":0}
  ret(v77)
block b13(v73:mutbuf,v74:u64,v75:u64,v76:u64)
  v78:u64 = const() {"value":1}
  v79:u64 = int.add.wrap(v76,v78)
  jump b9(v73,v74,v75,v79)
end
fn qmodulet0_f16(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0,v1) {"function":"qmodulet0_f8"}
  jump b1(v0,v2,v3)
block b1(v4:mutbuf,v6:u64,v7:u64)
  v8:u64 = const() {"value":18446744073709551615}
  v9:bool = compare.ne(v7,v8)
  branch v9 b2(v4,v6,v7) b3(v4)
block b2(v10:mutbuf,v12:u64,v13:u64)
  v18:u64 = call(v10,v13,v12) {"function":"qmodulet0_f15"}
  v19:u64 = const() {"value":1}
  v20:bool = compare.eq(v18,v19)
  branch v20 b4(v10) b5(v10,v12,v13)
block b3(v14:mutbuf)
  v31:u64 = const() {"value":0}
  ret(v31)
block b4(v21:mutbuf)
  v29:u64 = const() {"value":1}
  ret(v29)
block b5(v25:mutbuf,v27:u64,v28:u64)
  v30:u64 = call(v25,v28) {"function":"qmodulet0_f9"}
  jump b1(v25,v27,v30)
end
fn qmodulet0_f17(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"qmodulet0_f5"}
  v3:u64 = const() {"value":4}
  v4:bool = compare.ne(v2,v3)
  branch v4 b2(v0,v1,v4) b1(v0,v1)
block b1(v5:mutbuf,v6:u64)
  v11:u64 = call(v5,v6) {"function":"qmodulet0_f6"}
  v12:u64 = const() {"value":1}
  v13:bool = compare.lt(v11,v12)
  jump b2(v5,v6,v13)
block b2(v8:mutbuf,v9:u64,v10:bool)
  branch v10 b4(v8,v9,v10) b3(v8,v9)
block b3(v14:mutbuf,v15:u64)
  v20:u64 = call(v14,v15) {"function":"qmodulet0_f6"}
  v21:u64 = const() {"value":128}
  v22:bool = compare.gt(v20,v21)
  jump b4(v14,v15,v22)
block b4(v17:mutbuf,v18:u64,v19:bool)
  branch v19 b5(v17) b6(v17,v18)
block b5(v23:mutbuf)
  v27:u64 = const() {"value":5}
  v28:u64 = call(v23,v27) {"function":"qmodulet0_f3"}
  ret(v28)
block b6(v25:mutbuf,v26:u64)
  v29:u64 = call(v25,v26) {"function":"qmodulet0_f7"}
  v30:u64 = call(v25,v26) {"function":"qmodulet0_f6"}
  v31:u64 = const() {"value":6}
  v32:bool = compare.ge(v30,v31)
  branch v32 b7(v25,v29,v30) b8(v25,v29,v30,v32)
block b7(v33:mutbuf,v35:u64,v36:u64)
  v43:u64 = const() {"value":6}
  v44:u64 = const() {"value":104871984914271}
  v45:u64 = const() {"value":0}
  v46:u64 = call(v33,v35,v43,v43,v44,v45,v45) {"function":"qmodulet0_f13"}
  v47:u64 = const() {"value":1}
  v48:bool = compare.eq(v46,v47)
  jump b8(v33,v35,v36,v48)
block b8(v38:mutbuf,v40:u64,v41:u64,v42:bool)
  branch v42 b9(v38) b10(v38,v40,v41)
block b9(v49:mutbuf)
  v57:u64 = const() {"value":5}
  v58:u64 = call(v49,v57) {"function":"qmodulet0_f3"}
  ret(v58)
block b10(v53:mutbuf,v55:u64,v56:u64)
  v59:u64 = const() {"value":11}
  v60:bool = compare.ge(v56,v59)
  branch v60 b11(v53,v55,v56) b12(v53,v55,v56,v60)
block b11(v61:mutbuf,v63:u64,v64:u64)
  v71:u64 = const() {"value":11}
  v72:u64 = const() {"value":7958535042260087400}
  v73:u64 = const() {"value":6253665}
  v74:u64 = const() {"value":0}
  v75:u64 = call(v61,v63,v71,v71,v72,v73,v74) {"function":"qmodulet0_f13"}
  v76:u64 = const() {"value":1}
  v77:bool = compare.eq(v75,v76)
  jump b12(v61,v63,v64,v77)
block b12(v66:mutbuf,v68:u64,v69:u64,v70:bool)
  branch v70 b13(v66) b14(v66,v68,v69)
block b13(v78:mutbuf)
  v86:u64 = const() {"value":6}
  v87:u64 = call(v78,v86) {"function":"qmodulet0_f3"}
  ret(v87)
block b14(v82:mutbuf,v84:u64,v85:u64)
  v88:u64 = const() {"value":0}
  jump b15(v82,v84,v85,v88)
block b15(v89:mutbuf,v91:u64,v92:u64,v93:u64)
  v94:bool = compare.lt(v93,v92)
  branch v94 b16(v89,v91,v92,v93) b17(v89)
block b16(v95:mutbuf,v97:u64,v98:u64,v99:u64)
  v105:u64 = int.add.wrap(v97,v99)
  v106:usize = int.cast(v105) {"mode":"wrap"}
  v107:u8 = buffer.load(v95,v106)
  v108:u64 = int.cast(v107) {"mode":"wrap"}
  v109:u64 = const() {"value":65}
  v110:bool = compare.ge(v108,v109)
  v111:u64 = const() {"value":90}
  v112:bool = compare.le(v108,v111)
  v113:bool = bool.and(v110,v112)
  v114:u64 = const() {"value":97}
  v115:bool = compare.ge(v108,v114)
  v116:u64 = const() {"value":122}
  v117:bool = compare.le(v108,v116)
  v118:bool = bool.and(v115,v117)
  v119:bool = bool.or(v113,v118)
  v120:u64 = const() {"value":95}
  v121:bool = compare.eq(v108,v120)
  v122:bool = bool.or(v119,v121)
  v123:u64 = const() {"value":0}
  v124:bool = compare.gt(v99,v123)
  v125:u64 = const() {"value":48}
  v126:bool = compare.ge(v108,v125)
  v127:u64 = const() {"value":57}
  v128:bool = compare.le(v108,v127)
  v129:bool = bool.and(v126,v128)
  v130:bool = bool.or(v122,v129)
  v131:bool = select(v124,v130,v122)
  v132:bool = const() {"value":false}
  v133:bool = compare.eq(v131,v132)
  branch v133 b18(v95) b19(v95,v97,v98,v99)
block b17(v100:mutbuf)
  v152:u64 = const() {"value":1}
  ret(v152)
block b18(v134:mutbuf)
  v148:u64 = const() {"value":5}
  v149:u64 = call(v134,v148) {"function":"qmodulet0_f3"}
  ret(v149)
block b19(v141:mutbuf,v143:u64,v144:u64,v145:u64)
  v150:u64 = const() {"value":1}
  v151:u64 = int.add.wrap(v145,v150)
  jump b15(v141,v143,v144,v151)
end
fn qmodulet0_f18(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  jump b1(v0,v1,v2)
block b1(v3:mutbuf,v4:u64,v5:u64)
  v6:u64 = const() {"value":100663296}
  v7:u64 = const() {"value":88}
  v8:u64 = int.add.wrap(v6,v7)
  v9:u64 = call(v3,v8) {"function":"qmodulef0_f20"}
  v10:bool = compare.lt(v5,v9)
  branch v10 b2(v3,v4,v5) b3(v3)
block b2(v11:mutbuf,v12:u64,v13:u64)
  v17:u64 = const() {"value":100667392}
  v18:u64 = const() {"value":24}
  v19:u64 = int.mul.wrap(v13,v18)
  v20:u64 = int.add.wrap(v17,v19)
  v21:u64 = call(v11,v20) {"function":"qmodulef0_f20"}
  v22:u64 = call(v11,v12,v21) {"function":"qmodulet0_f15"}
  v23:u64 = const() {"value":1}
  v24:bool = compare.eq(v22,v23)
  branch v24 b4(v11,v13) b5(v11,v12,v13)
block b3(v14:mutbuf)
  v35:u64 = const() {"value":0}
  ret(v35)
block b4(v25:mutbuf,v27:u64)
  v31:u64 = const() {"value":1}
  v32:u64 = int.add.wrap(v27,v31)
  ret(v32)
block b5(v28:mutbuf,v29:u64,v30:u64)
  v33:u64 = const() {"value":1}
  v34:u64 = int.add.wrap(v30,v33)
  jump b1(v28,v29,v34)
end
fn qmodulet0_f19(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":100667392}
  v3:u64 = const() {"value":1}
  v4:u64 = int.sub.wrap(v1,v3)
  v5:u64 = const() {"value":24}
  v6:u64 = int.mul.wrap(v4,v5)
  v7:u64 = int.add.wrap(v2,v6)
  v8:u64 = const() {"value":8}
  v9:u64 = int.add.wrap(v7,v8)
  v10:u64 = call(v0,v9) {"function":"qmodulef0_f20"}
  ret(v10)
end
fn qmodulet0_f21(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":1}
  jump b1(v0,v1)
block b1(v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":16}
  v5:bool = compare.le(v3,v4)
  branch v5 b2(v2,v3) b3(v2)
block b2(v6:mutbuf,v7:u64)
  v10:u64 = call(v7) {"function":"qmodulec0_f17"}
  v11:u64 = const() {"value":152}
  v12:u64 = int.add.wrap(v10,v11)
  v13:u64 = const() {"value":1}
  v14:u64 = call(v6,v12,v13) {"function":"qmodulef0_f21"}
  v15:u64 = const() {"value":160}
  v16:u64 = int.add.wrap(v10,v15)
  v17:u64 = call(v6,v16,v7) {"function":"qmodulef0_f21"}
  v18:u64 = const() {"value":37840}
  v19:u64 = int.add.wrap(v10,v18)
  v20:u64 = const() {"value":13}
  v21:bool = compare.ge(v7,v20)
  v22:u64 = const() {"value":0}
  v23:u64 = select(v21,v13,v22)
  v24:u64 = call(v6,v19,v23) {"function":"qmodulef0_f21"}
  v25:u64 = const() {"value":37848}
  v26:u64 = int.add.wrap(v10,v25)
  v27:u64 = const() {"value":14}
  v28:bool = compare.eq(v7,v27)
  v29:u64 = const() {"value":15}
  v30:bool = compare.eq(v7,v29)
  v31:bool = bool.or(v28,v30)
  v32:u64 = select(v31,v13,v22)
  v33:u64 = call(v6,v26,v32) {"function":"qmodulef0_f21"}
  v34:u64 = const() {"value":37856}
  v35:u64 = int.add.wrap(v10,v34)
  v36:bool = compare.eq(v7,v20)
  v37:u64 = const() {"value":16}
  v38:bool = compare.eq(v7,v37)
  v39:bool = bool.or(v36,v38)
  v40:u64 = select(v39,v13,v22)
  v41:u64 = call(v6,v35,v40) {"function":"qmodulef0_f21"}
  v42:u64 = const() {"value":37872}
  v43:u64 = int.add.wrap(v10,v42)
  v44:u64 = call(v6,v43,v13) {"function":"qmodulef0_f21"}
  v45:u64 = int.add.wrap(v7,v13)
  jump b1(v6,v45)
block b3(v8:mutbuf)
  v46:u64 = const() {"value":100663296}
  v47:u64 = const() {"value":16}
  v48:u64 = int.add.wrap(v46,v47)
  v49:u64 = call(v8,v48,v47) {"function":"qmodulef0_f21"}
  v50:u64 = const() {"value":0}
  ret(v50)
end
fn qmodulet0_f22(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"qmodulet0_f5"}
  v3:u64 = const() {"value":5}
  v4:bool = compare.ne(v2,v3)
  branch v4 b2(v0,v1,v4) b1(v0,v1)
block b1(v5:mutbuf,v6:u64)
  v11:u64 = call(v5,v6) {"function":"qmodulet0_f6"}
  v12:u64 = const() {"value":128}
  v13:bool = compare.gt(v11,v12)
  jump b2(v5,v6,v13)
block b2(v8:mutbuf,v9:u64,v10:bool)
  branch v10 b3(v8) b4(v8,v9)
block b3(v14:mutbuf)
  v18:u64 = const() {"value":2}
  v19:u64 = call(v14,v18) {"function":"qmodulet0_f3"}
  ret(v19)
block b4(v16:mutbuf,v17:u64)
  v20:u64 = call(v16,v17) {"function":"qmodulet0_f8"}
  jump b5(v16,v20)
block b5(v21:mutbuf,v23:u64)
  v24:u64 = const() {"value":18446744073709551615}
  v25:bool = compare.ne(v23,v24)
  branch v25 b6(v21,v23) b7(v21,v23,v25)
block b6(v26:mutbuf,v28:u64)
  v34:u64 = call(v26) {"function":"qmodulet0_f2"}
  v35:u64 = const() {"value":0}
  v36:bool = compare.eq(v34,v35)
  jump b7(v26,v28,v36)
block b7(v30:mutbuf,v32:u64,v33:bool)
  branch v33 b8(v30,v32) b9(v30)
block b8(v37:mutbuf,v39:u64)
  v43:u64 = call(v37,v39) {"function":"qmodulet0_f23"}
  v44:u64 = call(v37,v39) {"function":"qmodulet0_f9"}
  jump b5(v37,v44)
block b9(v40:mutbuf)
  v45:u64 = const() {"value":1}
  jump b10(v40,v45)
block b10(v46:mutbuf,v49:u64)
  v50:u64 = const() {"value":100663296}
  v51:u64 = const() {"value":88}
  v52:u64 = int.add.wrap(v50,v51)
  v53:u64 = call(v46,v52) {"function":"qmodulef0_f20"}
  v54:bool = compare.le(v49,v53)
  branch v54 b11(v46,v49) b12(v46,v49,v54)
block b11(v55:mutbuf,v58:u64)
  v65:u64 = call(v55) {"function":"qmodulet0_f2"}
  v66:u64 = const() {"value":0}
  v67:bool = compare.eq(v65,v66)
  jump b12(v55,v58,v67)
block b12(v60:mutbuf,v63:u64,v64:bool)
  branch v64 b13(v60,v63) b14(v60)
block b13(v68:mutbuf,v71:u64)
  v76:u64 = call(v68,v71) {"function":"qmodulet0_f25"}
  v77:u64 = const() {"value":1}
  v78:u64 = int.add.wrap(v71,v77)
  jump b10(v68,v78)
block b14(v72:mutbuf)
  v79:u64 = call(v72) {"function":"qmodulet0_f2"}
  v80:u64 = const() {"value":0}
  v81:bool = compare.ne(v79,v80)
  branch v81 b15(v72) b16(v72)
block b15(v82:mutbuf)
  v90:u64 = const() {"value":0}
  ret(v90)
block b16(v86:mutbuf)
  v91:u64 = call(v86) {"function":"qmodulet0_f30"}
  v92:u64 = const() {"value":100663296}
  v93:u64 = const() {"value":80}
  v94:u64 = int.add.wrap(v92,v93)
  v95:u64 = const() {"value":0}
  v96:u64 = call(v86,v94,v95) {"function":"qmodulef0_f21"}
  jump b17(v86,v95)
block b17(v97:mutbuf,v100:u64)
  v101:u64 = const() {"value":100663296}
  v102:u64 = const() {"value":40}
  v103:u64 = int.add.wrap(v101,v102)
  v104:u64 = call(v97,v103) {"function":"qmodulef0_f20"}
  v105:bool = compare.lt(v100,v104)
  branch v105 b18(v97,v100) b19(v97,v100,v105)
block b18(v106:mutbuf,v109:u64)
  v116:u64 = call(v106) {"function":"qmodulet0_f2"}
  v117:u64 = const() {"value":0}
  v118:bool = compare.eq(v116,v117)
  jump b19(v106,v109,v118)
block b19(v111:mutbuf,v114:u64,v115:bool)
  branch v115 b20(v111,v114) b21(v111)
block b20(v119:mutbuf,v122:u64)
  v127:u64 = const() {"value":106954752}
  v128:u64 = const() {"value":16}
  v129:u64 = int.mul.wrap(v122,v128)
  v130:u64 = int.add.wrap(v127,v129)
  v131:u64 = call(v119,v130) {"function":"qmodulef0_f20"}
  v132:u64 = const() {"value":8}
  v133:u64 = int.add.wrap(v130,v132)
  v134:u64 = call(v119,v133) {"function":"qmodulef0_f20"}
  v135:u64 = call(v119,v131,v134) {"function":"qmodulet0_f52"}
  v136:u64 = call(v119) {"function":"qmodulet0_f2"}
  v137:u64 = const() {"value":0}
  v138:bool = compare.eq(v136,v137)
  branch v138 b22(v119,v122,v131,v134,v135) b32(v119,v122)
block b21(v123:mutbuf)
  v233:u64 = const() {"value":0}
  ret(v233)
block b22(v139:mutbuf,v142:u64,v143:u64,v144:u64,v145:u64)
  v153:u64 = const() {"value":0}
  v154:bool = compare.eq(v145,v153)
  branch v154 b24(v139,v142,v143) b25(v139,v142,v143,v144)
block b24(v155:mutbuf,v158:u64,v159:u64)
  v169:u64 = call(v155,v159) {"function":"qmodulet0_f33"}
  jump b32(v155,v158)
block b25(v162:mutbuf,v165:u64,v166:u64,v167:u64)
  v170:u64 = const() {"value":262144}
  v171:u64 = call(v162,v166,v170) {"function":"qmodulet0_f11"}
  v172:u64 = call(v162,v171,v167) {"function":"qmodulet0_f62"}
  v173:u64 = const() {"value":1}
  v174:bool = compare.eq(v172,v173)
  branch v174 b26(v162,v165) b27(v162,v165,v174)
block b26(v175:mutbuf,v178:u64)
  v191:u64 = call(v175) {"function":"qmodulet0_f2"}
  v192:u64 = const() {"value":0}
  v193:bool = compare.eq(v191,v192)
  jump b27(v175,v178,v193)
block b27(v183:mutbuf,v186:u64,v190:bool)
  branch v190 b28(v183,v186) b32(v183,v186)
block b28(v194:mutbuf,v197:u64)
  v208:u64 = const() {"value":28}
  v209:u64 = call(v194,v208) {"function":"qmodulet0_f3"}
  jump b32(v194,v197)
block b32(v224:mutbuf,v227:u64)
  v231:u64 = const() {"value":1}
  v232:u64 = int.add.wrap(v227,v231)
  jump b17(v224,v232)
end
fn qmodulet0_f23(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":128}
  v3:u64 = call(v0,v1,v2) {"function":"qmodulet0_f11"}
  v4:u64 = call(v0,v1) {"function":"qmodulet0_f5"}
  v5:u64 = const() {"value":6}
  v6:bool = compare.ne(v4,v5)
  branch v6 b2(v0,v1,v3,v6) b1(v0,v1,v3)
block b1(v7:mutbuf,v8:u64,v9:u64)
  v15:u64 = call(v7,v9) {"function":"qmodulet0_f5"}
  v16:u64 = const() {"value":4}
  v17:bool = compare.ne(v15,v16)
  jump b2(v7,v8,v9,v17)
block b2(v11:mutbuf,v12:u64,v13:u64,v14:bool)
  branch v14 b3(v11) b4(v11,v12,v13)
block b3(v18:mutbuf)
  v24:u64 = const() {"value":3}
  v25:u64 = call(v18,v24) {"function":"qmodulet0_f3"}
  ret(v25)
block b4(v21:mutbuf,v22:u64,v23:u64)
  v26:u64 = const() {"value":0}
  v27:u64 = const() {"value":256}
  v28:u64 = const() {"value":512}
  v29:u64 = bit.or(v27,v28)
  v30:u64 = const() {"value":128}
  v31:u64 = bit.or(v29,v30)
  v32:u64 = const() {"value":6}
  v33:u64 = const() {"value":110442657834354}
  v34:u64 = call(v21,v23,v32,v33,v26,v26) {"function":"qmodulet0_f14"}
  v35:u64 = const() {"value":1}
  v36:bool = compare.eq(v34,v35)
  branch v36 b5(v21,v22,v31) b6(v21,v22,v23,v31)
block b5(v37:mutbuf,v38:u64,v41:u64)
  v47:u64 = const() {"value":1}
  v48:u64 = const() {"value":1024}
  v49:u64 = bit.or(v41,v48)
  jump b12(v37,v38,v47,v49)
block b6(v42:mutbuf,v43:u64,v44:u64,v46:u64)
  v50:u64 = const() {"value":4}
  v51:u64 = const() {"value":1836412517}
  v52:u64 = const() {"value":0}
  v53:u64 = call(v42,v44,v50,v51,v52,v52) {"function":"qmodulet0_f14"}
  v54:u64 = const() {"value":1}
  v55:bool = compare.eq(v53,v54)
  branch v55 b7(v42,v43,v46) b8(v42,v43,v44,v46)
block b7(v56:mutbuf,v57:u64,v60:u64)
  v66:u64 = const() {"value":2}
  v67:u64 = const() {"value":2048}
  v68:u64 = bit.or(v60,v67)
  jump b12(v56,v57,v66,v68)
block b8(v61:mutbuf,v62:u64,v63:u64,v65:u64)
  v69:u64 = const() {"value":4}
  v70:u64 = const() {"value":1802723700}
  v71:u64 = const() {"value":0}
  v72:u64 = call(v61,v63,v69,v70,v71,v71) {"function":"qmodulet0_f14"}
  v73:u64 = const() {"value":1}
  v74:bool = compare.eq(v72,v73)
  branch v74 b9(v61,v62,v65) b10(v61)
block b9(v75:mutbuf,v76:u64,v79:u64)
  v85:u64 = const() {"value":3}
  v86:u64 = const() {"value":4096}
  v87:u64 = bit.or(v79,v86)
  v88:u64 = const() {"value":8192}
  v89:u64 = bit.or(v87,v88)
  v90:u64 = const() {"value":16384}
  v91:u64 = bit.or(v89,v90)
  v92:u64 = const() {"value":32768}
  v93:u64 = bit.or(v91,v92)
  jump b12(v75,v76,v85,v93)
block b10(v80:mutbuf)
  v94:u64 = const() {"value":4}
  v95:u64 = call(v80,v94) {"function":"qmodulet0_f3"}
  ret(v95)
block b12(v101:mutbuf,v102:u64,v104:u64,v105:u64)
  v106:u64 = call(v101,v102,v105) {"function":"qmodulet0_f12"}
  v107:u64 = const() {"value":0}
  v108:bool = compare.eq(v106,v107)
  branch v108 b13(v101) b14(v101,v102,v104)
block b13(v109:mutbuf)
  v119:u64 = const() {"value":1}
  v120:u64 = call(v109,v119) {"function":"qmodulet0_f3"}
  ret(v120)
block b14(v114:mutbuf,v115:u64,v117:u64)
  v121:u64 = const() {"value":256}
  v122:u64 = call(v114,v115,v121) {"function":"qmodulet0_f11"}
  v123:u64 = call(v114,v122) {"function":"qmodulet0_f17"}
  v124:u64 = const() {"value":0}
  v125:bool = compare.eq(v123,v124)
  branch v125 b15(v114) b16(v114,v115,v117,v122)
block b15(v126:mutbuf)
  v138:u64 = const() {"value":0}
  ret(v138)
block b16(v132:mutbuf,v133:u64,v135:u64,v137:u64)
  v139:u64 = call(v132,v137) {"function":"qmodulet0_f76"}
  v140:u64 = const() {"value":0}
  v141:bool = compare.ne(v139,v140)
  branch v141 b18(v132,v133,v135,v137,v141) b17(v132,v133,v135,v137)
block b17(v142:mutbuf,v143:u64,v145:u64,v147:u64)
  v156:u64 = call(v142,v147) {"function":"qmodulet0_f18"}
  v157:u64 = const() {"value":0}
  v158:bool = compare.ne(v156,v157)
  jump b18(v142,v143,v145,v147,v158)
block b18(v149:mutbuf,v150:u64,v152:u64,v154:u64,v155:bool)
  branch v155 b19(v149) b20(v149,v150,v152,v154)
block b19(v159:mutbuf)
  v171:u64 = const() {"value":7}
  v172:u64 = call(v159,v171) {"function":"qmodulet0_f3"}
  ret(v172)
block b20(v165:mutbuf,v166:u64,v168:u64,v170:u64)
  v173:u64 = const() {"value":512}
  v174:u64 = call(v165,v166,v173) {"function":"qmodulet0_f11"}
  v175:u64 = call(v165,v174) {"function":"qmodulet0_f5"}
  v176:u64 = const() {"value":5}
  v177:bool = compare.ne(v175,v176)
  branch v177 b22(v165,v166,v168,v170,v174,v177) b21(v165,v166,v168,v170,v174)
block b21(v178:mutbuf,v179:u64,v181:u64,v183:u64,v184:u64)
  v194:u64 = call(v178,v184) {"function":"qmodulet0_f6"}
  v195:u64 = const() {"value":16}
  v196:bool = compare.gt(v194,v195)
  jump b22(v178,v179,v181,v183,v184,v196)
block b22(v186:mutbuf,v187:u64,v189:u64,v191:u64,v192:u64,v193:bool)
  branch v193 b23(v186) b24(v186,v187,v189,v191,v192)
block b23(v197:mutbuf)
  v211:u64 = const() {"value":8}
  v212:u64 = call(v197,v211) {"function":"qmodulet0_f3"}
  ret(v212)
block b24(v204:mutbuf,v205:u64,v207:u64,v209:u64,v210:u64)
  v213:u64 = call(v204,v210) {"function":"qmodulet0_f8"}
  jump b25(v204,v205,v207,v209,v210,v213)
block b25(v214:mutbuf,v215:u64,v217:u64,v219:u64,v220:u64,v221:u64)
  v222:u64 = const() {"value":18446744073709551615}
  v223:bool = compare.ne(v221,v222)
  branch v223 b26(v214,v215,v217,v219,v220,v221) b27(v214,v215,v217,v219,v220)
block b26(v224:mutbuf,v225:u64,v227:u64,v229:u64,v230:u64,v231:u64)
  v240:u64 = call(v224,v231) {"function":"qmodulet0_f17"}
  v241:u64 = const() {"value":0}
  v242:bool = compare.eq(v240,v241)
  branch v242 b28(v224) b29(v224,v225,v227,v229,v230,v231)
block b27(v232:mutbuf,v233:u64,v235:u64,v237:u64,v238:u64)
  v303:u64 = call(v232,v238) {"function":"qmodulet0_f24"}
  v304:u64 = const() {"value":1}
  v305:bool = compare.eq(v303,v304)
  branch v305 b34(v232) b35(v232,v233,v235,v237,v238)
block b28(v243:mutbuf)
  v259:u64 = const() {"value":0}
  ret(v259)
block b29(v251:mutbuf,v252:u64,v254:u64,v256:u64,v257:u64,v258:u64)
  v260:u64 = call(v251,v258) {"function":"qmodulet0_f76"}
  v261:u64 = const() {"value":0}
  v262:bool = compare.ne(v260,v261)
  branch v262 b31(v251,v252,v254,v256,v257,v258,v262) b30(v251,v252,v254,v256,v257,v258)
block b30(v263:mutbuf,v264:u64,v266:u64,v268:u64,v269:u64,v270:u64)
  v281:u64 = call(v263,v270,v268) {"function":"qmodulet0_f15"}
  v282:u64 = const() {"value":1}
  v283:bool = compare.eq(v281,v282)
  jump b31(v263,v264,v266,v268,v269,v270,v283)
block b31(v272:mutbuf,v273:u64,v275:u64,v277:u64,v278:u64,v279:u64,v280:bool)
  branch v280 b32(v272) b33(v272,v273,v275,v277,v278,v279)
block b32(v284:mutbuf)
  v300:u64 = const() {"value":9}
  v301:u64 = call(v284,v300) {"function":"qmodulet0_f3"}
  ret(v301)
block b33(v292:mutbuf,v293:u64,v295:u64,v297:u64,v298:u64,v299:u64)
  v302:u64 = call(v292,v299) {"function":"qmodulet0_f9"}
  jump b25(v292,v293,v295,v297,v298,v302)
block b34(v306:mutbuf)
  v322:u64 = const() {"value":10}
  v323:u64 = call(v306,v322) {"function":"qmodulet0_f3"}
  ret(v323)
block b35(v314:mutbuf,v315:u64,v317:u64,v319:u64,v320:u64)
  v324:u64 = const() {"value":3}
  v325:bool = compare.eq(v317,v324)
  branch v325 b36(v314,v315,v317,v319,v320) b37(v314,v315,v317,v319,v325)
block b36(v326:mutbuf,v327:u64,v329:u64,v331:u64,v332:u64)
  v344:u64 = call(v326,v332) {"function":"qmodulet0_f6"}
  v345:u64 = const() {"value":0}
  v346:bool = compare.ne(v344,v345)
  jump b37(v326,v327,v329,v331,v346)
block b37(v335:mutbuf,v336:u64,v338:u64,v340:u64,v343:bool)
  branch v343 b38(v335) b39(v335,v336,v338,v340)
block b38(v347:mutbuf)
  v363:u64 = const() {"value":11}
  v364:u64 = call(v347,v363) {"function":"qmodulet0_f3"}
  ret(v364)
block b39(v355:mutbuf,v356:u64,v358:u64,v360:u64)
  v365:u64 = const() {"value":100667392}
  v366:u64 = const() {"value":100663296}
  v367:u64 = const() {"value":88}
  v368:u64 = int.add.wrap(v366,v367)
  v369:u64 = call(v355,v368) {"function":"qmodulef0_f20"}
  v370:u64 = const() {"value":24}
  v371:u64 = int.mul.wrap(v369,v370)
  v372:u64 = int.add.wrap(v365,v371)
  v373:u64 = call(v355,v372,v360) {"function":"qmodulef0_f21"}
  v374:u64 = const() {"value":8}
  v375:u64 = int.add.wrap(v372,v374)
  v376:u64 = call(v355,v375,v356) {"function":"qmodulef0_f21"}
  v377:u64 = const() {"value":16}
  v378:u64 = int.add.wrap(v372,v377)
  v379:u64 = call(v355,v378,v358) {"function":"qmodulef0_f21"}
  v380:u64 = call(v355,v368) {"function":"qmodulef0_f20"}
  v381:u64 = const() {"value":1}
  v382:u64 = int.add.wrap(v380,v381)
  v383:u64 = call(v355,v368,v382) {"function":"qmodulef0_f21"}
  v384:u64 = const() {"value":0}
  ret(v384)
end
fn qmodulet0_f24(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"qmodulet0_f8"}
  jump b1(v0,v1,v2)
block b1(v3:mutbuf,v4:u64,v5:u64)
  v6:u64 = const() {"value":18446744073709551615}
  v7:bool = compare.ne(v5,v6)
  branch v7 b2(v3,v4,v5) b3(v3)
block b2(v8:mutbuf,v9:u64,v10:u64)
  v14:u64 = call(v8,v9) {"function":"qmodulet0_f8"}
  jump b4(v8,v9,v10,v14)
block b3(v11:mutbuf)
  v42:u64 = const() {"value":0}
  ret(v42)
block b4(v15:mutbuf,v16:u64,v17:u64,v18:u64)
  v19:bool = compare.ne(v18,v17)
  branch v19 b5(v15,v16,v17,v18) b6(v15,v16,v17)
block b5(v20:mutbuf,v21:u64,v22:u64,v23:u64)
  v28:u64 = call(v20,v22,v23) {"function":"qmodulet0_f15"}
  v29:u64 = const() {"value":1}
  v30:bool = compare.eq(v28,v29)
  branch v30 b7(v20) b8(v20,v21,v22,v23)
block b6(v24:mutbuf,v25:u64,v26:u64)
  v41:u64 = call(v24,v26) {"function":"qmodulet0_f9"}
  jump b1(v24,v25,v41)
block b7(v31:mutbuf)
  v39:u64 = const() {"value":1}
  ret(v39)
block b8(v35:mutbuf,v36:u64,v37:u64,v38:u64)
  v40:u64 = call(v35,v38) {"function":"qmodulet0_f9"}
  jump b4(v35,v36,v37,v40)
end
fn qmodulet0_f25(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"qmodulet0_f19"}
  v3:u64 = const() {"value":512}
  v4:u64 = call(v0,v2,v3) {"function":"qmodulet0_f11"}
  v5:u64 = const() {"value":100667392}
  v6:u64 = const() {"value":1}
  v7:u64 = int.sub.wrap(v1,v6)
  v8:u64 = const() {"value":24}
  v9:u64 = int.mul.wrap(v7,v8)
  v10:u64 = int.add.wrap(v5,v9)
  v11:u64 = const() {"value":16}
  v12:u64 = int.add.wrap(v10,v11)
  v13:u64 = call(v0,v12) {"function":"qmodulef0_f20"}
  v14:u64 = const() {"value":100663296}
  v15:u64 = const() {"value":104}
  v16:u64 = int.add.wrap(v14,v15)
  v17:u64 = call(v0,v16,v1) {"function":"qmodulef0_f21"}
  v18:bool = compare.eq(v13,v6)
  branch v18 b1(v0,v2,v4) b2(v0,v2,v4,v13)
block b1(v19:mutbuf,v21:u64,v22:u64)
  v29:u64 = const() {"value":1024}
  v30:u64 = call(v19,v21,v29) {"function":"qmodulet0_f11"}
  v31:u64 = call(v19,v30,v22) {"function":"qmodulet0_f26"}
  jump b35(v19)
block b2(v24:mutbuf,v26:u64,v27:u64,v28:u64)
  v32:u64 = const() {"value":2}
  v33:bool = compare.eq(v28,v32)
  branch v33 b3(v24,v26,v27) b4(v24,v26,v27)
block b3(v34:mutbuf,v36:u64,v37:u64)
  v44:u64 = const() {"value":2048}
  v45:u64 = call(v34,v36,v44) {"function":"qmodulet0_f11"}
  v46:u64 = call(v34,v45) {"function":"qmodulet0_f5"}
  v47:u64 = const() {"value":5}
  v48:bool = compare.ne(v46,v47)
  branch v48 b6(v34,v37,v45,v48) b5(v34,v37,v45)
block b4(v39:mutbuf,v41:u64,v42:u64)
  v243:u64 = const() {"value":4096}
  v244:u64 = call(v39,v41,v243) {"function":"qmodulet0_f11"}
  v245:u64 = call(v39,v244,v42) {"function":"qmodulet0_f28"}
  v246:u64 = call(v39) {"function":"qmodulet0_f2"}
  v247:u64 = const() {"value":0}
  v248:bool = compare.eq(v246,v247)
  branch v248 b25(v39,v41,v42) b27(v39,v41)
block b5(v49:mutbuf,v52:u64,v54:u64)
  v63:u64 = call(v49,v54) {"function":"qmodulet0_f6"}
  v64:u64 = const() {"value":1}
  v65:bool = compare.lt(v63,v64)
  jump b6(v49,v52,v54,v65)
block b6(v56:mutbuf,v59:u64,v61:u64,v62:bool)
  branch v62 b8(v56,v59,v61,v62) b7(v56,v59,v61)
block b7(v66:mutbuf,v69:u64,v71:u64)
  v80:u64 = call(v66,v71) {"function":"qmodulet0_f6"}
  v81:u64 = const() {"value":32}
  v82:bool = compare.gt(v80,v81)
  jump b8(v66,v69,v71,v82)
block b8(v73:mutbuf,v76:u64,v78:u64,v79:bool)
  branch v79 b9(v73) b10(v73,v76,v78)
block b9(v83:mutbuf)
  v95:u64 = const() {"value":12}
  v96:u64 = call(v83,v95) {"function":"qmodulet0_f3"}
  ret(v96)
block b10(v89:mutbuf,v92:u64,v94:u64)
  v97:u64 = call(v89,v94) {"function":"qmodulet0_f8"}
  jump b11(v89,v92,v94,v97)
block b11(v98:mutbuf,v101:u64,v103:u64,v104:u64)
  v105:u64 = const() {"value":18446744073709551615}
  v106:bool = compare.ne(v104,v105)
  branch v106 b12(v98,v101,v103,v104) b13(v98,v101,v103,v104,v106)
block b12(v107:mutbuf,v110:u64,v112:u64,v113:u64)
  v123:u64 = call(v107) {"function":"qmodulet0_f2"}
  v124:u64 = const() {"value":0}
  v125:bool = compare.eq(v123,v124)
  jump b13(v107,v110,v112,v113,v125)
block b13(v115:mutbuf,v118:u64,v120:u64,v121:u64,v122:bool)
  branch v122 b14(v115,v118,v120,v121) b35(v115)
block b14(v126:mutbuf,v129:u64,v131:u64,v132:u64)
  v140:u64 = const() {"value":256}
  v141:u64 = const() {"value":1024}
  v142:u64 = bit.or(v140,v141)
  v143:u64 = call(v126,v132,v142) {"function":"qmodulet0_f12"}
  v144:u64 = const() {"value":0}
  v145:bool = compare.eq(v143,v144)
  branch v145 b16(v126) b17(v126,v129,v131,v132)
block b16(v146:mutbuf)
  v160:u64 = const() {"value":1}
  v161:u64 = call(v146,v160) {"function":"qmodulet0_f3"}
  ret(v161)
block b17(v153:mutbuf,v156:u64,v158:u64,v159:u64)
  v162:u64 = const() {"value":256}
  v163:u64 = call(v153,v159,v162) {"function":"qmodulet0_f11"}
  v164:u64 = call(v153,v163) {"function":"qmodulet0_f17"}
  v165:u64 = const() {"value":0}
  v166:bool = compare.eq(v164,v165)
  branch v166 b18(v153) b19(v153,v156,v158,v159,v163)
block b18(v167:mutbuf)
  v183:u64 = const() {"value":0}
  ret(v183)
block b19(v175:mutbuf,v178:u64,v180:u64,v181:u64,v182:u64)
  v184:u64 = call(v175,v180) {"function":"qmodulet0_f8"}
  jump b20(v175,v178,v180,v181,v182,v184)
block b20(v185:mutbuf,v188:u64,v190:u64,v191:u64,v192:u64,v193:u64)
  v194:bool = compare.ne(v193,v191)
  branch v194 b21(v185,v188,v190,v191,v192,v193) b22(v185,v188,v190,v191)
block b21(v195:mutbuf,v198:u64,v200:u64,v201:u64,v202:u64,v203:u64)
  v213:u64 = const() {"value":256}
  v214:u64 = call(v195,v203,v213) {"function":"qmodulet0_f11"}
  v215:u64 = call(v195,v202,v214) {"function":"qmodulet0_f15"}
  v216:u64 = const() {"value":1}
  v217:bool = compare.eq(v215,v216)
  branch v217 b23(v195) b24(v195,v198,v200,v201,v202,v203)
block b22(v204:mutbuf,v207:u64,v209:u64,v210:u64)
  v239:u64 = const() {"value":1024}
  v240:u64 = call(v204,v210,v239) {"function":"qmodulet0_f11"}
  v241:u64 = call(v204,v240,v207) {"function":"qmodulet0_f26"}
  v242:u64 = call(v204,v210) {"function":"qmodulet0_f9"}
  jump b11(v204,v207,v209,v242)
block b23(v218:mutbuf)
  v236:u64 = const() {"value":13}
  v237:u64 = call(v218,v236) {"function":"qmodulet0_f3"}
  ret(v237)
block b24(v227:mutbuf,v230:u64,v232:u64,v233:u64,v234:u64,v235:u64)
  v238:u64 = call(v227,v235) {"function":"qmodulet0_f9"}
  jump b20(v227,v230,v232,v233,v234,v238)
block b25(v249:mutbuf,v251:u64,v252:u64)
  v259:u64 = const() {"value":8192}
  v260:u64 = call(v249,v251,v259) {"function":"qmodulet0_f11"}
  v261:u64 = call(v249,v260,v252) {"function":"qmodulet0_f28"}
  jump b27(v249,v251)
block b27(v262:mutbuf,v264:u64)
  v267:u64 = call(v262) {"function":"qmodulet0_f2"}
  v268:u64 = const() {"value":0}
  v269:bool = compare.eq(v267,v268)
  branch v269 b28(v262,v264) b30(v262,v264)
block b28(v270:mutbuf,v272:u64)
  v280:u64 = const() {"value":16384}
  v281:u64 = call(v270,v272,v280) {"function":"qmodulet0_f11"}
  v282:u64 = call(v270,v281) {"function":"qmodulet0_f17"}
  jump b30(v270,v272)
block b30(v283:mutbuf,v285:u64)
  v288:u64 = call(v283) {"function":"qmodulet0_f2"}
  v289:u64 = const() {"value":0}
  v290:bool = compare.eq(v288,v289)
  branch v290 b31(v283,v285) b35(v283)
block b31(v291:mutbuf,v293:u64)
  v301:u64 = const() {"value":32768}
  v302:u64 = call(v291,v293,v301) {"function":"qmodulet0_f11"}
  v303:u64 = call(v291,v302) {"function":"qmodulet0_f17"}
  jump b35(v291)
block b35(v314:mutbuf)
  v319:u64 = const() {"value":0}
  ret(v319)
end
fn qmodulet0_f26(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0,v1) {"function":"qmodulet0_f5"}
  v4:u64 = const() {"value":5}
  v5:bool = compare.ne(v3,v4)
  branch v5 b2(v0,v1,v2,v5) b1(v0,v1,v2)
block b1(v6:mutbuf,v7:u64,v8:u64)
  v14:u64 = call(v6,v7) {"function":"qmodulet0_f6"}
  v15:u64 = const() {"value":64}
  v16:bool = compare.gt(v14,v15)
  jump b2(v6,v7,v8,v16)
block b2(v10:mutbuf,v11:u64,v12:u64,v13:bool)
  branch v13 b3(v10) b4(v10,v11,v12)
block b3(v17:mutbuf)
  v23:u64 = const() {"value":14}
  v24:u64 = call(v17,v23) {"function":"qmodulet0_f3"}
  ret(v24)
block b4(v20:mutbuf,v21:u64,v22:u64)
  v25:u64 = call(v20,v21) {"function":"qmodulet0_f8"}
  jump b5(v20,v21,v22,v25)
block b5(v26:mutbuf,v27:u64,v28:u64,v29:u64)
  v30:u64 = const() {"value":18446744073709551615}
  v31:bool = compare.ne(v29,v30)
  branch v31 b6(v26,v27,v28,v29) b7(v26,v27,v28,v29,v31)
block b6(v32:mutbuf,v33:u64,v34:u64,v35:u64)
  v42:u64 = call(v32) {"function":"qmodulet0_f2"}
  v43:u64 = const() {"value":0}
  v44:bool = compare.eq(v42,v43)
  jump b7(v32,v33,v34,v35,v44)
block b7(v37:mutbuf,v38:u64,v39:u64,v40:u64,v41:bool)
  branch v41 b8(v37,v38,v39,v40) b9(v37)
block b8(v45:mutbuf,v46:u64,v47:u64,v48:u64)
  v53:u64 = const() {"value":256}
  v54:u64 = const() {"value":65536}
  v55:u64 = bit.or(v53,v54)
  v56:u64 = call(v45,v48,v55) {"function":"qmodulet0_f12"}
  v57:u64 = const() {"value":0}
  v58:bool = compare.eq(v56,v57)
  branch v58 b10(v45) b11(v45,v46,v47,v48)
block b9(v49:mutbuf)
  v129:u64 = const() {"value":0}
  ret(v129)
block b10(v59:mutbuf)
  v67:u64 = const() {"value":1}
  v68:u64 = call(v59,v67) {"function":"qmodulet0_f3"}
  ret(v68)
block b11(v63:mutbuf,v64:u64,v65:u64,v66:u64)
  v69:u64 = const() {"value":256}
  v70:u64 = call(v63,v66,v69) {"function":"qmodulet0_f11"}
  v71:u64 = call(v63,v70) {"function":"qmodulet0_f17"}
  v72:u64 = const() {"value":0}
  v73:bool = compare.eq(v71,v72)
  branch v73 b12(v63) b13(v63,v64,v65,v66,v70)
block b12(v74:mutbuf)
  v84:u64 = const() {"value":0}
  ret(v84)
block b13(v79:mutbuf,v80:u64,v81:u64,v82:u64,v83:u64)
  v85:u64 = call(v79,v80) {"function":"qmodulet0_f8"}
  jump b14(v79,v80,v81,v82,v83,v85)
block b14(v86:mutbuf,v87:u64,v88:u64,v89:u64,v90:u64,v91:u64)
  v92:bool = compare.ne(v91,v89)
  branch v92 b15(v86,v87,v88,v89,v90,v91) b16(v86,v87,v88,v89)
block b15(v93:mutbuf,v94:u64,v95:u64,v96:u64,v97:u64,v98:u64)
  v105:u64 = const() {"value":256}
  v106:u64 = call(v93,v98,v105) {"function":"qmodulet0_f11"}
  v107:u64 = call(v93,v97,v106) {"function":"qmodulet0_f15"}
  v108:u64 = const() {"value":1}
  v109:bool = compare.eq(v107,v108)
  branch v109 b17(v93) b18(v93,v94,v95,v96,v97,v98)
block b16(v99:mutbuf,v100:u64,v101:u64,v102:u64)
  v125:u64 = const() {"value":65536}
  v126:u64 = call(v99,v102,v125) {"function":"qmodulet0_f11"}
  v127:u64 = call(v99,v126,v101) {"function":"qmodulet0_f28"}
  v128:u64 = call(v99,v102) {"function":"qmodulet0_f9"}
  jump b5(v99,v100,v101,v128)
block b17(v110:mutbuf)
  v122:u64 = const() {"value":15}
  v123:u64 = call(v110,v122) {"function":"qmodulet0_f3"}
  ret(v123)
block b18(v116:mutbuf,v117:u64,v118:u64,v119:u64,v120:u64,v121:u64)
  v124:u64 = call(v116,v121) {"function":"qmodulet0_f9"}
  jump b14(v116,v117,v118,v119,v120,v124)
end
fn qmodulet0_f27(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":100663296}
  v3:u64 = const() {"value":80}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = call(v0,v4) {"function":"qmodulef0_f20"}
  v6:u64 = const() {"value":1}
  v7:bool = compare.eq(v5,v6)
  branch v7 b1(v0,v1) b2(v0,v1,v7)
block b1(v8:mutbuf,v9:u64)
  v14:u64 = const() {"value":0}
  v15:bool = compare.ne(v9,v14)
  jump b2(v8,v9,v15)
block b2(v11:mutbuf,v12:u64,v13:bool)
  branch v13 b3(v11,v12) b5(v11)
block b3(v16:mutbuf,v17:u64)
  v20:u64 = const() {"value":100671488}
  v21:u64 = const() {"value":100663296}
  v22:u64 = const() {"value":104}
  v23:u64 = int.add.wrap(v21,v22)
  v24:u64 = call(v16,v23) {"function":"qmodulef0_f20"}
  v25:u64 = const() {"value":1}
  v26:u64 = int.sub.wrap(v24,v25)
  v27:u64 = const() {"value":128}
  v28:u64 = int.mul.wrap(v26,v27)
  v29:u64 = int.add.wrap(v20,v28)
  v30:u64 = int.add.wrap(v29,v17)
  v31:u64 = int.sub.wrap(v30,v25)
  v32:usize = int.cast(v31) {"mode":"wrap"}
  v33:u8 = int.cast(v25) {"mode":"wrap"}
  _ = buffer.store(v16,v32,v33)
  jump b5(v16)
block b5(v34:mutbuf)
  v36:u64 = const() {"value":0}
  ret(v36)
end
fn qmodulet0_f28(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":1}
  v4:u64 = const() {"value":132120576}
  v5:u64 = call(v0,v4,v1) {"function":"qmodulef0_f21"}
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v4,v6)
  v8:u64 = const() {"value":0}
  v9:u64 = call(v0,v7,v8) {"function":"qmodulef0_f21"}
  v10:u64 = const() {"value":16}
  v11:u64 = int.add.wrap(v4,v10)
  v12:u64 = call(v0,v11,v8) {"function":"qmodulef0_f21"}
  jump b1(v0,v2,v3)
block b1(v13:mutbuf,v15:u64,v16:u64)
  v17:u64 = const() {"value":0}
  v18:bool = compare.ne(v16,v17)
  branch v18 b2(v13,v15,v16) b3(v13,v15,v16,v18)
block b2(v19:mutbuf,v21:u64,v22:u64)
  v29:u64 = call(v19) {"function":"qmodulet0_f2"}
  v30:u64 = const() {"value":0}
  v31:bool = compare.eq(v29,v30)
  jump b3(v19,v21,v22,v31)
block b3(v24:mutbuf,v26:u64,v27:u64,v28:bool)
  branch v28 b4(v24,v26,v27) b5(v24)
block b4(v32:mutbuf,v34:u64,v35:u64)
  v40:u64 = const() {"value":132120576}
  v41:u64 = const() {"value":1}
  v42:u64 = int.sub.wrap(v35,v41)
  v43:u64 = const() {"value":32}
  v44:u64 = int.mul.wrap(v42,v43)
  v45:u64 = int.add.wrap(v40,v44)
  v46:u64 = call(v32,v45) {"function":"qmodulef0_f20"}
  v47:u64 = const() {"value":8}
  v48:u64 = int.add.wrap(v45,v47)
  v49:u64 = call(v32,v48) {"function":"qmodulef0_f20"}
  v50:u64 = const() {"value":16}
  v51:u64 = int.add.wrap(v45,v50)
  v52:u64 = call(v32,v51) {"function":"qmodulef0_f20"}
  v53:u64 = const() {"value":0}
  v54:bool = compare.eq(v52,v53)
  branch v54 b6(v32,v34,v35,v45,v46,v49) b7(v32,v34,v35,v45,v46,v49,v52)
block b5(v36:mutbuf)
  v1008:u64 = const() {"value":0}
  ret(v1008)
block b6(v55:mutbuf,v57:u64,v58:u64,v59:u64,v60:u64,v61:u64)
  v71:u64 = const() {"value":32}
  v72:bool = compare.gt(v61,v71)
  branch v72 b8(v55) b9(v55,v57,v58,v59,v60,v61)
block b7(v63:mutbuf,v65:u64,v66:u64,v67:u64,v68:u64,v69:u64,v70:u64)
  v682:u64 = const() {"value":1}
  v683:bool = compare.eq(v70,v682)
  branch v683 b58(v63,v65,v66,v68) b59(v63,v65,v66,v67,v69)
block b8(v73:mutbuf)
  v89:u64 = const() {"value":16}
  v90:u64 = call(v73,v89) {"function":"qmodulet0_f3"}
  ret(v90)
block b9(v81:mutbuf,v83:u64,v84:u64,v85:u64,v86:u64,v87:u64)
  v91:u64 = call(v81,v86) {"function":"qmodulet0_f5"}
  v92:u64 = const() {"value":4}
  v93:bool = compare.eq(v91,v92)
  branch v93 b10(v81,v83,v84,v86) b11(v81,v83,v84,v85,v86,v87)
block b10(v94:mutbuf,v96:u64,v97:u64,v99:u64)
  v110:u64 = call(v94,v99) {"function":"qmodulet0_f76"}
  v111:u64 = const() {"value":0}
  v112:bool = compare.eq(v110,v111)
  branch v112 b12(v94,v96,v97,v99) b13(v94,v96,v97,v99,v112)
block b11(v102:mutbuf,v104:u64,v105:u64,v106:u64,v107:u64,v108:u64)
  v306:u64 = const() {"value":262144}
  v307:u64 = call(v102,v107,v306) {"function":"qmodulet0_f11"}
  v308:u64 = const() {"value":18446744073709551615}
  v309:bool = compare.ne(v307,v308)
  branch v309 b29(v102,v104,v105,v106,v107,v108) b30(v102,v104,v105,v106,v107)
block b12(v113:mutbuf,v115:u64,v116:u64,v118:u64)
  v131:u64 = call(v113,v115,v118) {"function":"qmodulet0_f16"}
  v132:u64 = const() {"value":0}
  v133:bool = compare.eq(v131,v132)
  jump b13(v113,v115,v116,v118,v133)
block b13(v122:mutbuf,v124:u64,v125:u64,v127:u64,v130:bool)
  branch v130 b14(v122,v124,v125,v127) b28(v122,v124,v125)
block b14(v134:mutbuf,v136:u64,v137:u64,v139:u64)
  v150:u64 = call(v134,v139) {"function":"qmodulet0_f18"}
  v151:u64 = const() {"value":5}
  v152:u64 = const() {"value":474214393955}
  v153:u64 = const() {"value":0}
  v154:u64 = call(v134,v139,v151,v152,v153,v153) {"function":"qmodulet0_f14"}
  v155:u64 = const() {"value":1}
  v156:bool = compare.eq(v154,v155)
  branch v156 b16(v134,v136,v137,v139,v150) b17(v134,v136,v137,v139,v150,v156)
block b16(v157:mutbuf,v159:u64,v160:u64,v162:u64,v165:u64)
  v177:u64 = const() {"value":100663296}
  v178:u64 = const() {"value":56}
  v179:u64 = int.add.wrap(v177,v178)
  v180:u64 = call(v157,v179) {"function":"qmodulef0_f20"}
  v181:u64 = const() {"value":0}
  v182:bool = compare.eq(v180,v181)
  jump b17(v157,v159,v160,v162,v165,v182)
block b17(v167:mutbuf,v169:u64,v170:u64,v172:u64,v175:u64,v176:bool)
  branch v176 b18(v167,v169,v170,v172,v175) b19(v167,v169,v170,v172,v175,v176)
block b18(v183:mutbuf,v185:u64,v186:u64,v188:u64,v191:u64)
  v203:u64 = const() {"value":0}
  v204:bool = compare.eq(v191,v203)
  jump b19(v183,v185,v186,v188,v191,v204)
block b19(v193:mutbuf,v195:u64,v196:u64,v198:u64,v201:u64,v202:bool)
  branch v202 b20(v193) b21(v193,v195,v196,v198,v201)
block b20(v205:mutbuf)
  v223:u64 = const() {"value":17}
  v224:u64 = call(v205,v223) {"function":"qmodulet0_f3"}
  ret(v224)
block b21(v214:mutbuf,v216:u64,v217:u64,v219:u64,v222:u64)
  v225:u64 = call(v214,v219) {"function":"qmodulet0_f17"}
  v226:u64 = const() {"value":0}
  v227:bool = compare.eq(v225,v226)
  branch v227 b22(v214) b23(v214,v216,v217,v222)
block b22(v228:mutbuf)
  v246:u64 = const() {"value":0}
  ret(v246)
block b23(v237:mutbuf,v239:u64,v240:u64,v245:u64)
  v247:u64 = const() {"value":0}
  v248:bool = compare.eq(v245,v247)
  branch v248 b25(v237,v239,v240,v245,v248) b24(v237,v239,v240,v245)
block b24(v249:mutbuf,v251:u64,v252:u64,v257:u64)
  v269:u64 = call(v249,v257) {"function":"qmodulet0_f19"}
  v270:u64 = const() {"value":512}
  v271:u64 = call(v249,v269,v270) {"function":"qmodulet0_f11"}
  v272:u64 = call(v249,v271) {"function":"qmodulet0_f6"}
  v273:u64 = const() {"value":0}
  v274:bool = compare.ne(v272,v273)
  jump b25(v249,v251,v252,v257,v274)
block b25(v259:mutbuf,v261:u64,v262:u64,v267:u64,v268:bool)
  branch v268 b26(v259) b27(v259,v261,v262,v267)
block b26(v275:mutbuf)
  v293:u64 = const() {"value":18}
  v294:u64 = call(v275,v293) {"function":"qmodulet0_f3"}
  ret(v294)
block b27(v284:mutbuf,v286:u64,v287:u64,v292:u64)
  v295:u64 = call(v284,v292) {"function":"qmodulet0_f27"}
  jump b28(v284,v286,v287)
block b28(v296:mutbuf,v298:u64,v299:u64)
  v304:u64 = const() {"value":1}
  v305:u64 = int.sub.wrap(v299,v304)
  jump b1(v296,v298,v305)
block b29(v310:mutbuf,v312:u64,v313:u64,v314:u64,v315:u64,v316:u64)
  v326:u64 = const() {"value":100663296}
  v327:u64 = const() {"value":64}
  v328:u64 = int.add.wrap(v326,v327)
  v329:u64 = call(v310,v328) {"function":"qmodulef0_f20"}
  v330:u64 = const() {"value":0}
  v331:bool = compare.eq(v329,v330)
  branch v331 b32(v310,v312,v313,v314,v315,v316,v331) b31(v310,v312,v313,v314,v315,v316)
block b30(v318:mutbuf,v320:u64,v321:u64,v322:u64,v323:u64)
  v523:u64 = const() {"value":256}
  v524:u64 = const() {"value":131072}
  v525:u64 = bit.or(v523,v524)
  v526:u64 = call(v318,v323,v525) {"function":"qmodulet0_f12"}
  v527:u64 = const() {"value":0}
  v528:bool = compare.eq(v526,v527)
  branch v528 b46(v318) b47(v318,v320,v321,v322,v323)
block b31(v332:mutbuf,v334:u64,v335:u64,v336:u64,v337:u64,v338:u64)
  v350:u64 = const() {"value":262144}
  v351:u64 = const() {"value":64}
  v352:u64 = bit.or(v350,v351)
  v353:u64 = call(v332,v337,v352) {"function":"qmodulet0_f12"}
  v354:u64 = const() {"value":0}
  v355:bool = compare.eq(v353,v354)
  jump b32(v332,v334,v335,v336,v337,v338,v355)
block b32(v341:mutbuf,v343:u64,v344:u64,v345:u64,v346:u64,v347:u64,v349:bool)
  branch v349 b33(v341) b34(v341,v343,v344,v345,v346,v347)
block b33(v356:mutbuf)
  v372:u64 = const() {"value":1}
  v373:u64 = call(v356,v372) {"function":"qmodulet0_f3"}
  ret(v373)
block b34(v364:mutbuf,v366:u64,v367:u64,v368:u64,v369:u64,v370:u64)
  v374:u64 = const() {"value":64}
  v375:u64 = call(v364,v369,v374) {"function":"qmodulet0_f11"}
  v376:u64 = call(v364,v375) {"function":"qmodulet0_f5"}
  v377:u64 = const() {"value":5}
  v378:bool = compare.ne(v376,v377)
  branch v378 b36(v364,v366,v367,v368,v369,v370,v375,v378) b35(v364,v366,v367,v368,v369,v370,v375)
block b35(v379:mutbuf,v381:u64,v382:u64,v383:u64,v384:u64,v385:u64,v387:u64)
  v399:u64 = call(v379,v387) {"function":"qmodulet0_f6"}
  v400:u64 = const() {"value":64}
  v401:bool = compare.gt(v399,v400)
  jump b36(v379,v381,v382,v383,v384,v385,v387,v401)
block b36(v389:mutbuf,v391:u64,v392:u64,v393:u64,v394:u64,v395:u64,v397:u64,v398:bool)
  branch v398 b37(v389) b38(v389,v391,v392,v393,v394,v395,v397)
block b37(v402:mutbuf)
  v420:u64 = const() {"value":19}
  v421:u64 = call(v402,v420) {"function":"qmodulet0_f3"}
  ret(v421)
block b38(v411:mutbuf,v413:u64,v414:u64,v415:u64,v416:u64,v417:u64,v419:u64)
  v422:u64 = call(v411,v419) {"function":"qmodulet0_f8"}
  jump b39(v411,v413,v414,v415,v416,v417,v419,v422)
block b39(v423:mutbuf,v425:u64,v426:u64,v427:u64,v428:u64,v429:u64,v431:u64,v432:u64)
  v433:u64 = const() {"value":18446744073709551615}
  v434:bool = compare.ne(v432,v433)
  branch v434 b40(v423,v425,v426,v427,v428,v429,v431,v432) b41(v423,v425,v426,v427,v428,v429,v431)
block b40(v435:mutbuf,v437:u64,v438:u64,v439:u64,v440:u64,v441:u64,v443:u64,v444:u64)
  v455:u64 = call(v435,v444) {"function":"qmodulet0_f17"}
  v456:u64 = const() {"value":0}
  v457:bool = compare.eq(v455,v456)
  branch v457 b42(v435) b43(v435,v437,v438,v439,v440,v441,v443,v444)
block b41(v445:mutbuf,v447:u64,v448:u64,v449:u64,v450:u64,v451:u64,v453:u64)
  v480:u64 = call(v445,v453) {"function":"qmodulet0_f24"}
  v481:u64 = const() {"value":1}
  v482:bool = compare.eq(v480,v481)
  branch v482 b44(v445) b45(v445,v447,v448,v449,v450,v451)
block b42(v458:mutbuf)
  v478:u64 = const() {"value":0}
  ret(v478)
block b43(v468:mutbuf,v470:u64,v471:u64,v472:u64,v473:u64,v474:u64,v476:u64,v477:u64)
  v479:u64 = call(v468,v477) {"function":"qmodulet0_f9"}
  jump b39(v468,v470,v471,v472,v473,v474,v476,v479)
block b44(v483:mutbuf)
  v503:u64 = const() {"value":20}
  v504:u64 = call(v483,v503) {"function":"qmodulet0_f3"}
  ret(v504)
block b45(v493:mutbuf,v495:u64,v496:u64,v497:u64,v498:u64,v499:u64)
  v505:u64 = const() {"value":16}
  v506:u64 = int.add.wrap(v497,v505)
  v507:u64 = const() {"value":1}
  v508:u64 = call(v493,v506,v507) {"function":"qmodulef0_f21"}
  v509:u64 = const() {"value":32}
  v510:u64 = int.add.wrap(v497,v509)
  v511:u64 = const() {"value":262144}
  v512:u64 = call(v493,v498,v511) {"function":"qmodulet0_f11"}
  v513:u64 = call(v493,v510,v512) {"function":"qmodulef0_f21"}
  v514:u64 = const() {"value":40}
  v515:u64 = int.add.wrap(v497,v514)
  v516:u64 = int.add.wrap(v499,v507)
  v517:u64 = call(v493,v515,v516) {"function":"qmodulef0_f21"}
  v518:u64 = const() {"value":48}
  v519:u64 = int.add.wrap(v497,v518)
  v520:u64 = const() {"value":0}
  v521:u64 = call(v493,v519,v520) {"function":"qmodulef0_f21"}
  v522:u64 = int.add.wrap(v496,v507)
  jump b1(v493,v495,v522)
block b46(v529:mutbuf)
  v545:u64 = const() {"value":1}
  v546:u64 = call(v529,v545) {"function":"qmodulet0_f3"}
  ret(v546)
block b47(v537:mutbuf,v539:u64,v540:u64,v541:u64,v542:u64)
  v547:u64 = const() {"value":256}
  v548:u64 = call(v537,v542,v547) {"function":"qmodulet0_f11"}
  v549:u64 = call(v537,v548) {"function":"qmodulet0_f17"}
  v550:u64 = const() {"value":0}
  v551:bool = compare.eq(v549,v550)
  branch v551 b48(v537) b49(v537,v539,v540,v541,v542,v548)
block b48(v552:mutbuf)
  v570:u64 = const() {"value":0}
  ret(v570)
block b49(v561:mutbuf,v563:u64,v564:u64,v565:u64,v566:u64,v569:u64)
  v571:u64 = call(v561,v569) {"function":"qmodulet0_f18"}
  v572:u64 = const() {"value":131072}
  v573:u64 = call(v561,v566,v572) {"function":"qmodulet0_f11"}
  v574:u64 = const() {"value":0}
  v575:bool = compare.eq(v571,v574)
  branch v575 b51(v561,v563,v564,v565,v571,v573,v575) b50(v561,v563,v564,v565,v571,v573)
block b50(v576:mutbuf,v578:u64,v579:u64,v580:u64,v585:u64,v586:u64)
  v600:u64 = call(v576,v586) {"function":"qmodulet0_f5"}
  v601:u64 = const() {"value":5}
  v602:bool = compare.ne(v600,v601)
  jump b51(v576,v578,v579,v580,v585,v586,v602)
block b51(v588:mutbuf,v590:u64,v591:u64,v592:u64,v597:u64,v598:u64,v599:bool)
  branch v599 b53(v588,v590,v591,v592,v597,v598,v599) b52(v588,v590,v591,v592,v597,v598)
block b52(v603:mutbuf,v605:u64,v606:u64,v607:u64,v612:u64,v613:u64)
  v627:u64 = call(v603,v613) {"function":"qmodulet0_f6"}
  v628:u64 = call(v603,v612) {"function":"qmodulet0_f19"}
  v629:u64 = const() {"value":512}
  v630:u64 = call(v603,v628,v629) {"function":"qmodulet0_f11"}
  v631:u64 = call(v603,v630) {"function":"qmodulet0_f6"}
  v632:bool = compare.ne(v627,v631)
  jump b53(v603,v605,v606,v607,v612,v613,v632)
block b53(v615:mutbuf,v617:u64,v618:u64,v619:u64,v624:u64,v625:u64,v626:bool)
  branch v626 b54(v615) b55(v615,v617,v618,v619,v624,v625)
block b54(v633:mutbuf)
  v655:u64 = const() {"value":23}
  v656:u64 = call(v633,v655) {"function":"qmodulet0_f3"}
  ret(v656)
block b55(v644:mutbuf,v646:u64,v647:u64,v648:u64,v653:u64,v654:u64)
  v657:u64 = call(v644,v653) {"function":"qmodulet0_f27"}
  v658:u64 = const() {"value":16}
  v659:u64 = int.add.wrap(v648,v658)
  v660:u64 = const() {"value":2}
  v661:u64 = call(v644,v659,v660) {"function":"qmodulef0_f21"}
  v662:u64 = const() {"value":24}
  v663:u64 = int.add.wrap(v648,v662)
  v664:u64 = call(v644,v654) {"function":"qmodulet0_f8"}
  v665:u64 = call(v644,v663,v664) {"function":"qmodulef0_f21"}
  jump b1(v644,v646,v647)
block b58(v684:mutbuf,v686:u64,v687:u64,v689:u64)
  v700:u64 = const() {"value":262144}
  v701:u64 = call(v684,v689,v700) {"function":"qmodulet0_f11"}
  v702:u64 = call(v684,v701) {"function":"qmodulet0_f5"}
  v703:u64 = const() {"value":4}
  v704:bool = compare.ne(v702,v703)
  branch v704 b60(v684,v686,v687,v689,v701) b62(v684,v686,v687,v689,v701,v701)
block b59(v692:mutbuf,v694:u64,v695:u64,v696:u64,v698:u64)
  v941:u64 = const() {"value":24}
  v942:u64 = int.add.wrap(v696,v941)
  v943:u64 = call(v692,v942) {"function":"qmodulef0_f20"}
  v944:u64 = const() {"value":18446744073709551615}
  v945:bool = compare.eq(v943,v944)
  branch v945 b76(v692,v694,v695) b77(v692,v694,v695,v696,v698,v943)
block b60(v705:mutbuf,v707:u64,v708:u64,v710:u64,v713:u64)
  v725:u64 = const() {"value":256}
  v726:u64 = call(v705,v713,v725) {"function":"qmodulet0_f11"}
  jump b62(v705,v707,v708,v710,v713,v726)
block b62(v727:mutbuf,v729:u64,v730:u64,v732:u64,v735:u64,v736:u64)
  v737:u64 = call(v727,v736) {"function":"qmodulet0_f18"}
  v738:u64 = call(v727,v735) {"function":"qmodulet0_f5"}
  v739:u64 = const() {"value":4}
  v740:bool = compare.eq(v738,v739)
  branch v740 b63(v727,v729,v730,v732,v736,v737) b64(v727,v729,v730,v732,v737,v740)
block b63(v741:mutbuf,v743:u64,v744:u64,v746:u64,v750:u64,v751:u64)
  v765:u64 = call(v741,v743,v750) {"function":"qmodulet0_f16"}
  v766:u64 = const() {"value":1}
  v767:bool = compare.eq(v765,v766)
  jump b64(v741,v743,v744,v746,v751,v767)
block b64(v753:mutbuf,v755:u64,v756:u64,v758:u64,v763:u64,v764:bool)
  branch v764 b66(v753,v755,v756,v758,v763,v764) b65(v753,v755,v756,v758,v763)
block b65(v768:mutbuf,v770:u64,v771:u64,v773:u64,v778:u64)
  v792:u64 = const() {"value":0}
  v793:bool = compare.eq(v778,v792)
  jump b66(v768,v770,v771,v773,v778,v793)
block b66(v780:mutbuf,v782:u64,v783:u64,v785:u64,v790:u64,v791:bool)
  branch v791 b67(v780) b68(v780,v782,v783,v785,v790)
block b67(v794:mutbuf)
  v816:u64 = const() {"value":21}
  v817:u64 = call(v794,v816) {"function":"qmodulet0_f3"}
  ret(v817)
block b68(v805:mutbuf,v807:u64,v808:u64,v810:u64,v815:u64)
  v818:u64 = const() {"value":100667392}
  v819:u64 = const() {"value":1}
  v820:u64 = int.sub.wrap(v815,v819)
  v821:u64 = const() {"value":24}
  v822:u64 = int.mul.wrap(v820,v821)
  v823:u64 = int.add.wrap(v818,v822)
  v824:u64 = const() {"value":16}
  v825:u64 = int.add.wrap(v823,v824)
  v826:u64 = call(v805,v825) {"function":"qmodulef0_f20"}
  v827:bool = compare.ne(v826,v819)
  branch v827 b69(v805) b70(v805,v807,v808,v810,v815)
block b69(v828:mutbuf)
  v850:u64 = const() {"value":21}
  v851:u64 = call(v828,v850) {"function":"qmodulet0_f3"}
  ret(v851)
block b70(v839:mutbuf,v841:u64,v842:u64,v844:u64,v849:u64)
  v852:u64 = call(v839,v849) {"function":"qmodulet0_f19"}
  v853:u64 = const() {"value":1024}
  v854:u64 = call(v839,v852,v853) {"function":"qmodulet0_f11"}
  v855:u64 = const() {"value":64}
  v856:u64 = call(v839,v844,v855) {"function":"qmodulet0_f11"}
  v857:u64 = call(v839,v854,v856) {"function":"qmodulet0_f29"}
  v858:u64 = const() {"value":0}
  v859:bool = compare.eq(v857,v858)
  branch v859 b71(v839) b72(v839,v841,v842,v844)
block b71(v860:mutbuf)
  v882:u64 = const() {"value":22}
  v883:u64 = call(v860,v882) {"function":"qmodulet0_f3"}
  ret(v883)
block b72(v871:mutbuf,v873:u64,v874:u64,v876:u64)
  v884:u64 = const() {"value":100663296}
  v885:u64 = const() {"value":80}
  v886:u64 = int.add.wrap(v884,v885)
  v887:u64 = call(v871,v886) {"function":"qmodulef0_f20"}
  v888:u64 = const() {"value":1}
  v889:bool = compare.eq(v887,v888)
  branch v889 b73(v871,v873,v874,v876) b75(v871,v873,v874)
block b73(v890:mutbuf,v892:u64,v893:u64,v895:u64)
  v912:u64 = const() {"value":106954752}
  v913:u64 = const() {"value":100663296}
  v914:u64 = const() {"value":40}
  v915:u64 = int.add.wrap(v913,v914)
  v916:u64 = call(v890,v915) {"function":"qmodulef0_f20"}
  v917:u64 = const() {"value":16}
  v918:u64 = int.mul.wrap(v916,v917)
  v919:u64 = int.add.wrap(v912,v918)
  v920:u64 = call(v890,v919,v895) {"function":"qmodulef0_f21"}
  v921:u64 = const() {"value":8}
  v922:u64 = int.add.wrap(v919,v921)
  v923:u64 = call(v890,v922,v892) {"function":"qmodulef0_f21"}
  v924:u64 = call(v890,v915) {"function":"qmodulef0_f20"}
  v925:u64 = const() {"value":1}
  v926:u64 = int.add.wrap(v924,v925)
  v927:u64 = call(v890,v915,v926) {"function":"qmodulef0_f21"}
  jump b75(v890,v892,v893)
block b75(v928:mutbuf,v930:u64,v931:u64)
  v939:u64 = const() {"value":1}
  v940:u64 = int.sub.wrap(v931,v939)
  jump b1(v928,v930,v940)
block b76(v946:mutbuf,v948:u64,v949:u64)
  v964:u64 = const() {"value":1}
  v965:u64 = int.sub.wrap(v949,v964)
  jump b1(v946,v948,v965)
block b77(v955:mutbuf,v957:u64,v958:u64,v959:u64,v961:u64,v963:u64)
  v966:u64 = const() {"value":24}
  v967:u64 = int.add.wrap(v959,v966)
  v968:u64 = call(v955,v963) {"function":"qmodulet0_f9"}
  v969:u64 = call(v955,v967,v968) {"function":"qmodulef0_f21"}
  v970:u64 = const() {"value":32}
  v971:u64 = int.add.wrap(v959,v970)
  v972:u64 = call(v955,v971,v963) {"function":"qmodulef0_f21"}
  v973:u64 = const() {"value":40}
  v974:u64 = int.add.wrap(v959,v973)
  v975:u64 = const() {"value":1}
  v976:u64 = int.add.wrap(v961,v975)
  v977:u64 = call(v955,v974,v976) {"function":"qmodulef0_f21"}
  v978:u64 = const() {"value":48}
  v979:u64 = int.add.wrap(v959,v978)
  v980:u64 = const() {"value":0}
  v981:u64 = call(v955,v979,v980) {"function":"qmodulef0_f21"}
  v982:u64 = int.add.wrap(v958,v975)
  jump b1(v955,v957,v982)
end
fn qmodulet0_f29(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0,v2) {"function":"qmodulet0_f8"}
  v4:u64 = call(v0,v1) {"function":"qmodulet0_f8"}
  jump b1(v0,v2,v3,v4)
block b1(v5:mutbuf,v7:u64,v8:u64,v9:u64)
  v10:u64 = const() {"value":18446744073709551615}
  v11:bool = compare.ne(v9,v10)
  branch v11 b2(v5,v7,v8,v9) b3(v5,v8)
block b2(v12:mutbuf,v14:u64,v15:u64,v16:u64)
  v22:u64 = const() {"value":256}
  v23:u64 = call(v12,v16,v22) {"function":"qmodulet0_f11"}
  v24:u64 = call(v12,v14,v23) {"function":"qmodulet0_f16"}
  v25:u64 = const() {"value":1}
  v26:bool = compare.eq(v24,v25)
  branch v26 b4(v12,v14,v15,v16,v23) b10(v12,v14,v15,v16)
block b3(v17:mutbuf,v20:u64)
  v79:u64 = const() {"value":18446744073709551615}
  v80:bool = compare.eq(v20,v79)
  v81:u64 = const() {"value":1}
  v82:u64 = const() {"value":0}
  v83:u64 = select(v80,v81,v82)
  ret(v83)
block b4(v27:mutbuf,v29:u64,v30:u64,v31:u64,v32:u64)
  v39:u64 = const() {"value":18446744073709551615}
  v40:bool = compare.eq(v30,v39)
  branch v40 b7(v27,v29,v30,v31,v40) b6(v27,v29,v30,v31,v32)
block b6(v41:mutbuf,v43:u64,v44:u64,v45:u64,v46:u64)
  v55:u64 = call(v41,v46,v44) {"function":"qmodulet0_f15"}
  v56:u64 = const() {"value":0}
  v57:bool = compare.eq(v55,v56)
  jump b7(v41,v43,v44,v45,v57)
block b7(v48:mutbuf,v50:u64,v51:u64,v52:u64,v54:bool)
  branch v54 b8(v48) b9(v48,v50,v51,v52)
block b8(v58:mutbuf)
  v70:u64 = const() {"value":0}
  ret(v70)
block b9(v64:mutbuf,v66:u64,v67:u64,v68:u64)
  v71:u64 = call(v64,v67) {"function":"qmodulet0_f9"}
  jump b10(v64,v66,v71,v68)
block b10(v72:mutbuf,v74:u64,v75:u64,v76:u64)
  v78:u64 = call(v72,v76) {"function":"qmodulet0_f9"}
  jump b1(v72,v74,v75,v78)
end
fn qmodulet0_f30(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":132644864}
  v2:u64 = const() {"value":128}
  v3:u64 = const() {"value":0}
  v4:usize = int.cast(v1) {"mode":"wrap"}
  v5:usize = int.cast(v2) {"mode":"wrap"}
  v6:u8 = int.cast(v3) {"mode":"wrap"}
  _ = buffer.fill_range(v0,v4,v5,v6)
  jump b1(v0,v3)
block b1(v7:mutbuf,v8:u64)
  v9:u64 = const() {"value":100663296}
  v10:u64 = const() {"value":88}
  v11:u64 = int.add.wrap(v9,v10)
  v12:u64 = call(v7,v11) {"function":"qmodulef0_f20"}
  v13:bool = compare.lt(v8,v12)
  branch v13 b2(v7,v8) b3(v7)
block b2(v14:mutbuf,v15:u64)
  v18:u64 = const() {"value":132644864}
  v19:u64 = int.add.wrap(v18,v15)
  v20:usize = int.cast(v19) {"mode":"wrap"}
  v21:u8 = buffer.load(v14,v20)
  v22:u64 = int.cast(v21) {"mode":"wrap"}
  v23:u64 = const() {"value":0}
  v24:bool = compare.eq(v22,v23)
  branch v24 b4(v14,v15) b20(v14,v15)
block b3(v16:mutbuf)
  v190:u64 = const() {"value":0}
  ret(v190)
block b4(v25:mutbuf,v26:u64)
  v29:u64 = const() {"value":1}
  v30:u64 = const() {"value":132644864}
  v31:u64 = const() {"value":128}
  v32:u64 = int.add.wrap(v30,v31)
  v33:u64 = call(v25,v32,v26) {"function":"qmodulef0_f21"}
  v34:u64 = const() {"value":136}
  v35:u64 = int.add.wrap(v30,v34)
  v36:u64 = const() {"value":0}
  v37:u64 = call(v25,v35,v36) {"function":"qmodulef0_f21"}
  v38:u64 = int.add.wrap(v30,v26)
  v39:usize = int.cast(v38) {"mode":"wrap"}
  v40:u8 = int.cast(v29) {"mode":"wrap"}
  _ = buffer.store(v25,v39,v40)
  jump b6(v25,v26,v29)
block b6(v41:mutbuf,v42:u64,v43:u64)
  v44:u64 = const() {"value":0}
  v45:bool = compare.ne(v43,v44)
  branch v45 b7(v41,v42,v43) b20(v41,v42)
block b7(v46:mutbuf,v47:u64,v48:u64)
  v52:u64 = const() {"value":132644864}
  v53:u64 = const() {"value":128}
  v54:u64 = int.add.wrap(v52,v53)
  v55:u64 = const() {"value":1}
  v56:u64 = int.sub.wrap(v48,v55)
  v57:u64 = const() {"value":16}
  v58:u64 = int.mul.wrap(v56,v57)
  v59:u64 = int.add.wrap(v54,v58)
  v60:u64 = call(v46,v59) {"function":"qmodulef0_f20"}
  v61:u64 = const() {"value":8}
  v62:u64 = int.add.wrap(v59,v61)
  v63:u64 = call(v46,v62) {"function":"qmodulef0_f20"}
  v64:u64 = const() {"value":100663296}
  v65:u64 = const() {"value":88}
  v66:u64 = int.add.wrap(v64,v65)
  v67:u64 = call(v46,v66) {"function":"qmodulef0_f20"}
  v68:bool = compare.eq(v63,v67)
  branch v68 b9(v46,v47,v48,v60) b10(v46,v47,v48,v59,v60,v63)
block b9(v69:mutbuf,v70:u64,v71:u64,v73:u64)
  v81:u64 = const() {"value":132644864}
  v82:u64 = int.add.wrap(v81,v73)
  v83:u64 = const() {"value":2}
  v84:usize = int.cast(v82) {"mode":"wrap"}
  v85:u8 = int.cast(v83) {"mode":"wrap"}
  _ = buffer.store(v69,v84,v85)
  v86:u64 = const() {"value":1}
  v87:u64 = int.sub.wrap(v71,v86)
  jump b6(v69,v70,v87)
block b10(v75:mutbuf,v76:u64,v77:u64,v78:u64,v79:u64,v80:u64)
  v88:u64 = const() {"value":8}
  v89:u64 = int.add.wrap(v78,v88)
  v90:u64 = const() {"value":1}
  v91:u64 = int.add.wrap(v80,v90)
  v92:u64 = call(v75,v89,v91) {"function":"qmodulef0_f21"}
  v93:u64 = const() {"value":100671488}
  v94:u64 = const() {"value":128}
  v95:u64 = int.mul.wrap(v79,v94)
  v96:u64 = int.add.wrap(v93,v95)
  v97:u64 = int.add.wrap(v96,v80)
  v98:usize = int.cast(v97) {"mode":"wrap"}
  v99:u8 = buffer.load(v75,v98)
  v100:u64 = int.cast(v99) {"mode":"wrap"}
  v101:u64 = const() {"value":0}
  v102:bool = compare.ne(v100,v101)
  branch v102 b11(v75,v76,v77,v78,v80) b6(v75,v76,v77)
block b11(v103:mutbuf,v104:u64,v105:u64,v106:u64,v108:u64)
  v115:u64 = const() {"value":132644864}
  v116:u64 = int.add.wrap(v115,v108)
  v117:usize = int.cast(v116) {"mode":"wrap"}
  v118:u8 = buffer.load(v103,v117)
  v119:u64 = int.cast(v118) {"mode":"wrap"}
  v120:u64 = const() {"value":1}
  v121:bool = compare.eq(v119,v120)
  branch v121 b13(v103) b14(v103,v104,v105,v106,v108)
block b13(v122:mutbuf)
  v134:u64 = const() {"value":24}
  v135:u64 = call(v122,v134) {"function":"qmodulet0_f3"}
  ret(v135)
block b14(v128:mutbuf,v129:u64,v130:u64,v131:u64,v133:u64)
  v136:u64 = const() {"value":132644864}
  v137:u64 = int.add.wrap(v136,v133)
  v138:usize = int.cast(v137) {"mode":"wrap"}
  v139:u8 = buffer.load(v128,v138)
  v140:u64 = int.cast(v139) {"mode":"wrap"}
  v141:u64 = const() {"value":0}
  v142:bool = compare.eq(v140,v141)
  branch v142 b15(v128,v129,v130,v131,v133) b6(v128,v129,v130)
block b15(v143:mutbuf,v144:u64,v145:u64,v146:u64,v148:u64)
  v155:u64 = const() {"value":132644864}
  v156:u64 = int.add.wrap(v155,v148)
  v157:u64 = const() {"value":1}
  v158:usize = int.cast(v156) {"mode":"wrap"}
  v159:u8 = int.cast(v157) {"mode":"wrap"}
  _ = buffer.store(v143,v158,v159)
  v160:u64 = const() {"value":16}
  v161:u64 = int.add.wrap(v146,v160)
  v162:u64 = call(v143,v161,v148) {"function":"qmodulef0_f21"}
  v163:u64 = const() {"value":24}
  v164:u64 = int.add.wrap(v146,v163)
  v165:u64 = const() {"value":0}
  v166:u64 = call(v143,v164,v165) {"function":"qmodulef0_f21"}
  v167:u64 = int.add.wrap(v145,v157)
  jump b6(v143,v144,v167)
block b20(v186:mutbuf,v187:u64)
  v188:u64 = const() {"value":1}
  v189:u64 = int.add.wrap(v187,v188)
  jump b1(v186,v189)
end
fn qmodulet0_f31(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":0}
  v4:bool = compare.eq(v1,v3)
  branch v4 b1(v0) b2(v0,v1,v2)
block b1(v5:mutbuf)
  v11:u64 = const() {"value":0}
  ret(v11)
block b2(v8:mutbuf,v9:u64,v10:u64)
  v12:u64 = call(v9) {"function":"qmodulec0_f17"}
  v13:u64 = const() {"value":8}
  v14:u64 = int.add.wrap(v12,v13)
  v15:u64 = call(v8,v14) {"function":"qmodulef0_f20"}
  v16:u64 = call(v8,v15) {"function":"qmodulet0_f19"}
  v17:u64 = const() {"value":512}
  v18:u64 = call(v8,v16,v17) {"function":"qmodulet0_f11"}
  v19:u64 = call(v8,v18) {"function":"qmodulet0_f8"}
  v20:u64 = const() {"value":0}
  jump b3(v8,v10,v12,v19,v20)
block b3(v21:mutbuf,v23:u64,v24:u64,v26:u64,v27:u64)
  v28:u64 = const() {"value":18446744073709551615}
  v29:bool = compare.ne(v26,v28)
  branch v29 b4(v21,v23,v24,v26,v27) b5(v21)
block b4(v30:mutbuf,v32:u64,v33:u64,v35:u64,v36:u64)
  v44:u64 = call(v30,v35,v32) {"function":"qmodulet0_f15"}
  v45:u64 = const() {"value":1}
  v46:bool = compare.eq(v44,v45)
  branch v46 b6(v30,v33,v36) b7(v30,v32,v33,v35,v36)
block b5(v37:mutbuf)
  v70:u64 = const() {"value":0}
  ret(v70)
block b6(v47:mutbuf,v50:u64,v53:u64)
  v61:u64 = const() {"value":24}
  v62:u64 = int.add.wrap(v50,v61)
  v63:u64 = const() {"value":8}
  v64:u64 = int.mul.wrap(v53,v63)
  v65:u64 = int.add.wrap(v62,v64)
  v66:u64 = call(v47,v65) {"function":"qmodulef0_f20"}
  ret(v66)
block b7(v54:mutbuf,v56:u64,v57:u64,v59:u64,v60:u64)
  v67:u64 = const() {"value":1}
  v68:u64 = int.add.wrap(v60,v67)
  v69:u64 = call(v54,v59) {"function":"qmodulet0_f9"}
  jump b3(v54,v56,v57,v69,v68)
end
fn qmodulet0_f32(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":256}
  v6:u64 = const() {"value":0}
  v7:usize = int.cast(v1) {"mode":"wrap"}
  v8:usize = int.cast(v5) {"mode":"wrap"}
  v9:u8 = int.cast(v6) {"mode":"wrap"}
  _ = buffer.fill_range(v0,v7,v8,v9)
  v10:u64 = call(v0,v1,v2) {"function":"qmodulef0_f21"}
  v11:u64 = const() {"value":8}
  v12:u64 = int.add.wrap(v1,v11)
  v13:u64 = call(v0,v12,v3) {"function":"qmodulef0_f21"}
  v14:u64 = const() {"value":16}
  v15:u64 = int.add.wrap(v1,v14)
  v16:u64 = call(v0,v15,v4) {"function":"qmodulef0_f21"}
  ret(v6)
end
fn qmodulet0_f33(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":132186112}
  v3:u64 = const() {"value":0}
  v4:u64 = call(v0,v2,v1,v3,v3) {"function":"qmodulet0_f32"}
  v5:u64 = const() {"value":1}
  jump b1(v0,v5)
block b1(v6:mutbuf,v8:u64)
  v9:u64 = const() {"value":0}
  v10:bool = compare.ne(v8,v9)
  branch v10 b2(v6,v8) b3(v6,v8,v10)
block b2(v11:mutbuf,v13:u64)
  v19:u64 = call(v11) {"function":"qmodulet0_f2"}
  v20:u64 = const() {"value":0}
  v21:bool = compare.eq(v19,v20)
  jump b3(v11,v13,v21)
block b3(v15:mutbuf,v17:u64,v18:bool)
  branch v18 b4(v15,v17) b5(v15)
block b4(v22:mutbuf,v24:u64)
  v28:u64 = const() {"value":132186112}
  v29:u64 = const() {"value":1}
  v30:u64 = int.sub.wrap(v24,v29)
  v31:u64 = const() {"value":256}
  v32:u64 = int.mul.wrap(v30,v31)
  v33:u64 = int.add.wrap(v28,v32)
  v34:u64 = const() {"value":24}
  v35:u64 = int.add.wrap(v33,v34)
  v36:u64 = call(v22,v35) {"function":"qmodulef0_f20"}
  v37:u64 = const() {"value":0}
  v38:bool = compare.eq(v36,v37)
  branch v38 b6(v22,v24,v33) b7(v22,v24,v33,v36,v37)
block b5(v25:mutbuf)
  v347:u64 = call(v25) {"function":"qmodulet0_f2"}
  v348:u64 = const() {"value":0}
  v349:bool = compare.ne(v347,v348)
  branch v349 b36(v25) b37(v25)
block b6(v39:mutbuf,v41:u64,v42:u64)
  v51:u64 = call(v39,v42) {"function":"qmodulet0_f34"}
  jump b32(v39,v41,v51)
block b7(v45:mutbuf,v47:u64,v48:u64,v49:u64,v50:u64)
  v52:u64 = const() {"value":1}
  v53:bool = compare.eq(v49,v52)
  branch v53 b8(v45,v47,v48) b9(v45,v47,v48,v49,v50)
block b8(v54:mutbuf,v56:u64,v57:u64)
  v66:u64 = call(v54,v57) {"function":"qmodulet0_f35"}
  jump b32(v54,v56,v66)
block b9(v60:mutbuf,v62:u64,v63:u64,v64:u64,v65:u64)
  v67:u64 = const() {"value":2}
  v68:bool = compare.eq(v64,v67)
  branch v68 b10(v60,v62,v63) b11(v60,v62,v63,v64,v65)
block b10(v69:mutbuf,v71:u64,v72:u64)
  v81:u64 = call(v69,v72) {"function":"qmodulet0_f36"}
  jump b32(v69,v71,v81)
block b11(v75:mutbuf,v77:u64,v78:u64,v79:u64,v80:u64)
  v82:u64 = const() {"value":3}
  v83:bool = compare.eq(v79,v82)
  branch v83 b12(v75,v77,v78) b13(v75,v77,v78,v79,v80)
block b12(v84:mutbuf,v86:u64,v87:u64)
  v96:u64 = call(v84,v87) {"function":"qmodulet0_f37"}
  v97:u64 = const() {"value":1}
  jump b32(v84,v86,v97)
block b13(v90:mutbuf,v92:u64,v93:u64,v94:u64,v95:u64)
  v98:u64 = const() {"value":4}
  v99:bool = compare.eq(v94,v98)
  branch v99 b14(v90,v92,v93) b15(v90,v92,v93,v94,v95)
block b14(v100:mutbuf,v102:u64,v103:u64)
  v112:u64 = const() {"value":24}
  v113:u64 = int.add.wrap(v103,v112)
  v114:u64 = const() {"value":8}
  v115:u64 = call(v100,v113,v114) {"function":"qmodulef0_f21"}
  v116:u64 = const() {"value":56}
  v117:u64 = int.add.wrap(v103,v116)
  v118:u64 = call(v100,v117) {"function":"qmodulef0_f20"}
  v119:u64 = const() {"value":48}
  v120:u64 = int.add.wrap(v103,v119)
  v121:u64 = call(v100,v120) {"function":"qmodulef0_f20"}
  v122:u64 = call(v100,v121) {"function":"qmodulet0_f19"}
  v123:u64 = const() {"value":256}
  v124:u64 = int.add.wrap(v103,v123)
  v125:u64 = const() {"value":4096}
  v126:u64 = call(v100,v122,v125) {"function":"qmodulet0_f11"}
  v127:u64 = const() {"value":16}
  v128:u64 = int.add.wrap(v103,v127)
  v129:u64 = call(v100,v128) {"function":"qmodulef0_f20"}
  v130:u64 = const() {"value":1}
  v131:u64 = int.add.wrap(v129,v130)
  v132:u64 = call(v100,v124,v126,v118,v131) {"function":"qmodulet0_f32"}
  v133:u64 = const() {"value":2}
  jump b32(v100,v102,v133)
block b15(v106:mutbuf,v108:u64,v109:u64,v110:u64,v111:u64)
  v134:u64 = const() {"value":5}
  v135:bool = compare.eq(v110,v134)
  branch v135 b16(v106,v108,v109,v111) b17(v106,v108,v109,v110,v111)
block b16(v136:mutbuf,v138:u64,v139:u64,v141:u64)
  v148:u64 = const() {"value":100663296}
  v149:u64 = const() {"value":112}
  v150:u64 = int.add.wrap(v148,v149)
  v151:u64 = call(v136,v150) {"function":"qmodulef0_f20"}
  v152:u64 = call(v136,v139) {"function":"qmodulef0_f20"}
  v153:u64 = const() {"value":64}
  v154:u64 = call(v136,v152,v153) {"function":"qmodulet0_f11"}
  v155:u64 = call(v136,v151,v154) {"function":"qmodulet0_f41"}
  v156:u64 = call(v136,v150,v155) {"function":"qmodulef0_f21"}
  jump b32(v136,v138,v141)
block b17(v142:mutbuf,v144:u64,v145:u64,v146:u64,v147:u64)
  v157:u64 = const() {"value":6}
  v158:bool = compare.eq(v146,v157)
  branch v158 b18(v142,v144,v145) b19(v142,v144,v145,v146,v147)
block b18(v159:mutbuf,v161:u64,v162:u64)
  v171:u64 = const() {"value":40}
  v172:u64 = int.add.wrap(v162,v171)
  v173:u64 = call(v159,v172) {"function":"qmodulef0_f20"}
  v174:u64 = const() {"value":96}
  v175:u64 = int.add.wrap(v162,v174)
  v176:u64 = const() {"value":8}
  v177:u64 = int.mul.wrap(v173,v176)
  v178:u64 = int.add.wrap(v175,v177)
  v179:u64 = const() {"value":100663296}
  v180:u64 = const() {"value":112}
  v181:u64 = int.add.wrap(v179,v180)
  v182:u64 = call(v159,v181) {"function":"qmodulef0_f20"}
  v183:u64 = call(v159,v178,v182) {"function":"qmodulef0_f21"}
  v184:u64 = const() {"value":1}
  v185:u64 = int.add.wrap(v173,v184)
  v186:u64 = call(v159,v172,v185) {"function":"qmodulef0_f21"}
  v187:u64 = const() {"value":24}
  v188:u64 = int.add.wrap(v162,v187)
  v189:u64 = call(v159,v188,v184) {"function":"qmodulef0_f21"}
  jump b32(v159,v161,v184)
block b19(v165:mutbuf,v167:u64,v168:u64,v169:u64,v170:u64)
  v190:u64 = const() {"value":7}
  v191:bool = compare.eq(v169,v190)
  branch v191 b20(v165,v167,v168) b21(v165,v167,v168,v169,v170)
block b20(v192:mutbuf,v194:u64,v195:u64)
  v204:u64 = call(v192,v195) {"function":"qmodulet0_f38"}
  jump b32(v192,v194,v204)
block b21(v198:mutbuf,v200:u64,v201:u64,v202:u64,v203:u64)
  v205:u64 = const() {"value":8}
  v206:bool = compare.eq(v202,v205)
  branch v206 b22(v198,v200,v201) b23(v198,v200,v201,v203)
block b22(v207:mutbuf,v209:u64,v210:u64)
  v219:u64 = const() {"value":56}
  v220:u64 = int.add.wrap(v210,v219)
  v221:u64 = call(v207,v220) {"function":"qmodulef0_f20"}
  v222:u64 = call(v221) {"function":"qmodulec0_f17"}
  v223:u64 = const() {"value":100663296}
  v224:u64 = const() {"value":112}
  v225:u64 = int.add.wrap(v223,v224)
  v226:u64 = call(v207,v225) {"function":"qmodulef0_f20"}
  v227:u64 = const() {"value":37808}
  v228:u64 = int.add.wrap(v222,v227)
  v229:u64 = call(v207,v228,v226) {"function":"qmodulef0_f21"}
  v230:u64 = call(v207,v222,v226) {"function":"qmodulet0_f39"}
  v231:u64 = const() {"value":24}
  v232:u64 = int.add.wrap(v210,v231)
  v233:u64 = const() {"value":9}
  v234:u64 = call(v207,v232,v233) {"function":"qmodulef0_f21"}
  v235:u64 = const() {"value":48}
  v236:u64 = int.add.wrap(v210,v235)
  v237:u64 = call(v207,v236) {"function":"qmodulef0_f20"}
  v238:u64 = call(v207,v237) {"function":"qmodulet0_f19"}
  v239:u64 = const() {"value":256}
  v240:u64 = int.add.wrap(v210,v239)
  v241:u64 = const() {"value":8192}
  v242:u64 = call(v207,v238,v241) {"function":"qmodulet0_f11"}
  v243:u64 = const() {"value":16}
  v244:u64 = int.add.wrap(v210,v243)
  v245:u64 = call(v207,v244) {"function":"qmodulef0_f20"}
  v246:u64 = const() {"value":1}
  v247:u64 = int.add.wrap(v245,v246)
  v248:u64 = call(v207,v240,v242,v221,v247) {"function":"qmodulet0_f32"}
  v249:u64 = const() {"value":2}
  jump b32(v207,v209,v249)
block b23(v213:mutbuf,v215:u64,v216:u64,v218:u64)
  v250:u64 = const() {"value":56}
  v251:u64 = int.add.wrap(v216,v250)
  v252:u64 = call(v213,v251) {"function":"qmodulef0_f20"}
  v253:u64 = call(v252) {"function":"qmodulec0_f17"}
  v254:u64 = const() {"value":100663296}
  v255:u64 = const() {"value":112}
  v256:u64 = int.add.wrap(v254,v255)
  v257:u64 = call(v213,v256) {"function":"qmodulef0_f20"}
  v258:u64 = const() {"value":37816}
  v259:u64 = int.add.wrap(v253,v258)
  v260:u64 = call(v213,v259,v257) {"function":"qmodulef0_f21"}
  v261:u64 = call(v213,v253,v257) {"function":"qmodulet0_f39"}
  v262:u64 = call(v213,v252) {"function":"qmodulet0_f40"}
  jump b32(v213,v215,v218)
block b32(v314:mutbuf,v316:u64,v319:u64)
  v320:u64 = const() {"value":0}
  v321:bool = compare.eq(v319,v320)
  branch v321 b33(v314,v316) b34(v314,v316,v319)
block b33(v322:mutbuf,v324:u64)
  v334:u64 = const() {"value":1}
  v335:u64 = int.sub.wrap(v324,v334)
  jump b1(v322,v335)
block b34(v328:mutbuf,v330:u64,v333:u64)
  v336:u64 = const() {"value":2}
  v337:bool = compare.eq(v333,v336)
  v338:u64 = const() {"value":1}
  v339:u64 = int.add.wrap(v330,v338)
  v340:u64 = select(v337,v339,v330)
  jump b1(v328,v340)
block b36(v350:mutbuf)
  v356:u64 = const() {"value":0}
  ret(v356)
block b37(v353:mutbuf)
  v357:u64 = const() {"value":100663296}
  v358:u64 = const() {"value":112}
  v359:u64 = int.add.wrap(v357,v358)
  v360:u64 = call(v353,v359) {"function":"qmodulef0_f20"}
  ret(v360)
end
fn qmodulet0_f34(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"qmodulef0_f20"}
  v3:u64 = const() {"value":16}
  v4:u64 = int.add.wrap(v1,v3)
  v5:u64 = call(v0,v4) {"function":"qmodulef0_f20"}
  v6:u64 = const() {"value":32}
  v7:bool = compare.gt(v5,v6)
  branch v7 b1(v0) b2(v0,v1,v2)
block b1(v8:mutbuf)
  v14:u64 = const() {"value":26}
  v15:u64 = call(v8,v14) {"function":"qmodulet0_f3"}
  v16:u64 = const() {"value":0}
  ret(v16)
block b2(v11:mutbuf,v12:u64,v13:u64)
  v17:u64 = const() {"value":8}
  v18:u64 = int.add.wrap(v12,v17)
  v19:u64 = call(v11,v18) {"function":"qmodulef0_f20"}
  v20:u64 = const() {"value":18446744073709551615}
  v21:u64 = call(v11,v13) {"function":"qmodulet0_f5"}
  v22:u64 = const() {"value":4}
  v23:bool = compare.eq(v21,v22)
  branch v23 b3(v11,v12,v13,v19,v20) b10(v11,v12,v13,v19,v20)
block b3(v24:mutbuf,v25:u64,v26:u64,v27:u64,v28:u64)
  v34:u64 = call(v24,v27,v26) {"function":"qmodulet0_f31"}
  v35:u64 = const() {"value":0}
  v36:bool = compare.eq(v34,v35)
  branch v36 b5(v24,v25,v26,v27,v28) b7(v24,v25,v26,v27,v28,v34)
block b5(v37:mutbuf,v38:u64,v39:u64,v40:u64,v41:u64)
  v49:u64 = call(v37,v39) {"function":"qmodulet0_f76"}
  jump b7(v37,v38,v39,v40,v41,v49)
block b7(v50:mutbuf,v51:u64,v52:u64,v53:u64,v54:u64,v55:u64)
  v56:u64 = const() {"value":0}
  v57:bool = compare.ne(v55,v56)
  branch v57 b8(v50,v55) b10(v50,v51,v52,v53,v54)
block b8(v58:mutbuf,v63:u64)
  v70:u64 = const() {"value":100663296}
  v71:u64 = const() {"value":112}
  v72:u64 = int.add.wrap(v70,v71)
  v73:u64 = call(v58,v72,v63) {"function":"qmodulef0_f21"}
  v74:u64 = const() {"value":0}
  ret(v74)
block b10(v75:mutbuf,v76:u64,v77:u64,v78:u64,v79:u64)
  v80:u64 = const() {"value":0}
  v81:bool = compare.ne(v78,v80)
  branch v81 b11(v75,v76,v77,v78) b13(v75,v76,v77,v78,v79)
block b11(v82:mutbuf,v83:u64,v84:u64,v85:u64)
  v92:u64 = call(v85) {"function":"qmodulec0_f17"}
  v93:u64 = const() {"value":8}
  v94:u64 = int.add.wrap(v92,v93)
  v95:u64 = call(v82,v94) {"function":"qmodulef0_f20"}
  v96:u64 = call(v82,v95) {"function":"qmodulet0_f19"}
  v97:u64 = const() {"value":512}
  v98:u64 = call(v82,v96,v97) {"function":"qmodulet0_f11"}
  jump b13(v82,v83,v84,v85,v98)
block b13(v99:mutbuf,v100:u64,v101:u64,v102:u64,v103:u64)
  v104:u64 = call(v99,v101,v103) {"function":"qmodulet0_f28"}
  v105:u64 = call(v99) {"function":"qmodulet0_f2"}
  v106:u64 = const() {"value":0}
  v107:bool = compare.ne(v105,v106)
  branch v107 b14(v99) b15(v99,v100,v101,v102)
block b14(v108:mutbuf)
  v118:u64 = const() {"value":0}
  ret(v118)
block b15(v113:mutbuf,v114:u64,v115:u64,v116:u64)
  v119:u64 = const() {"value":262144}
  v120:u64 = call(v113,v115,v119) {"function":"qmodulet0_f11"}
  v121:u64 = const() {"value":18446744073709551615}
  v122:bool = compare.ne(v120,v121)
  branch v122 b16(v113,v114,v115,v116) b17(v113,v114,v115)
block b16(v123:mutbuf,v124:u64,v125:u64,v126:u64)
  v133:u64 = const() {"value":24}
  v134:u64 = int.add.wrap(v124,v133)
  v135:u64 = const() {"value":5}
  v136:u64 = call(v123,v134,v135) {"function":"qmodulef0_f21"}
  v137:u64 = const() {"value":256}
  v138:u64 = int.add.wrap(v124,v137)
  v139:u64 = const() {"value":262144}
  v140:u64 = call(v123,v125,v139) {"function":"qmodulet0_f11"}
  v141:u64 = const() {"value":16}
  v142:u64 = int.add.wrap(v124,v141)
  v143:u64 = call(v123,v142) {"function":"qmodulef0_f20"}
  v144:u64 = const() {"value":1}
  v145:u64 = int.add.wrap(v143,v144)
  v146:u64 = call(v123,v138,v140,v126,v145) {"function":"qmodulet0_f32"}
  v147:u64 = const() {"value":2}
  ret(v147)
block b17(v128:mutbuf,v129:u64,v130:u64)
  v148:u64 = const() {"value":18446744073709551615}
  v149:u64 = call(v128,v130) {"function":"qmodulet0_f5"}
  v150:u64 = const() {"value":4}
  v151:bool = compare.ne(v149,v150)
  branch v151 b18(v128,v129,v130) b20(v128,v129,v130,v148)
block b18(v152:mutbuf,v153:u64,v154:u64)
  v166:u64 = const() {"value":256}
  v167:u64 = call(v152,v154,v166) {"function":"qmodulet0_f11"}
  v168:u64 = const() {"value":131072}
  v169:u64 = call(v152,v154,v168) {"function":"qmodulet0_f11"}
  jump b20(v152,v153,v167,v169)
block b20(v170:mutbuf,v171:u64,v175:u64,v176:u64)
  v177:u64 = const() {"value":48}
  v178:u64 = int.add.wrap(v171,v177)
  v179:u64 = call(v170,v175) {"function":"qmodulet0_f18"}
  v180:u64 = call(v170,v178,v179) {"function":"qmodulef0_f21"}
  v181:u64 = const() {"value":32}
  v182:u64 = int.add.wrap(v171,v181)
  v183:u64 = call(v170,v176) {"function":"qmodulet0_f8"}
  v184:u64 = call(v170,v182,v183) {"function":"qmodulef0_f21"}
  v185:u64 = const() {"value":40}
  v186:u64 = int.add.wrap(v171,v185)
  v187:u64 = const() {"value":0}
  v188:u64 = call(v170,v186,v187) {"function":"qmodulef0_f21"}
  v189:u64 = const() {"value":24}
  v190:u64 = int.add.wrap(v171,v189)
  v191:u64 = const() {"value":1}
  v192:u64 = call(v170,v190,v191) {"function":"qmodulef0_f21"}
  ret(v191)
end
fn qmodulet0_f35(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":32}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = call(v0,v3) {"function":"qmodulef0_f20"}
  v5:u64 = const() {"value":18446744073709551615}
  v6:bool = compare.ne(v4,v5)
  branch v6 b1(v0,v1,v4) b2(v0,v1)
block b1(v7:mutbuf,v8:u64,v9:u64)
  v13:u64 = const() {"value":32}
  v14:u64 = int.add.wrap(v8,v13)
  v15:u64 = call(v7,v9) {"function":"qmodulet0_f9"}
  v16:u64 = call(v7,v14,v15) {"function":"qmodulef0_f21"}
  v17:u64 = const() {"value":24}
  v18:u64 = int.add.wrap(v8,v17)
  v19:u64 = const() {"value":6}
  v20:u64 = call(v7,v18,v19) {"function":"qmodulef0_f21"}
  v21:u64 = const() {"value":256}
  v22:u64 = int.add.wrap(v8,v21)
  v23:u64 = const() {"value":8}
  v24:u64 = int.add.wrap(v8,v23)
  v25:u64 = call(v7,v24) {"function":"qmodulef0_f20"}
  v26:u64 = const() {"value":16}
  v27:u64 = int.add.wrap(v8,v26)
  v28:u64 = call(v7,v27) {"function":"qmodulef0_f20"}
  v29:u64 = const() {"value":1}
  v30:u64 = int.add.wrap(v28,v29)
  v31:u64 = call(v7,v22,v9,v25,v30) {"function":"qmodulet0_f32"}
  v32:u64 = const() {"value":2}
  ret(v32)
block b2(v10:mutbuf,v11:u64)
  v33:u64 = const() {"value":17}
  jump b3(v10,v11,v33)
block b3(v34:mutbuf,v35:u64,v37:u64)
  v38:u64 = const() {"value":100663296}
  v39:u64 = const() {"value":16}
  v40:u64 = int.add.wrap(v38,v39)
  v41:u64 = call(v34,v40) {"function":"qmodulef0_f20"}
  v42:bool = compare.le(v37,v41)
  branch v42 b4(v34,v35,v37) b5(v34,v35)
block b4(v43:mutbuf,v44:u64,v46:u64)
  v51:u64 = call(v46) {"function":"qmodulec0_f17"}
  v52:u64 = call(v43,v51) {"function":"qmodulef0_f20"}
  v53:u64 = const() {"value":4}
  v54:bool = compare.ne(v52,v53)
  branch v54 b6(v43,v44,v46,v51) b7(v43,v44,v46,v51,v54)
block b5(v47:mutbuf,v48:u64)
  v201:u64 = const() {"value":100663296}
  v202:u64 = const() {"value":16}
  v203:u64 = int.add.wrap(v201,v202)
  v204:u64 = call(v47,v203) {"function":"qmodulef0_f20"}
  v205:u64 = const() {"value":144}
  v206:bool = compare.ge(v204,v205)
  branch v206 b21(v47) b22(v47,v48)
block b6(v55:mutbuf,v56:u64,v58:u64,v59:u64)
  v67:u64 = const() {"value":8}
  v68:u64 = int.add.wrap(v59,v67)
  v69:u64 = call(v55,v68) {"function":"qmodulef0_f20"}
  v70:u64 = const() {"value":48}
  v71:u64 = int.add.wrap(v56,v70)
  v72:u64 = call(v55,v71) {"function":"qmodulef0_f20"}
  v73:bool = compare.eq(v69,v72)
  jump b7(v55,v56,v58,v59,v73)
block b7(v61:mutbuf,v62:u64,v64:u64,v65:u64,v66:bool)
  branch v66 b8(v61,v62,v64,v65) b9(v61,v62,v64,v65,v66)
block b8(v74:mutbuf,v75:u64,v77:u64,v78:u64)
  v86:u64 = const() {"value":16}
  v87:u64 = int.add.wrap(v78,v86)
  v88:u64 = call(v74,v87) {"function":"qmodulef0_f20"}
  v89:u64 = const() {"value":40}
  v90:u64 = int.add.wrap(v75,v89)
  v91:u64 = call(v74,v90) {"function":"qmodulef0_f20"}
  v92:bool = compare.eq(v88,v91)
  jump b9(v74,v75,v77,v78,v92)
block b9(v80:mutbuf,v81:u64,v83:u64,v84:u64,v85:bool)
  branch v85 b10(v80,v81,v83,v84) b20(v80,v81,v83)
block b10(v93:mutbuf,v94:u64,v96:u64,v97:u64)
  v103:u64 = const() {"value":0}
  v104:u64 = const() {"value":1}
  jump b12(v93,v94,v96,v97,v103,v104)
block b12(v105:mutbuf,v106:u64,v108:u64,v109:u64,v110:u64,v111:u64)
  v112:u64 = const() {"value":40}
  v113:u64 = int.add.wrap(v106,v112)
  v114:u64 = call(v105,v113) {"function":"qmodulef0_f20"}
  v115:bool = compare.lt(v110,v114)
  branch v115 b13(v105,v106,v108,v109,v110,v111) b14(v105,v106,v108,v109,v111)
block b13(v116:mutbuf,v117:u64,v119:u64,v120:u64,v121:u64,v122:u64)
  v130:u64 = const() {"value":24}
  v131:u64 = int.add.wrap(v120,v130)
  v132:u64 = const() {"value":8}
  v133:u64 = int.mul.wrap(v121,v132)
  v134:u64 = int.add.wrap(v131,v133)
  v135:u64 = call(v116,v134) {"function":"qmodulef0_f20"}
  v136:u64 = const() {"value":96}
  v137:u64 = int.add.wrap(v117,v136)
  v138:u64 = int.add.wrap(v137,v133)
  v139:u64 = call(v116,v138) {"function":"qmodulef0_f20"}
  v140:bool = compare.ne(v135,v139)
  v141:u64 = const() {"value":0}
  v142:u64 = select(v140,v141,v122)
  v143:u64 = const() {"value":1}
  v144:u64 = int.add.wrap(v121,v143)
  jump b12(v116,v117,v119,v120,v144,v142)
block b14(v123:mutbuf,v124:u64,v126:u64,v127:u64,v129:u64)
  v145:u64 = const() {"value":1}
  v146:bool = compare.eq(v129,v145)
  branch v146 b15(v123,v126,v127) b20(v123,v124,v126)
block b15(v147:mutbuf,v150:u64,v151:u64)
  v161:u64 = const() {"value":37872}
  v162:u64 = int.add.wrap(v151,v161)
  v163:u64 = call(v147,v162) {"function":"qmodulef0_f20"}
  v164:u64 = const() {"value":0}
  v165:bool = compare.eq(v163,v164)
  branch v165 b17(v147) b18(v147,v150)
block b17(v166:mutbuf)
  v180:u64 = const() {"value":29}
  v181:u64 = call(v166,v180) {"function":"qmodulet0_f3"}
  jump b19(v166)
block b18(v173:mutbuf,v176:u64)
  v182:u64 = const() {"value":100663296}
  v183:u64 = const() {"value":112}
  v184:u64 = int.add.wrap(v182,v183)
  v185:u64 = call(v173,v184,v176) {"function":"qmodulef0_f21"}
  jump b19(v173)
block b19(v186:mutbuf)
  v193:u64 = const() {"value":0}
  ret(v193)
block b20(v194:mutbuf,v195:u64,v197:u64)
  v199:u64 = const() {"value":1}
  v200:u64 = int.add.wrap(v197,v199)
  jump b3(v194,v195,v200)
block b21(v207:mutbuf)
  v215:u64 = const() {"value":30}
  v216:u64 = call(v207,v215) {"function":"qmodulet0_f3"}
  v217:u64 = const() {"value":0}
  ret(v217)
block b22(v211:mutbuf,v212:u64)
  v218:u64 = const() {"value":100663296}
  v219:u64 = const() {"value":16}
  v220:u64 = int.add.wrap(v218,v219)
  v221:u64 = call(v211,v220) {"function":"qmodulef0_f20"}
  v222:u64 = const() {"value":1}
  v223:u64 = int.add.wrap(v221,v222)
  v224:u64 = call(v211,v220,v223) {"function":"qmodulef0_f21"}
  v225:u64 = const() {"value":56}
  v226:u64 = int.add.wrap(v212,v225)
  v227:u64 = call(v211,v226,v223) {"function":"qmodulef0_f21"}
  v228:u64 = call(v223) {"function":"qmodulec0_f17"}
  v229:u64 = const() {"value":48}
  v230:u64 = int.add.wrap(v212,v229)
  v231:u64 = call(v211,v230) {"function":"qmodulef0_f20"}
  v232:u64 = const() {"value":100667392}
  v233:u64 = int.sub.wrap(v231,v222)
  v234:u64 = const() {"value":24}
  v235:u64 = int.mul.wrap(v233,v234)
  v236:u64 = int.add.wrap(v232,v235)
  v237:u64 = int.add.wrap(v236,v219)
  v238:u64 = call(v211,v237) {"function":"qmodulef0_f20"}
  v239:u64 = call(v211,v228,v238) {"function":"qmodulef0_f21"}
  v240:u64 = const() {"value":8}
  v241:u64 = int.add.wrap(v228,v240)
  v242:u64 = call(v211,v241,v231) {"function":"qmodulef0_f21"}
  v243:u64 = int.add.wrap(v228,v219)
  v244:u64 = const() {"value":40}
  v245:u64 = int.add.wrap(v212,v244)
  v246:u64 = call(v211,v245) {"function":"qmodulef0_f20"}
  v247:u64 = call(v211,v243,v246) {"function":"qmodulef0_f21"}
  v248:u64 = const() {"value":0}
  jump b23(v211,v212,v228,v231,v238,v248)
block b23(v249:mutbuf,v250:u64,v253:u64,v254:u64,v255:u64,v256:u64)
  v257:u64 = const() {"value":40}
  v258:u64 = int.add.wrap(v250,v257)
  v259:u64 = call(v249,v258) {"function":"qmodulef0_f20"}
  v260:bool = compare.lt(v256,v259)
  branch v260 b24(v249,v250,v253,v254,v255,v256) b25(v249,v250,v253,v254,v255)
block b24(v261:mutbuf,v262:u64,v265:u64,v266:u64,v267:u64,v268:u64)
  v277:u64 = const() {"value":24}
  v278:u64 = int.add.wrap(v265,v277)
  v279:u64 = const() {"value":8}
  v280:u64 = int.mul.wrap(v268,v279)
  v281:u64 = int.add.wrap(v278,v280)
  v282:u64 = const() {"value":96}
  v283:u64 = int.add.wrap(v262,v282)
  v284:u64 = int.add.wrap(v283,v280)
  v285:u64 = call(v261,v284) {"function":"qmodulef0_f20"}
  v286:u64 = call(v261,v281,v285) {"function":"qmodulef0_f21"}
  v287:u64 = const() {"value":1}
  v288:u64 = int.add.wrap(v268,v287)
  jump b23(v261,v262,v265,v266,v267,v288)
block b25(v269:mutbuf,v270:u64,v273:u64,v274:u64,v275:u64)
  v289:u64 = call(v269,v274) {"function":"qmodulet0_f19"}
  v290:u64 = const() {"value":1}
  v291:bool = compare.eq(v275,v290)
  branch v291 b26(v269,v270,v289) b27(v269,v270,v289,v273,v275)
block b26(v292:mutbuf,v293:u64,v294:u64)
  v308:u64 = const() {"value":64}
  v309:u64 = int.add.wrap(v293,v308)
  v310:u64 = const() {"value":1024}
  v311:u64 = call(v292,v294,v310) {"function":"qmodulet0_f11"}
  v312:u64 = call(v292,v311) {"function":"qmodulet0_f8"}
  v313:u64 = call(v292,v309,v312) {"function":"qmodulef0_f21"}
  v314:u64 = const() {"value":24}
  v315:u64 = int.add.wrap(v293,v314)
  v316:u64 = const() {"value":2}
  v317:u64 = call(v292,v315,v316) {"function":"qmodulef0_f21"}
  jump b31(v292)
block b27(v300:mutbuf,v301:u64,v302:u64,v304:u64,v306:u64)
  v318:u64 = const() {"value":2}
  v319:bool = compare.eq(v306,v318)
  branch v319 b28(v300,v301,v302,v304) b29(v300,v301,v302,v304)
block b28(v320:mutbuf,v321:u64,v322:u64,v324:u64)
  v336:u64 = const() {"value":152}
  v337:u64 = int.add.wrap(v324,v336)
  v338:u64 = const() {"value":1}
  v339:u64 = call(v320,v337,v338) {"function":"qmodulef0_f21"}
  v340:u64 = const() {"value":160}
  v341:u64 = int.add.wrap(v324,v340)
  v342:u64 = const() {"value":9}
  v343:u64 = call(v320,v341,v342) {"function":"qmodulef0_f21"}
  v344:u64 = const() {"value":72}
  v345:u64 = int.add.wrap(v321,v344)
  v346:u64 = const() {"value":2048}
  v347:u64 = call(v320,v322,v346) {"function":"qmodulet0_f11"}
  v348:u64 = call(v320,v347) {"function":"qmodulet0_f8"}
  v349:u64 = call(v320,v345,v348) {"function":"qmodulef0_f21"}
  v350:u64 = const() {"value":24}
  v351:u64 = int.add.wrap(v321,v350)
  v352:u64 = const() {"value":7}
  v353:u64 = call(v320,v351,v352) {"function":"qmodulef0_f21"}
  jump b31(v320)
block b29(v328:mutbuf,v329:u64,v330:u64,v332:u64)
  v354:u64 = const() {"value":152}
  v355:u64 = int.add.wrap(v332,v354)
  v356:u64 = const() {"value":2}
  v357:u64 = call(v328,v355,v356) {"function":"qmodulef0_f21"}
  v358:u64 = const() {"value":160}
  v359:u64 = int.add.wrap(v332,v358)
  v360:u64 = const() {"value":7}
  v361:u64 = call(v328,v359,v360) {"function":"qmodulef0_f21"}
  v362:u64 = const() {"value":168}
  v363:u64 = int.add.wrap(v332,v362)
  v364:u64 = const() {"value":13}
  v365:u64 = call(v328,v363,v364) {"function":"qmodulef0_f21"}
  v366:u64 = const() {"value":37824}
  v367:u64 = int.add.wrap(v332,v366)
  v368:u64 = const() {"value":16384}
  v369:u64 = call(v328,v330,v368) {"function":"qmodulet0_f11"}
  v370:u64 = call(v328,v367,v369) {"function":"qmodulef0_f21"}
  v371:u64 = const() {"value":37832}
  v372:u64 = int.add.wrap(v332,v371)
  v373:u64 = const() {"value":32768}
  v374:u64 = call(v328,v330,v373) {"function":"qmodulet0_f11"}
  v375:u64 = call(v328,v372,v374) {"function":"qmodulef0_f21"}
  v376:u64 = const() {"value":37840}
  v377:u64 = int.add.wrap(v332,v376)
  v378:u64 = const() {"value":1}
  v379:u64 = call(v328,v377,v378) {"function":"qmodulef0_f21"}
  v380:u64 = const() {"value":37856}
  v381:u64 = int.add.wrap(v332,v380)
  v382:u64 = call(v328,v381,v378) {"function":"qmodulef0_f21"}
  v383:u64 = const() {"value":24}
  v384:u64 = int.add.wrap(v329,v383)
  v385:u64 = const() {"value":4}
  v386:u64 = call(v328,v384,v385) {"function":"qmodulef0_f21"}
  jump b31(v328)
block b31(v395:mutbuf)
  v403:u64 = const() {"value":1}
  ret(v403)
end
fn qmodulet0_f36(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":56}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = call(v0,v3) {"function":"qmodulef0_f20"}
  v5:u64 = call(v4) {"function":"qmodulec0_f17"}
  v6:u64 = const() {"value":64}
  v7:u64 = int.add.wrap(v1,v6)
  v8:u64 = call(v0,v7) {"function":"qmodulef0_f20"}
  v9:u64 = const() {"value":18446744073709551615}
  v10:bool = compare.eq(v8,v9)
  branch v10 b1(v0,v1,v4,v5) b2(v0,v1,v4,v8)
block b1(v11:mutbuf,v12:u64,v13:u64,v14:u64)
  v21:u64 = call(v11,v14) {"function":"qmodulef0_f20"}
  v22:u64 = const() {"value":2}
  v23:bool = compare.eq(v21,v22)
  branch v23 b3(v11,v12,v14) b4(v11,v13)
block b2(v16:mutbuf,v17:u64,v18:u64,v20:u64)
  v59:u64 = const() {"value":24}
  v60:u64 = int.add.wrap(v17,v59)
  v61:u64 = const() {"value":3}
  v62:u64 = call(v16,v60,v61) {"function":"qmodulef0_f21"}
  v63:u64 = const() {"value":256}
  v64:u64 = int.add.wrap(v17,v63)
  v65:u64 = const() {"value":65536}
  v66:u64 = call(v16,v20,v65) {"function":"qmodulet0_f11"}
  v67:u64 = const() {"value":16}
  v68:u64 = int.add.wrap(v17,v67)
  v69:u64 = call(v16,v68) {"function":"qmodulef0_f20"}
  v70:u64 = const() {"value":1}
  v71:u64 = int.add.wrap(v69,v70)
  v72:u64 = call(v16,v64,v66,v18,v71) {"function":"qmodulet0_f32"}
  v73:u64 = const() {"value":2}
  ret(v73)
block b3(v24:mutbuf,v25:u64,v27:u64)
  v34:u64 = const() {"value":37040}
  v35:u64 = int.add.wrap(v27,v34)
  v36:u64 = const() {"value":37032}
  v37:u64 = int.add.wrap(v27,v36)
  v38:u64 = call(v24,v37) {"function":"qmodulef0_f20"}
  v39:u64 = const() {"value":1}
  v40:u64 = int.sub.wrap(v38,v39)
  v41:u64 = const() {"value":24}
  v42:u64 = int.mul.wrap(v40,v41)
  v43:u64 = int.add.wrap(v35,v42)
  v44:u64 = const() {"value":16}
  v45:u64 = int.add.wrap(v43,v44)
  v46:u64 = const() {"value":4256}
  v47:u64 = int.add.wrap(v27,v46)
  v48:u64 = call(v24,v47) {"function":"qmodulef0_f20"}
  v49:u64 = const() {"value":8}
  v50:u64 = int.add.wrap(v43,v49)
  v51:u64 = call(v24,v50) {"function":"qmodulef0_f20"}
  v52:u64 = int.sub.wrap(v48,v51)
  v53:u64 = call(v24,v45,v52) {"function":"qmodulef0_f21"}
  v54:u64 = int.add.wrap(v25,v41)
  v55:u64 = const() {"value":7}
  v56:u64 = call(v24,v54,v55) {"function":"qmodulef0_f21"}
  ret(v39)
block b4(v29:mutbuf,v31:u64)
  v57:u64 = call(v29,v31) {"function":"qmodulet0_f40"}
  v58:u64 = const() {"value":0}
  ret(v58)
end
fn qmodulet0_f37(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":64}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = call(v0,v3) {"function":"qmodulef0_f20"}
  v5:u64 = const() {"value":56}
  v6:u64 = int.add.wrap(v1,v5)
  v7:u64 = call(v0,v6) {"function":"qmodulef0_f20"}
  v8:u64 = call(v7) {"function":"qmodulec0_f17"}
  v9:u64 = const() {"value":4256}
  v10:u64 = int.add.wrap(v8,v9)
  v11:u64 = call(v0,v10) {"function":"qmodulef0_f20"}
  v12:u64 = const() {"value":4264}
  v13:u64 = int.add.wrap(v8,v12)
  v14:u64 = const() {"value":16}
  v15:u64 = int.mul.wrap(v11,v14)
  v16:u64 = int.add.wrap(v13,v15)
  v17:u64 = const() {"value":256}
  v18:u64 = call(v0,v4,v17) {"function":"qmodulet0_f11"}
  v19:u64 = call(v0,v16,v18) {"function":"qmodulef0_f21"}
  v20:u64 = const() {"value":4272}
  v21:u64 = int.add.wrap(v8,v20)
  v22:u64 = int.add.wrap(v21,v15)
  v23:u64 = const() {"value":100663296}
  v24:u64 = const() {"value":112}
  v25:u64 = int.add.wrap(v23,v24)
  v26:u64 = call(v0,v25) {"function":"qmodulef0_f20"}
  v27:u64 = call(v0,v22,v26) {"function":"qmodulef0_f21"}
  v28:u64 = const() {"value":1}
  v29:u64 = int.add.wrap(v11,v28)
  v30:u64 = call(v0,v10,v29) {"function":"qmodulef0_f21"}
  v31:u64 = call(v0,v25) {"function":"qmodulef0_f20"}
  v32:u64 = call(v0,v8,v31) {"function":"qmodulet0_f39"}
  v33:u64 = call(v0,v4) {"function":"qmodulet0_f9"}
  v34:u64 = call(v0,v3,v33) {"function":"qmodulef0_f21"}
  v35:u64 = const() {"value":24}
  v36:u64 = int.add.wrap(v1,v35)
  v37:u64 = const() {"value":2}
  v38:u64 = call(v0,v36,v37) {"function":"qmodulef0_f21"}
  v39:u64 = const() {"value":0}
  ret(v39)
end
fn qmodulet0_f38(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":72}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = call(v0,v3) {"function":"qmodulef0_f20"}
  v5:u64 = const() {"value":56}
  v6:u64 = int.add.wrap(v1,v5)
  v7:u64 = call(v0,v6) {"function":"qmodulef0_f20"}
  v8:u64 = call(v7) {"function":"qmodulec0_f17"}
  v9:u64 = const() {"value":18446744073709551615}
  v10:bool = compare.eq(v4,v9)
  branch v10 b1(v0,v1) b2(v0,v1,v4,v8)
block b1(v11:mutbuf,v12:u64)
  v19:u64 = const() {"value":56}
  v20:u64 = int.add.wrap(v12,v19)
  v21:u64 = call(v11,v20) {"function":"qmodulef0_f20"}
  v22:u64 = call(v11,v21) {"function":"qmodulet0_f40"}
  v23:u64 = const() {"value":0}
  ret(v23)
block b2(v15:mutbuf,v16:u64,v17:u64,v18:u64)
  v24:u64 = const() {"value":37032}
  v25:u64 = int.add.wrap(v18,v24)
  v26:u64 = call(v15,v25) {"function":"qmodulef0_f20"}
  v27:u64 = const() {"value":37040}
  v28:u64 = int.add.wrap(v18,v27)
  v29:u64 = const() {"value":24}
  v30:u64 = int.mul.wrap(v26,v29)
  v31:u64 = int.add.wrap(v28,v30)
  v32:u64 = const() {"value":256}
  v33:u64 = call(v15,v17,v32) {"function":"qmodulet0_f11"}
  v34:u64 = call(v15,v31,v33) {"function":"qmodulef0_f21"}
  v35:u64 = const() {"value":8}
  v36:u64 = int.add.wrap(v31,v35)
  v37:u64 = const() {"value":4256}
  v38:u64 = int.add.wrap(v18,v37)
  v39:u64 = call(v15,v38) {"function":"qmodulef0_f20"}
  v40:u64 = call(v15,v36,v39) {"function":"qmodulef0_f21"}
  v41:u64 = const() {"value":1}
  v42:u64 = int.add.wrap(v26,v41)
  v43:u64 = call(v15,v25,v42) {"function":"qmodulef0_f21"}
  v44:u64 = const() {"value":72}
  v45:u64 = int.add.wrap(v16,v44)
  v46:u64 = call(v15,v17) {"function":"qmodulet0_f9"}
  v47:u64 = call(v15,v45,v46) {"function":"qmodulef0_f21"}
  v48:u64 = const() {"value":64}
  v49:u64 = int.add.wrap(v16,v48)
  v50:u64 = const() {"value":1024}
  v51:u64 = call(v15,v17,v50) {"function":"qmodulet0_f11"}
  v52:u64 = call(v15,v51) {"function":"qmodulet0_f8"}
  v53:u64 = call(v15,v49,v52) {"function":"qmodulef0_f21"}
  v54:u64 = int.add.wrap(v16,v29)
  v55:u64 = const() {"value":2}
  v56:u64 = call(v15,v54,v55) {"function":"qmodulef0_f21"}
  ret(v41)
end
fn qmodulet0_f39(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v2) {"function":"qmodulec0_f17"}
  v4:u64 = const() {"value":152}
  v5:u64 = int.add.wrap(v1,v4)
  v6:u64 = call(v0,v5) {"function":"qmodulef0_f20"}
  v7:u64 = const() {"value":0}
  jump b1(v0,v1,v3,v6,v7)
block b1(v8:mutbuf,v9:u64,v11:u64,v12:u64,v13:u64)
  v14:u64 = const() {"value":152}
  v15:u64 = int.add.wrap(v11,v14)
  v16:u64 = call(v8,v15) {"function":"qmodulef0_f20"}
  v17:bool = compare.lt(v13,v16)
  branch v17 b2(v8,v9,v11,v12,v13) b3(v8,v9,v11,v12,v13)
block b2(v18:mutbuf,v19:u64,v21:u64,v22:u64,v23:u64)
  v30:u64 = int.add.wrap(v22,v23)
  v31:u64 = const() {"value":512}
  v32:bool = compare.lt(v30,v31)
  branch v32 b4(v18,v19,v21,v22,v23) b6(v18,v19,v21,v22,v23)
block b3(v24:mutbuf,v25:u64,v27:u64,v28:u64,v29:u64)
  v64:u64 = const() {"value":152}
  v65:u64 = int.add.wrap(v25,v64)
  v66:u64 = int.add.wrap(v28,v29)
  v67:u64 = call(v24,v65,v66) {"function":"qmodulef0_f21"}
  v68:u64 = const() {"value":37840}
  v69:u64 = int.add.wrap(v25,v68)
  v70:u64 = call(v24,v69) {"function":"qmodulef0_f20"}
  v71:u64 = int.add.wrap(v27,v68)
  v72:u64 = call(v24,v71) {"function":"qmodulef0_f20"}
  v73:u64 = bit.or(v70,v72)
  v74:u64 = call(v24,v69,v73) {"function":"qmodulef0_f21"}
  v75:u64 = const() {"value":37848}
  v76:u64 = int.add.wrap(v25,v75)
  v77:u64 = call(v24,v76) {"function":"qmodulef0_f20"}
  v78:u64 = int.add.wrap(v27,v75)
  v79:u64 = call(v24,v78) {"function":"qmodulef0_f20"}
  v80:u64 = bit.or(v77,v79)
  v81:u64 = call(v24,v76,v80) {"function":"qmodulef0_f21"}
  v82:u64 = const() {"value":37856}
  v83:u64 = int.add.wrap(v25,v82)
  v84:u64 = call(v24,v83) {"function":"qmodulef0_f20"}
  v85:u64 = int.add.wrap(v27,v82)
  v86:u64 = call(v24,v85) {"function":"qmodulef0_f20"}
  v87:u64 = bit.or(v84,v86)
  v88:u64 = call(v24,v83,v87) {"function":"qmodulef0_f21"}
  v89:u64 = const() {"value":0}
  ret(v89)
block b4(v33:mutbuf,v34:u64,v36:u64,v37:u64,v38:u64)
  v45:u64 = const() {"value":160}
  v46:u64 = int.add.wrap(v34,v45)
  v47:u64 = int.add.wrap(v37,v38)
  v48:u64 = const() {"value":8}
  v49:u64 = int.mul.wrap(v47,v48)
  v50:u64 = int.add.wrap(v46,v49)
  v51:u64 = int.add.wrap(v36,v45)
  v52:u64 = int.mul.wrap(v38,v48)
  v53:u64 = int.add.wrap(v51,v52)
  v54:u64 = call(v33,v53) {"function":"qmodulef0_f20"}
  v55:u64 = call(v33,v50,v54) {"function":"qmodulef0_f21"}
  jump b6(v33,v34,v36,v37,v38)
block b6(v56:mutbuf,v57:u64,v59:u64,v60:u64,v61:u64)
  v62:u64 = const() {"value":1}
  v63:u64 = int.add.wrap(v61,v62)
  jump b1(v56,v57,v59,v60,v63)
end
fn qmodulet0_f40(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v1) {"function":"qmodulec0_f17"}
  v3:u64 = call(v0,v2) {"function":"qmodulef0_f20"}
  v4:u64 = const() {"value":2}
  v5:bool = compare.eq(v3,v4)
  branch v5 b1(v0,v1,v2) b2(v0,v1,v2,v5)
block b1(v6:mutbuf,v7:u64,v8:u64)
  v14:u64 = const() {"value":37848}
  v15:u64 = int.add.wrap(v8,v14)
  v16:u64 = call(v6,v15) {"function":"qmodulef0_f20"}
  v17:u64 = const() {"value":1}
  v18:bool = compare.eq(v16,v17)
  jump b2(v6,v7,v8,v18)
block b2(v10:mutbuf,v11:u64,v12:u64,v13:bool)
  branch v13 b3(v10) b4(v10,v11,v12)
block b3(v19:mutbuf)
  v25:u64 = const() {"value":31}
  v26:u64 = call(v19,v25) {"function":"qmodulet0_f3"}
  ret(v26)
block b4(v22:mutbuf,v23:u64,v24:u64)
  v27:u64 = call(v22,v24) {"function":"qmodulef0_f20"}
  v28:u64 = const() {"value":3}
  v29:bool = compare.eq(v27,v28)
  branch v29 b5(v22,v23,v24) b6(v22,v23,v24,v29)
block b5(v30:mutbuf,v31:u64,v32:u64)
  v38:u64 = const() {"value":37848}
  v39:u64 = int.add.wrap(v32,v38)
  v40:u64 = call(v30,v39) {"function":"qmodulef0_f20"}
  v41:u64 = const() {"value":1}
  v42:bool = compare.eq(v40,v41)
  jump b6(v30,v31,v32,v42)
block b6(v34:mutbuf,v35:u64,v36:u64,v37:bool)
  branch v37 b7(v34) b8(v34,v35,v36)
block b7(v43:mutbuf)
  v49:u64 = const() {"value":32}
  v50:u64 = call(v43,v49) {"function":"qmodulet0_f3"}
  ret(v50)
block b8(v46:mutbuf,v47:u64,v48:u64)
  v51:u64 = const() {"value":152}
  v52:u64 = int.add.wrap(v48,v51)
  v53:u64 = call(v46,v52) {"function":"qmodulef0_f20"}
  v54:u64 = const() {"value":512}
  v55:bool = compare.gt(v53,v54)
  branch v55 b9(v46) b10(v46,v47,v48)
block b9(v56:mutbuf)
  v62:u64 = const() {"value":33}
  v63:u64 = call(v56,v62) {"function":"qmodulet0_f3"}
  ret(v63)
block b10(v59:mutbuf,v60:u64,v61:u64)
  v64:u64 = const() {"value":37872}
  v65:u64 = int.add.wrap(v61,v64)
  v66:u64 = const() {"value":1}
  v67:u64 = call(v59,v65,v66) {"function":"qmodulef0_f21"}
  v68:u64 = const() {"value":100663296}
  v69:u64 = const() {"value":24}
  v70:u64 = int.add.wrap(v68,v69)
  v71:u64 = call(v59,v70) {"function":"qmodulef0_f20"}
  v72:u64 = int.add.wrap(v71,v66)
  v73:u64 = call(v59,v70,v72) {"function":"qmodulef0_f21"}
  v74:u64 = const() {"value":112}
  v75:u64 = int.add.wrap(v68,v74)
  v76:u64 = call(v59,v75,v60) {"function":"qmodulef0_f21"}
  v77:u64 = const() {"value":0}
  ret(v77)
end
fn qmodulet0_f41(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v1) {"function":"qmodulec0_f17"}
  v4:u64 = const() {"value":100663296}
  v5:u64 = const() {"value":64}
  v6:u64 = int.add.wrap(v4,v5)
  v7:u64 = call(v0,v6) {"function":"qmodulef0_f20"}
  v8:u64 = const() {"value":0}
  v9:bool = compare.eq(v7,v8)
  branch v9 b2(v0,v1,v2,v3,v9) b1(v0,v1,v2,v3)
block b1(v10:mutbuf,v11:u64,v12:u64,v13:u64)
  v20:u64 = call(v10,v13) {"function":"qmodulef0_f20"}
  v21:u64 = const() {"value":1}
  v22:bool = compare.ne(v20,v21)
  jump b2(v10,v11,v12,v13,v22)
block b2(v15:mutbuf,v16:u64,v17:u64,v18:u64,v19:bool)
  branch v19 b3(v15) b4(v15,v16,v17,v18)
block b3(v23:mutbuf)
  v31:u64 = const() {"value":34}
  v32:u64 = call(v23,v31) {"function":"qmodulet0_f3"}
  ret(v32)
block b4(v27:mutbuf,v28:u64,v29:u64,v30:u64)
  v33:u64 = const() {"value":37848}
  v34:u64 = int.add.wrap(v30,v33)
  v35:u64 = call(v27,v34) {"function":"qmodulef0_f20"}
  v36:u64 = const() {"value":1}
  v37:bool = compare.eq(v35,v36)
  branch v37 b5(v27) b6(v27,v28,v29,v30)
block b5(v38:mutbuf)
  v46:u64 = const() {"value":28}
  v47:u64 = call(v38,v46) {"function":"qmodulet0_f3"}
  ret(v47)
block b6(v42:mutbuf,v43:u64,v44:u64,v45:u64)
  v48:u64 = call(v42,v44) {"function":"qmodulet0_f5"}
  v49:u64 = const() {"value":5}
  v50:bool = compare.ne(v48,v49)
  branch v50 b7(v42) b8(v42,v43,v44,v45)
block b7(v51:mutbuf)
  v59:u64 = const() {"value":22}
  v60:u64 = call(v51,v59) {"function":"qmodulet0_f3"}
  ret(v60)
block b8(v55:mutbuf,v56:u64,v57:u64,v58:u64)
  v61:u64 = const() {"value":0}
  v62:u64 = const() {"value":1}
  v63:u64 = call(v55,v57) {"function":"qmodulet0_f8"}
  jump b9(v55,v56,v57,v58,v61,v62,v63,v61)
block b9(v64:mutbuf,v65:u64,v66:u64,v67:u64,v68:u64,v69:u64,v70:u64,v71:u64)
  v72:u64 = const() {"value":4256}
  v73:u64 = int.add.wrap(v67,v72)
  v74:u64 = call(v64,v73) {"function":"qmodulef0_f20"}
  v75:bool = compare.lt(v71,v74)
  branch v75 b10(v64,v65,v66,v67,v68,v69,v70,v71) b11(v64,v65,v67,v68,v69,v70)
block b10(v76:mutbuf,v77:u64,v78:u64,v79:u64,v80:u64,v81:u64,v82:u64,v83:u64)
  v92:u64 = const() {"value":4264}
  v93:u64 = int.add.wrap(v79,v92)
  v94:u64 = const() {"value":16}
  v95:u64 = int.mul.wrap(v83,v94)
  v96:u64 = int.add.wrap(v93,v95)
  v97:u64 = call(v76,v96) {"function":"qmodulef0_f20"}
  v98:u64 = call(v76,v78,v97) {"function":"qmodulet0_f16"}
  v99:u64 = const() {"value":1}
  v100:bool = compare.eq(v98,v99)
  branch v100 b12(v76,v77,v78,v79,v80,v81,v82,v83,v97) b18(v76,v77,v78,v79,v80,v81,v82,v83)
block b11(v84:mutbuf,v85:u64,v87:u64,v88:u64,v89:u64,v90:u64)
  v196:u64 = const() {"value":18446744073709551615}
  v197:bool = compare.ne(v90,v196)
  branch v197 b19(v84) b20(v84,v85,v87,v88,v89)
block b12(v101:mutbuf,v102:u64,v103:u64,v104:u64,v105:u64,v106:u64,v107:u64,v108:u64,v109:u64)
  v119:u64 = const() {"value":18446744073709551615}
  v120:bool = compare.eq(v107,v119)
  branch v120 b15(v101,v102,v103,v104,v105,v106,v107,v108,v120) b14(v101,v102,v103,v104,v105,v106,v107,v108,v109)
block b14(v121:mutbuf,v122:u64,v123:u64,v124:u64,v125:u64,v126:u64,v127:u64,v128:u64,v129:u64)
  v141:u64 = call(v121,v129,v127) {"function":"qmodulet0_f15"}
  v142:u64 = const() {"value":0}
  v143:bool = compare.eq(v141,v142)
  jump b15(v121,v122,v123,v124,v125,v126,v127,v128,v143)
block b15(v131:mutbuf,v132:u64,v133:u64,v134:u64,v135:u64,v136:u64,v137:u64,v138:u64,v140:bool)
  branch v140 b16(v131) b17(v131,v132,v133,v134,v135,v136,v137,v138)
block b16(v144:mutbuf)
  v162:u64 = const() {"value":22}
  v163:u64 = call(v144,v162) {"function":"qmodulet0_f3"}
  ret(v163)
block b17(v153:mutbuf,v154:u64,v155:u64,v156:u64,v157:u64,v158:u64,v159:u64,v160:u64)
  v164:u64 = call(v153,v159) {"function":"qmodulet0_f9"}
  v165:u64 = const() {"value":132644864}
  v166:u64 = const() {"value":4096}
  v167:u64 = int.add.wrap(v165,v166)
  v168:u64 = const() {"value":8}
  v169:u64 = int.mul.wrap(v157,v168)
  v170:u64 = int.add.wrap(v167,v169)
  v171:u64 = call(v153,v170,v160) {"function":"qmodulef0_f21"}
  v172:u64 = const() {"value":1}
  v173:u64 = int.add.wrap(v157,v172)
  v174:u64 = const() {"value":4272}
  v175:u64 = int.add.wrap(v156,v174)
  v176:u64 = const() {"value":16}
  v177:u64 = int.mul.wrap(v160,v176)
  v178:u64 = int.add.wrap(v175,v177)
  v179:u64 = call(v153,v178) {"function":"qmodulef0_f20"}
  v180:u64 = call(v179) {"function":"qmodulec0_f17"}
  v181:u64 = const() {"value":152}
  v182:u64 = int.add.wrap(v180,v181)
  v183:u64 = call(v153,v182) {"function":"qmodulef0_f20"}
  v184:u64 = int.add.wrap(v158,v183)
  jump b18(v153,v154,v155,v156,v173,v184,v164,v160)
block b18(v185:mutbuf,v186:u64,v187:u64,v188:u64,v189:u64,v190:u64,v191:u64,v192:u64)
  v194:u64 = const() {"value":1}
  v195:u64 = int.add.wrap(v192,v194)
  jump b9(v185,v186,v187,v188,v189,v190,v191,v195)
block b19(v198:mutbuf)
  v214:u64 = const() {"value":22}
  v215:u64 = call(v198,v214) {"function":"qmodulet0_f3"}
  ret(v215)
block b20(v206:mutbuf,v207:u64,v209:u64,v210:u64,v211:u64)
  v216:u64 = const() {"value":17}
  jump b21(v206,v207,v209,v210,v211,v216)
block b21(v217:mutbuf,v218:u64,v220:u64,v221:u64,v222:u64,v225:u64)
  v226:u64 = const() {"value":100663296}
  v227:u64 = const() {"value":16}
  v228:u64 = int.add.wrap(v226,v227)
  v229:u64 = call(v217,v228) {"function":"qmodulef0_f20"}
  v230:bool = compare.le(v225,v229)
  branch v230 b22(v217,v218,v220,v221,v222,v225) b23(v217,v218,v220,v221,v222)
block b22(v231:mutbuf,v232:u64,v234:u64,v235:u64,v236:u64,v239:u64)
  v249:u64 = call(v239) {"function":"qmodulec0_f17"}
  v250:u64 = call(v231,v249) {"function":"qmodulef0_f20"}
  v251:u64 = const() {"value":4}
  v252:bool = compare.eq(v250,v251)
  branch v252 b24(v231,v232,v234,v235,v236,v239,v249) b25(v231,v232,v234,v235,v236,v239,v249,v252)
block b23(v240:mutbuf,v241:u64,v243:u64,v244:u64,v245:u64)
  v419:u64 = const() {"value":100663296}
  v420:u64 = const() {"value":16}
  v421:u64 = int.add.wrap(v419,v420)
  v422:u64 = call(v240,v421) {"function":"qmodulef0_f20"}
  v423:u64 = const() {"value":144}
  v424:bool = compare.ge(v422,v423)
  branch v424 b36(v240) b37(v240,v241,v243,v244,v245)
block b24(v253:mutbuf,v254:u64,v256:u64,v257:u64,v258:u64,v261:u64,v262:u64)
  v275:u64 = const() {"value":37864}
  v276:u64 = int.add.wrap(v262,v275)
  v277:u64 = call(v253,v276) {"function":"qmodulef0_f20"}
  v278:bool = compare.eq(v277,v254)
  jump b25(v253,v254,v256,v257,v258,v261,v262,v278)
block b25(v264:mutbuf,v265:u64,v267:u64,v268:u64,v269:u64,v272:u64,v273:u64,v274:bool)
  branch v274 b26(v264,v265,v267,v268,v269,v272,v273) b27(v264,v265,v267,v268,v269,v272,v273,v274)
block b26(v279:mutbuf,v280:u64,v282:u64,v283:u64,v284:u64,v287:u64,v288:u64)
  v301:u64 = const() {"value":4256}
  v302:u64 = int.add.wrap(v288,v301)
  v303:u64 = call(v279,v302) {"function":"qmodulef0_f20"}
  v304:bool = compare.eq(v303,v283)
  jump b27(v279,v280,v282,v283,v284,v287,v288,v304)
block b27(v290:mutbuf,v291:u64,v293:u64,v294:u64,v295:u64,v298:u64,v299:u64,v300:bool)
  branch v300 b28(v290,v291,v293,v294,v295,v298,v299) b35(v290,v291,v293,v294,v295,v298)
block b28(v305:mutbuf,v306:u64,v308:u64,v309:u64,v310:u64,v313:u64,v314:u64)
  v325:u64 = const() {"value":1}
  v326:u64 = const() {"value":0}
  jump b30(v305,v306,v308,v309,v310,v326,v313,v314,v325)
block b30(v327:mutbuf,v328:u64,v330:u64,v331:u64,v332:u64,v334:u64,v335:u64,v336:u64,v337:u64)
  v338:bool = compare.lt(v334,v331)
  branch v338 b31(v327,v328,v330,v331,v332,v334,v335,v336,v337) b32(v327,v328,v330,v331,v332,v335,v337)
block b31(v339:mutbuf,v340:u64,v342:u64,v343:u64,v344:u64,v346:u64,v347:u64,v348:u64,v349:u64)
  v361:u64 = const() {"value":132644864}
  v362:u64 = const() {"value":4096}
  v363:u64 = int.add.wrap(v361,v362)
  v364:u64 = const() {"value":8}
  v365:u64 = int.mul.wrap(v346,v364)
  v366:u64 = int.add.wrap(v363,v365)
  v367:u64 = call(v339,v366) {"function":"qmodulef0_f20"}
  v368:u64 = const() {"value":4264}
  v369:u64 = int.add.wrap(v348,v368)
  v370:u64 = const() {"value":16}
  v371:u64 = int.mul.wrap(v346,v370)
  v372:u64 = int.add.wrap(v369,v371)
  v373:u64 = call(v339,v372) {"function":"qmodulef0_f20"}
  v374:u64 = int.add.wrap(v342,v368)
  v375:u64 = int.mul.wrap(v367,v370)
  v376:u64 = int.add.wrap(v374,v375)
  v377:u64 = call(v339,v376) {"function":"qmodulef0_f20"}
  v378:bool = compare.ne(v373,v377)
  v379:u64 = const() {"value":0}
  v380:u64 = select(v378,v379,v349)
  v381:u64 = const() {"value":1}
  v382:u64 = int.add.wrap(v346,v381)
  jump b30(v339,v340,v342,v343,v344,v382,v347,v348,v380)
block b32(v350:mutbuf,v351:u64,v353:u64,v354:u64,v355:u64,v358:u64,v360:u64)
  v383:u64 = const() {"value":1}
  v384:bool = compare.eq(v360,v383)
  branch v384 b33(v350,v358) b35(v350,v351,v353,v354,v355,v358)
block b33(v385:mutbuf,v393:u64)
  ret(v393)
block b35(v407:mutbuf,v408:u64,v410:u64,v411:u64,v412:u64,v415:u64)
  v417:u64 = const() {"value":1}
  v418:u64 = int.add.wrap(v415,v417)
  jump b21(v407,v408,v410,v411,v412,v418)
block b36(v425:mutbuf)
  v443:u64 = const() {"value":35}
  v444:u64 = call(v425,v443) {"function":"qmodulet0_f3"}
  ret(v444)
block b37(v434:mutbuf,v435:u64,v437:u64,v438:u64,v439:u64)
  v445:u64 = const() {"value":512}
  v446:bool = compare.gt(v439,v445)
  branch v446 b38(v434) b39(v434,v435,v437,v438)
block b38(v447:mutbuf)
  v465:u64 = const() {"value":36}
  v466:u64 = call(v447,v465) {"function":"qmodulet0_f3"}
  ret(v466)
block b39(v456:mutbuf,v457:u64,v459:u64,v460:u64)
  v467:u64 = const() {"value":100663296}
  v468:u64 = const() {"value":16}
  v469:u64 = int.add.wrap(v467,v468)
  v470:u64 = call(v456,v469) {"function":"qmodulef0_f20"}
  v471:u64 = const() {"value":1}
  v472:u64 = int.add.wrap(v470,v471)
  v473:u64 = call(v456,v469,v472) {"function":"qmodulef0_f21"}
  v474:u64 = call(v472) {"function":"qmodulec0_f17"}
  v475:u64 = const() {"value":4}
  v476:u64 = call(v456,v474,v475) {"function":"qmodulef0_f21"}
  v477:u64 = const() {"value":152}
  v478:u64 = int.add.wrap(v474,v477)
  v479:u64 = call(v456,v478,v471) {"function":"qmodulef0_f21"}
  v480:u64 = const() {"value":160}
  v481:u64 = int.add.wrap(v474,v480)
  v482:u64 = const() {"value":13}
  v483:u64 = call(v456,v481,v482) {"function":"qmodulef0_f21"}
  v484:u64 = const() {"value":4256}
  v485:u64 = int.add.wrap(v474,v484)
  v486:u64 = call(v456,v485,v460) {"function":"qmodulef0_f21"}
  v487:u64 = const() {"value":37840}
  v488:u64 = int.add.wrap(v474,v487)
  v489:u64 = call(v456,v488,v471) {"function":"qmodulef0_f21"}
  v490:u64 = const() {"value":37856}
  v491:u64 = int.add.wrap(v474,v490)
  v492:u64 = call(v456,v491,v471) {"function":"qmodulef0_f21"}
  v493:u64 = const() {"value":37864}
  v494:u64 = int.add.wrap(v474,v493)
  v495:u64 = call(v456,v494,v457) {"function":"qmodulef0_f21"}
  v496:u64 = const() {"value":0}
  jump b40(v456,v459,v460,v496,v472,v474)
block b40(v497:mutbuf,v500:u64,v501:u64,v504:u64,v505:u64,v506:u64)
  v507:bool = compare.lt(v504,v501)
  branch v507 b41(v497,v500,v501,v504,v505,v506) b42(v497,v505,v506)
block b41(v508:mutbuf,v511:u64,v512:u64,v515:u64,v516:u64,v517:u64)
  v528:u64 = const() {"value":132644864}
  v529:u64 = const() {"value":4096}
  v530:u64 = int.add.wrap(v528,v529)
  v531:u64 = const() {"value":8}
  v532:u64 = int.mul.wrap(v515,v531)
  v533:u64 = int.add.wrap(v530,v532)
  v534:u64 = call(v508,v533) {"function":"qmodulef0_f20"}
  v535:u64 = const() {"value":4264}
  v536:u64 = int.add.wrap(v517,v535)
  v537:u64 = const() {"value":16}
  v538:u64 = int.mul.wrap(v515,v537)
  v539:u64 = int.add.wrap(v536,v538)
  v540:u64 = int.add.wrap(v511,v535)
  v541:u64 = int.mul.wrap(v534,v537)
  v542:u64 = int.add.wrap(v540,v541)
  v543:u64 = call(v508,v542) {"function":"qmodulef0_f20"}
  v544:u64 = call(v508,v539,v543) {"function":"qmodulef0_f21"}
  v545:u64 = const() {"value":4272}
  v546:u64 = int.add.wrap(v511,v545)
  v547:u64 = int.add.wrap(v546,v541)
  v548:u64 = call(v508,v547) {"function":"qmodulef0_f20"}
  v549:u64 = int.add.wrap(v517,v545)
  v550:u64 = int.add.wrap(v549,v538)
  v551:u64 = call(v508,v550,v548) {"function":"qmodulef0_f21"}
  v552:u64 = call(v508,v517,v548) {"function":"qmodulet0_f39"}
  v553:u64 = const() {"value":1}
  v554:u64 = int.add.wrap(v515,v553)
  jump b40(v508,v511,v512,v554,v516,v517)
block b42(v518:mutbuf,v526:u64,v527:u64)
  v555:u64 = const() {"value":37872}
  v556:u64 = int.add.wrap(v527,v555)
  v557:u64 = const() {"value":1}
  v558:u64 = call(v518,v556,v557) {"function":"qmodulef0_f21"}
  v559:u64 = const() {"value":100663296}
  v560:u64 = const() {"value":24}
  v561:u64 = int.add.wrap(v559,v560)
  v562:u64 = call(v518,v561) {"function":"qmodulef0_f20"}
  v563:u64 = int.add.wrap(v562,v557)
  v564:u64 = call(v518,v561,v563) {"function":"qmodulef0_f21"}
  ret(v526)
end
fn qmodulet0_f42(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = call(v1,v2) {"function":"qmodulet0_f5"}
  v4:u64 = const() {"value":3}
  v5:bool = compare.ne(v3,v4)
  branch v5 b2(v0,v1,v2,v5) b1(v0,v1,v2)
block b1(v6:readbuf,v7:mutbuf,v8:u64)
  v14:u64 = call(v7,v8) {"function":"qmodulet0_f6"}
  v15:u64 = const() {"value":1}
  v16:bool = compare.lt(v14,v15)
  jump b2(v6,v7,v8,v16)
block b2(v10:readbuf,v11:mutbuf,v12:u64,v13:bool)
  branch v13 b4(v10,v11,v12,v13) b3(v10,v11,v12)
block b3(v17:readbuf,v18:mutbuf,v19:u64)
  v25:u64 = call(v18,v19) {"function":"qmodulet0_f6"}
  v26:u64 = const() {"value":3}
  v27:bool = compare.gt(v25,v26)
  jump b4(v17,v18,v19,v27)
block b4(v21:readbuf,v22:mutbuf,v23:u64,v24:bool)
  branch v24 b5(v21,v22) b6(v21,v22,v23)
block b5(v28:readbuf,v29:mutbuf)
  v34:u64 = const() {"value":0}
  ret(v34)
block b6(v31:readbuf,v32:mutbuf,v33:u64)
  v35:u64 = const() {"value":24}
  v36:u64 = int.add.wrap(v33,v35)
  v37:u64 = call(v32,v36) {"function":"qmodulef0_f20"}
  v38:u64 = const() {"value":0}
  jump b7(v31,v32,v33,v37,v38,v38)
block b7(v39:readbuf,v40:mutbuf,v41:u64,v42:u64,v43:u64,v44:u64)
  v45:u64 = call(v40,v41) {"function":"qmodulet0_f6"}
  v46:bool = compare.lt(v43,v45)
  branch v46 b8(v39,v40,v41,v42,v43,v44) b9(v39,v40,v44)
block b8(v47:readbuf,v48:mutbuf,v49:u64,v50:u64,v51:u64,v52:u64)
  v59:u64 = int.add.wrap(v50,v51)
  v60:usize = int.cast(v59) {"mode":"wrap"}
  v61:u8 = buffer.load(v47,v60)
  v62:u64 = int.cast(v61) {"mode":"wrap"}
  v63:u64 = const() {"value":48}
  v64:bool = compare.lt(v62,v63)
  v65:u64 = const() {"value":57}
  v66:bool = compare.gt(v62,v65)
  v67:bool = bool.or(v64,v66)
  branch v67 b10(v47,v48) b11(v47,v48,v49,v50,v51,v52,v62)
block b9(v53:readbuf,v54:mutbuf,v58:u64)
  ret(v58)
block b10(v68:readbuf,v69:mutbuf)
  v82:u64 = const() {"value":0}
  ret(v82)
block b11(v75:readbuf,v76:mutbuf,v77:u64,v78:u64,v79:u64,v80:u64,v81:u64)
  v83:u64 = const() {"value":10}
  v84:u64 = int.mul.wrap(v80,v83)
  v85:u64 = int.add.wrap(v84,v81)
  v86:u64 = const() {"value":48}
  v87:u64 = int.sub.wrap(v85,v86)
  v88:u64 = const() {"value":1}
  v89:u64 = int.add.wrap(v79,v88)
  jump b7(v75,v76,v77,v78,v89,v87)
end
fn qmodulet0_f43(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = call(v0,v1,v2) {"function":"qmodulet0_f42"}
  v4:u64 = const() {"value":0}
  v5:bool = compare.eq(v3,v4)
  branch v5 b2(v0,v1,v3,v5) b1(v0,v1,v3)
block b1(v6:readbuf,v7:mutbuf,v9:u64)
  v16:u64 = const() {"value":100663296}
  v17:u64 = const() {"value":16}
  v18:u64 = int.add.wrap(v16,v17)
  v19:u64 = call(v7,v18) {"function":"qmodulef0_f20"}
  v20:bool = compare.gt(v9,v19)
  jump b2(v6,v7,v9,v20)
block b2(v11:readbuf,v12:mutbuf,v14:u64,v15:bool)
  branch v15 b4(v11,v12,v14,v15) b3(v11,v12,v14)
block b3(v21:readbuf,v22:mutbuf,v24:u64)
  v31:u64 = call(v24) {"function":"qmodulec0_f17"}
  v32:u64 = const() {"value":37872}
  v33:u64 = int.add.wrap(v31,v32)
  v34:u64 = call(v22,v33) {"function":"qmodulef0_f20"}
  v35:u64 = const() {"value":1}
  v36:bool = compare.ne(v34,v35)
  jump b4(v21,v22,v24,v36)
block b4(v26:readbuf,v27:mutbuf,v29:u64,v30:bool)
  v37:u64 = const() {"value":0}
  v38:u64 = select(v30,v37,v29)
  ret(v38)
end
fn qmodulet0_f44(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"qmodulet0_f5"}
  v3:u64 = const() {"value":5}
  v4:bool = compare.ne(v2,v3)
  branch v4 b1(v0) b2(v0,v1)
block b1(v5:mutbuf)
  v9:u64 = const() {"value":45}
  v10:u64 = call(v5,v9) {"function":"qmodulet0_f3"}
  ret(v10)
block b2(v7:mutbuf,v8:u64)
  v11:u64 = const() {"value":132710400}
  v12:u64 = const() {"value":1048576}
  v13:u64 = const() {"value":0}
  v14:usize = int.cast(v11) {"mode":"wrap"}
  v15:usize = int.cast(v12) {"mode":"wrap"}
  v16:u8 = int.cast(v13) {"mode":"wrap"}
  _ = buffer.fill_range(v7,v14,v15,v16)
  v17:u64 = call(v7,v8) {"function":"qmodulet0_f8"}
  jump b3(v7,v17)
block b3(v18:mutbuf,v20:u64)
  v21:u64 = const() {"value":18446744073709551615}
  v22:bool = compare.ne(v20,v21)
  branch v22 b4(v18,v20) b5(v18)
block b4(v23:mutbuf,v25:u64)
  v29:u64 = const() {"value":256}
  v30:u64 = const() {"value":65536}
  v31:u64 = bit.or(v29,v30)
  v32:u64 = call(v23,v25,v31) {"function":"qmodulet0_f12"}
  v33:u64 = const() {"value":0}
  v34:bool = compare.eq(v32,v33)
  branch v34 b6(v23) b7(v23,v25)
block b5(v26:mutbuf)
  v134:u64 = const() {"value":1}
  ret(v134)
block b6(v35:mutbuf)
  v41:u64 = const() {"value":1}
  v42:u64 = call(v35,v41) {"function":"qmodulet0_f3"}
  ret(v42)
block b7(v38:mutbuf,v40:u64)
  v43:u64 = const() {"value":256}
  v44:u64 = call(v38,v40,v43) {"function":"qmodulet0_f11"}
  v45:u64 = call(v38,v44) {"function":"qmodulet0_f17"}
  v46:u64 = const() {"value":0}
  v47:bool = compare.eq(v45,v46)
  branch v47 b8(v38) b9(v38,v40,v44)
block b8(v48:mutbuf)
  v56:u64 = const() {"value":0}
  ret(v56)
block b9(v52:mutbuf,v54:u64,v55:u64)
  v57:u64 = call(v52,v55) {"function":"qmodulet0_f54"}
  v58:u64 = const() {"value":131071}
  v59:u64 = bit.and(v57,v58)
  jump b10(v52,v54,v55,v59)
block b10(v60:mutbuf,v62:u64,v63:u64,v64:u64)
  v65:u64 = const() {"value":132710400}
  v66:u64 = const() {"value":8}
  v67:u64 = int.mul.wrap(v64,v66)
  v68:u64 = int.add.wrap(v65,v67)
  v69:u64 = call(v60,v68) {"function":"qmodulef0_f20"}
  v70:u64 = const() {"value":0}
  v71:bool = compare.ne(v69,v70)
  branch v71 b11(v60,v62,v63,v64) b12(v60,v62,v63,v64)
block b11(v72:mutbuf,v74:u64,v75:u64,v76:u64)
  v82:u64 = const() {"value":132710400}
  v83:u64 = const() {"value":8}
  v84:u64 = int.mul.wrap(v76,v83)
  v85:u64 = int.add.wrap(v82,v84)
  v86:u64 = call(v72,v85) {"function":"qmodulef0_f20"}
  v87:u64 = call(v72,v75,v86) {"function":"qmodulet0_f15"}
  v88:u64 = const() {"value":1}
  v89:bool = compare.eq(v87,v88)
  branch v89 b13(v72) b14(v72,v74,v75,v76)
block b12(v77:mutbuf,v79:u64,v80:u64,v81:u64)
  v106:u64 = const() {"value":132710400}
  v107:u64 = const() {"value":8}
  v108:u64 = int.mul.wrap(v81,v107)
  v109:u64 = int.add.wrap(v106,v108)
  v110:u64 = call(v77,v109,v80) {"function":"qmodulef0_f21"}
  v111:u64 = const() {"value":65536}
  v112:u64 = call(v77,v79,v111) {"function":"qmodulet0_f11"}
  v113:u64 = call(v77,v112) {"function":"qmodulet0_f33"}
  v114:u64 = call(v77) {"function":"qmodulet0_f2"}
  v115:u64 = const() {"value":0}
  v116:bool = compare.ne(v114,v115)
  branch v116 b15(v77) b16(v77,v79,v113)
block b13(v90:mutbuf)
  v100:u64 = const() {"value":46}
  v101:u64 = call(v90,v100) {"function":"qmodulet0_f3"}
  ret(v101)
block b14(v95:mutbuf,v97:u64,v98:u64,v99:u64)
  v102:u64 = const() {"value":1}
  v103:u64 = int.add.wrap(v99,v102)
  v104:u64 = const() {"value":131071}
  v105:u64 = bit.and(v103,v104)
  jump b10(v95,v97,v98,v105)
block b15(v117:mutbuf)
  v129:u64 = const() {"value":0}
  ret(v129)
block b16(v123:mutbuf,v125:u64,v128:u64)
  v130:u64 = const() {"value":8}
  v131:u64 = int.add.wrap(v125,v130)
  v132:u64 = call(v123,v131,v128) {"function":"qmodulef0_f21"}
  v133:u64 = call(v123,v125) {"function":"qmodulet0_f9"}
  jump b3(v123,v133)
end
fn qmodulet0_f45(v0:mutbuf,v1:mutbuf,v2:u64) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":0}
  v4:u32 = call(v0,v1,v3) {"function":"qmodulet0_f72"}
  v5:u64 = int.cast(v4) {"mode":"wrap"}
  v6:u64 = call(v5) {"function":"qmodulef0_f8"}
  v7:u64 = const() {"value":4294967280}
  v8:bool = compare.ge(v6,v7)
  branch v8 b1(v0,v1,v6) b2(v0,v1,v2,v6)
block b1(v9:mutbuf,v10:mutbuf,v12:u64)
  v17:u32 = int.cast(v12) {"mode":"wrap"}
  ret(v17)
block b2(v13:mutbuf,v14:mutbuf,v15:u64,v16:u64)
  v18:u64 = const() {"value":100663296}
  v19:u64 = const() {"value":136}
  v20:u64 = int.add.wrap(v18,v19)
  v21:u64 = const() {"value":1}
  v22:u64 = int.sub.wrap(v16,v21)
  v23:u64 = call(v14,v20,v22) {"function":"qmodulef0_f21"}
  v24:u64 = const() {"value":11}
  v25:u64 = const() {"value":8317411230712078892}
  v26:u64 = const() {"value":5978658}
  v27:u64 = const() {"value":0}
  v28:u64 = call(v13,v14,v24,v25,v26,v27) {"function":"qmodulet0_f67"}
  v29:u64 = call(v14,v15) {"function":"qmodulet0_f8"}
  jump b3(v13,v14,v29,v27)
block b3(v30:mutbuf,v31:mutbuf,v34:u64,v35:u64)
  v36:u64 = const() {"value":18446744073709551615}
  v37:bool = compare.ne(v34,v36)
  branch v37 b4(v30,v31,v34,v35) b5(v30,v31,v34,v35,v37)
block b4(v38:mutbuf,v39:mutbuf,v42:u64,v43:u64)
  v52:u64 = call(v39) {"function":"qmodulet0_f2"}
  v53:u64 = const() {"value":0}
  v54:bool = compare.eq(v52,v53)
  jump b5(v38,v39,v42,v43,v54)
block b5(v45:mutbuf,v46:mutbuf,v49:u64,v50:u64,v51:bool)
  branch v51 b6(v45,v46,v49,v50) b7(v45,v46,v50)
block b6(v55:mutbuf,v56:mutbuf,v59:u64,v60:u64)
  v67:u64 = const() {"value":0}
  v68:bool = compare.ne(v60,v67)
  branch v68 b8(v55,v56,v59,v60) b10(v55,v56,v59,v60)
block b7(v61:mutbuf,v62:mutbuf,v66:u64)
  v105:u64 = const() {"value":2}
  v106:u64 = const() {"value":32093}
  v107:u64 = const() {"value":0}
  v108:u64 = call(v61,v62,v105,v106,v107,v107) {"function":"qmodulet0_f67"}
  v109:u64 = const() {"value":100663296}
  v110:u64 = const() {"value":144}
  v111:u64 = int.add.wrap(v109,v110)
  v112:u64 = call(v62,v111) {"function":"qmodulef0_f20"}
  v113:bool = compare.ne(v112,v107)
  branch v113 b11(v61,v62) b12(v61,v62,v66)
block b8(v69:mutbuf,v70:mutbuf,v73:u64,v74:u64)
  v81:u64 = const() {"value":44}
  v82:u64 = call(v69,v70,v81) {"function":"qmodulet0_f66"}
  jump b10(v69,v70,v73,v74)
block b10(v83:mutbuf,v84:mutbuf,v87:u64,v88:u64)
  v89:u64 = const() {"value":91}
  v90:u64 = call(v83,v84,v89) {"function":"qmodulet0_f66"}
  v91:u64 = const() {"value":256}
  v92:u64 = call(v84,v87,v91) {"function":"qmodulet0_f11"}
  v93:u64 = call(v83,v84,v92) {"function":"qmodulet0_f68"}
  v94:u64 = const() {"value":44}
  v95:u64 = call(v83,v84,v94) {"function":"qmodulet0_f66"}
  v96:u64 = const() {"value":8}
  v97:u64 = int.add.wrap(v87,v96)
  v98:u64 = call(v84,v97) {"function":"qmodulef0_f20"}
  v99:u64 = call(v83,v84,v98) {"function":"qmodulet0_f69"}
  v100:u64 = const() {"value":93}
  v101:u64 = call(v83,v84,v100) {"function":"qmodulet0_f66"}
  v102:u64 = const() {"value":1}
  v103:u64 = int.add.wrap(v88,v102)
  v104:u64 = call(v84,v87) {"function":"qmodulet0_f9"}
  jump b3(v83,v84,v104,v103)
block b11(v114:mutbuf,v115:mutbuf)
  v126:u64 = const() {"value":4294967280}
  v127:u32 = int.cast(v126) {"mode":"wrap"}
  ret(v127)
block b12(v120:mutbuf,v121:mutbuf,v125:u64)
  v128:u64 = const() {"value":0}
  v129:u64 = const() {"value":3544417922669693256}
  v130:u64 = call(v120,v128,v129) {"function":"qmodulef0_f21"}
  v131:u64 = const() {"value":16}
  v132:u64 = call(v120,v131,v125) {"function":"qmodulef0_f21"}
  v133:u64 = const() {"value":24}
  v134:u64 = const() {"value":100663296}
  v135:u64 = const() {"value":136}
  v136:u64 = int.add.wrap(v134,v135)
  v137:u64 = call(v121,v136) {"function":"qmodulef0_f20"}
  v138:u64 = const() {"value":64}
  v139:u64 = int.sub.wrap(v137,v138)
  v140:u64 = call(v120,v133,v139) {"function":"qmodulef0_f21"}
  v141:u64 = call(v121,v136) {"function":"qmodulef0_f20"}
  v142:u32 = int.cast(v141) {"mode":"wrap"}
  ret(v142)
end
fn qmodulet0_f46(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":1}
  v4:u64 = const() {"value":4194304}
  v5:u64 = bit.or(v3,v4)
  v6:u64 = const() {"value":8388608}
  v7:u64 = bit.or(v5,v6)
  v8:u64 = call(v1,v2,v7) {"function":"qmodulet0_f12"}
  v9:u64 = const() {"value":0}
  v10:bool = compare.eq(v8,v9)
  branch v10 b1(v0,v1) b2(v0,v1,v2)
block b1(v11:readbuf,v12:mutbuf)
  v17:u64 = const() {"value":18446744073709551615}
  ret(v17)
block b2(v14:readbuf,v15:mutbuf,v16:u64)
  v18:u64 = const() {"value":4194304}
  v19:u64 = call(v15,v16,v18) {"function":"qmodulet0_f11"}
  v20:u64 = call(v14,v15,v19) {"function":"qmodulet0_f43"}
  v21:u64 = const() {"value":0}
  v22:bool = compare.eq(v20,v21)
  branch v22 b4(v14,v15,v16,v20,v22) b3(v14,v15,v16,v20)
block b3(v23:readbuf,v24:mutbuf,v25:u64,v26:u64)
  v33:u64 = call(v26) {"function":"qmodulec0_f17"}
  v34:u64 = call(v24,v33) {"function":"qmodulef0_f20"}
  v35:u64 = const() {"value":3}
  v36:bool = compare.ne(v34,v35)
  jump b4(v23,v24,v25,v26,v36)
block b4(v28:readbuf,v29:mutbuf,v30:u64,v31:u64,v32:bool)
  branch v32 b5(v28,v29) b6(v28,v29,v30,v31)
block b5(v37:readbuf,v38:mutbuf)
  v45:u64 = const() {"value":18446744073709551615}
  ret(v45)
block b6(v41:readbuf,v42:mutbuf,v43:u64,v44:u64)
  v46:u64 = const() {"value":8388608}
  v47:u64 = call(v42,v43,v46) {"function":"qmodulet0_f11"}
  v48:u64 = call(v42,v47) {"function":"qmodulet0_f5"}
  v49:u64 = const() {"value":5}
  v50:bool = compare.ne(v48,v49)
  branch v50 b8(v41,v42,v44,v47,v50) b7(v41,v42,v44,v47)
block b7(v51:readbuf,v52:mutbuf,v54:u64,v55:u64)
  v63:u64 = call(v52,v55) {"function":"qmodulet0_f6"}
  v64:u64 = const() {"value":1024}
  v65:bool = compare.gt(v63,v64)
  jump b8(v51,v52,v54,v55,v65)
block b8(v57:readbuf,v58:mutbuf,v60:u64,v61:u64,v62:bool)
  branch v62 b9(v57,v58) b10(v57,v58,v60,v61)
block b9(v66:readbuf,v67:mutbuf)
  v76:u64 = const() {"value":18446744073709551615}
  ret(v76)
block b10(v71:readbuf,v72:mutbuf,v74:u64,v75:u64)
  v77:u64 = call(v74) {"function":"qmodulec0_f17"}
  v78:u64 = const() {"value":18446744073709551615}
  v79:u64 = const() {"value":132710400}
  v80:u64 = const() {"value":1048576}
  v81:u64 = const() {"value":0}
  v82:usize = int.cast(v79) {"mode":"wrap"}
  v83:usize = int.cast(v80) {"mode":"wrap"}
  v84:u8 = int.cast(v81) {"mode":"wrap"}
  _ = buffer.fill_range(v72,v82,v83,v84)
  v85:u64 = call(v72,v75) {"function":"qmodulet0_f8"}
  jump b11(v71,v72,v77,v78,v78,v85)
block b11(v86:readbuf,v87:mutbuf,v91:u64,v92:u64,v93:u64,v94:u64)
  v95:u64 = const() {"value":18446744073709551615}
  v96:bool = compare.ne(v94,v95)
  branch v96 b12(v86,v87,v91,v92,v93,v94) b13(v86,v87,v91,v92,v93)
block b12(v97:readbuf,v98:mutbuf,v102:u64,v103:u64,v104:u64,v105:u64)
  v115:u64 = call(v98,v105) {"function":"qmodulet0_f5"}
  v116:u64 = const() {"value":5}
  v117:bool = compare.ne(v115,v116)
  branch v117 b15(v97,v98,v102,v103,v104,v105,v117) b14(v97,v98,v102,v103,v104,v105)
block b13(v106:readbuf,v107:mutbuf,v111:u64,v112:u64,v113:u64)
  v501:u64 = const() {"value":18446744073709551615}
  v502:bool = compare.eq(v112,v501)
  v503:bool = compare.eq(v113,v501)
  v504:bool = bool.or(v502,v503)
  branch v504 b39(v106,v107) b40(v106,v107,v111,v112,v113)
block b14(v118:readbuf,v119:mutbuf,v123:u64,v124:u64,v125:u64,v126:u64)
  v138:u64 = call(v119,v126) {"function":"qmodulet0_f6"}
  v139:u64 = const() {"value":3}
  v140:bool = compare.ne(v138,v139)
  jump b15(v118,v119,v123,v124,v125,v126,v140)
block b15(v128:readbuf,v129:mutbuf,v133:u64,v134:u64,v135:u64,v136:u64,v137:bool)
  branch v137 b16(v128,v129) b17(v128,v129,v133,v134,v135,v136)
block b16(v141:readbuf,v142:mutbuf)
  v159:u64 = const() {"value":18446744073709551615}
  ret(v159)
block b17(v150:readbuf,v151:mutbuf,v155:u64,v156:u64,v157:u64,v158:u64)
  v160:u64 = call(v151,v158) {"function":"qmodulet0_f8"}
  v161:u64 = call(v151,v160) {"function":"qmodulet0_f17"}
  v162:u64 = const() {"value":0}
  v163:bool = compare.eq(v161,v162)
  branch v163 b18(v150,v151) b19(v150,v151,v155,v156,v157,v158,v160)
block b18(v164:readbuf,v165:mutbuf)
  v184:u64 = const() {"value":18446744073709551615}
  ret(v184)
block b19(v174:readbuf,v175:mutbuf,v179:u64,v180:u64,v181:u64,v182:u64,v183:u64)
  v185:u64 = call(v175,v183) {"function":"qmodulet0_f54"}
  v186:u64 = const() {"value":131071}
  v187:u64 = bit.and(v185,v186)
  jump b20(v174,v175,v179,v180,v181,v182,v183,v187)
block b20(v188:readbuf,v189:mutbuf,v193:u64,v194:u64,v195:u64,v196:u64,v197:u64,v198:u64)
  v199:u64 = const() {"value":132710400}
  v200:u64 = const() {"value":8}
  v201:u64 = int.mul.wrap(v198,v200)
  v202:u64 = int.add.wrap(v199,v201)
  v203:u64 = call(v189,v202) {"function":"qmodulef0_f20"}
  v204:u64 = const() {"value":0}
  v205:bool = compare.ne(v203,v204)
  branch v205 b21(v188,v189,v193,v194,v195,v196,v197,v198) b22(v188,v189,v193,v194,v195,v196,v197,v198)
block b21(v206:readbuf,v207:mutbuf,v211:u64,v212:u64,v213:u64,v214:u64,v215:u64,v216:u64)
  v228:u64 = const() {"value":132710400}
  v229:u64 = const() {"value":8}
  v230:u64 = int.mul.wrap(v216,v229)
  v231:u64 = int.add.wrap(v228,v230)
  v232:u64 = call(v207,v231) {"function":"qmodulef0_f20"}
  v233:u64 = call(v207,v215,v232) {"function":"qmodulet0_f15"}
  v234:u64 = const() {"value":1}
  v235:bool = compare.eq(v233,v234)
  branch v235 b23(v206,v207) b24(v206,v207,v211,v212,v213,v214,v215,v216)
block b22(v217:readbuf,v218:mutbuf,v222:u64,v223:u64,v224:u64,v225:u64,v226:u64,v227:u64)
  v263:u64 = const() {"value":132710400}
  v264:u64 = const() {"value":8}
  v265:u64 = int.mul.wrap(v227,v264)
  v266:u64 = int.add.wrap(v263,v265)
  v267:u64 = call(v218,v266,v226) {"function":"qmodulef0_f21"}
  v268:u64 = call(v218,v226) {"function":"qmodulet0_f9"}
  v269:u64 = call(v218,v268) {"function":"qmodulet0_f9"}
  v270:u64 = call(v218,v268) {"function":"qmodulet0_f5"}
  v271:u64 = const() {"value":5}
  v272:bool = compare.ne(v270,v271)
  branch v272 b26(v217,v218,v222,v223,v224,v225,v226,v268,v269,v272) b25(v217,v218,v222,v223,v224,v225,v226,v268,v269)
block b23(v236:readbuf,v237:mutbuf)
  v258:u64 = const() {"value":18446744073709551615}
  ret(v258)
block b24(v247:readbuf,v248:mutbuf,v252:u64,v253:u64,v254:u64,v255:u64,v256:u64,v257:u64)
  v259:u64 = const() {"value":1}
  v260:u64 = int.add.wrap(v257,v259)
  v261:u64 = const() {"value":131071}
  v262:u64 = bit.and(v260,v261)
  jump b20(v247,v248,v252,v253,v254,v255,v256,v262)
block b25(v273:readbuf,v274:mutbuf,v278:u64,v279:u64,v280:u64,v281:u64,v282:u64,v284:u64,v285:u64)
  v301:u64 = call(v274,v285) {"function":"qmodulet0_f5"}
  v302:u64 = const() {"value":5}
  v303:bool = compare.ne(v301,v302)
  jump b26(v273,v274,v278,v279,v280,v281,v282,v284,v285,v303)
block b26(v287:readbuf,v288:mutbuf,v292:u64,v293:u64,v294:u64,v295:u64,v296:u64,v298:u64,v299:u64,v300:bool)
  branch v300 b27(v287,v288) b28(v287,v288,v292,v293,v294,v295,v296,v298,v299)
block b27(v304:readbuf,v305:mutbuf)
  v330:u64 = const() {"value":18446744073709551615}
  ret(v330)
block b28(v317:readbuf,v318:mutbuf,v322:u64,v323:u64,v324:u64,v325:u64,v326:u64,v328:u64,v329:u64)
  v331:u64 = call(v318,v328) {"function":"qmodulet0_f8"}
  jump b29(v317,v318,v322,v323,v324,v325,v326,v329,v331)
block b29(v332:readbuf,v333:mutbuf,v337:u64,v338:u64,v339:u64,v340:u64,v341:u64,v344:u64,v345:u64)
  v346:u64 = const() {"value":18446744073709551615}
  v347:bool = compare.ne(v345,v346)
  branch v347 b30(v332,v333,v337,v338,v339,v340,v341,v344,v345) b31(v332,v333,v337,v338,v339,v340,v341,v344)
block b30(v348:readbuf,v349:mutbuf,v353:u64,v354:u64,v355:u64,v356:u64,v357:u64,v360:u64,v361:u64)
  v376:u64 = call(v348,v349,v361) {"function":"qmodulet0_f43"}
  v377:u64 = const() {"value":0}
  v378:bool = compare.eq(v376,v377)
  branch v378 b32(v348,v349) b33(v348,v349,v353,v354,v355,v356,v357,v360,v361)
block b31(v362:readbuf,v363:mutbuf,v367:u64,v368:u64,v369:u64,v370:u64,v371:u64,v374:u64)
  v409:u64 = call(v363,v374) {"function":"qmodulet0_f8"}
  jump b34(v362,v363,v367,v368,v369,v370,v371,v409)
block b32(v379:readbuf,v380:mutbuf)
  v407:u64 = const() {"value":18446744073709551615}
  ret(v407)
block b33(v393:readbuf,v394:mutbuf,v398:u64,v399:u64,v400:u64,v401:u64,v402:u64,v405:u64,v406:u64)
  v408:u64 = call(v394,v406) {"function":"qmodulet0_f9"}
  jump b29(v393,v394,v398,v399,v400,v401,v402,v405,v408)
block b34(v410:readbuf,v411:mutbuf,v415:u64,v416:u64,v417:u64,v418:u64,v419:u64,v423:u64)
  v424:u64 = const() {"value":18446744073709551615}
  v425:bool = compare.ne(v423,v424)
  branch v425 b35(v410,v411,v415,v416,v417,v418,v419,v423) b36(v410,v411,v415,v416,v417,v418,v419)
block b35(v426:readbuf,v427:mutbuf,v431:u64,v432:u64,v433:u64,v434:u64,v435:u64,v439:u64)
  v454:u64 = call(v426,v427,v439) {"function":"qmodulet0_f43"}
  v455:u64 = const() {"value":0}
  v456:bool = compare.eq(v454,v455)
  branch v456 b37(v426,v427) b38(v426,v427,v431,v432,v433,v434,v435,v439)
block b36(v440:readbuf,v441:mutbuf,v445:u64,v446:u64,v447:u64,v448:u64,v449:u64)
  v487:u64 = const() {"value":37824}
  v488:u64 = int.add.wrap(v445,v487)
  v489:u64 = call(v441,v488) {"function":"qmodulef0_f20"}
  v490:u64 = call(v441,v449,v489) {"function":"qmodulet0_f15"}
  v491:u64 = const() {"value":1}
  v492:bool = compare.eq(v490,v491)
  v493:u64 = select(v492,v448,v446)
  v494:u64 = const() {"value":37832}
  v495:u64 = int.add.wrap(v445,v494)
  v496:u64 = call(v441,v495) {"function":"qmodulef0_f20"}
  v497:u64 = call(v441,v449,v496) {"function":"qmodulet0_f15"}
  v498:bool = compare.eq(v497,v491)
  v499:u64 = select(v498,v448,v447)
  v500:u64 = call(v441,v448) {"function":"qmodulet0_f9"}
  jump b11(v440,v441,v445,v493,v499,v500)
block b37(v457:readbuf,v458:mutbuf)
  v485:u64 = const() {"value":18446744073709551615}
  ret(v485)
block b38(v471:readbuf,v472:mutbuf,v476:u64,v477:u64,v478:u64,v479:u64,v480:u64,v484:u64)
  v486:u64 = call(v472,v484) {"function":"qmodulet0_f9"}
  jump b34(v471,v472,v476,v477,v478,v479,v480,v486)
block b39(v505:readbuf,v506:mutbuf)
  v523:u64 = const() {"value":47}
  v524:u64 = call(v506,v523) {"function":"qmodulet0_f3"}
  ret(v524)
block b40(v514:readbuf,v515:mutbuf,v519:u64,v520:u64,v521:u64)
  v525:u64 = call(v515,v520) {"function":"qmodulet0_f8"}
  v526:u64 = call(v515,v525) {"function":"qmodulet0_f9"}
  v527:u64 = call(v515,v526) {"function":"qmodulet0_f9"}
  v528:u64 = const() {"value":37808}
  v529:u64 = int.add.wrap(v519,v528)
  v530:u64 = call(v515,v529) {"function":"qmodulef0_f20"}
  v531:u64 = call(v515,v526) {"function":"qmodulet0_f6"}
  v532:u64 = const() {"value":1}
  v533:bool = compare.ne(v531,v532)
  branch v533 b42(v514,v515,v519,v521,v527,v530,v533) b41(v514,v515,v519,v521,v526,v527,v530)
block b41(v534:readbuf,v535:mutbuf,v539:u64,v541:u64,v543:u64,v544:u64,v545:u64)
  v560:u64 = call(v535,v543) {"function":"qmodulet0_f8"}
  v561:u64 = call(v534,v535,v560) {"function":"qmodulet0_f42"}
  v562:bool = compare.ne(v561,v545)
  jump b42(v534,v535,v539,v541,v544,v545,v562)
block b42(v547:readbuf,v548:mutbuf,v552:u64,v554:u64,v557:u64,v558:u64,v559:bool)
  branch v559 b44(v547,v548,v552,v554,v557,v558,v559) b43(v547,v548,v552,v554,v557,v558)
block b43(v563:readbuf,v564:mutbuf,v568:u64,v570:u64,v573:u64,v574:u64)
  v589:u64 = call(v564,v573) {"function":"qmodulet0_f6"}
  v590:u64 = const() {"value":1}
  v591:bool = compare.ne(v589,v590)
  jump b44(v563,v564,v568,v570,v573,v574,v591)
block b44(v576:readbuf,v577:mutbuf,v581:u64,v583:u64,v586:u64,v587:u64,v588:bool)
  branch v588 b45(v576,v577) b46(v576,v577,v581,v583,v586,v587)
block b45(v592:readbuf,v593:mutbuf)
  v616:u64 = const() {"value":48}
  v617:u64 = call(v593,v616) {"function":"qmodulet0_f3"}
  ret(v617)
block b46(v604:readbuf,v605:mutbuf,v609:u64,v611:u64,v614:u64,v615:u64)
  v618:u64 = call(v605,v614) {"function":"qmodulet0_f8"}
  v619:u64 = call(v604,v605,v618) {"function":"qmodulet0_f42"}
  v620:u64 = call(v619) {"function":"qmodulec0_f17"}
  v621:u64 = call(v605,v620) {"function":"qmodulef0_f20"}
  v622:u64 = const() {"value":2}
  v623:bool = compare.ne(v621,v622)
  branch v623 b48(v604,v605,v609,v611,v615,v619,v620,v623) b47(v604,v605,v609,v611,v615,v619,v620)
block b47(v624:readbuf,v625:mutbuf,v629:u64,v631:u64,v635:u64,v636:u64,v637:u64)
  v654:u64 = const() {"value":37032}
  v655:u64 = int.add.wrap(v637,v654)
  v656:u64 = call(v625,v655) {"function":"qmodulef0_f20"}
  v657:u64 = const() {"value":2}
  v658:bool = compare.ne(v656,v657)
  jump b48(v624,v625,v629,v631,v635,v636,v637,v658)
block b48(v639:readbuf,v640:mutbuf,v644:u64,v646:u64,v650:u64,v651:u64,v652:u64,v653:bool)
  branch v653 b49(v639,v640) b50(v639,v640,v644,v646,v650,v651,v652)
block b49(v659:readbuf,v660:mutbuf)
  v687:u64 = const() {"value":49}
  v688:u64 = call(v660,v687) {"function":"qmodulet0_f3"}
  ret(v688)
block b50(v673:readbuf,v674:mutbuf,v678:u64,v680:u64,v684:u64,v685:u64,v686:u64)
  v689:u64 = const() {"value":0}
  jump b51(v673,v674,v678,v680,v684,v685,v686,v689,v689,v689)
block b51(v690:readbuf,v691:mutbuf,v695:u64,v697:u64,v701:u64,v702:u64,v703:u64,v704:u64,v705:u64,v706:u64)
  v707:u64 = const() {"value":2}
  v708:bool = compare.lt(v706,v707)
  branch v708 b52(v690,v691,v695,v697,v701,v702,v703,v704,v705,v706) b53(v690,v691,v697,v701,v702,v704,v705)
block b52(v709:readbuf,v710:mutbuf,v714:u64,v716:u64,v720:u64,v721:u64,v722:u64,v723:u64,v724:u64,v725:u64)
  v743:u64 = const() {"value":37040}
  v744:u64 = int.add.wrap(v722,v743)
  v745:u64 = const() {"value":24}
  v746:u64 = int.mul.wrap(v725,v745)
  v747:u64 = int.add.wrap(v744,v746)
  v748:u64 = const() {"value":16}
  v749:u64 = int.add.wrap(v747,v748)
  v750:u64 = call(v710,v749) {"function":"qmodulef0_f20"}
  v751:u64 = const() {"value":1}
  v752:bool = compare.ne(v750,v751)
  branch v752 b54(v709,v710) b55(v709,v710,v714,v716,v720,v721,v722,v723,v724,v725,v747)
block b53(v726:readbuf,v727:mutbuf,v733:u64,v737:u64,v738:u64,v740:u64,v741:u64)
  v1000:u64 = const() {"value":0}
  v1001:bool = compare.eq(v740,v1000)
  v1002:bool = compare.eq(v741,v1000)
  v1003:bool = bool.or(v1001,v1002)
  branch v1003 b65(v726,v727) b66(v726,v727,v733,v737,v738)
block b54(v753:readbuf,v754:mutbuf)
  v789:u64 = const() {"value":49}
  v790:u64 = call(v754,v789) {"function":"qmodulet0_f3"}
  ret(v790)
block b55(v771:readbuf,v772:mutbuf,v776:u64,v778:u64,v782:u64,v783:u64,v784:u64,v785:u64,v786:u64,v787:u64,v788:u64)
  v791:u64 = const() {"value":4272}
  v792:u64 = int.add.wrap(v784,v791)
  v793:u64 = const() {"value":8}
  v794:u64 = int.add.wrap(v788,v793)
  v795:u64 = call(v772,v794) {"function":"qmodulef0_f20"}
  v796:u64 = const() {"value":16}
  v797:u64 = int.mul.wrap(v795,v796)
  v798:u64 = int.add.wrap(v792,v797)
  v799:u64 = call(v772,v798) {"function":"qmodulef0_f20"}
  v800:u64 = call(v772,v788) {"function":"qmodulef0_f20"}
  v801:u64 = const() {"value":7}
  v802:u64 = const() {"value":29113321536775536}
  v803:u64 = const() {"value":0}
  v804:u64 = call(v772,v800,v801,v802,v803,v803) {"function":"qmodulet0_f14"}
  v805:u64 = const() {"value":1}
  v806:bool = compare.eq(v804,v805)
  branch v806 b56(v771,v772,v776,v778,v782,v783,v784,v785,v786,v787,v788,v799) b57(v771,v772,v776,v778,v782,v783,v784,v785,v786,v787,v788,v799,v806)
block b56(v807:readbuf,v808:mutbuf,v812:u64,v814:u64,v818:u64,v819:u64,v820:u64,v821:u64,v822:u64,v823:u64,v824:u64,v825:u64)
  v847:bool = compare.eq(v825,v818)
  jump b57(v807,v808,v812,v814,v818,v819,v820,v821,v822,v823,v824,v825,v847)
block b57(v827:readbuf,v828:mutbuf,v832:u64,v834:u64,v838:u64,v839:u64,v840:u64,v841:u64,v842:u64,v843:u64,v844:u64,v845:u64,v846:bool)
  branch v846 b58(v827,v828,v832,v834,v838,v839,v840,v842,v843) b59(v827,v828,v832,v834,v838,v839,v840,v841,v843,v844,v845)
block b58(v848:readbuf,v849:mutbuf,v853:u64,v855:u64,v859:u64,v860:u64,v861:u64,v863:u64,v864:u64)
  v886:u64 = const() {"value":1}
  jump b64(v848,v849,v853,v855,v859,v860,v861,v886,v863,v864)
block b59(v867:readbuf,v868:mutbuf,v872:u64,v874:u64,v878:u64,v879:u64,v880:u64,v881:u64,v883:u64,v884:u64,v885:u64)
  v887:u64 = call(v868,v884) {"function":"qmodulef0_f20"}
  v888:u64 = const() {"value":5}
  v889:u64 = const() {"value":521375147378}
  v890:u64 = const() {"value":0}
  v891:u64 = call(v868,v887,v888,v889,v890,v890) {"function":"qmodulet0_f14"}
  v892:u64 = const() {"value":1}
  v893:bool = compare.eq(v891,v892)
  branch v893 b60(v867,v868,v872,v874,v878,v879,v880,v881,v883,v885) b61(v867,v868,v872,v874,v878,v879,v880,v881,v883,v893)
block b60(v894:readbuf,v895:mutbuf,v899:u64,v901:u64,v905:u64,v906:u64,v907:u64,v908:u64,v910:u64,v912:u64)
  v934:u64 = const() {"value":37816}
  v935:u64 = int.add.wrap(v899,v934)
  v936:u64 = call(v895,v935) {"function":"qmodulef0_f20"}
  v937:bool = compare.eq(v912,v936)
  jump b61(v894,v895,v899,v901,v905,v906,v907,v908,v910,v937)
block b61(v914:readbuf,v915:mutbuf,v919:u64,v921:u64,v925:u64,v926:u64,v927:u64,v928:u64,v930:u64,v933:bool)
  branch v933 b62(v914,v915,v919,v921,v925,v926,v927,v928,v930) b63(v914,v915)
block b62(v938:readbuf,v939:mutbuf,v943:u64,v945:u64,v949:u64,v950:u64,v951:u64,v952:u64,v954:u64)
  v976:u64 = const() {"value":1}
  jump b64(v938,v939,v943,v945,v949,v950,v951,v952,v976,v954)
block b63(v957:readbuf,v958:mutbuf)
  v977:u64 = const() {"value":49}
  v978:u64 = call(v958,v977) {"function":"qmodulet0_f3"}
  ret(v978)
block b64(v979:readbuf,v980:mutbuf,v984:u64,v986:u64,v990:u64,v991:u64,v992:u64,v993:u64,v994:u64,v995:u64)
  v998:u64 = const() {"value":1}
  v999:u64 = int.add.wrap(v995,v998)
  jump b51(v979,v980,v984,v986,v990,v991,v992,v993,v994,v999)
block b65(v1004:readbuf,v1005:mutbuf)
  v1038:u64 = const() {"value":49}
  v1039:u64 = call(v1005,v1038) {"function":"qmodulet0_f3"}
  ret(v1039)
block b66(v1021:readbuf,v1022:mutbuf,v1028:u64,v1032:u64,v1033:u64)
  v1040:u64 = call(v1022,v1028) {"function":"qmodulet0_f8"}
  v1041:u64 = call(v1022,v1040) {"function":"qmodulet0_f9"}
  v1042:u64 = call(v1022,v1041) {"function":"qmodulet0_f9"}
  v1043:u64 = call(v1022,v1041) {"function":"qmodulet0_f6"}
  v1044:u64 = const() {"value":1}
  v1045:bool = compare.ne(v1043,v1044)
  branch v1045 b68(v1021,v1022,v1042,v1033,v1045) b67(v1021,v1022,v1041,v1042,v1032,v1033)
block b67(v1046:readbuf,v1047:mutbuf,v1055:u64,v1056:u64,v1057:u64,v1058:u64)
  v1082:u64 = call(v1047,v1055) {"function":"qmodulet0_f8"}
  v1083:u64 = call(v1046,v1047,v1082) {"function":"qmodulet0_f42"}
  v1084:bool = compare.ne(v1083,v1057)
  jump b68(v1046,v1047,v1056,v1058,v1084)
block b68(v1064:readbuf,v1065:mutbuf,v1074:u64,v1076:u64,v1081:bool)
  branch v1081 b70(v1064,v1065,v1076,v1081) b69(v1064,v1065,v1074,v1076)
block b69(v1085:readbuf,v1086:mutbuf,v1095:u64,v1097:u64)
  v1121:u64 = call(v1086,v1095) {"function":"qmodulet0_f6"}
  v1122:u64 = const() {"value":0}
  v1123:bool = compare.ne(v1121,v1122)
  jump b70(v1085,v1086,v1097,v1123)
block b70(v1103:readbuf,v1104:mutbuf,v1115:u64,v1120:bool)
  branch v1120 b71(v1103,v1104) b72(v1103,v1104,v1115)
block b71(v1124:readbuf,v1125:mutbuf)
  v1158:u64 = const() {"value":50}
  v1159:u64 = call(v1125,v1158) {"function":"qmodulet0_f3"}
  ret(v1159)
block b72(v1141:readbuf,v1142:mutbuf,v1153:u64)
  ret(v1153)
end
fn qmodulet0_f47(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":1}
  v4:u64 = const() {"value":512}
  v5:u64 = bit.or(v3,v4)
  v6:u64 = const() {"value":524288}
  v7:u64 = bit.or(v5,v6)
  v8:u64 = const() {"value":1048576}
  v9:u64 = call(v1,v2,v8) {"function":"qmodulet0_f11"}
  v10:u64 = const() {"value":18446744073709551615}
  v11:bool = compare.ne(v9,v10)
  v12:u64 = bit.or(v7,v8)
  v13:u64 = select(v11,v12,v7)
  v14:u64 = call(v1,v2,v4) {"function":"qmodulet0_f11"}
  v15:u64 = call(v1,v2,v6) {"function":"qmodulet0_f11"}
  v16:u64 = call(v1,v2,v13) {"function":"qmodulet0_f12"}
  v17:u64 = const() {"value":0}
  v18:bool = compare.eq(v16,v17)
  branch v18 b2(v0,v1,v14,v15,v18) b1(v0,v1,v14,v15)
block b1(v19:readbuf,v20:mutbuf,v23:u64,v24:u64)
  v33:u64 = call(v20,v23) {"function":"qmodulet0_f5"}
  v34:u64 = const() {"value":5}
  v35:bool = compare.ne(v33,v34)
  jump b2(v19,v20,v23,v24,v35)
block b2(v26:readbuf,v27:mutbuf,v30:u64,v31:u64,v32:bool)
  branch v32 b4(v26,v27,v30,v31,v32) b3(v26,v27,v30,v31)
block b3(v36:readbuf,v37:mutbuf,v40:u64,v41:u64)
  v50:u64 = call(v37,v41) {"function":"qmodulet0_f5"}
  v51:u64 = const() {"value":5}
  v52:bool = compare.ne(v50,v51)
  jump b4(v36,v37,v40,v41,v52)
block b4(v43:readbuf,v44:mutbuf,v47:u64,v48:u64,v49:bool)
  branch v49 b5(v43,v44) b6(v43,v44,v47,v48)
block b5(v53:readbuf,v54:mutbuf)
  v65:u64 = const() {"value":0}
  ret(v65)
block b6(v59:readbuf,v60:mutbuf,v63:u64,v64:u64)
  v66:u64 = const() {"value":132710400}
  v67:u64 = const() {"value":1048576}
  v68:u64 = const() {"value":0}
  v69:usize = int.cast(v66) {"mode":"wrap"}
  v70:usize = int.cast(v67) {"mode":"wrap"}
  v71:u8 = int.cast(v68) {"mode":"wrap"}
  _ = buffer.fill_range(v60,v69,v70,v71)
  v72:u64 = call(v60,v63) {"function":"qmodulet0_f8"}
  jump b7(v59,v60,v64,v72)
block b7(v73:readbuf,v74:mutbuf,v78:u64,v79:u64)
  v80:u64 = const() {"value":18446744073709551615}
  v81:bool = compare.ne(v79,v80)
  branch v81 b8(v73,v74,v78,v79) b9(v73,v74,v78)
block b8(v82:readbuf,v83:mutbuf,v87:u64,v88:u64)
  v96:u64 = call(v83,v88) {"function":"qmodulet0_f5"}
  v97:u64 = const() {"value":5}
  v98:bool = compare.ne(v96,v97)
  branch v98 b11(v82,v83,v87,v88,v98) b10(v82,v83,v87,v88)
block b9(v89:readbuf,v90:mutbuf,v94:u64)
  v308:u64 = call(v90,v94) {"function":"qmodulet0_f8"}
  jump b27(v89,v90,v308)
block b10(v99:readbuf,v100:mutbuf,v104:u64,v105:u64)
  v115:u64 = call(v100,v105) {"function":"qmodulet0_f6"}
  v116:u64 = const() {"value":2}
  v117:bool = compare.ne(v115,v116)
  jump b11(v99,v100,v104,v105,v117)
block b11(v107:readbuf,v108:mutbuf,v112:u64,v113:u64,v114:bool)
  branch v114 b12(v107,v108) b13(v107,v108,v112,v113)
block b12(v118:readbuf,v119:mutbuf)
  v132:u64 = const() {"value":0}
  ret(v132)
block b13(v125:readbuf,v126:mutbuf,v130:u64,v131:u64)
  v133:u64 = call(v126,v131) {"function":"qmodulet0_f8"}
  v134:u64 = call(v126,v133) {"function":"qmodulet0_f17"}
  v135:u64 = const() {"value":0}
  v136:bool = compare.eq(v134,v135)
  branch v136 b14(v125,v126) b15(v125,v126,v130,v131,v133)
block b14(v137:readbuf,v138:mutbuf)
  v153:u64 = const() {"value":0}
  ret(v153)
block b15(v145:readbuf,v146:mutbuf,v150:u64,v151:u64,v152:u64)
  v154:u64 = call(v146,v152) {"function":"qmodulet0_f9"}
  v155:u64 = call(v145,v146,v154) {"function":"qmodulet0_f42"}
  v156:u64 = const() {"value":0}
  v157:bool = compare.eq(v155,v156)
  branch v157 b17(v145,v146,v150,v151,v152,v155,v157) b16(v145,v146,v150,v151,v152,v155)
block b16(v158:readbuf,v159:mutbuf,v163:u64,v164:u64,v165:u64,v166:u64)
  v178:u64 = const() {"value":100663296}
  v179:u64 = const() {"value":16}
  v180:u64 = int.add.wrap(v178,v179)
  v181:u64 = call(v159,v180) {"function":"qmodulef0_f20"}
  v182:bool = compare.gt(v166,v181)
  jump b17(v158,v159,v163,v164,v165,v166,v182)
block b17(v168:readbuf,v169:mutbuf,v173:u64,v174:u64,v175:u64,v176:u64,v177:bool)
  branch v177 b19(v168,v169,v173,v174,v175,v177) b18(v168,v169,v173,v174,v175,v176)
block b18(v183:readbuf,v184:mutbuf,v188:u64,v189:u64,v190:u64,v191:u64)
  v203:u64 = call(v191) {"function":"qmodulec0_f17"}
  v204:u64 = const() {"value":37872}
  v205:u64 = int.add.wrap(v203,v204)
  v206:u64 = call(v184,v205) {"function":"qmodulef0_f20"}
  v207:u64 = const() {"value":1}
  v208:bool = compare.ne(v206,v207)
  jump b19(v183,v184,v188,v189,v190,v208)
block b19(v193:readbuf,v194:mutbuf,v198:u64,v199:u64,v200:u64,v202:bool)
  branch v202 b20(v193,v194) b21(v193,v194,v198,v199,v200)
block b20(v209:readbuf,v210:mutbuf)
  v227:u64 = const() {"value":0}
  ret(v227)
block b21(v218:readbuf,v219:mutbuf,v223:u64,v224:u64,v225:u64)
  v228:u64 = call(v219,v225) {"function":"qmodulet0_f54"}
  v229:u64 = const() {"value":131071}
  v230:u64 = bit.and(v228,v229)
  jump b22(v218,v219,v223,v224,v225,v230)
block b22(v231:readbuf,v232:mutbuf,v236:u64,v237:u64,v238:u64,v240:u64)
  v241:u64 = const() {"value":132710400}
  v242:u64 = const() {"value":8}
  v243:u64 = int.mul.wrap(v240,v242)
  v244:u64 = int.add.wrap(v241,v243)
  v245:u64 = call(v232,v244) {"function":"qmodulef0_f20"}
  v246:u64 = const() {"value":0}
  v247:bool = compare.ne(v245,v246)
  branch v247 b23(v231,v232,v236,v237,v238,v240) b24(v231,v232,v236,v237,v240)
block b23(v248:readbuf,v249:mutbuf,v253:u64,v254:u64,v255:u64,v257:u64)
  v268:u64 = const() {"value":132710400}
  v269:u64 = const() {"value":8}
  v270:u64 = int.mul.wrap(v257,v269)
  v271:u64 = int.add.wrap(v268,v270)
  v272:u64 = call(v249,v271) {"function":"qmodulef0_f20"}
  v273:u64 = call(v249,v272) {"function":"qmodulet0_f8"}
  v274:u64 = call(v249,v255,v273) {"function":"qmodulet0_f15"}
  v275:u64 = const() {"value":1}
  v276:bool = compare.eq(v274,v275)
  branch v276 b25(v248,v249) b26(v248,v249,v253,v254,v255,v257)
block b24(v258:readbuf,v259:mutbuf,v263:u64,v264:u64,v267:u64)
  v302:u64 = const() {"value":132710400}
  v303:u64 = const() {"value":8}
  v304:u64 = int.mul.wrap(v267,v303)
  v305:u64 = int.add.wrap(v302,v304)
  v306:u64 = call(v259,v305,v264) {"function":"qmodulef0_f21"}
  v307:u64 = call(v259,v264) {"function":"qmodulet0_f9"}
  jump b7(v258,v259,v263,v307)
block b25(v277:readbuf,v278:mutbuf)
  v297:u64 = const() {"value":0}
  ret(v297)
block b26(v287:readbuf,v288:mutbuf,v292:u64,v293:u64,v294:u64,v296:u64)
  v298:u64 = const() {"value":1}
  v299:u64 = int.add.wrap(v296,v298)
  v300:u64 = const() {"value":131071}
  v301:u64 = bit.and(v299,v300)
  jump b22(v287,v288,v292,v293,v294,v301)
block b27(v309:readbuf,v310:mutbuf,v315:u64)
  v316:u64 = const() {"value":18446744073709551615}
  v317:bool = compare.ne(v315,v316)
  branch v317 b28(v309,v310,v315) b29(v309,v310)
block b28(v318:readbuf,v319:mutbuf,v324:u64)
  v332:u64 = call(v318,v319,v324) {"function":"qmodulet0_f42"}
  v333:u64 = const() {"value":0}
  v334:bool = compare.eq(v332,v333)
  branch v334 b31(v318,v319,v324,v332,v334) b30(v318,v319,v324,v332)
block b29(v325:readbuf,v326:mutbuf)
  v400:u64 = const() {"value":1}
  ret(v400)
block b30(v335:readbuf,v336:mutbuf,v341:u64,v342:u64)
  v353:u64 = const() {"value":100663296}
  v354:u64 = const() {"value":16}
  v355:u64 = int.add.wrap(v353,v354)
  v356:u64 = call(v336,v355) {"function":"qmodulef0_f20"}
  v357:bool = compare.gt(v342,v356)
  jump b31(v335,v336,v341,v342,v357)
block b31(v344:readbuf,v345:mutbuf,v350:u64,v351:u64,v352:bool)
  branch v352 b33(v344,v345,v350,v352) b32(v344,v345,v350,v351)
block b32(v358:readbuf,v359:mutbuf,v364:u64,v365:u64)
  v376:u64 = call(v365) {"function":"qmodulec0_f17"}
  v377:u64 = const() {"value":37872}
  v378:u64 = int.add.wrap(v376,v377)
  v379:u64 = call(v359,v378) {"function":"qmodulef0_f20"}
  v380:u64 = const() {"value":1}
  v381:bool = compare.ne(v379,v380)
  jump b33(v358,v359,v364,v381)
block b33(v367:readbuf,v368:mutbuf,v373:u64,v375:bool)
  branch v375 b34(v367,v368) b35(v367,v368,v373)
block b34(v382:readbuf,v383:mutbuf)
  v398:u64 = const() {"value":0}
  ret(v398)
block b35(v390:readbuf,v391:mutbuf,v396:u64)
  v399:u64 = call(v391,v396) {"function":"qmodulet0_f9"}
  jump b27(v390,v391,v399)
end
fn qmodulet0_f48(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = call(v1,v2) {"function":"qmodulet0_f54"}
  v4:u64 = const() {"value":131071}
  v5:u64 = bit.and(v3,v4)
  v6:u64 = const() {"value":132710400}
  v7:u64 = const() {"value":8}
  v8:u64 = int.mul.wrap(v5,v7)
  v9:u64 = int.add.wrap(v6,v8)
  v10:u64 = call(v1,v9) {"function":"qmodulef0_f20"}
  jump b1(v0,v1,v2,v5,v10)
block b1(v11:readbuf,v12:mutbuf,v13:u64,v14:u64,v15:u64)
  v16:u64 = const() {"value":0}
  v17:bool = compare.ne(v15,v16)
  branch v17 b2(v11,v12,v13,v14,v15) b3(v11,v12)
block b2(v18:readbuf,v19:mutbuf,v20:u64,v21:u64,v22:u64)
  v28:u64 = call(v19,v22) {"function":"qmodulet0_f8"}
  v29:u64 = call(v19,v20,v28) {"function":"qmodulet0_f15"}
  v30:u64 = const() {"value":1}
  v31:bool = compare.eq(v29,v30)
  branch v31 b4(v18,v19,v28) b5(v18,v19,v20,v21)
block b3(v23:readbuf,v24:mutbuf)
  v55:u64 = const() {"value":0}
  ret(v55)
block b4(v32:readbuf,v33:mutbuf,v37:u64)
  v44:u64 = call(v33,v37) {"function":"qmodulet0_f9"}
  v45:u64 = call(v32,v33,v44) {"function":"qmodulet0_f42"}
  ret(v45)
block b5(v38:readbuf,v39:mutbuf,v40:u64,v41:u64)
  v46:u64 = const() {"value":1}
  v47:u64 = int.add.wrap(v41,v46)
  v48:u64 = const() {"value":131071}
  v49:u64 = bit.and(v47,v48)
  v50:u64 = const() {"value":132710400}
  v51:u64 = const() {"value":8}
  v52:u64 = int.mul.wrap(v49,v51)
  v53:u64 = int.add.wrap(v50,v52)
  v54:u64 = call(v39,v53) {"function":"qmodulef0_f20"}
  jump b1(v38,v39,v40,v49,v54)
end
fn qmodulet0_f49(v0:readbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":100663296}
  v5:u64 = const() {"value":176}
  v6:u64 = int.add.wrap(v4,v5)
  v7:u64 = const() {"value":18446744073709551615}
  v8:u64 = call(v1,v6,v7) {"function":"qmodulef0_f21"}
  v9:u64 = const() {"value":184}
  v10:u64 = int.add.wrap(v4,v9)
  v11:u64 = const() {"value":0}
  v12:u64 = call(v1,v10,v11) {"function":"qmodulef0_f21"}
  v13:u64 = call(v2) {"function":"qmodulec0_f17"}
  v14:u64 = const() {"value":37848}
  v15:u64 = int.add.wrap(v13,v14)
  v16:u64 = call(v1,v15) {"function":"qmodulef0_f20"}
  v17:bool = compare.eq(v16,v11)
  branch v17 b1(v0,v1,v3) b2(v0,v1,v2,v3)
block b1(v18:readbuf,v19:mutbuf,v21:u64)
  v26:u64 = const() {"value":18446744073709551615}
  v27:bool = compare.ne(v21,v26)
  branch v27 b3(v18,v19,v21) b4(v18,v19,v27)
block b2(v22:readbuf,v23:mutbuf,v24:u64,v25:u64)
  v52:u64 = const() {"value":2097152}
  v53:u64 = const() {"value":1024}
  v54:u64 = bit.or(v52,v53)
  v55:u64 = call(v23,v25,v54) {"function":"qmodulet0_f12"}
  v56:u64 = const() {"value":0}
  v57:bool = compare.eq(v55,v56)
  branch v57 b7(v22,v23) b8(v22,v23,v24,v25)
block b3(v28:readbuf,v29:mutbuf,v31:u64)
  v38:u64 = call(v29,v31) {"function":"qmodulet0_f5"}
  v39:u64 = const() {"value":0}
  v40:bool = compare.ne(v38,v39)
  jump b4(v28,v29,v40)
block b4(v33:readbuf,v34:mutbuf,v37:bool)
  branch v37 b5(v33,v34) b6(v33,v34)
block b5(v41:readbuf,v42:mutbuf)
  v49:u64 = const() {"value":38}
  v50:u64 = call(v42,v49) {"function":"qmodulet0_f3"}
  ret(v50)
block b6(v45:readbuf,v46:mutbuf)
  v51:u64 = const() {"value":1}
  ret(v51)
block b7(v58:readbuf,v59:mutbuf)
  v66:u64 = const() {"value":1}
  v67:u64 = call(v59,v66) {"function":"qmodulet0_f3"}
  ret(v67)
block b8(v62:readbuf,v63:mutbuf,v64:u64,v65:u64)
  v68:u64 = const() {"value":2097152}
  v69:u64 = call(v63,v65,v68) {"function":"qmodulet0_f11"}
  v70:u64 = call(v63,v69) {"function":"qmodulet0_f17"}
  v71:u64 = const() {"value":0}
  v72:bool = compare.eq(v70,v71)
  branch v72 b9(v62,v63) b10(v62,v63,v64,v65,v69)
block b9(v73:readbuf,v74:mutbuf)
  v83:u64 = const() {"value":0}
  ret(v83)
block b10(v78:readbuf,v79:mutbuf,v80:u64,v81:u64,v82:u64)
  v84:u64 = call(v78,v79,v82) {"function":"qmodulet0_f48"}
  v85:u64 = const() {"value":0}
  v86:bool = compare.eq(v84,v85)
  branch v86 b11(v78,v79) b12(v78,v79,v80,v81,v82,v84)
block b11(v87:readbuf,v88:mutbuf)
  v99:u64 = const() {"value":39}
  v100:u64 = call(v88,v99) {"function":"qmodulet0_f3"}
  ret(v100)
block b12(v93:readbuf,v94:mutbuf,v95:u64,v96:u64,v97:u64,v98:u64)
  v101:u64 = call(v98) {"function":"qmodulec0_f17"}
  v102:u64 = call(v94,v101) {"function":"qmodulef0_f20"}
  v103:u64 = const() {"value":1}
  v104:bool = compare.gt(v102,v103)
  branch v104 b14(v93,v94,v95,v96,v97,v98,v104) b13(v93,v94,v95,v96,v97,v98,v101)
block b13(v105:readbuf,v106:mutbuf,v107:u64,v108:u64,v109:u64,v110:u64,v111:u64)
  v121:u64 = const() {"value":37856}
  v122:u64 = int.add.wrap(v111,v121)
  v123:u64 = call(v106,v122) {"function":"qmodulef0_f20"}
  v124:u64 = const() {"value":0}
  v125:bool = compare.ne(v123,v124)
  jump b14(v105,v106,v107,v108,v109,v110,v125)
block b14(v113:readbuf,v114:mutbuf,v115:u64,v116:u64,v117:u64,v118:u64,v120:bool)
  branch v120 b15(v113,v114) b16(v113,v114,v115,v116,v117,v118)
block b15(v126:readbuf,v127:mutbuf)
  v140:u64 = const() {"value":40}
  v141:u64 = call(v127,v140) {"function":"qmodulet0_f3"}
  ret(v141)
block b16(v133:readbuf,v134:mutbuf,v135:u64,v136:u64,v137:u64,v138:u64)
  v142:u64 = const() {"value":1024}
  v143:u64 = call(v134,v136,v142) {"function":"qmodulet0_f11"}
  v144:u64 = call(v134,v143) {"function":"qmodulet0_f5"}
  v145:u64 = const() {"value":5}
  v146:bool = compare.ne(v144,v145)
  branch v146 b18(v133,v134,v135,v137,v138,v143,v146) b17(v133,v134,v135,v137,v138,v143)
block b17(v147:readbuf,v148:mutbuf,v149:u64,v151:u64,v152:u64,v154:u64)
  v165:u64 = call(v148,v154) {"function":"qmodulet0_f6"}
  v166:u64 = const() {"value":32}
  v167:bool = compare.gt(v165,v166)
  jump b18(v147,v148,v149,v151,v152,v154,v167)
block b18(v156:readbuf,v157:mutbuf,v158:u64,v160:u64,v161:u64,v163:u64,v164:bool)
  branch v164 b19(v156,v157) b20(v156,v157,v158,v160,v161,v163)
block b19(v168:readbuf,v169:mutbuf)
  v184:u64 = const() {"value":41}
  v185:u64 = call(v169,v184) {"function":"qmodulet0_f3"}
  ret(v185)
block b20(v176:readbuf,v177:mutbuf,v178:u64,v180:u64,v181:u64,v183:u64)
  v186:u64 = const() {"value":0}
  v187:u64 = call(v177,v183) {"function":"qmodulet0_f8"}
  jump b21(v176,v177,v178,v180,v181,v186,v187)
block b21(v188:readbuf,v189:mutbuf,v190:u64,v192:u64,v193:u64,v196:u64,v197:u64)
  v198:u64 = const() {"value":18446744073709551615}
  v199:bool = compare.ne(v197,v198)
  branch v199 b22(v188,v189,v190,v192,v193,v196,v197) b23(v188,v189,v190,v192,v193,v196)
block b22(v200:readbuf,v201:mutbuf,v202:u64,v204:u64,v205:u64,v208:u64,v209:u64)
  v220:u64 = call(v201,v209) {"function":"qmodulet0_f17"}
  v221:u64 = const() {"value":0}
  v222:bool = compare.eq(v220,v221)
  branch v222 b24(v200,v201) b25(v200,v201,v202,v204,v205,v208,v209)
block b23(v210:readbuf,v211:mutbuf,v212:u64,v214:u64,v215:u64,v218:u64)
  v428:u64 = const() {"value":14}
  v429:bool = compare.ne(v215,v428)
  v430:u64 = const() {"value":15}
  v431:bool = compare.ne(v215,v430)
  v432:bool = bool.and(v429,v431)
  v433:bool = compare.eq(v212,v430)
  v434:bool = bool.and(v433,v431)
  v435:bool = bool.or(v432,v434)
  branch v435 b38(v210,v211) b39(v210,v211,v214,v218)
block b24(v223:readbuf,v224:mutbuf)
  v243:u64 = const() {"value":0}
  ret(v243)
block b25(v233:readbuf,v234:mutbuf,v235:u64,v237:u64,v238:u64,v241:u64,v242:u64)
  v244:u64 = call(v238) {"function":"qmodulec0_f17"}
  v245:u64 = call(v234,v244) {"function":"qmodulef0_f20"}
  v246:u64 = const() {"value":1}
  v247:bool = compare.ne(v245,v246)
  branch v247 b26(v233,v234) b27(v233,v234,v235,v237,v238,v244,v241,v242)
block b26(v248:readbuf,v249:mutbuf)
  v268:u64 = const() {"value":42}
  v269:u64 = call(v249,v268) {"function":"qmodulet0_f3"}
  ret(v269)
block b27(v258:readbuf,v259:mutbuf,v260:u64,v262:u64,v263:u64,v264:u64,v266:u64,v267:u64)
  v270:u64 = const() {"value":0}
  jump b28(v258,v259,v260,v262,v263,v264,v266,v267,v270,v270)
block b28(v271:readbuf,v272:mutbuf,v273:u64,v275:u64,v276:u64,v277:u64,v279:u64,v280:u64,v281:u64,v282:u64)
  v283:u64 = const() {"value":4256}
  v284:u64 = int.add.wrap(v277,v283)
  v285:u64 = call(v272,v284) {"function":"qmodulef0_f20"}
  v286:bool = compare.lt(v281,v285)
  branch v286 b29(v271,v272,v273,v275,v276,v277,v279,v280,v281,v282) b30(v271,v272,v273,v275,v276,v277,v279,v280,v281,v282,v286)
block b29(v287:readbuf,v288:mutbuf,v289:u64,v291:u64,v292:u64,v293:u64,v295:u64,v296:u64,v297:u64,v298:u64)
  v313:u64 = const() {"value":0}
  v314:bool = compare.eq(v298,v313)
  jump b30(v287,v288,v289,v291,v292,v293,v295,v296,v297,v298,v314)
block b30(v300:readbuf,v301:mutbuf,v302:u64,v304:u64,v305:u64,v306:u64,v308:u64,v309:u64,v310:u64,v311:u64,v312:bool)
  branch v312 b31(v300,v301,v302,v304,v305,v306,v308,v309,v310,v311) b32(v300,v301,v302,v304,v305,v308,v309,v311)
block b31(v315:readbuf,v316:mutbuf,v317:u64,v319:u64,v320:u64,v321:u64,v323:u64,v324:u64,v325:u64,v326:u64)
  v339:u64 = const() {"value":4272}
  v340:u64 = int.add.wrap(v321,v339)
  v341:u64 = const() {"value":16}
  v342:u64 = int.mul.wrap(v325,v341)
  v343:u64 = int.add.wrap(v340,v342)
  v344:u64 = call(v316,v343) {"function":"qmodulef0_f20"}
  v345:u64 = const() {"value":4264}
  v346:u64 = int.add.wrap(v321,v345)
  v347:u64 = int.add.wrap(v346,v342)
  v348:u64 = call(v316,v347) {"function":"qmodulef0_f20"}
  v349:u64 = call(v316,v324,v348) {"function":"qmodulet0_f15"}
  v350:u64 = const() {"value":1}
  v351:bool = compare.eq(v349,v350)
  branch v351 b33(v315,v316,v317,v319,v321,v323,v324,v325,v344) b34(v315,v316,v317,v319,v320,v321,v323,v324,v325,v326,v344)
block b32(v327:readbuf,v328:mutbuf,v329:u64,v331:u64,v332:u64,v335:u64,v336:u64,v338:u64)
  v399:u64 = const() {"value":0}
  v400:bool = compare.eq(v338,v399)
  branch v400 b36(v327,v328) b37(v327,v328,v329,v331,v332,v335,v336)
block b33(v352:readbuf,v353:mutbuf,v354:u64,v356:u64,v358:u64,v360:u64,v361:u64,v362:u64,v364:u64)
  v378:u64 = const() {"value":1}
  jump b35(v352,v353,v354,v356,v364,v358,v360,v361,v362,v378)
block b34(v365:readbuf,v366:mutbuf,v367:u64,v369:u64,v370:u64,v371:u64,v373:u64,v374:u64,v375:u64,v376:u64,v377:u64)
  v379:u64 = call(v377) {"function":"qmodulec0_f17"}
  v380:u64 = const() {"value":152}
  v381:u64 = int.add.wrap(v379,v380)
  v382:u64 = call(v366,v381) {"function":"qmodulef0_f20"}
  v383:u64 = int.add.wrap(v373,v382)
  jump b35(v365,v366,v367,v369,v370,v371,v383,v374,v375,v376)
block b35(v384:readbuf,v385:mutbuf,v386:u64,v388:u64,v389:u64,v390:u64,v392:u64,v393:u64,v394:u64,v395:u64)
  v397:u64 = const() {"value":1}
  v398:u64 = int.add.wrap(v394,v397)
  jump b28(v384,v385,v386,v388,v389,v390,v392,v393,v398,v395)
block b36(v401:readbuf,v402:mutbuf)
  v425:u64 = const() {"value":43}
  v426:u64 = call(v402,v425) {"function":"qmodulet0_f3"}
  ret(v426)
block b37(v413:readbuf,v414:mutbuf,v415:u64,v417:u64,v418:u64,v421:u64,v422:u64)
  v427:u64 = call(v414,v422) {"function":"qmodulet0_f9"}
  jump b21(v413,v414,v415,v417,v418,v421,v427)
block b38(v436:readbuf,v437:mutbuf)
  v456:u64 = const() {"value":44}
  v457:u64 = call(v437,v456) {"function":"qmodulet0_f3"}
  ret(v457)
block b39(v446:readbuf,v447:mutbuf,v450:u64,v454:u64)
  v458:u64 = const() {"value":100663296}
  v459:u64 = const() {"value":176}
  v460:u64 = int.add.wrap(v458,v459)
  v461:u64 = call(v447,v460,v450) {"function":"qmodulef0_f21"}
  v462:u64 = const() {"value":184}
  v463:u64 = int.add.wrap(v458,v462)
  v464:u64 = call(v447,v463,v454) {"function":"qmodulef0_f21"}
  v465:u64 = const() {"value":1}
  ret(v465)
end
fn qmodulet0_f50(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":524288}
  v5:u64 = call(v2,v3,v4) {"function":"qmodulet0_f11"}
  v6:u64 = const() {"value":1048576}
  v7:u64 = call(v2,v3,v6) {"function":"qmodulet0_f11"}
  v8:u64 = const() {"value":18446744073709551615}
  v9:bool = compare.ne(v7,v8)
  branch v9 b1(v0,v1,v2,v5,v7) b2(v0,v1,v2,v5,v7,v9)
block b1(v10:readbuf,v11:mutbuf,v12:mutbuf,v14:u64,v15:u64)
  v24:u64 = call(v12,v15) {"function":"qmodulet0_f5"}
  v25:u64 = const() {"value":5}
  v26:bool = compare.ne(v24,v25)
  branch v26 b2(v10,v11,v12,v14,v15,v26) b3(v10,v11,v12,v14,v15)
block b2(v17:readbuf,v18:mutbuf,v19:mutbuf,v21:u64,v22:u64,v23:bool)
  branch v23 b5(v17,v18,v19,v21,v22) b7(v17,v18,v19,v21,v22)
block b3(v27:readbuf,v28:mutbuf,v29:mutbuf,v31:u64,v32:u64)
  v43:u64 = call(v29,v32) {"function":"qmodulet0_f6"}
  v44:u64 = call(v29,v31) {"function":"qmodulet0_f6"}
  v45:bool = compare.ne(v43,v44)
  jump b2(v27,v28,v29,v31,v32,v45)
block b5(v46:readbuf,v47:mutbuf,v48:mutbuf,v50:u64,v51:u64)
  v58:u64 = const() {"value":37}
  v59:u64 = call(v48,v58) {"function":"qmodulet0_f3"}
  jump b7(v46,v47,v48,v50,v51)
block b7(v60:readbuf,v61:mutbuf,v62:mutbuf,v64:u64,v65:u64)
  v66:u64 = const() {"value":100663296}
  v67:u64 = const() {"value":136}
  v68:u64 = int.add.wrap(v66,v67)
  v69:u64 = const() {"value":64}
  v70:u64 = call(v62,v68,v69) {"function":"qmodulef0_f21"}
  v71:u64 = const() {"value":144}
  v72:u64 = int.add.wrap(v66,v71)
  v73:u64 = const() {"value":0}
  v74:u64 = call(v62,v72,v73) {"function":"qmodulef0_f21"}
  v75:u64 = const() {"value":12}
  v76:u64 = const() {"value":7956003919315804795}
  v77:u64 = const() {"value":1530536563}
  v78:u64 = call(v61,v62,v75,v76,v77,v73) {"function":"qmodulet0_f67"}
  v79:u64 = call(v62,v64) {"function":"qmodulet0_f8"}
  v80:u64 = call(v62,v65) {"function":"qmodulet0_f8"}
  jump b8(v60,v61,v62,v79,v80,v73)
block b8(v81:readbuf,v82:mutbuf,v83:mutbuf,v87:u64,v88:u64,v89:u64)
  v90:u64 = const() {"value":18446744073709551615}
  v91:bool = compare.ne(v87,v90)
  branch v91 b9(v81,v82,v83,v87,v88,v89) b10(v81,v82,v83,v87,v88,v89,v91)
block b9(v92:readbuf,v93:mutbuf,v94:mutbuf,v98:u64,v99:u64,v100:u64)
  v112:u64 = call(v94) {"function":"qmodulet0_f2"}
  v113:u64 = const() {"value":0}
  v114:bool = compare.eq(v112,v113)
  jump b10(v92,v93,v94,v98,v99,v100,v114)
block b10(v102:readbuf,v103:mutbuf,v104:mutbuf,v108:u64,v109:u64,v110:u64,v111:bool)
  branch v111 b11(v102,v103,v104,v108,v109,v110) b12(v102,v103,v104,v110)
block b11(v115:readbuf,v116:mutbuf,v117:mutbuf,v121:u64,v122:u64,v123:u64)
  v133:u64 = call(v115,v117,v121) {"function":"qmodulet0_f42"}
  v134:u64 = call(v115,v117,v133,v122) {"function":"qmodulet0_f49"}
  v135:u64 = call(v117) {"function":"qmodulet0_f2"}
  v136:u64 = const() {"value":0}
  v137:bool = compare.eq(v135,v136)
  branch v137 b13(v115,v116,v117,v121,v122,v123) b21(v115,v116,v117,v121,v122,v123)
block b12(v124:readbuf,v125:mutbuf,v126:mutbuf,v132:u64)
  v252:u64 = call(v126) {"function":"qmodulet0_f2"}
  v253:u64 = const() {"value":0}
  v254:bool = compare.ne(v252,v253)
  branch v254 b22(v124,v125,v126) b24(v124,v125,v126,v132)
block b13(v138:readbuf,v139:mutbuf,v140:mutbuf,v144:u64,v145:u64,v146:u64)
  v156:u64 = const() {"value":0}
  v157:bool = compare.ne(v146,v156)
  branch v157 b15(v138,v139,v140,v144,v145,v146) b17(v138,v139,v140,v144,v145,v146)
block b15(v158:readbuf,v159:mutbuf,v160:mutbuf,v164:u64,v165:u64,v166:u64)
  v176:u64 = const() {"value":44}
  v177:u64 = call(v159,v160,v176) {"function":"qmodulet0_f66"}
  jump b17(v158,v159,v160,v164,v165,v166)
block b17(v178:readbuf,v179:mutbuf,v180:mutbuf,v184:u64,v185:u64,v186:u64)
  v187:u64 = const() {"value":100663296}
  v188:u64 = const() {"value":176}
  v189:u64 = int.add.wrap(v187,v188)
  v190:u64 = call(v180,v189) {"function":"qmodulef0_f20"}
  v191:u64 = const() {"value":18446744073709551615}
  v192:bool = compare.eq(v190,v191)
  branch v192 b18(v178,v179,v180,v184,v185,v186) b19(v178,v179,v180,v184,v185,v186,v190)
block b18(v193:readbuf,v194:mutbuf,v195:mutbuf,v199:u64,v200:u64,v201:u64)
  v213:u64 = const() {"value":4}
  v214:u64 = const() {"value":1819047278}
  v215:u64 = const() {"value":0}
  v216:u64 = call(v194,v195,v213,v214,v215,v215) {"function":"qmodulet0_f67"}
  jump b20(v193,v194,v195,v199,v200,v201)
block b19(v203:readbuf,v204:mutbuf,v205:mutbuf,v209:u64,v210:u64,v211:u64,v212:u64)
  v217:u64 = const() {"value":91}
  v218:u64 = call(v204,v205,v217) {"function":"qmodulet0_f66"}
  v219:u64 = call(v204,v205,v212) {"function":"qmodulet0_f68"}
  v220:u64 = const() {"value":44}
  v221:u64 = call(v204,v205,v220) {"function":"qmodulet0_f66"}
  v222:u64 = const() {"value":100663296}
  v223:u64 = const() {"value":184}
  v224:u64 = int.add.wrap(v222,v223)
  v225:u64 = call(v205,v224) {"function":"qmodulef0_f20"}
  v226:u64 = call(v204,v205,v225) {"function":"qmodulet0_f69"}
  v227:u64 = const() {"value":93}
  v228:u64 = call(v204,v205,v227) {"function":"qmodulet0_f66"}
  jump b20(v203,v204,v205,v209,v210,v211)
block b20(v229:readbuf,v230:mutbuf,v231:mutbuf,v235:u64,v236:u64,v237:u64)
  v239:u64 = const() {"value":1}
  v240:u64 = int.add.wrap(v237,v239)
  jump b21(v229,v230,v231,v235,v236,v240)
block b21(v241:readbuf,v242:mutbuf,v243:mutbuf,v247:u64,v248:u64,v249:u64)
  v250:u64 = call(v243,v247) {"function":"qmodulet0_f9"}
  v251:u64 = call(v243,v248) {"function":"qmodulet0_f9"}
  jump b8(v241,v242,v243,v250,v251,v249)
block b22(v255:readbuf,v256:mutbuf,v257:mutbuf)
  v273:u64 = const() {"value":100663296}
  v274:u64 = const() {"value":136}
  v275:u64 = int.add.wrap(v273,v274)
  v276:u64 = const() {"value":64}
  v277:u64 = call(v257,v275,v276) {"function":"qmodulef0_f21"}
  v278:u64 = const() {"value":0}
  v279:u64 = const() {"value":12}
  v280:u64 = const() {"value":7956003919315804795}
  v281:u64 = const() {"value":1530536563}
  v282:u64 = call(v256,v257,v279,v280,v281,v278) {"function":"qmodulet0_f67"}
  jump b24(v255,v256,v257,v278)
block b24(v283:readbuf,v284:mutbuf,v285:mutbuf,v291:u64)
  v292:u64 = const() {"value":2}
  v293:u64 = const() {"value":32093}
  v294:u64 = const() {"value":0}
  v295:u64 = call(v284,v285,v292,v293,v294,v294) {"function":"qmodulet0_f67"}
  v296:u64 = const() {"value":100663296}
  v297:u64 = const() {"value":144}
  v298:u64 = int.add.wrap(v296,v297)
  v299:u64 = call(v285,v298) {"function":"qmodulef0_f20"}
  v300:bool = compare.ne(v299,v294)
  branch v300 b25(v283,v284,v285) b26(v283,v284,v285,v291)
block b25(v301:readbuf,v302:mutbuf,v303:mutbuf)
  v319:u64 = const() {"value":4294967280}
  v320:u32 = int.cast(v319) {"mode":"wrap"}
  ret(v320)
block b26(v310:readbuf,v311:mutbuf,v312:mutbuf,v318:u64)
  v321:u64 = const() {"value":0}
  v322:u64 = const() {"value":3544423407275821384}
  v323:u64 = call(v311,v321,v322) {"function":"qmodulef0_f21"}
  v324:u64 = const() {"value":8}
  v325:u64 = call(v312) {"function":"qmodulet0_f2"}
  v326:u64 = call(v311,v324,v325) {"function":"qmodulef0_f21"}
  v327:u64 = const() {"value":16}
  v328:u64 = call(v311,v327,v318) {"function":"qmodulef0_f21"}
  v329:u64 = const() {"value":24}
  v330:u64 = const() {"value":100663296}
  v331:u64 = const() {"value":136}
  v332:u64 = int.add.wrap(v330,v331)
  v333:u64 = call(v312,v332) {"function":"qmodulef0_f20"}
  v334:u64 = const() {"value":64}
  v335:u64 = int.sub.wrap(v333,v334)
  v336:u64 = call(v311,v329,v335) {"function":"qmodulef0_f21"}
  v337:u64 = const() {"value":32}
  v338:u64 = int.add.wrap(v330,v329)
  v339:u64 = call(v312,v338) {"function":"qmodulef0_f20"}
  v340:u64 = call(v311,v337,v339) {"function":"qmodulef0_f21"}
  v341:u64 = const() {"value":40}
  v342:u64 = int.add.wrap(v330,v327)
  v343:u64 = call(v312,v342) {"function":"qmodulef0_f20"}
  v344:u64 = int.sub.wrap(v343,v327)
  v345:u64 = call(v312,v338) {"function":"qmodulef0_f20"}
  v346:u64 = int.sub.wrap(v344,v345)
  v347:u64 = call(v311,v341,v346) {"function":"qmodulef0_f21"}
  v348:u64 = const() {"value":48}
  v349:u64 = int.add.wrap(v330,v337)
  v350:u64 = call(v312,v349) {"function":"qmodulef0_f20"}
  v351:u64 = call(v311,v348,v350) {"function":"qmodulef0_f21"}
  v352:u64 = const() {"value":56}
  v353:u64 = call(v311,v352,v321) {"function":"qmodulef0_f21"}
  v354:u64 = call(v312,v332) {"function":"qmodulef0_f20"}
  v355:u32 = int.cast(v354) {"mode":"wrap"}
  ret(v355)
end
fn qmodulet0_f51(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":100663296}
  v2:u64 = const() {"value":32}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = call(v0,v3) {"function":"qmodulef0_f20"}
  v5:u64 = const() {"value":1}
  v6:u64 = int.add.wrap(v4,v5)
  v7:u64 = call(v0,v3,v6) {"function":"qmodulef0_f21"}
  v8:u64 = const() {"value":32768}
  v9:bool = compare.gt(v6,v8)
  branch v9 b1(v0) b2(v0)
block b1(v10:mutbuf)
  v14:u64 = const() {"value":25}
  v15:u64 = call(v10,v14) {"function":"qmodulet0_f3"}
  ret(v15)
block b2(v12:mutbuf)
  v16:u64 = const() {"value":1}
  ret(v16)
end
fn qmodulet0_f52(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":1}
  v4:u64 = const() {"value":132120576}
  v5:u64 = call(v0,v4,v1) {"function":"qmodulef0_f21"}
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v4,v6)
  v8:u64 = const() {"value":0}
  v9:u64 = call(v0,v7,v8) {"function":"qmodulef0_f21"}
  jump b1(v0,v2,v3)
block b1(v10:mutbuf,v12:u64,v13:u64)
  v14:u64 = const() {"value":0}
  v15:bool = compare.ne(v13,v14)
  branch v15 b2(v10,v12,v13) b3(v10,v12,v13,v15)
block b2(v16:mutbuf,v18:u64,v19:u64)
  v26:u64 = call(v16) {"function":"qmodulet0_f2"}
  v27:u64 = const() {"value":0}
  v28:bool = compare.eq(v26,v27)
  jump b3(v16,v18,v19,v28)
block b3(v21:mutbuf,v23:u64,v24:u64,v25:bool)
  branch v25 b4(v21,v23,v24) b5(v21)
block b4(v29:mutbuf,v31:u64,v32:u64)
  v37:u64 = const() {"value":132120576}
  v38:u64 = const() {"value":1}
  v39:u64 = int.sub.wrap(v32,v38)
  v40:u64 = const() {"value":24}
  v41:u64 = int.mul.wrap(v39,v40)
  v42:u64 = int.add.wrap(v37,v41)
  v43:u64 = call(v29,v42) {"function":"qmodulef0_f20"}
  v44:u64 = const() {"value":8}
  v45:u64 = int.add.wrap(v42,v44)
  v46:u64 = call(v29,v45) {"function":"qmodulef0_f20"}
  v47:u64 = const() {"value":0}
  v48:bool = compare.eq(v46,v47)
  branch v48 b6(v29,v31,v32,v42,v43) b7(v29,v31,v32,v42)
block b5(v33:mutbuf)
  v198:u64 = const() {"value":0}
  ret(v198)
block b6(v49:mutbuf,v51:u64,v52:u64,v53:u64,v54:u64)
  v61:u64 = call(v49) {"function":"qmodulet0_f51"}
  v62:u64 = const() {"value":0}
  v63:bool = compare.eq(v61,v62)
  branch v63 b8(v49) b9(v49,v51,v52,v53,v54)
block b7(v55:mutbuf,v57:u64,v58:u64,v59:u64)
  v151:u64 = const() {"value":16}
  v152:u64 = int.add.wrap(v59,v151)
  v153:u64 = call(v55,v152) {"function":"qmodulef0_f20"}
  v154:u64 = const() {"value":18446744073709551615}
  v155:bool = compare.eq(v153,v154)
  branch v155 b18(v55,v57,v58) b19(v55,v57,v58,v59,v153)
block b8(v64:mutbuf)
  v76:u64 = const() {"value":0}
  ret(v76)
block b9(v70:mutbuf,v72:u64,v73:u64,v74:u64,v75:u64)
  v77:u64 = call(v70,v75) {"function":"qmodulet0_f5"}
  v78:u64 = const() {"value":4}
  v79:bool = compare.eq(v77,v78)
  branch v79 b10(v70,v72,v73,v75) b11(v70,v72,v73,v74,v75)
block b10(v80:mutbuf,v82:u64,v83:u64,v85:u64)
  v92:u64 = call(v80,v82,v85) {"function":"qmodulet0_f16"}
  v93:u64 = const() {"value":1}
  v94:bool = compare.eq(v92,v93)
  branch v94 b12(v80) b13(v80,v82,v83)
block b11(v86:mutbuf,v88:u64,v89:u64,v90:u64,v91:u64)
  v110:u64 = const() {"value":262144}
  v111:u64 = call(v86,v91,v110) {"function":"qmodulet0_f11"}
  v112:u64 = const() {"value":18446744073709551615}
  v113:bool = compare.ne(v111,v112)
  branch v113 b14(v86,v88,v89,v90,v91) b15(v86,v88,v89,v90,v91)
block b12(v95:mutbuf)
  v107:u64 = const() {"value":1}
  ret(v107)
block b13(v101:mutbuf,v103:u64,v104:u64)
  v108:u64 = const() {"value":1}
  v109:u64 = int.sub.wrap(v104,v108)
  jump b1(v101,v103,v109)
block b14(v114:mutbuf,v116:u64,v117:u64,v118:u64,v119:u64)
  v126:u64 = const() {"value":262144}
  v127:u64 = call(v114,v119,v126) {"function":"qmodulet0_f11"}
  v128:u64 = call(v114,v118,v127) {"function":"qmodulef0_f21"}
  jump b1(v114,v116,v117)
block b15(v120:mutbuf,v122:u64,v123:u64,v124:u64,v125:u64)
  v129:u64 = const() {"value":8}
  v130:u64 = int.add.wrap(v124,v129)
  v131:u64 = const() {"value":1}
  v132:u64 = call(v120,v130,v131) {"function":"qmodulef0_f21"}
  v133:u64 = const() {"value":16}
  v134:u64 = int.add.wrap(v124,v133)
  v135:u64 = const() {"value":131072}
  v136:u64 = call(v120,v125,v135) {"function":"qmodulet0_f11"}
  v137:u64 = call(v120,v136) {"function":"qmodulet0_f8"}
  v138:u64 = call(v120,v134,v137) {"function":"qmodulef0_f21"}
  jump b1(v120,v122,v123)
block b18(v156:mutbuf,v158:u64,v159:u64)
  v170:u64 = const() {"value":1}
  v171:u64 = int.sub.wrap(v159,v170)
  jump b1(v156,v158,v171)
block b19(v163:mutbuf,v165:u64,v166:u64,v167:u64,v169:u64)
  v172:u64 = const() {"value":16}
  v173:u64 = int.add.wrap(v167,v172)
  v174:u64 = call(v163,v169) {"function":"qmodulet0_f9"}
  v175:u64 = call(v163,v173,v174) {"function":"qmodulef0_f21"}
  v176:u64 = const() {"value":24}
  v177:u64 = int.add.wrap(v167,v176)
  v178:u64 = call(v163,v177,v169) {"function":"qmodulef0_f21"}
  v179:u64 = const() {"value":32}
  v180:u64 = int.add.wrap(v167,v179)
  v181:u64 = const() {"value":0}
  v182:u64 = call(v163,v180,v181) {"function":"qmodulef0_f21"}
  v183:u64 = const() {"value":1}
  v184:u64 = int.add.wrap(v166,v183)
  jump b1(v163,v165,v184)
end
fn qmodulet0_f53(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":0}
  v4:bool = compare.eq(v1,v3)
  branch v4 b1(v0) b2(v0,v1,v2)
block b1(v5:mutbuf)
  v11:u64 = const() {"value":0}
  ret(v11)
block b2(v8:mutbuf,v9:u64,v10:u64)
  v12:u64 = call(v8,v9) {"function":"qmodulef0_f20"}
  v13:u64 = call(v8,v12) {"function":"qmodulet0_f8"}
  v14:u64 = const() {"value":1}
  jump b3(v8,v10,v13,v14)
block b3(v15:mutbuf,v17:u64,v18:u64,v19:u64)
  v20:u64 = const() {"value":18446744073709551615}
  v21:bool = compare.ne(v18,v20)
  branch v21 b4(v15,v17,v18,v19) b5(v15)
block b4(v22:mutbuf,v24:u64,v25:u64,v26:u64)
  v32:u64 = call(v22,v25,v24) {"function":"qmodulet0_f15"}
  v33:u64 = const() {"value":1}
  v34:bool = compare.eq(v32,v33)
  branch v34 b6(v22,v26) b7(v22,v24,v25,v26)
block b5(v27:mutbuf)
  v48:u64 = const() {"value":0}
  ret(v48)
block b6(v35:mutbuf,v39:u64)
  ret(v39)
block b7(v40:mutbuf,v42:u64,v43:u64,v44:u64)
  v45:u64 = call(v40,v43) {"function":"qmodulet0_f9"}
  v46:u64 = const() {"value":1}
  v47:u64 = int.add.wrap(v44,v46)
  jump b3(v40,v42,v45,v47)
end
fn qmodulet0_f54(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":1469598103934665603}
  v3:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3)
block b1(v4:mutbuf,v5:u64,v6:u64,v7:u64)
  v8:u64 = call(v4,v5) {"function":"qmodulet0_f6"}
  v9:bool = compare.lt(v7,v8)
  branch v9 b2(v4,v5,v6,v7) b3(v4,v6)
block b2(v10:mutbuf,v11:u64,v12:u64,v13:u64)
  v18:u64 = call(v10,v11) {"function":"qmodulet0_f7"}
  v19:u64 = int.add.wrap(v18,v13)
  v20:usize = int.cast(v19) {"mode":"wrap"}
  v21:u8 = buffer.load(v10,v20)
  v22:u64 = int.cast(v21) {"mode":"wrap"}
  v23:u64 = bit.xor(v12,v22)
  v24:u64 = const() {"value":1099511628211}
  v25:u64 = int.mul.wrap(v23,v24)
  v26:u64 = const() {"value":1}
  v27:u64 = int.add.wrap(v13,v26)
  jump b1(v10,v11,v25,v27)
block b3(v14:mutbuf,v16:u64)
  ret(v16)
end
fn qmodulet0_f55(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":1099511628211}
  v6:u64 = int.mul.wrap(v1,v5)
  v7:u64 = const() {"value":18446744073709551615}
  v8:bool = compare.ne(v2,v7)
  branch v8 b1(v0,v1,v2,v3,v4,v6) b3(v0,v1,v2,v3,v4,v6)
block b1(v9:mutbuf,v10:u64,v11:u64,v12:u64,v13:u64,v14:u64)
  v21:u64 = call(v9,v11) {"function":"qmodulet0_f54"}
  v22:u64 = bit.xor(v14,v21)
  jump b3(v9,v10,v11,v12,v13,v22)
block b3(v23:mutbuf,v24:u64,v25:u64,v26:u64,v27:u64,v28:u64)
  v29:u64 = const() {"value":0}
  jump b4(v23,v24,v25,v26,v27,v28,v29)
block b4(v30:mutbuf,v31:u64,v32:u64,v33:u64,v34:u64,v35:u64,v36:u64)
  v37:bool = compare.lt(v36,v33)
  branch v37 b5(v30,v31,v32,v33,v34,v35,v36) b6(v30,v31,v32,v33,v34,v35)
block b5(v38:mutbuf,v39:u64,v40:u64,v41:u64,v42:u64,v43:u64,v44:u64)
  v52:u64 = const() {"value":8}
  v53:u64 = int.mul.wrap(v44,v52)
  v54:u64 = int.add.wrap(v42,v53)
  v55:u64 = call(v38,v54) {"function":"qmodulef0_f20"}
  v56:u64 = const() {"value":4}
  v57:bool = compare.eq(v39,v56)
  v58:u64 = const() {"value":0}
  v59:bool = compare.gt(v44,v58)
  v60:bool = bool.and(v57,v59)
  branch v60 b7(v38,v39,v40,v41,v42,v43,v44,v55) b9(v38,v39,v40,v41,v42,v43,v44,v55)
block b6(v45:mutbuf,v46:u64,v47:u64,v48:u64,v49:u64,v50:u64)
  v91:u64 = const() {"value":65535}
  v92:u64 = bit.and(v50,v91)
  v93:u64 = const() {"value":111149056}
  v94:u64 = const() {"value":8}
  v95:u64 = int.mul.wrap(v92,v94)
  v96:u64 = int.add.wrap(v93,v95)
  v97:u64 = call(v45,v96) {"function":"qmodulef0_f20"}
  jump b10(v45,v46,v47,v48,v49,v50,v92,v97)
block b7(v61:mutbuf,v62:u64,v63:u64,v64:u64,v65:u64,v66:u64,v67:u64,v68:u64)
  v77:u64 = call(v61,v68) {"function":"qmodulet0_f54"}
  jump b9(v61,v62,v63,v64,v65,v66,v67,v77)
block b9(v78:mutbuf,v79:u64,v80:u64,v81:u64,v82:u64,v83:u64,v84:u64,v85:u64)
  v86:u64 = bit.xor(v83,v85)
  v87:u64 = const() {"value":1099511628211}
  v88:u64 = int.mul.wrap(v86,v87)
  v89:u64 = const() {"value":1}
  v90:u64 = int.add.wrap(v84,v89)
  jump b4(v78,v79,v80,v81,v82,v88,v90)
block b10(v98:mutbuf,v99:u64,v100:u64,v101:u64,v102:u64,v103:u64,v105:u64,v106:u64)
  v107:u64 = const() {"value":0}
  v108:bool = compare.ne(v106,v107)
  branch v108 b11(v98,v99,v100,v101,v102,v103,v105,v106) b12(v98,v99,v100,v101,v102,v103,v105)
block b11(v109:mutbuf,v110:u64,v111:u64,v112:u64,v113:u64,v114:u64,v116:u64,v117:u64)
  v127:u64 = call(v109,v117) {"function":"qmodulef0_f20"}
  v128:bool = compare.eq(v127,v110)
  branch v128 b13(v109,v110,v111,v112,v113,v114,v116,v117) b14(v109,v110,v111,v112,v113,v114,v116,v117,v128)
block b12(v118:mutbuf,v119:u64,v120:u64,v121:u64,v122:u64,v123:u64,v125:u64)
  v357:u64 = const() {"value":100663296}
  v358:u64 = const() {"value":96}
  v359:u64 = int.add.wrap(v357,v358)
  v360:u64 = call(v118,v359) {"function":"qmodulef0_f20"}
  v361:u64 = const() {"value":32}
  v362:u64 = int.add.wrap(v360,v361)
  v363:u64 = const() {"value":8}
  v364:u64 = int.mul.wrap(v121,v363)
  v365:u64 = int.add.wrap(v362,v364)
  v366:u64 = const() {"value":160}
  v367:u64 = int.add.wrap(v357,v366)
  v368:u64 = call(v118,v367) {"function":"qmodulef0_f20"}
  v369:bool = compare.gt(v365,v368)
  branch v369 b30(v118) b31(v118,v119,v120,v121,v122,v123,v125,v360)
block b13(v129:mutbuf,v130:u64,v131:u64,v132:u64,v133:u64,v134:u64,v136:u64,v137:u64)
  v149:u64 = const() {"value":16}
  v150:u64 = int.add.wrap(v137,v149)
  v151:u64 = call(v129,v150) {"function":"qmodulef0_f20"}
  v152:bool = compare.eq(v151,v132)
  jump b14(v129,v130,v131,v132,v133,v134,v136,v137,v152)
block b14(v139:mutbuf,v140:u64,v141:u64,v142:u64,v143:u64,v144:u64,v146:u64,v147:u64,v148:bool)
  branch v148 b15(v139,v140,v141,v142,v143,v144,v146,v147) b16(v139,v140,v141,v142,v143,v144,v146,v147,v148)
block b15(v153:mutbuf,v154:u64,v155:u64,v156:u64,v157:u64,v158:u64,v160:u64,v161:u64)
  v173:u64 = const() {"value":24}
  v174:u64 = int.add.wrap(v161,v173)
  v175:u64 = call(v153,v174) {"function":"qmodulef0_f20"}
  v176:bool = compare.eq(v175,v158)
  jump b16(v153,v154,v155,v156,v157,v158,v160,v161,v176)
block b16(v163:mutbuf,v164:u64,v165:u64,v166:u64,v167:u64,v168:u64,v170:u64,v171:u64,v172:bool)
  branch v172 b17(v163,v164,v165,v166,v167,v168,v170,v171) b29(v163,v164,v165,v166,v167,v168,v170)
block b17(v177:mutbuf,v178:u64,v179:u64,v180:u64,v181:u64,v182:u64,v184:u64,v185:u64)
  v195:u64 = const() {"value":1}
  v196:u64 = const() {"value":18446744073709551615}
  v197:bool = compare.ne(v179,v196)
  branch v197 b19(v177,v178,v179,v180,v181,v182,v184,v185,v195) b20(v177,v178,v179,v180,v181,v182,v184,v185,v195,v197)
block b19(v198:mutbuf,v199:u64,v200:u64,v201:u64,v202:u64,v203:u64,v205:u64,v206:u64,v207:u64)
  v220:u64 = const() {"value":8}
  v221:u64 = int.add.wrap(v206,v220)
  v222:u64 = call(v198,v221) {"function":"qmodulef0_f20"}
  v223:u64 = call(v198,v222,v200) {"function":"qmodulet0_f15"}
  v224:u64 = const() {"value":0}
  v225:bool = compare.eq(v223,v224)
  jump b20(v198,v199,v200,v201,v202,v203,v205,v206,v207,v225)
block b20(v209:mutbuf,v210:u64,v211:u64,v212:u64,v213:u64,v214:u64,v216:u64,v217:u64,v218:u64,v219:bool)
  v226:u64 = const() {"value":0}
  v227:u64 = select(v219,v226,v218)
  jump b21(v209,v210,v211,v212,v213,v214,v226,v216,v217,v227)
block b21(v228:mutbuf,v229:u64,v230:u64,v231:u64,v232:u64,v233:u64,v234:u64,v235:u64,v236:u64,v237:u64)
  v238:bool = compare.lt(v234,v231)
  v239:u64 = const() {"value":1}
  v240:bool = compare.eq(v237,v239)
  v241:bool = bool.and(v238,v240)
  branch v241 b22(v228,v229,v230,v231,v232,v233,v234,v235,v236,v237) b23(v228,v229,v230,v231,v232,v233,v235,v236,v237)
block b22(v242:mutbuf,v243:u64,v244:u64,v245:u64,v246:u64,v247:u64,v248:u64,v249:u64,v250:u64,v251:u64)
  v262:u64 = const() {"value":32}
  v263:u64 = int.add.wrap(v250,v262)
  v264:u64 = const() {"value":8}
  v265:u64 = int.mul.wrap(v248,v264)
  v266:u64 = int.add.wrap(v263,v265)
  v267:u64 = call(v242,v266) {"function":"qmodulef0_f20"}
  v268:u64 = int.add.wrap(v246,v265)
  v269:u64 = call(v242,v268) {"function":"qmodulef0_f20"}
  v270:u64 = const() {"value":4}
  v271:bool = compare.eq(v243,v270)
  v272:u64 = const() {"value":0}
  v273:bool = compare.gt(v248,v272)
  v274:bool = bool.and(v271,v273)
  branch v274 b24(v242,v243,v244,v245,v246,v247,v248,v249,v250,v267,v269) b25(v242,v243,v244,v245,v246,v247,v248,v249,v250,v251,v267,v269)
block b23(v252:mutbuf,v253:u64,v254:u64,v255:u64,v256:u64,v257:u64,v259:u64,v260:u64,v261:u64)
  v317:u64 = const() {"value":1}
  v318:bool = compare.eq(v261,v317)
  branch v318 b27(v252,v260) b29(v252,v253,v254,v255,v256,v257,v259)
block b24(v275:mutbuf,v276:u64,v277:u64,v278:u64,v279:u64,v280:u64,v281:u64,v282:u64,v283:u64,v285:u64,v286:u64)
  v299:u64 = call(v275,v285,v286) {"function":"qmodulet0_f15"}
  jump b26(v275,v276,v277,v278,v279,v280,v281,v282,v283,v299)
block b25(v287:mutbuf,v288:u64,v289:u64,v290:u64,v291:u64,v292:u64,v293:u64,v294:u64,v295:u64,v296:u64,v297:u64,v298:u64)
  v300:bool = compare.ne(v297,v298)
  v301:u64 = const() {"value":0}
  v302:u64 = select(v300,v301,v296)
  jump b26(v287,v288,v289,v290,v291,v292,v293,v294,v295,v302)
block b26(v303:mutbuf,v304:u64,v305:u64,v306:u64,v307:u64,v308:u64,v309:u64,v310:u64,v311:u64,v312:u64)
  v315:u64 = const() {"value":1}
  v316:u64 = int.add.wrap(v309,v315)
  jump b21(v303,v304,v305,v306,v307,v308,v316,v310,v311,v312)
block b27(v319:mutbuf,v327:u64)
  ret(v327)
block b29(v339:mutbuf,v340:u64,v341:u64,v342:u64,v343:u64,v344:u64,v346:u64)
  v348:u64 = const() {"value":1}
  v349:u64 = int.add.wrap(v346,v348)
  v350:u64 = const() {"value":65535}
  v351:u64 = bit.and(v349,v350)
  v352:u64 = const() {"value":111149056}
  v353:u64 = const() {"value":8}
  v354:u64 = int.mul.wrap(v351,v353)
  v355:u64 = int.add.wrap(v352,v354)
  v356:u64 = call(v339,v355) {"function":"qmodulef0_f20"}
  jump b10(v339,v340,v341,v342,v343,v344,v351,v356)
block b30(v370:mutbuf)
  v390:u64 = const() {"value":25}
  v391:u64 = call(v370,v390) {"function":"qmodulet0_f3"}
  ret(v391)
block b31(v380:mutbuf,v381:u64,v382:u64,v383:u64,v384:u64,v385:u64,v387:u64,v389:u64)
  v392:u64 = call(v380,v389,v381) {"function":"qmodulef0_f21"}
  v393:u64 = const() {"value":8}
  v394:u64 = int.add.wrap(v389,v393)
  v395:u64 = call(v380,v394,v382) {"function":"qmodulef0_f21"}
  v396:u64 = const() {"value":16}
  v397:u64 = int.add.wrap(v389,v396)
  v398:u64 = call(v380,v397,v383) {"function":"qmodulef0_f21"}
  v399:u64 = const() {"value":24}
  v400:u64 = int.add.wrap(v389,v399)
  v401:u64 = call(v380,v400,v385) {"function":"qmodulef0_f21"}
  v402:u64 = const() {"value":0}
  jump b32(v380,v383,v384,v402,v387,v389)
block b32(v403:mutbuf,v406:u64,v407:u64,v409:u64,v410:u64,v412:u64)
  v413:bool = compare.lt(v409,v406)
  branch v413 b33(v403,v406,v407,v409,v410,v412) b34(v403,v406,v410,v412)
block b33(v414:mutbuf,v417:u64,v418:u64,v420:u64,v421:u64,v423:u64)
  v434:u64 = const() {"value":32}
  v435:u64 = int.add.wrap(v423,v434)
  v436:u64 = const() {"value":8}
  v437:u64 = int.mul.wrap(v420,v436)
  v438:u64 = int.add.wrap(v435,v437)
  v439:u64 = int.add.wrap(v418,v437)
  v440:u64 = call(v414,v439) {"function":"qmodulef0_f20"}
  v441:u64 = call(v414,v438,v440) {"function":"qmodulef0_f21"}
  v442:u64 = const() {"value":1}
  v443:u64 = int.add.wrap(v420,v442)
  jump b32(v414,v417,v418,v443,v421,v423)
block b34(v424:mutbuf,v427:u64,v431:u64,v433:u64)
  v444:u64 = const() {"value":100663296}
  v445:u64 = const() {"value":96}
  v446:u64 = int.add.wrap(v444,v445)
  v447:u64 = const() {"value":32}
  v448:u64 = int.add.wrap(v433,v447)
  v449:u64 = const() {"value":8}
  v450:u64 = int.mul.wrap(v427,v449)
  v451:u64 = int.add.wrap(v448,v450)
  v452:u64 = call(v424,v446,v451) {"function":"qmodulef0_f21"}
  v453:u64 = const() {"value":111149056}
  v454:u64 = int.mul.wrap(v431,v449)
  v455:u64 = int.add.wrap(v453,v454)
  v456:u64 = call(v424,v455,v433) {"function":"qmodulef0_f21"}
  ret(v433)
end
fn qmodulet0_f56(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64)
  v5:u64 = call(v0,v1,v2) {"function":"qmodulef0_f21"}
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v1,v6)
  v8:u64 = call(v0,v7,v3) {"function":"qmodulef0_f21"}
  v9:u64 = const() {"value":16}
  v10:u64 = int.add.wrap(v1,v9)
  v11:u64 = call(v0,v10,v4) {"function":"qmodulef0_f21"}
  v12:u64 = const() {"value":24}
  v13:u64 = int.add.wrap(v1,v12)
  v14:u64 = const() {"value":0}
  v15:u64 = call(v0,v13,v14) {"function":"qmodulef0_f21"}
  v16:u64 = const() {"value":56}
  v17:u64 = int.add.wrap(v1,v16)
  v18:u64 = call(v0,v17,v14) {"function":"qmodulef0_f21"}
  ret(v14)
end
fn qmodulet0_f57(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":132251648}
  v4:u64 = const() {"value":0}
  v5:u64 = call(v0,v3,v1,v2,v4) {"function":"qmodulet0_f56"}
  v6:u64 = const() {"value":1}
  jump b1(v0,v6)
block b1(v7:mutbuf,v10:u64)
  v11:u64 = const() {"value":0}
  v12:bool = compare.ne(v10,v11)
  branch v12 b2(v7,v10) b3(v7,v10,v12)
block b2(v13:mutbuf,v16:u64)
  v23:u64 = call(v13) {"function":"qmodulet0_f2"}
  v24:u64 = const() {"value":0}
  v25:bool = compare.eq(v23,v24)
  jump b3(v13,v16,v25)
block b3(v18:mutbuf,v21:u64,v22:bool)
  branch v22 b4(v18,v21) b5(v18)
block b4(v26:mutbuf,v29:u64)
  v34:u64 = const() {"value":132251648}
  v35:u64 = const() {"value":1}
  v36:u64 = int.sub.wrap(v29,v35)
  v37:u64 = const() {"value":640}
  v38:u64 = int.mul.wrap(v36,v37)
  v39:u64 = int.add.wrap(v34,v38)
  v40:u64 = const() {"value":24}
  v41:u64 = int.add.wrap(v39,v40)
  v42:u64 = call(v26,v41) {"function":"qmodulef0_f20"}
  v43:u64 = const() {"value":0}
  v44:bool = compare.eq(v42,v43)
  branch v44 b6(v26,v29,v39) b7(v26,v29,v39,v42,v43)
block b5(v30:mutbuf)
  v306:u64 = call(v30) {"function":"qmodulet0_f2"}
  v307:u64 = const() {"value":0}
  v308:bool = compare.ne(v306,v307)
  branch v308 b27(v30) b28(v30)
block b6(v45:mutbuf,v48:u64,v49:u64)
  v59:u64 = call(v45,v49) {"function":"qmodulet0_f58"}
  jump b23(v45,v48,v59)
block b7(v52:mutbuf,v55:u64,v56:u64,v57:u64,v58:u64)
  v60:u64 = const() {"value":1}
  v61:bool = compare.eq(v57,v60)
  branch v61 b8(v52,v55,v56,v58) b9(v52,v55,v56,v57,v58)
block b8(v62:mutbuf,v65:u64,v66:u64,v68:u64)
  v76:u64 = const() {"value":48}
  v77:u64 = int.add.wrap(v66,v76)
  v78:u64 = call(v62,v77) {"function":"qmodulef0_f20"}
  v79:u64 = const() {"value":18446744073709551615}
  v80:bool = compare.eq(v78,v79)
  branch v80 b10(v62,v65,v66,v68) b11(v62,v65,v66,v78)
block b9(v69:mutbuf,v72:u64,v73:u64,v74:u64,v75:u64)
  v138:u64 = const() {"value":2}
  v139:bool = compare.eq(v74,v138)
  branch v139 b13(v69,v72,v73) b14(v69,v72,v73,v74,v75)
block b10(v81:mutbuf,v84:u64,v85:u64,v87:u64)
  v97:u64 = const() {"value":3}
  v98:u64 = const() {"value":40}
  v99:u64 = int.add.wrap(v85,v98)
  v100:u64 = call(v81,v99) {"function":"qmodulef0_f20"}
  v101:u64 = const() {"value":56}
  v102:u64 = int.add.wrap(v85,v101)
  v103:u64 = call(v81,v102) {"function":"qmodulef0_f20"}
  v104:u64 = const() {"value":96}
  v105:u64 = int.add.wrap(v85,v104)
  v106:u64 = call(v81,v97,v100,v103,v105) {"function":"qmodulet0_f55"}
  v107:u64 = const() {"value":100663296}
  v108:u64 = const() {"value":120}
  v109:u64 = int.add.wrap(v107,v108)
  v110:u64 = call(v81,v109,v106) {"function":"qmodulef0_f21"}
  jump b23(v81,v84,v87)
block b11(v89:mutbuf,v92:u64,v93:u64,v96:u64)
  v111:u64 = const() {"value":48}
  v112:u64 = int.add.wrap(v93,v111)
  v113:u64 = call(v89,v96) {"function":"qmodulet0_f9"}
  v114:u64 = call(v89,v112,v113) {"function":"qmodulef0_f21"}
  v115:u64 = const() {"value":24}
  v116:u64 = int.add.wrap(v93,v115)
  v117:u64 = const() {"value":2}
  v118:u64 = call(v89,v116,v117) {"function":"qmodulef0_f21"}
  v119:u64 = const() {"value":640}
  v120:u64 = int.add.wrap(v93,v119)
  v121:u64 = const() {"value":8}
  v122:u64 = int.add.wrap(v93,v121)
  v123:u64 = call(v89,v122) {"function":"qmodulef0_f20"}
  v124:u64 = const() {"value":16}
  v125:u64 = int.add.wrap(v93,v124)
  v126:u64 = call(v89,v125) {"function":"qmodulef0_f20"}
  v127:u64 = const() {"value":1}
  v128:u64 = int.add.wrap(v126,v127)
  v129:u64 = call(v89,v120,v96,v123,v128) {"function":"qmodulet0_f56"}
  jump b23(v89,v92,v117)
block b13(v140:mutbuf,v143:u64,v144:u64)
  v154:u64 = const() {"value":56}
  v155:u64 = int.add.wrap(v144,v154)
  v156:u64 = call(v140,v155) {"function":"qmodulef0_f20"}
  v157:u64 = const() {"value":96}
  v158:u64 = int.add.wrap(v144,v157)
  v159:u64 = const() {"value":8}
  v160:u64 = int.mul.wrap(v156,v159)
  v161:u64 = int.add.wrap(v158,v160)
  v162:u64 = const() {"value":100663296}
  v163:u64 = const() {"value":120}
  v164:u64 = int.add.wrap(v162,v163)
  v165:u64 = call(v140,v164) {"function":"qmodulef0_f20"}
  v166:u64 = call(v140,v161,v165) {"function":"qmodulef0_f21"}
  v167:u64 = const() {"value":1}
  v168:u64 = int.add.wrap(v156,v167)
  v169:u64 = call(v140,v155,v168) {"function":"qmodulef0_f21"}
  v170:u64 = const() {"value":24}
  v171:u64 = int.add.wrap(v144,v170)
  v172:u64 = call(v140,v171,v167) {"function":"qmodulef0_f21"}
  jump b23(v140,v143,v167)
block b14(v147:mutbuf,v150:u64,v151:u64,v152:u64,v153:u64)
  v173:u64 = const() {"value":4}
  v174:bool = compare.eq(v152,v173)
  branch v174 b15(v147,v150,v151,v153) b23(v147,v150,v153)
block b15(v175:mutbuf,v178:u64,v179:u64,v181:u64)
  v189:u64 = const() {"value":96}
  v190:u64 = int.add.wrap(v179,v189)
  v191:u64 = const() {"value":100663296}
  v192:u64 = const() {"value":120}
  v193:u64 = int.add.wrap(v191,v192)
  v194:u64 = call(v175,v193) {"function":"qmodulef0_f20"}
  v195:u64 = call(v175,v190,v194) {"function":"qmodulef0_f21"}
  v196:u64 = call(v175,v179) {"function":"qmodulef0_f20"}
  v197:u64 = const() {"value":64}
  v198:u64 = call(v175,v196,v197) {"function":"qmodulet0_f11"}
  v199:u64 = call(v175,v198) {"function":"qmodulet0_f8"}
  v200:u64 = const() {"value":1}
  jump b17(v175,v178,v179,v181,v199,v200)
block b17(v201:mutbuf,v204:u64,v205:u64,v207:u64,v208:u64,v209:u64)
  v210:u64 = const() {"value":18446744073709551615}
  v211:bool = compare.ne(v208,v210)
  branch v211 b18(v201,v204,v205,v207,v208,v209) b19(v201,v204,v205,v207,v209)
block b18(v212:mutbuf,v215:u64,v216:u64,v218:u64,v219:u64,v220:u64)
  v230:u64 = const() {"value":96}
  v231:u64 = int.add.wrap(v216,v230)
  v232:u64 = const() {"value":8}
  v233:u64 = int.mul.wrap(v220,v232)
  v234:u64 = int.add.wrap(v231,v233)
  v235:u64 = call(v212,v234,v219) {"function":"qmodulef0_f21"}
  v236:u64 = const() {"value":1}
  v237:u64 = int.add.wrap(v220,v236)
  v238:u64 = call(v212,v219) {"function":"qmodulet0_f9"}
  jump b17(v212,v215,v216,v218,v238,v237)
block b19(v221:mutbuf,v224:u64,v225:u64,v227:u64,v229:u64)
  v239:u64 = const() {"value":100663296}
  v240:u64 = const() {"value":120}
  v241:u64 = int.add.wrap(v239,v240)
  v242:u64 = const() {"value":4}
  v243:u64 = const() {"value":18446744073709551615}
  v244:u64 = const() {"value":96}
  v245:u64 = int.add.wrap(v225,v244)
  v246:u64 = call(v221,v242,v243,v229,v245) {"function":"qmodulet0_f55"}
  v247:u64 = call(v221,v241,v246) {"function":"qmodulef0_f21"}
  jump b23(v221,v224,v227)
block b23(v269:mutbuf,v272:u64,v275:u64)
  v276:u64 = const() {"value":0}
  v277:bool = compare.eq(v275,v276)
  branch v277 b24(v269,v272) b25(v269,v272,v275)
block b24(v278:mutbuf,v281:u64)
  v292:u64 = const() {"value":1}
  v293:u64 = int.sub.wrap(v281,v292)
  jump b1(v278,v293)
block b25(v285:mutbuf,v288:u64,v291:u64)
  v294:u64 = const() {"value":2}
  v295:bool = compare.eq(v291,v294)
  v296:u64 = const() {"value":1}
  v297:u64 = int.add.wrap(v288,v296)
  v298:u64 = select(v295,v297,v288)
  jump b1(v285,v298)
block b27(v309:mutbuf)
  v317:u64 = const() {"value":0}
  ret(v317)
block b28(v313:mutbuf)
  v318:u64 = const() {"value":100663296}
  v319:u64 = const() {"value":120}
  v320:u64 = int.add.wrap(v318,v319)
  v321:u64 = call(v313,v320) {"function":"qmodulef0_f20"}
  ret(v321)
end
fn qmodulet0_f58(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0) {"function":"qmodulet0_f51"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.eq(v2,v3)
  branch v4 b1(v0) b2(v0,v1)
block b1(v5:mutbuf)
  v9:u64 = const() {"value":0}
  ret(v9)
block b2(v7:mutbuf,v8:u64)
  v10:u64 = const() {"value":16}
  v11:u64 = int.add.wrap(v8,v10)
  v12:u64 = call(v7,v11) {"function":"qmodulef0_f20"}
  v13:u64 = const() {"value":64}
  v14:bool = compare.gt(v12,v13)
  branch v14 b3(v7) b4(v7,v8)
block b3(v15:mutbuf)
  v19:u64 = const() {"value":27}
  v20:u64 = call(v15,v19) {"function":"qmodulet0_f3"}
  v21:u64 = const() {"value":0}
  ret(v21)
block b4(v17:mutbuf,v18:u64)
  v22:u64 = call(v17,v18) {"function":"qmodulef0_f20"}
  v23:u64 = const() {"value":8}
  v24:u64 = int.add.wrap(v18,v23)
  v25:u64 = call(v17,v24) {"function":"qmodulef0_f20"}
  v26:u64 = call(v17,v22) {"function":"qmodulet0_f5"}
  v27:u64 = const() {"value":4}
  v28:bool = compare.eq(v26,v27)
  branch v28 b5(v17,v18,v22,v25) b6(v17,v18,v22,v25)
block b5(v29:mutbuf,v30:u64,v31:u64,v32:u64)
  v37:u64 = call(v29,v32,v31) {"function":"qmodulet0_f53"}
  v38:u64 = const() {"value":0}
  v39:bool = compare.ne(v37,v38)
  branch v39 b7(v29,v30,v32,v37) b8(v29,v30,v31)
block b6(v33:mutbuf,v34:u64,v35:u64,v36:u64)
  v100:u64 = const() {"value":262144}
  v101:u64 = call(v33,v35,v100) {"function":"qmodulet0_f11"}
  v102:u64 = const() {"value":18446744073709551615}
  v103:bool = compare.ne(v101,v102)
  branch v103 b11(v33,v34,v35,v36) b12(v33,v34,v35)
block b7(v40:mutbuf,v41:u64,v43:u64,v44:u64)
  v50:u64 = const() {"value":24}
  v51:u64 = int.add.wrap(v43,v50)
  v52:u64 = call(v40,v51) {"function":"qmodulef0_f20"}
  v53:u64 = const() {"value":1}
  v54:bool = compare.eq(v52,v53)
  branch v54 b9(v40) b10(v40,v41,v43,v44)
block b8(v45:mutbuf,v46:u64,v47:u64)
  v91:u64 = const() {"value":100663296}
  v92:u64 = const() {"value":120}
  v93:u64 = int.add.wrap(v91,v92)
  v94:u64 = const() {"value":2}
  v95:u64 = const() {"value":0}
  v96:u64 = const() {"value":96}
  v97:u64 = int.add.wrap(v46,v96)
  v98:u64 = call(v45,v94,v47,v95,v97) {"function":"qmodulet0_f55"}
  v99:u64 = call(v45,v93,v98) {"function":"qmodulef0_f21"}
  ret(v95)
block b9(v55:mutbuf)
  v65:u64 = const() {"value":100663296}
  v66:u64 = const() {"value":120}
  v67:u64 = int.add.wrap(v65,v66)
  v68:u64 = const() {"value":1}
  v69:u64 = call(v55,v67,v68) {"function":"qmodulef0_f21"}
  v70:u64 = const() {"value":0}
  ret(v70)
block b10(v60:mutbuf,v61:u64,v63:u64,v64:u64)
  v71:u64 = const() {"value":24}
  v72:u64 = int.add.wrap(v61,v71)
  v73:u64 = const() {"value":3}
  v74:u64 = call(v60,v72,v73) {"function":"qmodulef0_f21"}
  v75:u64 = const() {"value":8}
  v76:u64 = int.add.wrap(v63,v75)
  v77:u64 = call(v60,v76) {"function":"qmodulef0_f20"}
  v78:u64 = const() {"value":1}
  v79:u64 = int.sub.wrap(v64,v78)
  v80:u64 = call(v60,v77,v79) {"function":"qmodulet0_f10"}
  v81:u64 = const() {"value":640}
  v82:u64 = int.add.wrap(v61,v81)
  v83:u64 = const() {"value":16}
  v84:u64 = int.add.wrap(v63,v83)
  v85:u64 = call(v60,v84) {"function":"qmodulef0_f20"}
  v86:u64 = int.add.wrap(v61,v83)
  v87:u64 = call(v60,v86) {"function":"qmodulef0_f20"}
  v88:u64 = int.add.wrap(v87,v78)
  v89:u64 = call(v60,v82,v80,v85,v88) {"function":"qmodulet0_f56"}
  v90:u64 = const() {"value":2}
  ret(v90)
block b11(v104:mutbuf,v105:u64,v106:u64,v107:u64)
  v112:u64 = const() {"value":24}
  v113:u64 = int.add.wrap(v105,v112)
  v114:u64 = const() {"value":4}
  v115:u64 = call(v104,v113,v114) {"function":"qmodulef0_f21"}
  v116:u64 = const() {"value":640}
  v117:u64 = int.add.wrap(v105,v116)
  v118:u64 = const() {"value":262144}
  v119:u64 = call(v104,v106,v118) {"function":"qmodulet0_f11"}
  v120:u64 = const() {"value":16}
  v121:u64 = int.add.wrap(v105,v120)
  v122:u64 = call(v104,v121) {"function":"qmodulef0_f20"}
  v123:u64 = const() {"value":1}
  v124:u64 = int.add.wrap(v122,v123)
  v125:u64 = call(v104,v117,v119,v107,v124) {"function":"qmodulet0_f56"}
  v126:u64 = const() {"value":2}
  ret(v126)
block b12(v108:mutbuf,v109:u64,v110:u64)
  v127:u64 = const() {"value":40}
  v128:u64 = int.add.wrap(v109,v127)
  v129:u64 = const() {"value":256}
  v130:u64 = call(v108,v110,v129) {"function":"qmodulet0_f11"}
  v131:u64 = call(v108,v128,v130) {"function":"qmodulef0_f21"}
  v132:u64 = const() {"value":48}
  v133:u64 = int.add.wrap(v109,v132)
  v134:u64 = const() {"value":131072}
  v135:u64 = call(v108,v110,v134) {"function":"qmodulet0_f11"}
  v136:u64 = call(v108,v135) {"function":"qmodulet0_f8"}
  v137:u64 = call(v108,v133,v136) {"function":"qmodulef0_f21"}
  v138:u64 = const() {"value":24}
  v139:u64 = int.add.wrap(v109,v138)
  v140:u64 = const() {"value":1}
  v141:u64 = call(v108,v139,v140) {"function":"qmodulef0_f21"}
  ret(v140)
end
fn qmodulet0_f59(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":1099511628211}
  v4:u64 = int.mul.wrap(v1,v3)
  v5:u64 = bit.xor(v4,v2)
  v6:u64 = const() {"value":65535}
  v7:u64 = bit.and(v5,v6)
  v8:u64 = const() {"value":111673344}
  v9:u64 = const() {"value":24}
  v10:u64 = int.mul.wrap(v7,v9)
  v11:u64 = int.add.wrap(v8,v10)
  jump b1(v0,v1,v2,v7,v11)
block b1(v12:mutbuf,v13:u64,v14:u64,v15:u64,v16:u64)
  v17:u64 = call(v12,v16) {"function":"qmodulef0_f20"}
  v18:u64 = const() {"value":0}
  v19:bool = compare.ne(v17,v18)
  branch v19 b2(v12,v13,v14,v15,v16) b3(v12)
block b2(v20:mutbuf,v21:u64,v22:u64,v23:u64,v24:u64)
  v30:u64 = call(v20,v24) {"function":"qmodulef0_f20"}
  v31:bool = compare.eq(v30,v21)
  branch v31 b4(v20,v21,v22,v23,v24) b5(v20,v21,v22,v23,v24,v31)
block b3(v25:mutbuf)
  v69:u64 = const() {"value":0}
  ret(v69)
block b4(v32:mutbuf,v33:u64,v34:u64,v35:u64,v36:u64)
  v44:u64 = const() {"value":8}
  v45:u64 = int.add.wrap(v36,v44)
  v46:u64 = call(v32,v45) {"function":"qmodulef0_f20"}
  v47:bool = compare.eq(v46,v34)
  jump b5(v32,v33,v34,v35,v36,v47)
block b5(v38:mutbuf,v39:u64,v40:u64,v41:u64,v42:u64,v43:bool)
  branch v43 b6(v38,v42) b7(v38,v39,v40,v41)
block b6(v48:mutbuf,v52:u64)
  v58:u64 = const() {"value":16}
  v59:u64 = int.add.wrap(v52,v58)
  v60:u64 = call(v48,v59) {"function":"qmodulef0_f20"}
  ret(v60)
block b7(v53:mutbuf,v54:u64,v55:u64,v56:u64)
  v61:u64 = const() {"value":1}
  v62:u64 = int.add.wrap(v56,v61)
  v63:u64 = const() {"value":65535}
  v64:u64 = bit.and(v62,v63)
  v65:u64 = const() {"value":111673344}
  v66:u64 = const() {"value":24}
  v67:u64 = int.mul.wrap(v64,v66)
  v68:u64 = int.add.wrap(v65,v67)
  jump b1(v53,v54,v55,v64,v68)
end
fn qmodulet0_f60(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = const() {"value":1099511628211}
  v5:u64 = int.mul.wrap(v1,v4)
  v6:u64 = bit.xor(v5,v2)
  v7:u64 = const() {"value":65535}
  v8:u64 = bit.and(v6,v7)
  v9:u64 = const() {"value":111673344}
  v10:u64 = const() {"value":24}
  v11:u64 = int.mul.wrap(v8,v10)
  v12:u64 = int.add.wrap(v9,v11)
  jump b1(v0,v1,v2,v3,v8,v12)
block b1(v13:mutbuf,v14:u64,v15:u64,v16:u64,v17:u64,v18:u64)
  v19:u64 = call(v13,v18) {"function":"qmodulef0_f20"}
  v20:u64 = const() {"value":0}
  v21:bool = compare.ne(v19,v20)
  branch v21 b2(v13,v14,v15,v16,v17,v18) b3(v13,v14,v15,v16,v18)
block b2(v22:mutbuf,v23:u64,v24:u64,v25:u64,v26:u64,v27:u64)
  v34:u64 = call(v22,v27) {"function":"qmodulef0_f20"}
  v35:bool = compare.eq(v34,v23)
  branch v35 b4(v22,v23,v24,v25,v26,v27) b5(v22,v23,v24,v25,v26,v27,v35)
block b3(v28:mutbuf,v29:u64,v30:u64,v31:u64,v33:u64)
  v80:u64 = call(v28,v33,v29) {"function":"qmodulef0_f21"}
  v81:u64 = const() {"value":8}
  v82:u64 = int.add.wrap(v33,v81)
  v83:u64 = call(v28,v82,v30) {"function":"qmodulef0_f21"}
  v84:u64 = const() {"value":16}
  v85:u64 = int.add.wrap(v33,v84)
  v86:u64 = const() {"value":1}
  v87:u64 = int.add.wrap(v31,v86)
  v88:u64 = call(v28,v85,v87) {"function":"qmodulef0_f21"}
  v89:u64 = const() {"value":0}
  ret(v89)
block b4(v36:mutbuf,v37:u64,v38:u64,v39:u64,v40:u64,v41:u64)
  v50:u64 = const() {"value":8}
  v51:u64 = int.add.wrap(v41,v50)
  v52:u64 = call(v36,v51) {"function":"qmodulef0_f20"}
  v53:bool = compare.eq(v52,v38)
  jump b5(v36,v37,v38,v39,v40,v41,v53)
block b5(v43:mutbuf,v44:u64,v45:u64,v46:u64,v47:u64,v48:u64,v49:bool)
  branch v49 b6(v43,v46,v48) b7(v43,v44,v45,v46,v47)
block b6(v54:mutbuf,v57:u64,v59:u64)
  v66:u64 = const() {"value":16}
  v67:u64 = int.add.wrap(v59,v66)
  v68:u64 = const() {"value":1}
  v69:u64 = int.add.wrap(v57,v68)
  v70:u64 = call(v54,v67,v69) {"function":"qmodulef0_f21"}
  v71:u64 = const() {"value":0}
  ret(v71)
block b7(v60:mutbuf,v61:u64,v62:u64,v63:u64,v64:u64)
  v72:u64 = const() {"value":1}
  v73:u64 = int.add.wrap(v64,v72)
  v74:u64 = const() {"value":65535}
  v75:u64 = bit.and(v73,v74)
  v76:u64 = const() {"value":111673344}
  v77:u64 = const() {"value":24}
  v78:u64 = int.mul.wrap(v75,v77)
  v79:u64 = int.add.wrap(v76,v78)
  jump b1(v60,v61,v62,v63,v75,v79)
end
fn qmodulet0_f61(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":100663296}
  v6:u64 = const() {"value":96}
  v7:u64 = int.add.wrap(v5,v6)
  v8:u64 = call(v0,v7) {"function":"qmodulef0_f20"}
  v9:bool = compare.lt(v1,v8)
  branch v9 b1(v0) b2(v0,v1,v2,v3,v4)
block b1(v10:mutbuf)
  v20:u64 = const() {"value":25}
  v21:u64 = call(v10,v20) {"function":"qmodulet0_f3"}
  ret(v21)
block b2(v15:mutbuf,v16:u64,v17:u64,v18:u64,v19:u64)
  v22:u64 = call(v15,v16,v17) {"function":"qmodulef0_f21"}
  v23:u64 = const() {"value":8}
  v24:u64 = int.add.wrap(v16,v23)
  v25:u64 = call(v15,v24,v18) {"function":"qmodulef0_f21"}
  v26:u64 = const() {"value":16}
  v27:u64 = int.add.wrap(v16,v26)
  v28:u64 = call(v15,v27,v19) {"function":"qmodulef0_f21"}
  v29:u64 = const() {"value":24}
  v30:u64 = int.add.wrap(v16,v29)
  v31:u64 = const() {"value":0}
  v32:u64 = call(v15,v30,v31) {"function":"qmodulef0_f21"}
  ret(v31)
end
fn qmodulet0_f62(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":132120576}
  v4:u64 = const() {"value":32}
  v5:u64 = int.sub.wrap(v3,v4)
  v6:u64 = call(v0,v5,v2) {"function":"qmodulef0_f21"}
  v7:u64 = const() {"value":8}
  v8:u64 = int.add.wrap(v5,v7)
  v9:u64 = const() {"value":18446744073709551615}
  v10:u64 = call(v0,v8,v9) {"function":"qmodulef0_f21"}
  v11:u64 = const() {"value":16}
  v12:u64 = int.add.wrap(v5,v11)
  v13:u64 = const() {"value":0}
  v14:u64 = call(v0,v12,v13) {"function":"qmodulef0_f21"}
  v15:u64 = const() {"value":24}
  v16:u64 = int.add.wrap(v5,v15)
  v17:u64 = const() {"value":1}
  v18:u64 = call(v0,v16,v17) {"function":"qmodulef0_f21"}
  v19:u64 = const() {"value":192}
  v20:u64 = int.sub.wrap(v5,v19)
  v21:u64 = call(v0,v20,v1,v5,v13) {"function":"qmodulet0_f61"}
  jump b1(v0,v5,v17)
block b1(v22:mutbuf,v25:u64,v26:u64)
  v27:u64 = const() {"value":0}
  v28:bool = compare.ne(v26,v27)
  branch v28 b2(v22,v25,v26) b3(v22,v25,v26,v28)
block b2(v29:mutbuf,v32:u64,v33:u64)
  v41:u64 = call(v29) {"function":"qmodulet0_f2"}
  v42:u64 = const() {"value":0}
  v43:bool = compare.eq(v41,v42)
  jump b3(v29,v32,v33,v43)
block b3(v35:mutbuf,v38:u64,v39:u64,v40:bool)
  branch v40 b4(v35,v38,v39) b5(v35)
block b4(v44:mutbuf,v47:u64,v48:u64)
  v54:u64 = const() {"value":192}
  v55:u64 = int.mul.wrap(v48,v54)
  v56:u64 = int.sub.wrap(v47,v55)
  v57:u64 = const() {"value":100663296}
  v58:u64 = const() {"value":160}
  v59:u64 = int.add.wrap(v57,v58)
  v60:u64 = call(v44,v59,v56) {"function":"qmodulef0_f21"}
  v61:u64 = const() {"value":24}
  v62:u64 = int.add.wrap(v56,v61)
  v63:u64 = call(v44,v62) {"function":"qmodulef0_f20"}
  v64:u64 = const() {"value":0}
  v65:bool = compare.eq(v63,v64)
  branch v65 b6(v44,v47,v48,v56) b7(v44,v47,v48,v56,v63,v64)
block b5(v49:mutbuf)
  v264:u64 = const() {"value":100663296}
  v265:u64 = const() {"value":160}
  v266:u64 = int.add.wrap(v264,v265)
  v267:u64 = const() {"value":132120576}
  v268:u64 = call(v49,v266,v267) {"function":"qmodulef0_f21"}
  v269:u64 = call(v49) {"function":"qmodulet0_f2"}
  v270:u64 = const() {"value":0}
  v271:bool = compare.ne(v269,v270)
  branch v271 b24(v49) b25(v49)
block b6(v66:mutbuf,v69:u64,v70:u64,v71:u64)
  v82:u64 = call(v66,v71) {"function":"qmodulet0_f63"}
  jump b20(v66,v69,v70,v82)
block b7(v74:mutbuf,v77:u64,v78:u64,v79:u64,v80:u64,v81:u64)
  v83:u64 = const() {"value":1}
  v84:bool = compare.eq(v80,v83)
  branch v84 b8(v74,v77,v78,v79,v81) b9(v74,v77,v78,v79,v80,v81)
block b8(v85:mutbuf,v88:u64,v89:u64,v90:u64,v92:u64)
  v101:u64 = call(v85,v90) {"function":"qmodulet0_f64"}
  v102:u64 = const() {"value":18446744073709551615}
  v103:bool = compare.eq(v101,v102)
  branch v103 b10(v85,v88,v89,v90,v92) b11(v85,v88,v89,v90,v101)
block b9(v93:mutbuf,v96:u64,v97:u64,v98:u64,v99:u64,v100:u64)
  v148:u64 = const() {"value":2}
  v149:bool = compare.eq(v99,v148)
  branch v149 b13(v93,v96,v97,v98,v100) b14(v93,v96,v97,v98,v100)
block b10(v104:mutbuf,v107:u64,v108:u64,v109:u64,v111:u64)
  v122:u64 = const() {"value":0}
  v123:u64 = call(v104,v109,v122) {"function":"qmodulet0_f65"}
  jump b20(v104,v107,v108,v111)
block b11(v113:mutbuf,v116:u64,v117:u64,v118:u64,v121:u64)
  v124:u64 = const() {"value":24}
  v125:u64 = int.add.wrap(v118,v124)
  v126:u64 = const() {"value":3}
  v127:u64 = call(v113,v125,v126) {"function":"qmodulef0_f21"}
  v128:u64 = const() {"value":192}
  v129:u64 = int.sub.wrap(v118,v128)
  v130:u64 = const() {"value":128}
  v131:u64 = int.add.wrap(v118,v130)
  v132:u64 = const() {"value":16}
  v133:u64 = int.add.wrap(v118,v132)
  v134:u64 = call(v113,v133) {"function":"qmodulef0_f20"}
  v135:u64 = const() {"value":1}
  v136:u64 = int.add.wrap(v134,v135)
  v137:u64 = call(v113,v129,v121,v131,v136) {"function":"qmodulet0_f61"}
  v138:u64 = const() {"value":2}
  jump b20(v113,v116,v117,v138)
block b13(v150:mutbuf,v153:u64,v154:u64,v155:u64,v157:u64)
  v166:u64 = const() {"value":100663296}
  v167:u64 = const() {"value":128}
  v168:u64 = int.add.wrap(v166,v167)
  v169:u64 = call(v150,v168) {"function":"qmodulef0_f20"}
  v170:u64 = call(v150,v155,v169) {"function":"qmodulet0_f65"}
  jump b20(v150,v153,v154,v157)
block b14(v158:mutbuf,v161:u64,v162:u64,v163:u64,v165:u64)
  v171:u64 = const() {"value":100663296}
  v172:u64 = const() {"value":128}
  v173:u64 = int.add.wrap(v171,v172)
  v174:u64 = call(v158,v173) {"function":"qmodulef0_f20"}
  v175:u64 = const() {"value":1}
  v176:bool = compare.eq(v174,v175)
  branch v176 b15(v158,v161,v162,v163,v165) b16(v158,v161,v162,v163)
block b15(v177:mutbuf,v180:u64,v181:u64,v182:u64,v184:u64)
  v193:u64 = const() {"value":1}
  v194:u64 = call(v177,v182,v193) {"function":"qmodulet0_f65"}
  jump b20(v177,v180,v181,v184)
block b16(v185:mutbuf,v188:u64,v189:u64,v190:u64)
  v195:u64 = const() {"value":24}
  v196:u64 = int.add.wrap(v190,v195)
  v197:u64 = const() {"value":1}
  v198:u64 = call(v185,v196,v197) {"function":"qmodulef0_f21"}
  jump b20(v185,v188,v189,v197)
block b20(v223:mutbuf,v226:u64,v227:u64,v230:u64)
  v231:u64 = const() {"value":0}
  v232:bool = compare.eq(v230,v231)
  branch v232 b21(v223,v226,v227) b22(v223,v226,v227,v230)
block b21(v233:mutbuf,v236:u64,v237:u64)
  v249:u64 = const() {"value":1}
  v250:u64 = int.sub.wrap(v237,v249)
  jump b1(v233,v236,v250)
block b22(v241:mutbuf,v244:u64,v245:u64,v248:u64)
  v251:u64 = const() {"value":2}
  v252:bool = compare.eq(v248,v251)
  v253:u64 = const() {"value":1}
  v254:u64 = int.add.wrap(v245,v253)
  v255:u64 = select(v252,v254,v245)
  jump b1(v241,v244,v255)
block b24(v272:mutbuf)
  v282:u64 = const() {"value":0}
  ret(v282)
block b25(v277:mutbuf)
  v283:u64 = const() {"value":100663296}
  v284:u64 = const() {"value":128}
  v285:u64 = int.add.wrap(v283,v284)
  v286:u64 = call(v277,v285) {"function":"qmodulef0_f20"}
  ret(v286)
end
fn qmodulet0_f63(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0) {"function":"qmodulet0_f51"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.eq(v2,v3)
  branch v4 b1(v0) b2(v0,v1)
block b1(v5:mutbuf)
  v9:u64 = const() {"value":0}
  ret(v9)
block b2(v7:mutbuf,v8:u64)
  v10:u64 = const() {"value":16}
  v11:u64 = int.add.wrap(v8,v10)
  v12:u64 = call(v7,v11) {"function":"qmodulef0_f20"}
  v13:u64 = const() {"value":32}
  v14:bool = compare.gt(v12,v13)
  branch v14 b3(v7) b4(v7,v8)
block b3(v15:mutbuf)
  v19:u64 = const() {"value":26}
  v20:u64 = call(v15,v19) {"function":"qmodulet0_f3"}
  v21:u64 = const() {"value":0}
  ret(v21)
block b4(v17:mutbuf,v18:u64)
  v22:u64 = call(v17,v18) {"function":"qmodulef0_f20"}
  v23:u64 = const() {"value":8}
  v24:u64 = int.add.wrap(v18,v23)
  v25:u64 = call(v17,v24) {"function":"qmodulef0_f20"}
  v26:u64 = call(v17,v22,v25) {"function":"qmodulet0_f57"}
  v27:u64 = call(v17) {"function":"qmodulet0_f2"}
  v28:u64 = const() {"value":0}
  v29:bool = compare.ne(v27,v28)
  branch v29 b5(v17) b6(v17,v18,v22,v25,v26)
block b5(v30:mutbuf)
  v40:u64 = const() {"value":0}
  ret(v40)
block b6(v35:mutbuf,v36:u64,v37:u64,v38:u64,v39:u64)
  v41:u64 = const() {"value":32}
  v42:u64 = int.add.wrap(v36,v41)
  v43:u64 = call(v35,v42,v39) {"function":"qmodulef0_f21"}
  v44:u64 = const() {"value":16}
  v45:u64 = int.add.wrap(v36,v44)
  v46:u64 = call(v35,v45) {"function":"qmodulef0_f20"}
  v47:u64 = call(v35,v39,v46) {"function":"qmodulet0_f59"}
  v48:u64 = const() {"value":0}
  v49:bool = compare.ne(v47,v48)
  branch v49 b7(v35,v47) b8(v35,v36,v37,v38)
block b7(v50:mutbuf,v55:u64)
  v62:u64 = const() {"value":100663296}
  v63:u64 = const() {"value":128}
  v64:u64 = int.add.wrap(v62,v63)
  v65:u64 = const() {"value":1}
  v66:u64 = int.sub.wrap(v55,v65)
  v67:u64 = call(v50,v64,v66) {"function":"qmodulef0_f21"}
  v68:u64 = const() {"value":0}
  ret(v68)
block b8(v56:mutbuf,v57:u64,v58:u64,v59:u64)
  v69:u64 = call(v56,v58) {"function":"qmodulet0_f5"}
  v70:u64 = const() {"value":4}
  v71:bool = compare.eq(v69,v70)
  branch v71 b9(v56,v57,v58,v59) b10(v56,v57,v58,v59)
block b9(v72:mutbuf,v73:u64,v74:u64,v75:u64)
  v84:u64 = call(v72,v75,v74) {"function":"qmodulet0_f53"}
  v85:u64 = const() {"value":0}
  v86:bool = compare.ne(v84,v85)
  branch v86 b11(v72,v73,v75,v84) b12(v72,v73,v74,v75)
block b10(v78:mutbuf,v79:u64,v80:u64,v81:u64)
  v168:u64 = const() {"value":262144}
  v169:u64 = call(v78,v80,v168) {"function":"qmodulet0_f11"}
  v170:u64 = const() {"value":18446744073709551615}
  v171:bool = compare.ne(v169,v170)
  branch v171 b17(v78,v79,v80,v81) b19(v78,v79,v80,v81)
block b11(v87:mutbuf,v88:u64,v90:u64,v93:u64)
  v101:u64 = const() {"value":24}
  v102:u64 = int.add.wrap(v90,v101)
  v103:u64 = call(v87,v102) {"function":"qmodulef0_f20"}
  v104:u64 = const() {"value":1}
  v105:bool = compare.eq(v103,v104)
  branch v105 b13(v87,v88) b14(v87,v88,v90,v93)
block b12(v94:mutbuf,v95:u64,v96:u64,v97:u64)
  v140:u64 = call(v94,v96) {"function":"qmodulet0_f76"}
  v141:u64 = const() {"value":0}
  v142:bool = compare.ne(v140,v141)
  branch v142 b15(v94,v95,v140) b19(v94,v95,v96,v97)
block b13(v106:mutbuf,v107:u64)
  v120:u64 = const() {"value":0}
  v121:u64 = call(v106,v107,v120) {"function":"qmodulet0_f65"}
  ret(v120)
block b14(v113:mutbuf,v114:u64,v116:u64,v119:u64)
  v122:u64 = const() {"value":24}
  v123:u64 = int.add.wrap(v114,v122)
  v124:u64 = const() {"value":2}
  v125:u64 = call(v113,v123,v124) {"function":"qmodulef0_f21"}
  v126:u64 = const() {"value":8}
  v127:u64 = int.add.wrap(v116,v126)
  v128:u64 = call(v113,v127) {"function":"qmodulef0_f20"}
  v129:u64 = const() {"value":1}
  v130:u64 = int.sub.wrap(v119,v129)
  v131:u64 = call(v113,v128,v130) {"function":"qmodulet0_f10"}
  v132:u64 = const() {"value":192}
  v133:u64 = int.sub.wrap(v114,v132)
  v134:u64 = const() {"value":16}
  v135:u64 = int.add.wrap(v116,v134)
  v136:u64 = call(v113,v135) {"function":"qmodulef0_f20"}
  v137:u64 = int.add.wrap(v114,v134)
  v138:u64 = call(v113,v137) {"function":"qmodulef0_f20"}
  v139:u64 = call(v113,v133,v131,v136,v138) {"function":"qmodulet0_f61"}
  ret(v124)
block b15(v143:mutbuf,v144:u64,v150:u64)
  v159:u64 = const() {"value":14}
  v160:bool = compare.eq(v150,v159)
  v161:u64 = const() {"value":15}
  v162:bool = compare.eq(v150,v161)
  v163:bool = bool.or(v160,v162)
  v164:u64 = const() {"value":1}
  v165:u64 = const() {"value":0}
  v166:u64 = select(v163,v164,v165)
  v167:u64 = call(v143,v144,v166) {"function":"qmodulet0_f65"}
  ret(v165)
block b17(v172:mutbuf,v173:u64,v174:u64,v175:u64)
  v184:u64 = const() {"value":24}
  v185:u64 = int.add.wrap(v173,v184)
  v186:u64 = const() {"value":2}
  v187:u64 = call(v172,v185,v186) {"function":"qmodulef0_f21"}
  v188:u64 = const() {"value":192}
  v189:u64 = int.sub.wrap(v173,v188)
  v190:u64 = const() {"value":262144}
  v191:u64 = call(v172,v174,v190) {"function":"qmodulet0_f11"}
  v192:u64 = const() {"value":16}
  v193:u64 = int.add.wrap(v173,v192)
  v194:u64 = call(v172,v193) {"function":"qmodulef0_f20"}
  v195:u64 = const() {"value":1}
  v196:u64 = int.add.wrap(v194,v195)
  v197:u64 = call(v172,v189,v191,v175,v196) {"function":"qmodulet0_f61"}
  ret(v186)
block b19(v198:mutbuf,v199:u64,v200:u64,v201:u64)
  v204:u64 = const() {"value":18446744073709551615}
  v205:u64 = call(v198,v200) {"function":"qmodulet0_f5"}
  v206:u64 = const() {"value":4}
  v207:bool = compare.ne(v205,v206)
  branch v207 b20(v198,v199,v200,v201) b22(v198,v199,v201,v200,v204)
block b20(v208:mutbuf,v209:u64,v210:u64,v211:u64)
  v224:u64 = const() {"value":256}
  v225:u64 = call(v208,v210,v224) {"function":"qmodulet0_f11"}
  v226:u64 = const() {"value":131072}
  v227:u64 = call(v208,v210,v226) {"function":"qmodulet0_f11"}
  jump b22(v208,v209,v211,v225,v227)
block b22(v228:mutbuf,v229:u64,v231:u64,v234:u64,v235:u64)
  v236:u64 = call(v228,v234) {"function":"qmodulet0_f18"}
  v237:u64 = call(v228,v236) {"function":"qmodulet0_f19"}
  v238:u64 = const() {"value":100667392}
  v239:u64 = const() {"value":1}
  v240:u64 = int.sub.wrap(v236,v239)
  v241:u64 = const() {"value":24}
  v242:u64 = int.mul.wrap(v240,v241)
  v243:u64 = int.add.wrap(v238,v242)
  v244:u64 = const() {"value":16}
  v245:u64 = int.add.wrap(v243,v244)
  v246:u64 = call(v228,v245) {"function":"qmodulef0_f20"}
  v247:u64 = const() {"value":48}
  v248:u64 = int.add.wrap(v229,v247)
  v249:u64 = call(v228,v248,v246) {"function":"qmodulef0_f21"}
  v250:u64 = const() {"value":56}
  v251:u64 = int.add.wrap(v229,v250)
  v252:u64 = call(v228,v251,v237) {"function":"qmodulef0_f21"}
  v253:u64 = const() {"value":64}
  v254:u64 = int.add.wrap(v229,v253)
  v255:u64 = const() {"value":18446744073709551615}
  v256:u64 = call(v228,v254,v255) {"function":"qmodulef0_f21"}
  v257:u64 = const() {"value":72}
  v258:u64 = int.add.wrap(v229,v257)
  v259:u64 = call(v228,v258,v255) {"function":"qmodulef0_f21"}
  v260:u64 = const() {"value":80}
  v261:u64 = int.add.wrap(v229,v260)
  v262:u64 = const() {"value":0}
  v263:u64 = call(v228,v261,v262) {"function":"qmodulef0_f21"}
  v264:u64 = const() {"value":128}
  v265:u64 = int.add.wrap(v229,v264)
  v266:u64 = const() {"value":512}
  v267:u64 = call(v228,v237,v266) {"function":"qmodulet0_f11"}
  v268:u64 = call(v228,v265,v267) {"function":"qmodulef0_f21"}
  v269:u64 = const() {"value":136}
  v270:u64 = int.add.wrap(v229,v269)
  v271:u64 = call(v228,v270,v235) {"function":"qmodulef0_f21"}
  v272:u64 = const() {"value":144}
  v273:u64 = int.add.wrap(v229,v272)
  v274:u64 = call(v228,v273,v231) {"function":"qmodulef0_f21"}
  v275:u64 = const() {"value":152}
  v276:u64 = int.add.wrap(v229,v275)
  v277:u64 = call(v228,v276,v262) {"function":"qmodulef0_f21"}
  v278:bool = compare.eq(v246,v239)
  branch v278 b23(v228,v229,v237) b24(v228,v229,v237,v246)
block b23(v279:mutbuf,v280:u64,v288:u64)
  v301:u64 = const() {"value":72}
  v302:u64 = int.add.wrap(v280,v301)
  v303:u64 = const() {"value":1024}
  v304:u64 = call(v279,v288,v303) {"function":"qmodulet0_f11"}
  v305:u64 = call(v279,v304) {"function":"qmodulet0_f8"}
  v306:u64 = call(v279,v302,v305) {"function":"qmodulef0_f21"}
  jump b28(v279,v280)
block b24(v290:mutbuf,v291:u64,v299:u64,v300:u64)
  v307:u64 = const() {"value":2}
  v308:bool = compare.eq(v300,v307)
  branch v308 b25(v290,v291,v299) b28(v290,v291)
block b25(v309:mutbuf,v310:u64,v318:u64)
  v331:u64 = const() {"value":64}
  v332:u64 = int.add.wrap(v310,v331)
  v333:u64 = const() {"value":2048}
  v334:u64 = call(v309,v318,v333) {"function":"qmodulet0_f11"}
  v335:u64 = call(v309,v334) {"function":"qmodulet0_f8"}
  v336:u64 = call(v309,v332,v335) {"function":"qmodulef0_f21"}
  jump b28(v309,v310)
block b28(v348:mutbuf,v349:u64)
  v359:u64 = const() {"value":24}
  v360:u64 = int.add.wrap(v349,v359)
  v361:u64 = const() {"value":1}
  v362:u64 = call(v348,v360,v361) {"function":"qmodulef0_f21"}
  ret(v361)
end
fn qmodulet0_f64(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":48}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = call(v0,v3) {"function":"qmodulef0_f20"}
  v5:u64 = const() {"value":3}
  v6:bool = compare.eq(v4,v5)
  branch v6 b1(v0,v1) b2(v0,v1,v4)
block b1(v7:mutbuf,v8:u64)
  v13:u64 = const() {"value":80}
  v14:u64 = int.add.wrap(v8,v13)
  v15:u64 = call(v7,v14) {"function":"qmodulef0_f20"}
  v16:u64 = const() {"value":1}
  v17:u64 = int.add.wrap(v15,v16)
  v18:u64 = call(v7,v14,v17) {"function":"qmodulef0_f21"}
  v19:u64 = const() {"value":0}
  v20:bool = compare.eq(v15,v19)
  branch v20 b3(v7,v8) b4(v7,v8,v15)
block b2(v10:mutbuf,v11:u64,v12:u64)
  v50:u64 = const() {"value":2}
  v51:bool = compare.eq(v12,v50)
  branch v51 b9(v10,v11) b14(v10,v11)
block b3(v21:mutbuf,v22:u64)
  v29:u64 = const() {"value":56}
  v30:u64 = int.add.wrap(v22,v29)
  v31:u64 = call(v21,v30) {"function":"qmodulef0_f20"}
  v32:u64 = const() {"value":4096}
  v33:u64 = call(v21,v31,v32) {"function":"qmodulet0_f11"}
  ret(v33)
block b4(v25:mutbuf,v26:u64,v28:u64)
  v34:u64 = const() {"value":1}
  v35:bool = compare.eq(v28,v34)
  branch v35 b5(v25,v26) b6(v25)
block b5(v36:mutbuf,v37:u64)
  v44:u64 = const() {"value":56}
  v45:u64 = int.add.wrap(v37,v44)
  v46:u64 = call(v36,v45) {"function":"qmodulef0_f20"}
  v47:u64 = const() {"value":8192}
  v48:u64 = call(v36,v46,v47) {"function":"qmodulet0_f11"}
  ret(v48)
block b6(v40:mutbuf)
  v49:u64 = const() {"value":18446744073709551615}
  ret(v49)
block b9(v58:mutbuf,v59:u64)
  v61:u64 = const() {"value":72}
  v62:u64 = int.add.wrap(v59,v61)
  v63:u64 = call(v58,v62) {"function":"qmodulef0_f20"}
  v64:u64 = const() {"value":18446744073709551615}
  v65:bool = compare.eq(v63,v64)
  branch v65 b10(v58,v59) b11(v58,v59,v65)
block b10(v66:mutbuf,v67:u64)
  v74:u64 = const() {"value":64}
  v75:u64 = int.add.wrap(v67,v74)
  v76:u64 = call(v66,v75) {"function":"qmodulef0_f20"}
  v77:u64 = const() {"value":18446744073709551615}
  v78:bool = compare.ne(v76,v77)
  jump b11(v66,v67,v78)
block b11(v70:mutbuf,v71:u64,v73:bool)
  branch v73 b12(v70,v71) b14(v70,v71)
block b12(v79:mutbuf,v80:u64)
  v85:u64 = const() {"value":64}
  v86:u64 = int.add.wrap(v80,v85)
  v87:u64 = call(v79,v86) {"function":"qmodulef0_f20"}
  v88:u64 = const() {"value":72}
  v89:u64 = int.add.wrap(v80,v88)
  v90:u64 = const() {"value":1024}
  v91:u64 = call(v79,v87,v90) {"function":"qmodulet0_f11"}
  v92:u64 = call(v79,v91) {"function":"qmodulet0_f8"}
  v93:u64 = call(v79,v89,v92) {"function":"qmodulef0_f21"}
  v94:u64 = call(v79,v87) {"function":"qmodulet0_f9"}
  v95:u64 = call(v79,v86,v94) {"function":"qmodulef0_f21"}
  jump b9(v79,v80)
block b14(v96:mutbuf,v97:u64)
  v99:u64 = const() {"value":72}
  v100:u64 = int.add.wrap(v97,v99)
  v101:u64 = call(v96,v100) {"function":"qmodulef0_f20"}
  v102:u64 = const() {"value":18446744073709551615}
  v103:bool = compare.eq(v101,v102)
  branch v103 b15(v96) b16(v96,v97,v101)
block b15(v104:mutbuf)
  v112:u64 = const() {"value":18446744073709551615}
  ret(v112)
block b16(v108:mutbuf,v109:u64,v111:u64)
  v113:u64 = const() {"value":72}
  v114:u64 = int.add.wrap(v109,v113)
  v115:u64 = call(v108,v111) {"function":"qmodulet0_f9"}
  v116:u64 = call(v108,v114,v115) {"function":"qmodulef0_f21"}
  v117:u64 = const() {"value":65536}
  v118:u64 = call(v108,v111,v117) {"function":"qmodulet0_f11"}
  ret(v118)
end
fn qmodulet0_f65(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":32}
  v4:u64 = int.add.wrap(v1,v3)
  v5:u64 = call(v0,v4) {"function":"qmodulef0_f20"}
  v6:u64 = const() {"value":16}
  v7:u64 = int.add.wrap(v1,v6)
  v8:u64 = call(v0,v7) {"function":"qmodulef0_f20"}
  v9:u64 = call(v0,v5,v8,v2) {"function":"qmodulet0_f60"}
  v10:u64 = const() {"value":100663296}
  v11:u64 = const() {"value":128}
  v12:u64 = int.add.wrap(v10,v11)
  v13:u64 = call(v0,v12,v2) {"function":"qmodulef0_f21"}
  v14:u64 = const() {"value":0}
  ret(v14)
end
fn qmodulet0_f66(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":100663296}
  v4:u64 = const() {"value":136}
  v5:u64 = int.add.wrap(v3,v4)
  v6:u64 = call(v1,v5) {"function":"qmodulef0_f20"}
  v7:u64 = const() {"value":67108864}
  v8:bool = compare.ge(v6,v7)
  branch v8 b1(v0,v1) b2(v0,v1,v2,v6)
block b1(v9:mutbuf,v10:mutbuf)
  v17:u64 = const() {"value":100663296}
  v18:u64 = const() {"value":144}
  v19:u64 = int.add.wrap(v17,v18)
  v20:u64 = const() {"value":1}
  v21:u64 = call(v10,v19,v20) {"function":"qmodulef0_f21"}
  jump b3(v9,v10)
block b2(v13:mutbuf,v14:mutbuf,v15:u64,v16:u64)
  v22:usize = int.cast(v16) {"mode":"wrap"}
  v23:u8 = int.cast(v15) {"mode":"wrap"}
  _ = buffer.store(v13,v22,v23)
  v24:u64 = const() {"value":100663296}
  v25:u64 = const() {"value":136}
  v26:u64 = int.add.wrap(v24,v25)
  v27:u64 = const() {"value":1}
  v28:u64 = int.add.wrap(v16,v27)
  v29:u64 = call(v14,v26,v28) {"function":"qmodulef0_f21"}
  jump b3(v13,v14)
block b3(v30:mutbuf,v31:mutbuf)
  v34:u64 = const() {"value":0}
  ret(v34)
end
fn qmodulet0_f67(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4,v5,v6)
block b1(v7:mutbuf,v8:mutbuf,v9:u64,v10:u64,v11:u64,v12:u64,v13:u64)
  v14:bool = compare.lt(v13,v9)
  branch v14 b2(v7,v8,v9,v10,v11,v12,v13) b3(v7,v8)
block b2(v15:mutbuf,v16:mutbuf,v17:u64,v18:u64,v19:u64,v20:u64,v21:u64)
  v29:u64 = const() {"value":8}
  v30:u64 = int.mul.wrap(v21,v29)
  v31:bool = compare.ge(v21,v29)
  branch v31 b4(v15,v16,v17,v18,v19,v20,v21) b6(v15,v16,v17,v18,v19,v20,v21,v18,v30)
block b3(v22:mutbuf,v23:mutbuf)
  v101:u64 = const() {"value":0}
  ret(v101)
block b4(v32:mutbuf,v33:mutbuf,v34:u64,v35:u64,v36:u64,v37:u64,v38:u64)
  v50:u64 = const() {"value":8}
  v51:u64 = int.sub.wrap(v38,v50)
  v52:u64 = int.mul.wrap(v51,v50)
  jump b6(v32,v33,v34,v35,v36,v37,v38,v36,v52)
block b6(v53:mutbuf,v54:mutbuf,v55:u64,v56:u64,v57:u64,v58:u64,v59:u64,v60:u64,v61:u64)
  v62:u64 = const() {"value":16}
  v63:bool = compare.ge(v59,v62)
  branch v63 b7(v53,v54,v55,v56,v57,v58,v59) b9(v53,v54,v55,v56,v57,v58,v59,v60,v61)
block b7(v64:mutbuf,v65:mutbuf,v66:u64,v67:u64,v68:u64,v69:u64,v70:u64)
  v82:u64 = const() {"value":16}
  v83:u64 = int.sub.wrap(v70,v82)
  v84:u64 = const() {"value":8}
  v85:u64 = int.mul.wrap(v83,v84)
  jump b9(v64,v65,v66,v67,v68,v69,v70,v69,v85)
block b9(v86:mutbuf,v87:mutbuf,v88:u64,v89:u64,v90:u64,v91:u64,v92:u64,v93:u64,v94:u64)
  v95:u64 = int.shr.checked(v93,v94)
  v96:u64 = const() {"value":255}
  v97:u64 = bit.and(v95,v96)
  v98:u64 = call(v86,v87,v97) {"function":"qmodulet0_f66"}
  v99:u64 = const() {"value":1}
  v100:u64 = int.add.wrap(v92,v99)
  jump b1(v86,v87,v88,v89,v90,v91,v100)
end
fn qmodulet0_f68(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":34}
  v4:u64 = call(v0,v1,v3) {"function":"qmodulet0_f66"}
  v5:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v5)
block b1(v6:mutbuf,v7:mutbuf,v8:u64,v9:u64)
  v10:u64 = call(v7,v8) {"function":"qmodulet0_f6"}
  v11:bool = compare.lt(v9,v10)
  branch v11 b2(v6,v7,v8,v9) b3(v6,v7)
block b2(v12:mutbuf,v13:mutbuf,v14:u64,v15:u64)
  v20:u64 = call(v13,v14) {"function":"qmodulet0_f7"}
  v21:u64 = int.add.wrap(v20,v15)
  v22:usize = int.cast(v21) {"mode":"wrap"}
  v23:u8 = buffer.load(v13,v22)
  v24:u64 = int.cast(v23) {"mode":"wrap"}
  v25:u64 = call(v12,v13,v24) {"function":"qmodulet0_f66"}
  v26:u64 = const() {"value":1}
  v27:u64 = int.add.wrap(v15,v26)
  jump b1(v12,v13,v14,v27)
block b3(v16:mutbuf,v17:mutbuf)
  v28:u64 = const() {"value":34}
  v29:u64 = call(v16,v17,v28) {"function":"qmodulet0_f66"}
  v30:u64 = const() {"value":0}
  ret(v30)
end
fn qmodulet0_f69(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3)
block b1(v4:mutbuf,v5:mutbuf,v6:u64,v7:u64)
  v8:u64 = const() {"value":100}
  v9:bool = compare.ge(v6,v8)
  branch v9 b2(v4,v5,v6,v7) b3(v4,v5,v6,v7)
block b2(v10:mutbuf,v11:mutbuf,v12:u64,v13:u64)
  v18:u64 = const() {"value":100}
  v19:u64 = int.sub.wrap(v12,v18)
  v20:u64 = const() {"value":1}
  v21:u64 = int.add.wrap(v13,v20)
  jump b1(v10,v11,v19,v21)
block b3(v14:mutbuf,v15:mutbuf,v16:u64,v17:u64)
  v22:u64 = const() {"value":0}
  jump b4(v14,v15,v16,v17,v22)
block b4(v23:mutbuf,v24:mutbuf,v25:u64,v26:u64,v27:u64)
  v28:u64 = const() {"value":10}
  v29:bool = compare.ge(v25,v28)
  branch v29 b5(v23,v24,v25,v26,v27) b6(v23,v24,v25,v26,v27)
block b5(v30:mutbuf,v31:mutbuf,v32:u64,v33:u64,v34:u64)
  v40:u64 = const() {"value":10}
  v41:u64 = int.sub.wrap(v32,v40)
  v42:u64 = const() {"value":1}
  v43:u64 = int.add.wrap(v34,v42)
  jump b4(v30,v31,v41,v33,v43)
block b6(v35:mutbuf,v36:mutbuf,v37:u64,v38:u64,v39:u64)
  v44:u64 = const() {"value":0}
  v45:bool = compare.ne(v38,v44)
  branch v45 b7(v35,v36,v37,v38,v39) b9(v35,v36,v37,v38,v39)
block b7(v46:mutbuf,v47:mutbuf,v48:u64,v49:u64,v50:u64)
  v56:u64 = const() {"value":48}
  v57:u64 = int.add.wrap(v56,v49)
  v58:u64 = call(v46,v47,v57) {"function":"qmodulet0_f66"}
  jump b9(v46,v47,v48,v49,v50)
block b9(v59:mutbuf,v60:mutbuf,v61:u64,v62:u64,v63:u64)
  v64:u64 = const() {"value":0}
  v65:bool = compare.ne(v62,v64)
  v66:bool = compare.ne(v63,v64)
  v67:bool = bool.or(v65,v66)
  branch v67 b10(v59,v60,v61,v63) b12(v59,v60,v61)
block b10(v68:mutbuf,v69:mutbuf,v70:u64,v72:u64)
  v78:u64 = const() {"value":48}
  v79:u64 = int.add.wrap(v78,v72)
  v80:u64 = call(v68,v69,v79) {"function":"qmodulet0_f66"}
  jump b12(v68,v69,v70)
block b12(v81:mutbuf,v82:mutbuf,v83:u64)
  v86:u64 = const() {"value":48}
  v87:u64 = int.add.wrap(v86,v83)
  v88:u64 = call(v81,v82,v87) {"function":"qmodulet0_f66"}
  v89:u64 = const() {"value":0}
  ret(v89)
end
fn qmodulet0_f70(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":0}
  v4:bool = compare.eq(v2,v3)
  branch v4 b1(v0,v1) b2(v0,v1,v2)
block b1(v5:mutbuf,v6:mutbuf)
  v11:u64 = const() {"value":4}
  v12:u64 = const() {"value":1819047278}
  v13:u64 = const() {"value":0}
  v14:u64 = call(v5,v6,v11,v12,v13,v13) {"function":"qmodulet0_f67"}
  jump b3(v5,v6)
block b2(v8:mutbuf,v9:mutbuf,v10:u64)
  v15:u64 = call(v8,v9,v10) {"function":"qmodulet0_f69"}
  jump b3(v8,v9)
block b3(v16:mutbuf,v17:mutbuf)
  v19:u64 = const() {"value":0}
  ret(v19)
end
fn qmodulet0_f71(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":0}
  v4:bool = compare.eq(v2,v3)
  branch v4 b1(v0,v1) b2(v0,v1,v2)
block b1(v5:mutbuf,v6:mutbuf)
  v11:u64 = const() {"value":4}
  v12:u64 = const() {"value":1819047278}
  v13:u64 = const() {"value":0}
  v14:u64 = call(v5,v6,v11,v12,v13,v13) {"function":"qmodulet0_f67"}
  jump b3(v5,v6)
block b2(v8:mutbuf,v9:mutbuf,v10:u64)
  v15:u64 = call(v8,v9,v10) {"function":"qmodulet0_f68"}
  jump b3(v8,v9)
block b3(v16:mutbuf,v17:mutbuf)
  v19:u64 = const() {"value":0}
  ret(v19)
end
fn qmodulet0_f72(v0:mutbuf,v1:mutbuf,v2:u64) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":100663296}
  v4:u64 = const() {"value":136}
  v5:u64 = int.add.wrap(v3,v4)
  v6:u64 = const() {"value":64}
  v7:u64 = call(v1,v5,v6) {"function":"qmodulef0_f21"}
  v8:u64 = const() {"value":144}
  v9:u64 = int.add.wrap(v3,v8)
  v10:u64 = const() {"value":0}
  v11:u64 = call(v1,v9,v10) {"function":"qmodulef0_f21"}
  v12:u64 = const() {"value":10}
  v13:u64 = const() {"value":2482439353359671931}
  v14:u64 = const() {"value":23354}
  v15:u64 = call(v0,v1,v12,v13,v14,v10) {"function":"qmodulet0_f67"}
  v16:u64 = const() {"value":1}
  jump b1(v0,v1,v2,v16,v10)
block b1(v17:mutbuf,v18:mutbuf,v19:u64,v20:u64,v21:u64)
  v22:u64 = const() {"value":100663296}
  v23:u64 = const() {"value":16}
  v24:u64 = int.add.wrap(v22,v23)
  v25:u64 = call(v18,v24) {"function":"qmodulef0_f20"}
  v26:bool = compare.le(v20,v25)
  branch v26 b2(v17,v18,v19,v20,v21) b3(v17,v18,v19)
block b2(v27:mutbuf,v28:mutbuf,v29:u64,v30:u64,v31:u64)
  v37:u64 = call(v30) {"function":"qmodulec0_f17"}
  v38:u64 = const() {"value":37872}
  v39:u64 = int.add.wrap(v37,v38)
  v40:u64 = call(v28,v39) {"function":"qmodulef0_f20"}
  v41:u64 = const() {"value":1}
  v42:bool = compare.eq(v40,v41)
  branch v42 b4(v27,v28,v29,v30,v31,v37) b5(v27,v28,v29,v30,v31,v42)
block b3(v32:mutbuf,v33:mutbuf,v34:u64)
  v106:u64 = const() {"value":2}
  v107:u64 = const() {"value":32093}
  v108:u64 = const() {"value":0}
  v109:u64 = call(v32,v33,v106,v107,v108,v108) {"function":"qmodulet0_f67"}
  v110:u64 = const() {"value":100663296}
  v111:u64 = const() {"value":144}
  v112:u64 = int.add.wrap(v110,v111)
  v113:u64 = call(v33,v112) {"function":"qmodulef0_f20"}
  v114:bool = compare.ne(v113,v108)
  branch v114 b12(v32,v33) b13(v32,v33,v34)
block b4(v43:mutbuf,v44:mutbuf,v45:u64,v46:u64,v47:u64,v48:u64)
  v57:u64 = const() {"value":37880}
  v58:u64 = int.add.wrap(v48,v57)
  v59:u64 = call(v44,v58) {"function":"qmodulef0_f20"}
  v60:u64 = const() {"value":0}
  v61:bool = compare.eq(v59,v60)
  jump b5(v43,v44,v45,v46,v47,v61)
block b5(v50:mutbuf,v51:mutbuf,v52:u64,v53:u64,v54:u64,v56:bool)
  branch v56 b6(v50,v51,v52,v53,v54) b11(v50,v51,v52,v53,v54)
block b6(v62:mutbuf,v63:mutbuf,v64:u64,v65:u64,v66:u64)
  v74:u64 = const() {"value":0}
  v75:bool = compare.ne(v66,v74)
  branch v75 b8(v62,v63,v64,v65) b10(v62,v63,v64,v65)
block b8(v76:mutbuf,v77:mutbuf,v78:u64,v79:u64)
  v88:u64 = const() {"value":44}
  v89:u64 = call(v76,v77,v88) {"function":"qmodulet0_f66"}
  jump b10(v76,v77,v78,v79)
block b10(v90:mutbuf,v91:mutbuf,v92:u64,v93:u64)
  v96:u64 = call(v90,v91,v93) {"function":"qmodulet0_f73"}
  v97:u64 = const() {"value":1}
  jump b11(v90,v91,v92,v93,v97)
block b11(v98:mutbuf,v99:mutbuf,v100:u64,v101:u64,v102:u64)
  v104:u64 = const() {"value":1}
  v105:u64 = int.add.wrap(v101,v104)
  jump b1(v98,v99,v100,v105,v102)
block b12(v115:mutbuf,v116:mutbuf)
  v125:u64 = const() {"value":4294967280}
  v126:u32 = int.cast(v125) {"mode":"wrap"}
  ret(v126)
block b13(v120:mutbuf,v121:mutbuf,v122:u64)
  v127:u64 = const() {"value":1}
  jump b14(v120,v121,v122,v127)
block b14(v128:mutbuf,v129:mutbuf,v130:u64,v131:u64)
  v133:u64 = const() {"value":100663296}
  v134:u64 = const() {"value":16}
  v135:u64 = int.add.wrap(v133,v134)
  v136:u64 = call(v129,v135) {"function":"qmodulef0_f20"}
  v137:bool = compare.le(v131,v136)
  branch v137 b15(v128,v129,v130,v131) b16(v128,v129,v130)
block b15(v138:mutbuf,v139:mutbuf,v140:u64,v141:u64)
  v148:u64 = call(v141) {"function":"qmodulec0_f17"}
  v149:u64 = const() {"value":37872}
  v150:u64 = int.add.wrap(v148,v149)
  v151:u64 = call(v139,v150) {"function":"qmodulef0_f20"}
  v152:u64 = const() {"value":1}
  v153:bool = compare.eq(v151,v152)
  branch v153 b17(v138,v139,v140,v141,v148) b19(v138,v139,v140,v141)
block b16(v143:mutbuf,v144:mutbuf,v145:u64)
  v178:u64 = const() {"value":0}
  v179:u64 = const() {"value":3544421251336456520}
  v180:u64 = call(v143,v178,v179) {"function":"qmodulef0_f21"}
  v181:u64 = const() {"value":8}
  v182:u64 = call(v144) {"function":"qmodulet0_f2"}
  v183:u64 = call(v143,v181,v182) {"function":"qmodulef0_f21"}
  v184:u64 = const() {"value":16}
  v185:u64 = call(v143,v184,v145) {"function":"qmodulef0_f21"}
  v186:u64 = const() {"value":24}
  v187:u64 = const() {"value":100663296}
  v188:u64 = const() {"value":136}
  v189:u64 = int.add.wrap(v187,v188)
  v190:u64 = call(v144,v189) {"function":"qmodulef0_f20"}
  v191:u64 = const() {"value":64}
  v192:u64 = int.sub.wrap(v190,v191)
  v193:u64 = call(v143,v186,v192) {"function":"qmodulef0_f21"}
  v194:u64 = const() {"value":32}
  v195:u64 = int.add.wrap(v187,v186)
  v196:u64 = call(v144,v195) {"function":"qmodulef0_f20"}
  v197:u64 = call(v143,v194,v196) {"function":"qmodulef0_f21"}
  v198:u64 = const() {"value":40}
  v199:u64 = int.add.wrap(v187,v184)
  v200:u64 = call(v144,v199) {"function":"qmodulef0_f20"}
  v201:u64 = int.sub.wrap(v200,v184)
  v202:u64 = call(v144,v195) {"function":"qmodulef0_f20"}
  v203:u64 = int.sub.wrap(v201,v202)
  v204:u64 = call(v143,v198,v203) {"function":"qmodulef0_f21"}
  v205:u64 = const() {"value":48}
  v206:u64 = int.add.wrap(v187,v194)
  v207:u64 = call(v144,v206) {"function":"qmodulef0_f20"}
  v208:u64 = call(v143,v205,v207) {"function":"qmodulef0_f21"}
  v209:u64 = const() {"value":56}
  v210:u64 = call(v143,v209,v178) {"function":"qmodulef0_f21"}
  v211:u64 = call(v144,v189) {"function":"qmodulef0_f20"}
  v212:u32 = int.cast(v211) {"mode":"wrap"}
  ret(v212)
block b17(v154:mutbuf,v155:mutbuf,v156:u64,v157:u64,v159:u64)
  v166:u64 = const() {"value":37880}
  v167:u64 = int.add.wrap(v159,v166)
  v168:u64 = const() {"value":1}
  v169:u64 = call(v155,v167,v168) {"function":"qmodulef0_f21"}
  jump b19(v154,v155,v156,v157)
block b19(v170:mutbuf,v171:mutbuf,v172:u64,v173:u64)
  v176:u64 = const() {"value":1}
  v177:u64 = int.add.wrap(v173,v176)
  jump b14(v170,v171,v172,v177)
end
fn qmodulet0_f73(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = call(v2) {"function":"qmodulec0_f17"}
  v4:u64 = call(v1,v3) {"function":"qmodulef0_f20"}
  v5:u64 = const() {"value":9}
  v6:u64 = const() {"value":4189037491545776763}
  v7:u64 = const() {"value":91}
  v8:u64 = const() {"value":0}
  v9:u64 = call(v0,v1,v5,v6,v7,v8) {"function":"qmodulet0_f67"}
  jump b1(v0,v1,v2,v3,v4,v8)
block b1(v10:mutbuf,v11:mutbuf,v12:u64,v13:u64,v14:u64,v15:u64)
  v16:u64 = const() {"value":16}
  v17:u64 = int.add.wrap(v13,v16)
  v18:u64 = call(v11,v17) {"function":"qmodulef0_f20"}
  v19:bool = compare.lt(v15,v18)
  branch v19 b2(v10,v11,v12,v13,v14,v15) b3(v10,v11,v12,v13,v14)
block b2(v20:mutbuf,v21:mutbuf,v22:u64,v23:u64,v24:u64,v25:u64)
  v32:u64 = const() {"value":0}
  v33:bool = compare.ne(v25,v32)
  branch v33 b4(v20,v21,v22,v23,v24,v25) b6(v20,v21,v22,v23,v24,v25)
block b3(v26:mutbuf,v27:mutbuf,v28:u64,v29:u64,v30:u64)
  v63:u64 = const() {"value":11}
  v64:u64 = const() {"value":7305804385079143517}
  v65:u64 = const() {"value":3809900}
  v66:u64 = const() {"value":0}
  v67:u64 = call(v26,v27,v63,v64,v65,v66) {"function":"qmodulet0_f67"}
  v68:u64 = const() {"value":37832}
  v69:u64 = int.add.wrap(v29,v68)
  v70:u64 = call(v27,v69) {"function":"qmodulef0_f20"}
  v71:u64 = call(v26,v27,v70) {"function":"qmodulet0_f71"}
  v72:u64 = const() {"value":10}
  v73:u64 = const() {"value":8314889994848576044}
  v74:u64 = const() {"value":14882}
  v75:u64 = call(v26,v27,v72,v73,v74,v66) {"function":"qmodulet0_f67"}
  v76:u64 = const() {"value":2}
  v77:bool = compare.eq(v30,v76)
  branch v77 b7(v26,v27,v28,v29,v30) b8(v26,v27,v28,v29,v30)
block b4(v34:mutbuf,v35:mutbuf,v36:u64,v37:u64,v38:u64,v39:u64)
  v46:u64 = const() {"value":44}
  v47:u64 = call(v34,v35,v46) {"function":"qmodulet0_f66"}
  jump b6(v34,v35,v36,v37,v38,v39)
block b6(v48:mutbuf,v49:mutbuf,v50:u64,v51:u64,v52:u64,v53:u64)
  v54:u64 = const() {"value":24}
  v55:u64 = int.add.wrap(v51,v54)
  v56:u64 = const() {"value":8}
  v57:u64 = int.mul.wrap(v53,v56)
  v58:u64 = int.add.wrap(v55,v57)
  v59:u64 = call(v49,v58) {"function":"qmodulef0_f20"}
  v60:u64 = call(v48,v49,v59) {"function":"qmodulet0_f69"}
  v61:u64 = const() {"value":1}
  v62:u64 = int.add.wrap(v53,v61)
  jump b1(v48,v49,v50,v51,v52,v62)
block b7(v78:mutbuf,v79:mutbuf,v80:u64,v81:u64,v82:u64)
  v90:u64 = const() {"value":2}
  v91:u64 = const() {"value":23899}
  v92:u64 = const() {"value":0}
  v93:u64 = call(v78,v79,v90,v91,v92,v92) {"function":"qmodulet0_f67"}
  jump b9(v78,v79,v80,v81,v82)
block b8(v84:mutbuf,v85:mutbuf,v86:u64,v87:u64,v88:u64)
  v94:u64 = const() {"value":0}
  v95:u64 = const() {"value":4256}
  v96:u64 = int.add.wrap(v87,v95)
  v97:u64 = call(v85,v96) {"function":"qmodulef0_f20"}
  v98:u64 = call(v84,v85,v87,v94,v97) {"function":"qmodulet0_f74"}
  jump b9(v84,v85,v86,v87,v88)
block b9(v99:mutbuf,v100:mutbuf,v101:u64,v102:u64,v103:u64)
  v105:u64 = const() {"value":9}
  v106:u64 = const() {"value":4189038565187265068}
  v107:u64 = const() {"value":91}
  v108:u64 = const() {"value":0}
  v109:u64 = call(v99,v100,v105,v106,v107,v108) {"function":"qmodulet0_f67"}
  jump b10(v99,v100,v101,v102,v103,v108)
block b10(v110:mutbuf,v111:mutbuf,v112:u64,v113:u64,v114:u64,v115:u64)
  v116:u64 = const() {"value":152}
  v117:u64 = int.add.wrap(v113,v116)
  v118:u64 = call(v111,v117) {"function":"qmodulef0_f20"}
  v119:bool = compare.lt(v115,v118)
  branch v119 b11(v110,v111,v112,v113,v114,v115) b12(v110,v111,v112,v113,v114)
block b11(v120:mutbuf,v121:mutbuf,v122:u64,v123:u64,v124:u64,v125:u64)
  v132:u64 = const() {"value":0}
  v133:bool = compare.ne(v125,v132)
  branch v133 b13(v120,v121,v122,v123,v124,v125) b15(v120,v121,v122,v123,v124,v125)
block b12(v126:mutbuf,v127:mutbuf,v128:u64,v129:u64,v130:u64)
  v163:u64 = const() {"value":7}
  v164:u64 = const() {"value":16363363305139293}
  v165:u64 = const() {"value":0}
  v166:u64 = call(v126,v127,v163,v164,v165,v165) {"function":"qmodulet0_f67"}
  v167:u64 = call(v126,v127,v128) {"function":"qmodulet0_f69"}
  v168:u64 = const() {"value":9}
  v169:u64 = const() {"value":4189021028785791532}
  v170:u64 = const() {"value":34}
  v171:u64 = call(v126,v127,v168,v169,v170,v165) {"function":"qmodulet0_f67"}
  v172:bool = compare.eq(v130,v165)
  branch v172 b16(v126,v127,v128,v129,v130) b17(v126,v127,v128,v129,v130)
block b13(v134:mutbuf,v135:mutbuf,v136:u64,v137:u64,v138:u64,v139:u64)
  v146:u64 = const() {"value":44}
  v147:u64 = call(v134,v135,v146) {"function":"qmodulet0_f66"}
  jump b15(v134,v135,v136,v137,v138,v139)
block b15(v148:mutbuf,v149:mutbuf,v150:u64,v151:u64,v152:u64,v153:u64)
  v154:u64 = const() {"value":160}
  v155:u64 = int.add.wrap(v151,v154)
  v156:u64 = const() {"value":8}
  v157:u64 = int.mul.wrap(v153,v156)
  v158:u64 = int.add.wrap(v155,v157)
  v159:u64 = call(v149,v158) {"function":"qmodulef0_f20"}
  v160:u64 = call(v148,v149,v159) {"function":"qmodulet0_f69"}
  v161:u64 = const() {"value":1}
  v162:u64 = int.add.wrap(v153,v161)
  jump b10(v148,v149,v150,v151,v152,v162)
block b16(v173:mutbuf,v174:mutbuf,v175:u64,v176:u64,v177:u64)
  v185:u64 = const() {"value":9}
  v186:u64 = const() {"value":8532478965186130544}
  v187:u64 = const() {"value":101}
  v188:u64 = const() {"value":0}
  v189:u64 = call(v173,v174,v185,v186,v187,v188) {"function":"qmodulet0_f67"}
  jump b27(v173,v174,v175,v176,v177)
block b17(v179:mutbuf,v180:mutbuf,v181:u64,v182:u64,v183:u64)
  v190:u64 = const() {"value":1}
  v191:bool = compare.eq(v183,v190)
  branch v191 b18(v179,v180,v181,v182,v183) b19(v179,v180,v181,v182,v183)
block b18(v192:mutbuf,v193:mutbuf,v194:u64,v195:u64,v196:u64)
  v204:u64 = const() {"value":6}
  v205:u64 = const() {"value":110442657834354}
  v206:u64 = const() {"value":0}
  v207:u64 = call(v192,v193,v204,v205,v206,v206) {"function":"qmodulet0_f67"}
  jump b27(v192,v193,v194,v195,v196)
block b19(v198:mutbuf,v199:mutbuf,v200:u64,v201:u64,v202:u64)
  v208:u64 = const() {"value":2}
  v209:bool = compare.eq(v202,v208)
  branch v209 b20(v198,v199,v200,v201,v202) b21(v198,v199,v200,v201,v202)
block b20(v210:mutbuf,v211:mutbuf,v212:u64,v213:u64,v214:u64)
  v222:u64 = const() {"value":4}
  v223:u64 = const() {"value":1836412517}
  v224:u64 = const() {"value":0}
  v225:u64 = call(v210,v211,v222,v223,v224,v224) {"function":"qmodulet0_f67"}
  jump b27(v210,v211,v212,v213,v214)
block b21(v216:mutbuf,v217:mutbuf,v218:u64,v219:u64,v220:u64)
  v226:u64 = const() {"value":3}
  v227:bool = compare.eq(v220,v226)
  branch v227 b22(v216,v217,v218,v219,v220) b23(v216,v217,v218,v219,v220)
block b22(v228:mutbuf,v229:mutbuf,v230:u64,v231:u64,v232:u64)
  v240:u64 = const() {"value":4}
  v241:u64 = const() {"value":1802723700}
  v242:u64 = const() {"value":0}
  v243:u64 = call(v228,v229,v240,v241,v242,v242) {"function":"qmodulet0_f67"}
  jump b27(v228,v229,v230,v231,v232)
block b23(v234:mutbuf,v235:mutbuf,v236:u64,v237:u64,v238:u64)
  v244:u64 = const() {"value":14}
  v245:u64 = const() {"value":6875977836641018224}
  v246:u64 = const() {"value":110442657834354}
  v247:u64 = const() {"value":0}
  v248:u64 = call(v234,v235,v244,v245,v246,v247) {"function":"qmodulet0_f67"}
  jump b27(v234,v235,v236,v237,v238)
block b27(v267:mutbuf,v268:mutbuf,v269:u64,v270:u64,v271:u64)
  v273:u64 = const() {"value":11}
  v274:u64 = const() {"value":7018136993391586338}
  v275:u64 = const() {"value":3809906}
  v276:u64 = const() {"value":0}
  v277:u64 = call(v267,v268,v273,v274,v275,v276) {"function":"qmodulet0_f67"}
  v278:u64 = const() {"value":37840}
  v279:u64 = int.add.wrap(v270,v278)
  v280:u64 = call(v268,v279) {"function":"qmodulef0_f20"}
  v281:bool = compare.eq(v280,v276)
  branch v281 b28(v267,v268,v269,v270,v271) b29(v267,v268,v269,v270,v271)
block b28(v282:mutbuf,v283:mutbuf,v284:u64,v285:u64,v286:u64)
  v294:u64 = const() {"value":5}
  v295:u64 = const() {"value":435728179558}
  v296:u64 = const() {"value":0}
  v297:u64 = call(v282,v283,v294,v295,v296,v296) {"function":"qmodulet0_f67"}
  jump b30(v282,v283,v284,v285,v286)
block b29(v288:mutbuf,v289:mutbuf,v290:u64,v291:u64,v292:u64)
  v298:u64 = const() {"value":4}
  v299:u64 = const() {"value":1702195828}
  v300:u64 = const() {"value":0}
  v301:u64 = call(v288,v289,v298,v299,v300,v300) {"function":"qmodulet0_f67"}
  jump b30(v288,v289,v290,v291,v292)
block b30(v302:mutbuf,v303:mutbuf,v304:u64,v305:u64,v306:u64)
  v308:u64 = const() {"value":8}
  v309:u64 = const() {"value":4189022123868430892}
  v310:u64 = const() {"value":0}
  v311:u64 = call(v302,v303,v308,v309,v310,v310) {"function":"qmodulet0_f67"}
  v312:bool = compare.eq(v306,v310)
  branch v312 b31(v302,v303,v304,v305) b32(v302,v303,v305,v306)
block b31(v313:mutbuf,v314:mutbuf,v315:u64,v316:u64)
  v325:u64 = const() {"value":34}
  v326:u64 = call(v313,v314,v325) {"function":"qmodulet0_f66"}
  v327:u64 = call(v313,v314,v315) {"function":"qmodulet0_f77"}
  v328:u64 = call(v313,v314,v325) {"function":"qmodulet0_f66"}
  jump b36(v313,v314,v316)
block b32(v319:mutbuf,v320:mutbuf,v322:u64,v323:u64)
  v329:u64 = const() {"value":4}
  v330:bool = compare.eq(v323,v329)
  branch v330 b33(v319,v320,v322) b34(v319,v320,v322)
block b33(v331:mutbuf,v332:mutbuf,v334:u64)
  v343:u64 = const() {"value":4}
  v344:u64 = const() {"value":1819047278}
  v345:u64 = const() {"value":0}
  v346:u64 = call(v331,v332,v343,v344,v345,v345) {"function":"qmodulet0_f67"}
  jump b36(v331,v332,v334)
block b34(v337:mutbuf,v338:mutbuf,v340:u64)
  v347:u64 = const() {"value":8}
  v348:u64 = int.add.wrap(v340,v347)
  v349:u64 = call(v338,v348) {"function":"qmodulef0_f20"}
  v350:u64 = call(v338,v349) {"function":"qmodulet0_f19"}
  v351:u64 = const() {"value":256}
  v352:u64 = call(v338,v350,v351) {"function":"qmodulet0_f11"}
  v353:u64 = call(v337,v338,v352) {"function":"qmodulet0_f68"}
  jump b36(v337,v338,v340)
block b36(v360:mutbuf,v361:mutbuf,v363:u64)
  v366:u64 = const() {"value":8}
  v367:u64 = const() {"value":4189029816389870124}
  v368:u64 = const() {"value":0}
  v369:u64 = call(v360,v361,v366,v367,v368,v368) {"function":"qmodulet0_f67"}
  v370:u64 = const() {"value":37824}
  v371:u64 = int.add.wrap(v363,v370)
  v372:u64 = call(v361,v371) {"function":"qmodulef0_f20"}
  v373:u64 = call(v360,v361,v372) {"function":"qmodulet0_f71"}
  v374:u64 = const() {"value":10}
  v375:u64 = const() {"value":7237970023832232492}
  v376:u64 = const() {"value":14882}
  v377:u64 = call(v360,v361,v374,v375,v376,v368) {"function":"qmodulet0_f67"}
  v378:u64 = const() {"value":37864}
  v379:u64 = int.add.wrap(v363,v378)
  v380:u64 = call(v361,v379) {"function":"qmodulef0_f20"}
  v381:u64 = call(v360,v361,v380) {"function":"qmodulet0_f70"}
  v382:u64 = const() {"value":8389209344368058924}
  v383:u64 = call(v360,v361,v374,v382,v376,v368) {"function":"qmodulet0_f67"}
  v384:u64 = const() {"value":37816}
  v385:u64 = int.add.wrap(v363,v384)
  v386:u64 = call(v361,v385) {"function":"qmodulef0_f20"}
  v387:u64 = call(v360,v361,v386) {"function":"qmodulet0_f70"}
  v388:u64 = const() {"value":9}
  v389:u64 = const() {"value":2478515131851678252}
  v390:u64 = const() {"value":58}
  v391:u64 = call(v360,v361,v388,v389,v390,v368) {"function":"qmodulet0_f67"}
  v392:u64 = const() {"value":37808}
  v393:u64 = int.add.wrap(v363,v392)
  v394:u64 = call(v361,v393) {"function":"qmodulef0_f20"}
  v395:u64 = call(v360,v361,v394) {"function":"qmodulet0_f70"}
  v396:u64 = const() {"value":13}
  v397:u64 = const() {"value":7953754356895326764}
  v398:u64 = const() {"value":391817360244}
  v399:u64 = call(v360,v361,v396,v397,v398,v368) {"function":"qmodulet0_f67"}
  jump b37(v360,v361,v363,v368)
block b37(v400:mutbuf,v401:mutbuf,v403:u64,v405:u64)
  v406:u64 = const() {"value":37032}
  v407:u64 = int.add.wrap(v403,v406)
  v408:u64 = call(v401,v407) {"function":"qmodulef0_f20"}
  v409:bool = compare.lt(v405,v408)
  branch v409 b38(v400,v401,v403,v405) b39(v400,v401)
block b38(v410:mutbuf,v411:mutbuf,v413:u64,v415:u64)
  v422:u64 = const() {"value":0}
  v423:bool = compare.ne(v415,v422)
  branch v423 b40(v410,v411,v413,v415) b42(v410,v411,v413,v415)
block b39(v416:mutbuf,v417:mutbuf)
  v466:u64 = const() {"value":2}
  v467:u64 = const() {"value":32093}
  v468:u64 = const() {"value":0}
  v469:u64 = call(v416,v417,v466,v467,v468,v468) {"function":"qmodulet0_f67"}
  ret(v468)
block b40(v424:mutbuf,v425:mutbuf,v427:u64,v429:u64)
  v436:u64 = const() {"value":44}
  v437:u64 = call(v424,v425,v436) {"function":"qmodulet0_f66"}
  jump b42(v424,v425,v427,v429)
block b42(v438:mutbuf,v439:mutbuf,v441:u64,v443:u64)
  v444:u64 = const() {"value":37040}
  v445:u64 = int.add.wrap(v441,v444)
  v446:u64 = const() {"value":24}
  v447:u64 = int.mul.wrap(v443,v446)
  v448:u64 = int.add.wrap(v445,v447)
  v449:u64 = const() {"value":91}
  v450:u64 = call(v438,v439,v449) {"function":"qmodulet0_f66"}
  v451:u64 = call(v439,v448) {"function":"qmodulef0_f20"}
  v452:u64 = call(v438,v439,v451) {"function":"qmodulet0_f68"}
  v453:u64 = const() {"value":44}
  v454:u64 = call(v438,v439,v453) {"function":"qmodulet0_f66"}
  v455:u64 = const() {"value":8}
  v456:u64 = int.add.wrap(v448,v455)
  v457:u64 = call(v439,v456) {"function":"qmodulef0_f20"}
  v458:u64 = const() {"value":16}
  v459:u64 = int.add.wrap(v448,v458)
  v460:u64 = call(v439,v459) {"function":"qmodulef0_f20"}
  v461:u64 = call(v438,v439,v441,v457,v460) {"function":"qmodulet0_f74"}
  v462:u64 = const() {"value":93}
  v463:u64 = call(v438,v439,v462) {"function":"qmodulet0_f66"}
  v464:u64 = const() {"value":1}
  v465:u64 = int.add.wrap(v443,v464)
  jump b37(v438,v439,v441,v465)
end
fn qmodulet0_f74(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":91}
  v6:u64 = call(v0,v1,v5) {"function":"qmodulet0_f66"}
  v7:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4,v7)
block b1(v8:mutbuf,v9:mutbuf,v10:u64,v11:u64,v12:u64,v13:u64)
  v14:bool = compare.lt(v13,v12)
  branch v14 b2(v8,v9,v10,v11,v12,v13) b3(v8,v9)
block b2(v15:mutbuf,v16:mutbuf,v17:u64,v18:u64,v19:u64,v20:u64)
  v27:u64 = const() {"value":0}
  v28:bool = compare.ne(v20,v27)
  branch v28 b4(v15,v16,v17,v18,v19,v20) b6(v15,v16,v17,v18,v19,v20)
block b3(v21:mutbuf,v22:mutbuf)
  v70:u64 = const() {"value":93}
  v71:u64 = call(v21,v22,v70) {"function":"qmodulet0_f66"}
  v72:u64 = const() {"value":0}
  ret(v72)
block b4(v29:mutbuf,v30:mutbuf,v31:u64,v32:u64,v33:u64,v34:u64)
  v41:u64 = const() {"value":44}
  v42:u64 = call(v29,v30,v41) {"function":"qmodulet0_f66"}
  jump b6(v29,v30,v31,v32,v33,v34)
block b6(v43:mutbuf,v44:mutbuf,v45:u64,v46:u64,v47:u64,v48:u64)
  v49:u64 = const() {"value":91}
  v50:u64 = call(v43,v44,v49) {"function":"qmodulet0_f66"}
  v51:u64 = const() {"value":4264}
  v52:u64 = int.add.wrap(v45,v51)
  v53:u64 = int.add.wrap(v46,v48)
  v54:u64 = const() {"value":16}
  v55:u64 = int.mul.wrap(v53,v54)
  v56:u64 = int.add.wrap(v52,v55)
  v57:u64 = call(v44,v56) {"function":"qmodulef0_f20"}
  v58:u64 = call(v43,v44,v57) {"function":"qmodulet0_f68"}
  v59:u64 = const() {"value":44}
  v60:u64 = call(v43,v44,v59) {"function":"qmodulet0_f66"}
  v61:u64 = const() {"value":4272}
  v62:u64 = int.add.wrap(v45,v61)
  v63:u64 = int.add.wrap(v62,v55)
  v64:u64 = call(v44,v63) {"function":"qmodulef0_f20"}
  v65:u64 = call(v43,v44,v64) {"function":"qmodulet0_f69"}
  v66:u64 = const() {"value":93}
  v67:u64 = call(v43,v44,v66) {"function":"qmodulet0_f66"}
  v68:u64 = const() {"value":1}
  v69:u64 = int.add.wrap(v48,v68)
  jump b1(v43,v44,v45,v46,v47,v69)
end
fn qmodulet0_f75(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v1) {"function":"qmodulet0_f4"}
  v3:u64 = const() {"value":40}
  v4:u64 = int.add.wrap(v1,v3)
  v5:u64 = call(v0,v4) {"function":"qmodulef0_f20"}
  v6:u64 = int.add.wrap(v2,v5)
  v7:u64 = const() {"value":48}
  v8:u64 = int.add.wrap(v1,v7)
  v9:u64 = call(v0,v8) {"function":"qmodulef0_f20"}
  v10:u64 = const() {"value":2}
  v11:u64 = const() {"value":28783}
  v12:u64 = const() {"value":0}
  v13:u64 = call(v0,v6,v9,v10,v11,v12,v12) {"function":"qmodulet0_f13"}
  v14:u64 = const() {"value":1}
  v15:bool = compare.eq(v13,v14)
  branch v15 b1(v0) b2(v0,v6,v9)
block b1(v16:mutbuf)
  v24:u64 = const() {"value":1}
  ret(v24)
block b2(v20:mutbuf,v22:u64,v23:u64)
  v25:u64 = const() {"value":11}
  v26:u64 = const() {"value":7598814394216506724}
  v27:u64 = const() {"value":7564911}
  v28:u64 = const() {"value":0}
  v29:u64 = call(v20,v22,v23,v25,v26,v27,v28) {"function":"qmodulet0_f13"}
  v30:u64 = const() {"value":1}
  v31:bool = compare.eq(v29,v30)
  branch v31 b3(v20) b4(v20,v22,v23)
block b3(v32:mutbuf)
  v40:u64 = const() {"value":2}
  ret(v40)
block b4(v36:mutbuf,v38:u64,v39:u64)
  v41:u64 = const() {"value":15}
  v42:u64 = const() {"value":8532477904463029618}
  v43:u64 = const() {"value":31078114522259301}
  v44:u64 = const() {"value":0}
  v45:u64 = call(v36,v38,v39,v41,v42,v43,v44) {"function":"qmodulet0_f13"}
  v46:u64 = const() {"value":1}
  v47:bool = compare.eq(v45,v46)
  branch v47 b5(v36) b6(v36,v38,v39)
block b5(v48:mutbuf)
  v56:u64 = const() {"value":4}
  ret(v56)
block b6(v52:mutbuf,v54:u64,v55:u64)
  v57:u64 = const() {"value":15}
  v58:u64 = const() {"value":6875977836641018224}
  v59:u64 = const() {"value":32480064979559794}
  v60:u64 = const() {"value":0}
  v61:u64 = call(v52,v54,v55,v57,v58,v59,v60) {"function":"qmodulet0_f13"}
  v62:u64 = const() {"value":1}
  v63:bool = compare.eq(v61,v62)
  branch v63 b7(v52) b8(v52,v54,v55)
block b7(v64:mutbuf)
  v72:u64 = const() {"value":8}
  ret(v72)
block b8(v68:mutbuf,v70:u64,v71:u64)
  v73:u64 = const() {"value":3}
  v74:u64 = const() {"value":6710642}
  v75:u64 = const() {"value":0}
  v76:u64 = call(v68,v70,v71,v73,v74,v75,v75) {"function":"qmodulet0_f13"}
  v77:u64 = const() {"value":1}
  v78:bool = compare.eq(v76,v77)
  branch v78 b9(v68) b10(v68,v70,v71)
block b9(v79:mutbuf)
  v87:u64 = const() {"value":16}
  ret(v87)
block b10(v83:mutbuf,v85:u64,v86:u64)
  v88:u64 = const() {"value":4}
  v89:u64 = const() {"value":1702060386}
  v90:u64 = const() {"value":0}
  v91:u64 = call(v83,v85,v86,v88,v89,v90,v90) {"function":"qmodulet0_f13"}
  v92:u64 = const() {"value":1}
  v93:bool = compare.eq(v91,v92)
  branch v93 b11(v83) b12(v83,v85,v86)
block b11(v94:mutbuf)
  v102:u64 = const() {"value":32}
  ret(v102)
block b12(v98:mutbuf,v100:u64,v101:u64)
  v103:u64 = const() {"value":11}
  v104:u64 = const() {"value":7596553777019711081}
  v105:u64 = const() {"value":6579578}
  v106:u64 = const() {"value":0}
  v107:u64 = call(v98,v100,v101,v103,v104,v105,v106) {"function":"qmodulet0_f13"}
  v108:u64 = const() {"value":1}
  v109:bool = compare.eq(v107,v108)
  branch v109 b13(v98) b14(v98,v100,v101)
block b13(v110:mutbuf)
  v118:u64 = const() {"value":64}
  ret(v118)
block b14(v114:mutbuf,v116:u64,v117:u64)
  v119:u64 = const() {"value":4}
  v120:u64 = const() {"value":1684957547}
  v121:u64 = const() {"value":0}
  v122:u64 = call(v114,v116,v117,v119,v120,v121,v121) {"function":"qmodulet0_f13"}
  v123:u64 = const() {"value":1}
  v124:bool = compare.eq(v122,v123)
  branch v124 b15(v114) b16(v114,v116,v117)
block b15(v125:mutbuf)
  v133:u64 = const() {"value":128}
  ret(v133)
block b16(v129:mutbuf,v131:u64,v132:u64)
  v134:u64 = const() {"value":4}
  v135:u64 = const() {"value":1701667182}
  v136:u64 = const() {"value":0}
  v137:u64 = call(v129,v131,v132,v134,v135,v136,v136) {"function":"qmodulet0_f13"}
  v138:u64 = const() {"value":1}
  v139:bool = compare.eq(v137,v138)
  branch v139 b17(v129) b18(v129,v131,v132)
block b17(v140:mutbuf)
  v148:u64 = const() {"value":256}
  ret(v148)
block b18(v144:mutbuf,v146:u64,v147:u64)
  v149:u64 = const() {"value":6}
  v150:u64 = const() {"value":126913623515504}
  v151:u64 = const() {"value":0}
  v152:u64 = call(v144,v146,v147,v149,v150,v151,v151) {"function":"qmodulet0_f13"}
  v153:u64 = const() {"value":1}
  v154:bool = compare.eq(v152,v153)
  branch v154 b19(v144) b20(v144,v146,v147)
block b19(v155:mutbuf)
  v163:u64 = const() {"value":512}
  ret(v163)
block b20(v159:mutbuf,v161:u64,v162:u64)
  v164:u64 = const() {"value":6}
  v165:u64 = const() {"value":126875152509286}
  v166:u64 = const() {"value":0}
  v167:u64 = call(v159,v161,v162,v164,v165,v166,v166) {"function":"qmodulet0_f13"}
  v168:u64 = const() {"value":1}
  v169:bool = compare.eq(v167,v168)
  branch v169 b21(v159) b22(v159,v161,v162)
block b21(v170:mutbuf)
  v178:u64 = const() {"value":1024}
  ret(v178)
block b22(v174:mutbuf,v176:u64,v177:u64)
  v179:u64 = const() {"value":8}
  v180:u64 = const() {"value":8319395776320135542}
  v181:u64 = const() {"value":0}
  v182:u64 = call(v174,v176,v177,v179,v180,v181,v181) {"function":"qmodulet0_f13"}
  v183:u64 = const() {"value":1}
  v184:bool = compare.eq(v182,v183)
  branch v184 b23(v174) b24(v174,v176,v177)
block b23(v185:mutbuf)
  v193:u64 = const() {"value":2048}
  ret(v193)
block b24(v189:mutbuf,v191:u64,v192:u64)
  v194:u64 = const() {"value":5}
  v195:u64 = const() {"value":435744240755}
  v196:u64 = const() {"value":0}
  v197:u64 = call(v189,v191,v192,v194,v195,v196,v196) {"function":"qmodulet0_f13"}
  v198:u64 = const() {"value":1}
  v199:bool = compare.eq(v197,v198)
  branch v199 b25(v189) b26(v189,v191,v192)
block b25(v200:mutbuf)
  v208:u64 = const() {"value":4096}
  ret(v208)
block b26(v204:mutbuf,v206:u64,v207:u64)
  v209:u64 = const() {"value":6}
  v210:u64 = const() {"value":128009175786866}
  v211:u64 = const() {"value":0}
  v212:u64 = call(v204,v206,v207,v209,v210,v211,v211) {"function":"qmodulet0_f13"}
  v213:u64 = const() {"value":1}
  v214:bool = compare.eq(v212,v213)
  branch v214 b27(v204) b28(v204,v206,v207)
block b27(v215:mutbuf)
  v223:u64 = const() {"value":8192}
  ret(v223)
block b28(v219:mutbuf,v221:u64,v222:u64)
  v224:u64 = const() {"value":4}
  v225:u64 = const() {"value":1819045744}
  v226:u64 = const() {"value":0}
  v227:u64 = call(v219,v221,v222,v224,v225,v226,v226) {"function":"qmodulet0_f13"}
  v228:u64 = const() {"value":1}
  v229:bool = compare.eq(v227,v228)
  branch v229 b29(v219) b30(v219,v221,v222)
block b29(v230:mutbuf)
  v238:u64 = const() {"value":16384}
  ret(v238)
block b30(v234:mutbuf,v236:u64,v237:u64)
  v239:u64 = const() {"value":6}
  v240:u64 = const() {"value":119182715674979}
  v241:u64 = const() {"value":0}
  v242:u64 = call(v234,v236,v237,v239,v240,v241,v241) {"function":"qmodulet0_f13"}
  v243:u64 = const() {"value":1}
  v244:bool = compare.eq(v242,v243)
  branch v244 b31(v234) b32(v234,v236,v237)
block b31(v245:mutbuf)
  v253:u64 = const() {"value":32768}
  ret(v253)
block b32(v249:mutbuf,v251:u64,v252:u64)
  v254:u64 = const() {"value":4}
  v255:u64 = const() {"value":1701869940}
  v256:u64 = const() {"value":0}
  v257:u64 = call(v249,v251,v252,v254,v255,v256,v256) {"function":"qmodulet0_f13"}
  v258:u64 = const() {"value":1}
  v259:bool = compare.eq(v257,v258)
  branch v259 b33(v249) b34(v249,v251,v252)
block b33(v260:mutbuf)
  v268:u64 = const() {"value":65536}
  ret(v268)
block b34(v264:mutbuf,v266:u64,v267:u64)
  v269:u64 = const() {"value":4}
  v270:u64 = const() {"value":1936159329}
  v271:u64 = const() {"value":0}
  v272:u64 = call(v264,v266,v267,v269,v270,v271,v271) {"function":"qmodulet0_f13"}
  v273:u64 = const() {"value":1}
  v274:bool = compare.eq(v272,v273)
  branch v274 b35(v264) b36(v264,v266,v267)
block b35(v275:mutbuf)
  v283:u64 = const() {"value":131072}
  ret(v283)
block b36(v279:mutbuf,v281:u64,v282:u64)
  v284:u64 = const() {"value":7}
  v285:u64 = const() {"value":30506403037864304}
  v286:u64 = const() {"value":0}
  v287:u64 = call(v279,v281,v282,v284,v285,v286,v286) {"function":"qmodulet0_f13"}
  v288:u64 = const() {"value":1}
  v289:bool = compare.eq(v287,v288)
  branch v289 b37(v279) b38(v279,v281,v282)
block b37(v290:mutbuf)
  v298:u64 = const() {"value":262144}
  ret(v298)
block b38(v294:mutbuf,v296:u64,v297:u64)
  v299:u64 = const() {"value":7}
  v300:u64 = const() {"value":32491060197614962}
  v301:u64 = const() {"value":0}
  v302:u64 = call(v294,v296,v297,v299,v300,v301,v301) {"function":"qmodulet0_f13"}
  v303:u64 = const() {"value":1}
  v304:bool = compare.eq(v302,v303)
  branch v304 b39(v294) b40(v294,v296,v297)
block b39(v305:mutbuf)
  v313:u64 = const() {"value":524288}
  ret(v313)
block b40(v309:mutbuf,v311:u64,v312:u64)
  v314:u64 = const() {"value":12}
  v315:u64 = const() {"value":7809081716759618930}
  v316:u64 = const() {"value":1936613743}
  v317:u64 = const() {"value":0}
  v318:u64 = call(v309,v311,v312,v314,v315,v316,v317) {"function":"qmodulet0_f13"}
  v319:u64 = const() {"value":1}
  v320:bool = compare.eq(v318,v319)
  branch v320 b41(v309) b42(v309,v311,v312)
block b41(v321:mutbuf)
  v329:u64 = const() {"value":1048576}
  ret(v329)
block b42(v325:mutbuf,v327:u64,v328:u64)
  v330:u64 = const() {"value":5}
  v331:u64 = const() {"value":469786321264}
  v332:u64 = const() {"value":0}
  v333:u64 = call(v325,v327,v328,v330,v331,v332,v332) {"function":"qmodulet0_f13"}
  v334:u64 = const() {"value":1}
  v335:bool = compare.eq(v333,v334)
  branch v335 b43(v325) b44(v325,v327,v328)
block b43(v336:mutbuf)
  v344:u64 = const() {"value":2097152}
  ret(v344)
block b44(v340:mutbuf,v342:u64,v343:u64)
  v345:u64 = const() {"value":4}
  v346:u64 = const() {"value":1802723700}
  v347:u64 = const() {"value":0}
  v348:u64 = call(v340,v342,v343,v345,v346,v347,v347) {"function":"qmodulet0_f13"}
  v349:u64 = const() {"value":1}
  v350:bool = compare.eq(v348,v349)
  branch v350 b45(v340) b46(v340,v342,v343)
block b45(v351:mutbuf)
  v359:u64 = const() {"value":4194304}
  ret(v359)
block b46(v355:mutbuf,v357:u64,v358:u64)
  v360:u64 = const() {"value":9}
  v361:u64 = const() {"value":7957695015192261990}
  v362:u64 = const() {"value":115}
  v363:u64 = const() {"value":0}
  v364:u64 = call(v355,v357,v358,v360,v361,v362,v363) {"function":"qmodulet0_f13"}
  v365:u64 = const() {"value":1}
  v366:bool = compare.eq(v364,v365)
  v367:u64 = const() {"value":8388608}
  v368:u64 = select(v366,v367,v363)
  ret(v368)
end
fn qmodulet0_f76(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":4}
  v3:u64 = const() {"value":1819242338}
  v4:u64 = const() {"value":0}
  v5:u64 = call(v0,v1,v2,v3,v4,v4) {"function":"qmodulet0_f14"}
  v6:u64 = const() {"value":1}
  v7:bool = compare.eq(v5,v6)
  branch v7 b1(v0) b2(v0,v1)
block b1(v8:mutbuf)
  v12:u64 = const() {"value":1}
  ret(v12)
block b2(v10:mutbuf,v11:u64)
  v13:u64 = const() {"value":4}
  v14:u64 = const() {"value":1953066613}
  v15:u64 = const() {"value":0}
  v16:u64 = call(v10,v11,v13,v14,v15,v15) {"function":"qmodulet0_f14"}
  v17:u64 = const() {"value":1}
  v18:bool = compare.eq(v16,v17)
  branch v18 b3(v10) b4(v10,v11)
block b3(v19:mutbuf)
  v23:u64 = const() {"value":2}
  ret(v23)
block b4(v21:mutbuf,v22:u64)
  v24:u64 = const() {"value":2}
  v25:u64 = const() {"value":14441}
  v26:u64 = const() {"value":0}
  v27:u64 = call(v21,v22,v24,v25,v26,v26) {"function":"qmodulet0_f14"}
  v28:u64 = const() {"value":1}
  v29:bool = compare.eq(v27,v28)
  branch v29 b5(v21) b6(v21,v22)
block b5(v30:mutbuf)
  v34:u64 = const() {"value":3}
  ret(v34)
block b6(v32:mutbuf,v33:u64)
  v35:u64 = const() {"value":3}
  v36:u64 = const() {"value":3551593}
  v37:u64 = const() {"value":0}
  v38:u64 = call(v32,v33,v35,v36,v37,v37) {"function":"qmodulet0_f14"}
  v39:u64 = const() {"value":1}
  v40:bool = compare.eq(v38,v39)
  branch v40 b7(v32) b8(v32,v33)
block b7(v41:mutbuf)
  v45:u64 = const() {"value":4}
  ret(v45)
block b8(v43:mutbuf,v44:u64)
  v46:u64 = const() {"value":3}
  v47:u64 = const() {"value":3289961}
  v48:u64 = const() {"value":0}
  v49:u64 = call(v43,v44,v46,v47,v48,v48) {"function":"qmodulet0_f14"}
  v50:u64 = const() {"value":1}
  v51:bool = compare.eq(v49,v50)
  branch v51 b9(v43) b10(v43,v44)
block b9(v52:mutbuf)
  v56:u64 = const() {"value":5}
  ret(v56)
block b10(v54:mutbuf,v55:u64)
  v57:u64 = const() {"value":3}
  v58:u64 = const() {"value":3421801}
  v59:u64 = const() {"value":0}
  v60:u64 = call(v54,v55,v57,v58,v59,v59) {"function":"qmodulet0_f14"}
  v61:u64 = const() {"value":1}
  v62:bool = compare.eq(v60,v61)
  branch v62 b11(v54) b12(v54,v55)
block b11(v63:mutbuf)
  v67:u64 = const() {"value":6}
  ret(v67)
block b12(v65:mutbuf,v66:u64)
  v68:u64 = const() {"value":2}
  v69:u64 = const() {"value":14453}
  v70:u64 = const() {"value":0}
  v71:u64 = call(v65,v66,v68,v69,v70,v70) {"function":"qmodulet0_f14"}
  v72:u64 = const() {"value":1}
  v73:bool = compare.eq(v71,v72)
  branch v73 b13(v65) b14(v65,v66)
block b13(v74:mutbuf)
  v78:u64 = const() {"value":7}
  ret(v78)
block b14(v76:mutbuf,v77:u64)
  v79:u64 = const() {"value":3}
  v80:u64 = const() {"value":3551605}
  v81:u64 = const() {"value":0}
  v82:u64 = call(v76,v77,v79,v80,v81,v81) {"function":"qmodulet0_f14"}
  v83:u64 = const() {"value":1}
  v84:bool = compare.eq(v82,v83)
  branch v84 b15(v76) b16(v76,v77)
block b15(v85:mutbuf)
  v89:u64 = const() {"value":8}
  ret(v89)
block b16(v87:mutbuf,v88:u64)
  v90:u64 = const() {"value":3}
  v91:u64 = const() {"value":3289973}
  v92:u64 = const() {"value":0}
  v93:u64 = call(v87,v88,v90,v91,v92,v92) {"function":"qmodulet0_f14"}
  v94:u64 = const() {"value":1}
  v95:bool = compare.eq(v93,v94)
  branch v95 b17(v87) b18(v87,v88)
block b17(v96:mutbuf)
  v100:u64 = const() {"value":9}
  ret(v100)
block b18(v98:mutbuf,v99:u64)
  v101:u64 = const() {"value":3}
  v102:u64 = const() {"value":3421813}
  v103:u64 = const() {"value":0}
  v104:u64 = call(v98,v99,v101,v102,v103,v103) {"function":"qmodulet0_f14"}
  v105:u64 = const() {"value":1}
  v106:bool = compare.eq(v104,v105)
  branch v106 b19(v98) b20(v98,v99)
block b19(v107:mutbuf)
  v111:u64 = const() {"value":10}
  ret(v111)
block b20(v109:mutbuf,v110:u64)
  v112:u64 = const() {"value":5}
  v113:u64 = const() {"value":435845428073}
  v114:u64 = const() {"value":0}
  v115:u64 = call(v109,v110,v112,v113,v114,v114) {"function":"qmodulet0_f14"}
  v116:u64 = const() {"value":1}
  v117:bool = compare.eq(v115,v116)
  branch v117 b21(v109) b22(v109,v110)
block b21(v118:mutbuf)
  v122:u64 = const() {"value":11}
  ret(v122)
block b22(v120:mutbuf,v121:u64)
  v123:u64 = const() {"value":5}
  v124:u64 = const() {"value":435845428085}
  v125:u64 = const() {"value":0}
  v126:u64 = call(v120,v121,v123,v124,v125,v125) {"function":"qmodulet0_f14"}
  v127:u64 = const() {"value":1}
  v128:bool = compare.eq(v126,v127)
  branch v128 b23(v120) b24(v120,v121)
block b23(v129:mutbuf)
  v133:u64 = const() {"value":12}
  ret(v133)
block b24(v131:mutbuf,v132:u64)
  v134:u64 = const() {"value":6}
  v135:u64 = const() {"value":125779835254114}
  v136:u64 = const() {"value":0}
  v137:u64 = call(v131,v132,v134,v135,v136,v136) {"function":"qmodulet0_f14"}
  v138:u64 = const() {"value":1}
  v139:bool = compare.eq(v137,v138)
  branch v139 b25(v131) b26(v131,v132)
block b25(v140:mutbuf)
  v144:u64 = const() {"value":13}
  ret(v144)
block b26(v142:mutbuf,v143:u64)
  v145:u64 = const() {"value":7}
  v146:u64 = const() {"value":28839513075836274}
  v147:u64 = const() {"value":0}
  v148:u64 = call(v142,v143,v145,v146,v147,v147) {"function":"qmodulet0_f14"}
  v149:u64 = const() {"value":1}
  v150:bool = compare.eq(v148,v149)
  branch v150 b27(v142) b28(v142,v143)
block b27(v151:mutbuf)
  v155:u64 = const() {"value":14}
  ret(v155)
block b28(v153:mutbuf,v154:u64)
  v156:u64 = const() {"value":6}
  v157:u64 = const() {"value":112654349006189}
  v158:u64 = const() {"value":0}
  v159:u64 = call(v153,v154,v156,v157,v158,v158) {"function":"qmodulet0_f14"}
  v160:u64 = const() {"value":1}
  v161:bool = compare.eq(v159,v160)
  branch v161 b29(v153) b30(v153,v154)
block b29(v162:mutbuf)
  v166:u64 = const() {"value":15}
  ret(v166)
block b30(v164:mutbuf,v165:u64)
  v167:u64 = const() {"value":5}
  v168:u64 = const() {"value":474214393955}
  v169:u64 = const() {"value":0}
  v170:u64 = call(v164,v165,v167,v168,v169,v169) {"function":"qmodulet0_f14"}
  v171:u64 = const() {"value":1}
  v172:bool = compare.eq(v170,v171)
  branch v172 b31(v164) b32(v164)
block b31(v173:mutbuf)
  v177:u64 = const() {"value":100663352}
  v178:u64 = call(v173,v177) {"function":"qmodulef0_f20"}
  v179:u64 = const() {"value":1}
  v180:bool = compare.eq(v178,v179)
  v181:u64 = const() {"value":16}
  v182:u64 = const() {"value":0}
  v183:u64 = select(v180,v181,v182)
  ret(v183)
block b32(v175:mutbuf)
  v184:u64 = const() {"value":0}
  ret(v184)
end
fn qmodulet0_f77(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":1}
  v4:bool = compare.eq(v2,v3)
  branch v4 b1(v0,v1) b2(v0,v1,v2)
block b1(v5:mutbuf,v6:mutbuf)
  v11:u64 = const() {"value":4}
  v12:u64 = const() {"value":1819242338}
  v13:u64 = const() {"value":0}
  v14:u64 = call(v5,v6,v11,v12,v13,v13) {"function":"qmodulet0_f67"}
  ret(v14)
block b2(v8:mutbuf,v9:mutbuf,v10:u64)
  v15:u64 = const() {"value":2}
  v16:bool = compare.eq(v10,v15)
  branch v16 b3(v8,v9) b4(v8,v9,v10)
block b3(v17:mutbuf,v18:mutbuf)
  v23:u64 = const() {"value":4}
  v24:u64 = const() {"value":1953066613}
  v25:u64 = const() {"value":0}
  v26:u64 = call(v17,v18,v23,v24,v25,v25) {"function":"qmodulet0_f67"}
  ret(v26)
block b4(v20:mutbuf,v21:mutbuf,v22:u64)
  v27:u64 = const() {"value":3}
  v28:bool = compare.eq(v22,v27)
  branch v28 b5(v20,v21) b6(v20,v21,v22)
block b5(v29:mutbuf,v30:mutbuf)
  v35:u64 = const() {"value":2}
  v36:u64 = const() {"value":14441}
  v37:u64 = const() {"value":0}
  v38:u64 = call(v29,v30,v35,v36,v37,v37) {"function":"qmodulet0_f67"}
  ret(v38)
block b6(v32:mutbuf,v33:mutbuf,v34:u64)
  v39:u64 = const() {"value":4}
  v40:bool = compare.eq(v34,v39)
  branch v40 b7(v32,v33) b8(v32,v33,v34)
block b7(v41:mutbuf,v42:mutbuf)
  v47:u64 = const() {"value":3}
  v48:u64 = const() {"value":3551593}
  v49:u64 = const() {"value":0}
  v50:u64 = call(v41,v42,v47,v48,v49,v49) {"function":"qmodulet0_f67"}
  ret(v50)
block b8(v44:mutbuf,v45:mutbuf,v46:u64)
  v51:u64 = const() {"value":5}
  v52:bool = compare.eq(v46,v51)
  branch v52 b9(v44,v45) b10(v44,v45,v46)
block b9(v53:mutbuf,v54:mutbuf)
  v59:u64 = const() {"value":3}
  v60:u64 = const() {"value":3289961}
  v61:u64 = const() {"value":0}
  v62:u64 = call(v53,v54,v59,v60,v61,v61) {"function":"qmodulet0_f67"}
  ret(v62)
block b10(v56:mutbuf,v57:mutbuf,v58:u64)
  v63:u64 = const() {"value":6}
  v64:bool = compare.eq(v58,v63)
  branch v64 b11(v56,v57) b12(v56,v57,v58)
block b11(v65:mutbuf,v66:mutbuf)
  v71:u64 = const() {"value":3}
  v72:u64 = const() {"value":3421801}
  v73:u64 = const() {"value":0}
  v74:u64 = call(v65,v66,v71,v72,v73,v73) {"function":"qmodulet0_f67"}
  ret(v74)
block b12(v68:mutbuf,v69:mutbuf,v70:u64)
  v75:u64 = const() {"value":7}
  v76:bool = compare.eq(v70,v75)
  branch v76 b13(v68,v69) b14(v68,v69,v70)
block b13(v77:mutbuf,v78:mutbuf)
  v83:u64 = const() {"value":2}
  v84:u64 = const() {"value":14453}
  v85:u64 = const() {"value":0}
  v86:u64 = call(v77,v78,v83,v84,v85,v85) {"function":"qmodulet0_f67"}
  ret(v86)
block b14(v80:mutbuf,v81:mutbuf,v82:u64)
  v87:u64 = const() {"value":8}
  v88:bool = compare.eq(v82,v87)
  branch v88 b15(v80,v81) b16(v80,v81,v82)
block b15(v89:mutbuf,v90:mutbuf)
  v95:u64 = const() {"value":3}
  v96:u64 = const() {"value":3551605}
  v97:u64 = const() {"value":0}
  v98:u64 = call(v89,v90,v95,v96,v97,v97) {"function":"qmodulet0_f67"}
  ret(v98)
block b16(v92:mutbuf,v93:mutbuf,v94:u64)
  v99:u64 = const() {"value":9}
  v100:bool = compare.eq(v94,v99)
  branch v100 b17(v92,v93) b18(v92,v93,v94)
block b17(v101:mutbuf,v102:mutbuf)
  v107:u64 = const() {"value":3}
  v108:u64 = const() {"value":3289973}
  v109:u64 = const() {"value":0}
  v110:u64 = call(v101,v102,v107,v108,v109,v109) {"function":"qmodulet0_f67"}
  ret(v110)
block b18(v104:mutbuf,v105:mutbuf,v106:u64)
  v111:u64 = const() {"value":10}
  v112:bool = compare.eq(v106,v111)
  branch v112 b19(v104,v105) b20(v104,v105,v106)
block b19(v113:mutbuf,v114:mutbuf)
  v119:u64 = const() {"value":3}
  v120:u64 = const() {"value":3421813}
  v121:u64 = const() {"value":0}
  v122:u64 = call(v113,v114,v119,v120,v121,v121) {"function":"qmodulet0_f67"}
  ret(v122)
block b20(v116:mutbuf,v117:mutbuf,v118:u64)
  v123:u64 = const() {"value":11}
  v124:bool = compare.eq(v118,v123)
  branch v124 b21(v116,v117) b22(v116,v117,v118)
block b21(v125:mutbuf,v126:mutbuf)
  v131:u64 = const() {"value":5}
  v132:u64 = const() {"value":435845428073}
  v133:u64 = const() {"value":0}
  v134:u64 = call(v125,v126,v131,v132,v133,v133) {"function":"qmodulet0_f67"}
  ret(v134)
block b22(v128:mutbuf,v129:mutbuf,v130:u64)
  v135:u64 = const() {"value":12}
  v136:bool = compare.eq(v130,v135)
  branch v136 b23(v128,v129) b24(v128,v129,v130)
block b23(v137:mutbuf,v138:mutbuf)
  v143:u64 = const() {"value":5}
  v144:u64 = const() {"value":435845428085}
  v145:u64 = const() {"value":0}
  v146:u64 = call(v137,v138,v143,v144,v145,v145) {"function":"qmodulet0_f67"}
  ret(v146)
block b24(v140:mutbuf,v141:mutbuf,v142:u64)
  v147:u64 = const() {"value":13}
  v148:bool = compare.eq(v142,v147)
  branch v148 b25(v140,v141) b26(v140,v141,v142)
block b25(v149:mutbuf,v150:mutbuf)
  v155:u64 = const() {"value":6}
  v156:u64 = const() {"value":125779835254114}
  v157:u64 = const() {"value":0}
  v158:u64 = call(v149,v150,v155,v156,v157,v157) {"function":"qmodulet0_f67"}
  ret(v158)
block b26(v152:mutbuf,v153:mutbuf,v154:u64)
  v159:u64 = const() {"value":14}
  v160:bool = compare.eq(v154,v159)
  branch v160 b27(v152,v153) b28(v152,v153,v154)
block b27(v161:mutbuf,v162:mutbuf)
  v167:u64 = const() {"value":7}
  v168:u64 = const() {"value":28839513075836274}
  v169:u64 = const() {"value":0}
  v170:u64 = call(v161,v162,v167,v168,v169,v169) {"function":"qmodulet0_f67"}
  ret(v170)
block b28(v164:mutbuf,v165:mutbuf,v166:u64)
  v171:u64 = const() {"value":15}
  v172:bool = compare.eq(v166,v171)
  branch v172 b29(v164,v165) b30(v164,v165,v166)
block b29(v173:mutbuf,v174:mutbuf)
  v179:u64 = const() {"value":6}
  v180:u64 = const() {"value":112654349006189}
  v181:u64 = const() {"value":0}
  v182:u64 = call(v173,v174,v179,v180,v181,v181) {"function":"qmodulet0_f67"}
  ret(v182)
block b30(v176:mutbuf,v177:mutbuf,v178:u64)
  v183:u64 = const() {"value":16}
  v184:bool = compare.eq(v178,v183)
  branch v184 b31(v176,v177) b32(v176,v177)
block b31(v185:mutbuf,v186:mutbuf)
  v191:u64 = const() {"value":5}
  v192:u64 = const() {"value":474214393955}
  v193:u64 = const() {"value":0}
  v194:u64 = call(v185,v186,v191,v192,v193,v193) {"function":"qmodulet0_f67"}
  ret(v194)
block b32(v188:mutbuf,v189:mutbuf)
  v195:u64 = const() {"value":0}
  ret(v195)
end
fn qmodulet0_f78(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":8388736}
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
  v88:u32 = call(v77,v79,v78) {"function":"qmodulet0_f83"}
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
fn qmodulet0_f83(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":8388736}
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
