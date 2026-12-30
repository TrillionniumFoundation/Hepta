hia-asm.v1 hepta.hia.program.v9 darwin_cross
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":1048576}
  v6:bool = compare.ge(v4,v5)
  branch v6 b2(v0,v1,v2,v4,v6) b1(v0,v1,v2,v4)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf,v10:u64)
  v17:usize = buffer.len(v8)
  v18:u64 = int.cast(v17) {"mode":"wrap"}
  v19:u64 = const() {"value":14680064}
  v20:bool = compare.ne(v18,v19)
  jump b2(v7,v8,v9,v10,v20)
block b2(v12:readbuf,v13:mutbuf,v14:mutbuf,v15:u64,v16:bool)
  branch v16 b4(v12,v13,v14,v15,v16) b3(v12,v13,v14,v15)
block b3(v21:readbuf,v22:mutbuf,v23:mutbuf,v24:u64)
  v31:usize = buffer.len(v23)
  v32:u64 = int.cast(v31) {"mode":"wrap"}
  v33:u64 = const() {"value":6291456}
  v34:bool = compare.ne(v32,v33)
  jump b4(v21,v22,v23,v24,v34)
block b4(v26:readbuf,v27:mutbuf,v28:mutbuf,v29:u64,v30:bool)
  branch v30 b5(v26,v27,v28) b6(v26,v27,v28,v29)
block b5(v35:readbuf,v36:mutbuf,v37:mutbuf)
  v43:u64 = const() {"value":4294967295}
  v44:u32 = int.cast(v43) {"mode":"wrap"}
  ret(v44)
block b6(v39:readbuf,v40:mutbuf,v41:mutbuf,v42:u64)
  v45:u64 = const() {"value":0}
  v46:u64 = const() {"value":3145728}
  v47:u64 = call(v39,v40,v41,v45,v42,v46) {"function":"f1"}
  v48:u64 = const() {"value":16}
  v49:bool = compare.lt(v47,v48)
  v50:u64 = const() {"value":1048576}
  v51:bool = compare.gt(v47,v50)
  v52:bool = bool.or(v49,v51)
  branch v52 b7(v39,v40,v41) b8(v39,v40,v41,v47)
block b7(v53:readbuf,v54:mutbuf,v55:mutbuf)
  v63:u64 = const() {"value":4294967295}
  v64:u32 = int.cast(v63) {"mode":"wrap"}
  ret(v64)
block b8(v58:readbuf,v59:mutbuf,v60:mutbuf,v62:u64)
  v65:u64 = const() {"value":3145728}
  v66:usize = int.cast(v65) {"mode":"wrap"}
  v67:u64 = buffer.load.u64.le(v60,v66)
  v68:u64 = const() {"value":3145744}
  v69:u64 = const() {"value":16}
  v70:u64 = int.sub.wrap(v62,v69)
  v71:u64 = const() {"value":0}
  v72:bool = compare.eq(v67,v71)
  branch v72 b9(v58,v59,v60,v70,v68) b10(v58,v59,v60,v70,v67,v68)
block b9(v73:readbuf,v74:mutbuf,v75:mutbuf,v76:u64,v79:u64)
  v87:u64 = const() {"value":0}
  jump b11(v73,v74,v75,v76,v79,v87)
block b10(v80:readbuf,v81:mutbuf,v82:mutbuf,v83:u64,v85:u64,v86:u64)
  v122:u64 = const() {"value":3}
  v123:bool = compare.lt(v85,v122)
  v124:u64 = const() {"value":16}
  v125:bool = compare.gt(v85,v124)
  v126:bool = bool.or(v123,v125)
  branch v126 b14(v80,v81,v82) b15(v80,v81,v82,v83,v85,v86)
block b11(v88:readbuf,v89:mutbuf,v90:mutbuf,v91:u64,v94:u64,v95:u64)
  v96:bool = compare.lt(v95,v91)
  branch v96 b12(v88,v89,v90,v91,v94,v95) b13(v88,v89,v90,v91)
block b12(v97:readbuf,v98:mutbuf,v99:mutbuf,v100:u64,v103:u64,v104:u64)
  v113:u64 = int.add.wrap(v103,v104)
  v114:usize = int.cast(v113) {"mode":"wrap"}
  v115:u8 = buffer.load(v99,v114)
  v116:u64 = int.cast(v115) {"mode":"wrap"}
  v117:usize = int.cast(v104) {"mode":"wrap"}
  v118:u8 = int.cast(v116) {"mode":"wrap"}
  _ = buffer.store(v98,v117,v118)
  v119:u64 = const() {"value":1}
  v120:u64 = int.add.wrap(v104,v119)
  jump b11(v97,v98,v99,v100,v103,v120)
block b13(v105:readbuf,v106:mutbuf,v107:mutbuf,v108:u64)
  v121:u32 = int.cast(v108) {"mode":"wrap"}
  ret(v121)
block b14(v127:readbuf,v128:mutbuf,v129:mutbuf)
  v141:u64 = const() {"value":4294967295}
  v142:u32 = int.cast(v141) {"mode":"wrap"}
  ret(v142)
block b15(v134:readbuf,v135:mutbuf,v136:mutbuf,v137:u64,v139:u64,v140:u64)
  v143:u64 = const() {"value":6}
  v144:bool = compare.le(v139,v143)
  v145:u64 = const() {"value":13}
  v146:bool = compare.ge(v139,v145)
  v147:bool = bool.or(v144,v146)
  branch v147 b16(v134,v135,v136,v137,v139,v140) b23(v134,v135,v136,v137,v139,v140)
block b16(v148:readbuf,v149:mutbuf,v150:mutbuf,v151:u64,v153:u64,v154:u64)
  v162:u64 = const() {"value":0}
  v163:u64 = const() {"value":1048576}
  v164:usize = int.cast(v162) {"mode":"wrap"}
  v165:usize = int.cast(v163) {"mode":"wrap"}
  v166:u8 = int.cast(v162) {"mode":"wrap"}
  _ = buffer.fill_range(v150,v164,v165,v166)
  v167:u64 = const() {"value":4194312}
  v168:u64 = call(v148,v149,v150,v154,v151,v167) {"function":"f2"}
  v169:bool = compare.eq(v168,v162)
  v170:bool = compare.gt(v168,v163)
  v171:bool = bool.or(v169,v170)
  branch v171 b18(v148,v149,v150) b19(v148,v149,v150,v168,v153)
block b18(v172:readbuf,v173:mutbuf,v174:mutbuf)
  v186:u64 = const() {"value":4294967295}
  v187:u32 = int.cast(v186) {"mode":"wrap"}
  ret(v187)
block b19(v179:readbuf,v180:mutbuf,v181:mutbuf,v183:u64,v184:u64)
  v188:u64 = const() {"value":6}
  v189:bool = compare.eq(v184,v188)
  v190:u64 = const() {"value":14}
  v191:bool = compare.ge(v184,v190)
  v192:bool = bool.or(v189,v191)
  branch v192 b20(v179,v180,v181,v183,v184) b21(v179,v180,v181,v183,v184)
block b20(v193:readbuf,v194:mutbuf,v195:mutbuf,v197:u64,v198:u64)
  v207:u64 = const() {"value":4194312}
  jump b23(v193,v194,v195,v197,v198,v207)
block b21(v200:readbuf,v201:mutbuf,v202:mutbuf,v204:u64,v205:u64)
  v208:u64 = const() {"value":4194304}
  v209:u64 = const() {"value":8}
  v210:u64 = int.add.wrap(v204,v209)
  v211:u64 = const() {"value":3145736}
  v212:usize = int.cast(v211) {"mode":"wrap"}
  v213:u64 = buffer.load.u64.le(v202,v212)
  v214:usize = int.cast(v208) {"mode":"wrap"}
  _ = buffer.store.u64.le(v202,v214,v213)
  jump b23(v200,v201,v202,v210,v205,v208)
block b23(v222:readbuf,v223:mutbuf,v224:mutbuf,v225:u64,v227:u64,v228:u64)
  v229:u64 = const() {"value":0}
  v230:u64 = const() {"value":3145728}
  v231:usize = int.cast(v229) {"mode":"wrap"}
  v232:usize = int.cast(v230) {"mode":"wrap"}
  v233:u8 = int.cast(v229) {"mode":"wrap"}
  _ = buffer.fill_range(v224,v231,v232,v233)
  v234:u64 = const() {"value":3}
  v235:bool = compare.eq(v227,v234)
  branch v235 b24(v222,v223,v224,v225,v227,v228) b26(v222,v223,v224,v225,v229,v227,v228)
block b24(v236:readbuf,v237:mutbuf,v238:mutbuf,v239:u64,v241:u64,v242:u64)
  v250:u64 = const() {"value":0}
  v251:u64 = call(v236,v237,v238,v242,v239,v250) {"function":"f3"}
  jump b26(v236,v237,v238,v239,v251,v241,v242)
block b26(v252:readbuf,v253:mutbuf,v254:mutbuf,v255:u64,v256:u64,v257:u64,v258:u64)
  v259:u64 = const() {"value":4}
  v260:bool = compare.eq(v257,v259)
  branch v260 b27(v252,v253,v254,v255,v257,v258) b29(v252,v253,v254,v255,v256,v257,v258)
block b27(v261:readbuf,v262:mutbuf,v263:mutbuf,v264:u64,v266:u64,v267:u64)
  v275:u64 = const() {"value":0}
  v276:u64 = call(v261,v262,v263,v267,v264,v275) {"function":"f4"}
  jump b29(v261,v262,v263,v264,v276,v266,v267)
block b29(v277:readbuf,v278:mutbuf,v279:mutbuf,v280:u64,v281:u64,v282:u64,v283:u64)
  v284:u64 = const() {"value":5}
  v285:bool = compare.eq(v282,v284)
  branch v285 b30(v277,v278,v279,v280,v282,v283) b32(v277,v278,v279,v280,v281,v282,v283)
block b30(v286:readbuf,v287:mutbuf,v288:mutbuf,v289:u64,v291:u64,v292:u64)
  v300:u64 = const() {"value":0}
  v301:u64 = call(v286,v287,v288,v292,v289,v300) {"function":"f5"}
  jump b32(v286,v287,v288,v289,v301,v291,v292)
block b32(v302:readbuf,v303:mutbuf,v304:mutbuf,v305:u64,v306:u64,v307:u64,v308:u64)
  v309:u64 = const() {"value":6}
  v310:bool = compare.eq(v307,v309)
  branch v310 b33(v302,v303,v304,v305,v307,v308) b35(v302,v303,v304,v305,v306,v307,v308)
block b33(v311:readbuf,v312:mutbuf,v313:mutbuf,v314:u64,v316:u64,v317:u64)
  v325:u64 = const() {"value":0}
  v326:u64 = call(v311,v312,v313,v317,v314,v325) {"function":"f6"}
  jump b35(v311,v312,v313,v314,v326,v316,v317)
block b35(v327:readbuf,v328:mutbuf,v329:mutbuf,v330:u64,v331:u64,v332:u64,v333:u64)
  v334:u64 = const() {"value":7}
  v335:bool = compare.eq(v332,v334)
  branch v335 b36(v327,v328,v329,v330,v332,v333) b38(v327,v328,v329,v330,v331,v332,v333)
block b36(v336:readbuf,v337:mutbuf,v338:mutbuf,v339:u64,v341:u64,v342:u64)
  v350:u64 = const() {"value":0}
  v351:u64 = call(v336,v337,v338,v342,v339,v350) {"function":"f7"}
  jump b38(v336,v337,v338,v339,v351,v341,v342)
block b38(v352:readbuf,v353:mutbuf,v354:mutbuf,v355:u64,v356:u64,v357:u64,v358:u64)
  v359:u64 = const() {"value":8}
  v360:bool = compare.eq(v357,v359)
  branch v360 b39(v352,v353,v354,v355,v357,v358) b41(v352,v353,v354,v355,v356,v357,v358)
block b39(v361:readbuf,v362:mutbuf,v363:mutbuf,v364:u64,v366:u64,v367:u64)
  v375:u64 = const() {"value":0}
  v376:u64 = call(v361,v362,v363,v367,v364,v375) {"function":"f8"}
  jump b41(v361,v362,v363,v364,v376,v366,v367)
block b41(v377:readbuf,v378:mutbuf,v379:mutbuf,v380:u64,v381:u64,v382:u64,v383:u64)
  v384:u64 = const() {"value":9}
  v385:bool = compare.eq(v382,v384)
  branch v385 b42(v377,v378,v379,v380,v382,v383) b44(v377,v378,v379,v380,v381,v382,v383)
block b42(v386:readbuf,v387:mutbuf,v388:mutbuf,v389:u64,v391:u64,v392:u64)
  v400:u64 = const() {"value":0}
  v401:u64 = call(v386,v387,v388,v392,v389,v400) {"function":"f9"}
  jump b44(v386,v387,v388,v389,v401,v391,v392)
block b44(v402:readbuf,v403:mutbuf,v404:mutbuf,v405:u64,v406:u64,v407:u64,v408:u64)
  v409:u64 = const() {"value":10}
  v410:bool = compare.eq(v407,v409)
  branch v410 b45(v402,v403,v404,v405,v407,v408) b47(v402,v403,v404,v405,v406,v407,v408)
block b45(v411:readbuf,v412:mutbuf,v413:mutbuf,v414:u64,v416:u64,v417:u64)
  v425:u64 = const() {"value":0}
  v426:u64 = call(v411,v412,v413,v417,v414,v425) {"function":"f10"}
  jump b47(v411,v412,v413,v414,v426,v416,v417)
block b47(v427:readbuf,v428:mutbuf,v429:mutbuf,v430:u64,v431:u64,v432:u64,v433:u64)
  v434:u64 = const() {"value":11}
  v435:bool = compare.eq(v432,v434)
  branch v435 b48(v427,v428,v429,v430,v432,v433) b50(v427,v428,v429,v430,v431,v432,v433)
block b48(v436:readbuf,v437:mutbuf,v438:mutbuf,v439:u64,v441:u64,v442:u64)
  v450:u64 = const() {"value":0}
  v451:u64 = call(v436,v437,v438,v442,v439,v450) {"function":"f11"}
  jump b50(v436,v437,v438,v439,v451,v441,v442)
block b50(v452:readbuf,v453:mutbuf,v454:mutbuf,v455:u64,v456:u64,v457:u64,v458:u64)
  v459:u64 = const() {"value":12}
  v460:bool = compare.eq(v457,v459)
  branch v460 b51(v452,v453,v454,v455,v457,v458) b53(v452,v453,v454,v455,v456,v457,v458)
block b51(v461:readbuf,v462:mutbuf,v463:mutbuf,v464:u64,v466:u64,v467:u64)
  v475:u64 = const() {"value":0}
  v476:u64 = call(v461,v462,v463,v467,v464,v475) {"function":"f12"}
  jump b53(v461,v462,v463,v464,v476,v466,v467)
block b53(v477:readbuf,v478:mutbuf,v479:mutbuf,v480:u64,v481:u64,v482:u64,v483:u64)
  v484:u64 = const() {"value":13}
  v485:bool = compare.eq(v482,v484)
  branch v485 b54(v477,v478,v479,v480,v482,v483) b56(v477,v478,v479,v480,v481,v482,v483)
block b54(v486:readbuf,v487:mutbuf,v488:mutbuf,v489:u64,v491:u64,v492:u64)
  v500:u64 = const() {"value":0}
  v501:u64 = call(v486,v487,v488,v492,v489,v500) {"function":"f13"}
  jump b56(v486,v487,v488,v489,v501,v491,v492)
block b56(v502:readbuf,v503:mutbuf,v504:mutbuf,v505:u64,v506:u64,v507:u64,v508:u64)
  v509:u64 = const() {"value":14}
  v510:bool = compare.eq(v507,v509)
  branch v510 b57(v502,v503,v504,v505,v507,v508) b59(v502,v503,v504,v505,v506,v507,v508)
block b57(v511:readbuf,v512:mutbuf,v513:mutbuf,v514:u64,v516:u64,v517:u64)
  v525:u64 = const() {"value":0}
  v526:u64 = call(v511,v512,v513,v517,v514,v525) {"function":"f14"}
  jump b59(v511,v512,v513,v514,v526,v516,v517)
block b59(v527:readbuf,v528:mutbuf,v529:mutbuf,v530:u64,v531:u64,v532:u64,v533:u64)
  v534:u64 = const() {"value":15}
  v535:bool = compare.eq(v532,v534)
  branch v535 b60(v527,v528,v529,v530,v532,v533) b62(v527,v528,v529,v530,v531,v532,v533)
block b60(v536:readbuf,v537:mutbuf,v538:mutbuf,v539:u64,v541:u64,v542:u64)
  v550:u64 = const() {"value":0}
  v551:u64 = call(v536,v537,v538,v542,v539,v550) {"function":"f15"}
  jump b62(v536,v537,v538,v539,v551,v541,v542)
block b62(v552:readbuf,v553:mutbuf,v554:mutbuf,v555:u64,v556:u64,v557:u64,v558:u64)
  v559:u64 = const() {"value":16}
  v560:bool = compare.eq(v557,v559)
  branch v560 b63(v552,v553,v554,v555,v558) b65(v552,v553,v554,v556)
block b63(v561:readbuf,v562:mutbuf,v563:mutbuf,v564:u64,v567:u64)
  v575:u64 = const() {"value":0}
  v576:u64 = call(v561,v562,v563,v567,v564,v575) {"function":"f16"}
  jump b65(v561,v562,v563,v576)
block b65(v577:readbuf,v578:mutbuf,v579:mutbuf,v581:u64)
  v584:u64 = const() {"value":0}
  v585:bool = compare.eq(v581,v584)
  v586:u64 = const() {"value":1048576}
  v587:bool = compare.gt(v581,v586)
  v588:bool = bool.or(v585,v587)
  v589:u64 = const() {"value":4294967295}
  v590:u32 = int.cast(v589) {"mode":"wrap"}
  v591:u32 = int.cast(v581) {"mode":"wrap"}
  v592:u32 = select(v588,v590,v591)
  ret(v592)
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
fn f6(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45061}
  ret(v6)
end
fn f7(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45062}
  ret(v6)
end
fn f8(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45063}
  ret(v6)
end
fn f9(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45064}
  ret(v6)
end
fn f10(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45065}
  ret(v6)
end
fn f11(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45066}
  ret(v6)
end
fn f12(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45067}
  ret(v6)
end
fn f13(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45068}
  ret(v6)
end
fn f14(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45069}
  ret(v6)
end
fn f15(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45070}
  ret(v6)
end
fn f16(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45071}
  ret(v6)
end
