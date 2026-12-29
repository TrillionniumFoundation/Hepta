fn qa0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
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
  v43:u64 = const() {"value":16}
  v44:bool = compare.ge(v42,v43)
  branch v44 b7(v36,v37,v38) b8(v36,v37,v38,v44)
block b7(v45:readbuf,v46:mutbuf,v47:mutbuf)
  v53:u64 = const() {"value":0}
  v54:u64 = call(v45,v53) {"function":"qmodulec0_f39"}
  v55:u64 = const() {"value":3544429999949957448}
  v56:bool = compare.eq(v54,v55)
  jump b8(v45,v46,v47,v56)
block b8(v49:readbuf,v50:mutbuf,v51:mutbuf,v52:bool)
  branch v52 b9(v49,v50,v51) b10(v49,v50,v51)
block b9(v57:readbuf,v58:mutbuf,v59:mutbuf)
  v63:u64 = const() {"value":4096}
  v64:u64 = call(v59,v63) {"function":"qmodulec0_f41"}
  v65:u64 = const() {"value":3544424502391818568}
  v66:bool = compare.ne(v64,v65)
  branch v66 b12(v57,v58,v59,v66) b11(v57,v58,v59)
block b10(v60:readbuf,v61:mutbuf,v62:mutbuf)
  v102:usize = buffer.len(v60)
  v103:u64 = int.cast(v102) {"mode":"wrap"}
  v104:u64 = const() {"value":134217728}
  v105:bool = compare.eq(v103,v104)
  branch v105 b17(v60,v61,v62) b18(v60,v61,v62)
block b11(v67:readbuf,v68:mutbuf,v69:mutbuf)
  v75:u64 = const() {"value":4096}
  v76:u64 = const() {"value":312}
  v77:u64 = int.add.wrap(v75,v76)
  v78:u64 = call(v69,v77) {"function":"qmodulec0_f41"}
  v79:u64 = const() {"value":0}
  v80:bool = compare.ne(v78,v79)
  jump b12(v67,v68,v69,v80)
block b12(v71:readbuf,v72:mutbuf,v73:mutbuf,v74:bool)
  branch v74 b13(v71,v72,v73) b14(v71,v72,v73)
block b13(v81:readbuf,v82:mutbuf,v83:mutbuf)
  v87:u64 = call(v83) {"function":"qmodulec0_f38"}
  v88:u32 = int.cast(v87) {"mode":"wrap"}
  ret(v88)
block b14(v84:readbuf,v85:mutbuf,v86:mutbuf)
  v89:u64 = call(v84,v86) {"function":"qmodulea0_f4"}
  v90:u64 = const() {"value":0}
  v91:bool = compare.eq(v89,v90)
  branch v91 b15(v84,v85,v86) b16(v84,v85,v86)
block b15(v92:readbuf,v93:mutbuf,v94:mutbuf)
  v98:u64 = call(v94) {"function":"qmodulec0_f38"}
  v99:u32 = int.cast(v98) {"mode":"wrap"}
  ret(v99)
block b16(v95:readbuf,v96:mutbuf,v97:mutbuf)
  v100:u64 = const() {"value":0}
  v101:u32 = call(v96,v97,v100) {"function":"qmodulea0_f1"}
  ret(v101)
block b17(v106:readbuf,v107:mutbuf,v108:mutbuf)
  v112:u64 = const() {"value":4096}
  v113:u64 = call(v108,v112) {"function":"qmodulec0_f41"}
  v114:u64 = const() {"value":3544424502391818568}
  v115:bool = compare.ne(v113,v114)
  branch v115 b20(v106,v107,v108,v115) b19(v106,v107,v108)
block b18(v109:readbuf,v110:mutbuf,v111:mutbuf)
  v194:usize = buffer.len(v109)
  v195:u64 = int.cast(v194) {"mode":"wrap"}
  v196:u64 = const() {"value":32}
  v197:bool = compare.ge(v195,v196)
  branch v197 b31(v109,v110,v111) b32(v109,v110,v111,v197)
block b19(v116:readbuf,v117:mutbuf,v118:mutbuf)
  v124:u64 = const() {"value":100663296}
  v125:u64 = call(v116,v124) {"function":"qmodulec0_f39"}
  v126:u64 = const() {"value":3544424549871339848}
  v127:bool = compare.ne(v125,v126)
  jump b20(v116,v117,v118,v127)
block b20(v120:readbuf,v121:mutbuf,v122:mutbuf,v123:bool)
  branch v123 b22(v120,v121,v122,v123) b21(v120,v121,v122)
block b21(v128:readbuf,v129:mutbuf,v130:mutbuf)
  v136:u64 = const() {"value":100663296}
  v137:u64 = const() {"value":48}
  v138:u64 = int.add.wrap(v136,v137)
  v139:u64 = call(v128,v138) {"function":"qmodulec0_f39"}
  v140:u64 = const() {"value":1}
  v141:bool = compare.ne(v139,v140)
  jump b22(v128,v129,v130,v141)
block b22(v132:readbuf,v133:mutbuf,v134:mutbuf,v135:bool)
  branch v135 b23(v132,v133,v134) b24(v132,v133,v134)
block b23(v142:readbuf,v143:mutbuf,v144:mutbuf)
  v148:u64 = call(v144) {"function":"qmodulec0_f38"}
  v149:u32 = int.cast(v148) {"mode":"wrap"}
  ret(v149)
block b24(v145:readbuf,v146:mutbuf,v147:mutbuf)
  v150:u64 = const() {"value":4096}
  v151:u64 = const() {"value":312}
  v152:u64 = int.add.wrap(v150,v151)
  v153:u64 = call(v147,v152) {"function":"qmodulec0_f41"}
  v154:u64 = const() {"value":0}
  v155:bool = compare.ne(v153,v154)
  branch v155 b26(v145,v146,v147,v155) b25(v145,v146,v147)
block b25(v156:readbuf,v157:mutbuf,v158:mutbuf)
  v164:u64 = const() {"value":4096}
  v165:u64 = const() {"value":112}
  v166:u64 = int.add.wrap(v164,v165)
  v167:u64 = call(v158,v166) {"function":"qmodulec0_f41"}
  v168:u64 = const() {"value":0}
  v169:bool = compare.ne(v167,v168)
  jump b26(v156,v157,v158,v169)
block b26(v160:readbuf,v161:mutbuf,v162:mutbuf,v163:bool)
  branch v163 b28(v160,v161,v162,v163) b27(v160,v161,v162)
block b27(v170:readbuf,v171:mutbuf,v172:mutbuf)
  v178:u64 = const() {"value":4096}
  v179:u64 = const() {"value":120}
  v180:u64 = int.add.wrap(v178,v179)
  v181:u64 = call(v172,v180) {"function":"qmodulec0_f41"}
  v182:u64 = const() {"value":100}
  v183:bool = compare.ge(v181,v182)
  jump b28(v170,v171,v172,v183)
block b28(v174:readbuf,v175:mutbuf,v176:mutbuf,v177:bool)
  branch v177 b29(v174,v175,v176) b30(v174,v175,v176)
block b29(v184:readbuf,v185:mutbuf,v186:mutbuf)
  v190:u64 = call(v186) {"function":"qmodulec0_f38"}
  v191:u32 = int.cast(v190) {"mode":"wrap"}
  ret(v191)
block b30(v187:readbuf,v188:mutbuf,v189:mutbuf)
  v192:u64 = call(v187,v189) {"function":"qmodulea0_f6"}
  v193:u32 = call(v188,v189,v192) {"function":"qmodulea0_f1"}
  ret(v193)
block b31(v198:readbuf,v199:mutbuf,v200:mutbuf)
  v206:u64 = const() {"value":0}
  v207:u64 = call(v198,v206) {"function":"qmodulec0_f39"}
  v208:u64 = const() {"value":3544424519571687752}
  v209:bool = compare.eq(v207,v208)
  jump b32(v198,v199,v200,v209)
block b32(v202:readbuf,v203:mutbuf,v204:mutbuf,v205:bool)
  branch v205 b33(v202,v203,v204) b34(v202,v203,v204)
block b33(v210:readbuf,v211:mutbuf,v212:mutbuf)
  v216:u64 = const() {"value":4096}
  v217:u64 = call(v212,v216) {"function":"qmodulec0_f41"}
  v218:u64 = const() {"value":3544424502391818568}
  v219:bool = compare.ne(v217,v218)
  branch v219 b36(v210,v211,v212,v219) b35(v210,v211,v212)
block b34(v213:readbuf,v214:mutbuf,v215:mutbuf)
  v418:u64 = const() {"value":4096}
  v419:u64 = call(v215,v418) {"function":"qmodulec0_f41"}
  v420:u64 = const() {"value":0}
  v421:bool = compare.ne(v419,v420)
  branch v421 b59(v213,v214,v215,v421) b58(v213,v214,v215)
block b35(v220:readbuf,v221:mutbuf,v222:mutbuf)
  v228:u64 = const() {"value":4096}
  v229:u64 = const() {"value":312}
  v230:u64 = int.add.wrap(v228,v229)
  v231:u64 = call(v222,v230) {"function":"qmodulec0_f41"}
  v232:u64 = const() {"value":2}
  v233:bool = compare.ne(v231,v232)
  jump b36(v220,v221,v222,v233)
block b36(v224:readbuf,v225:mutbuf,v226:mutbuf,v227:bool)
  branch v227 b37(v224,v225,v226) b38(v224,v225,v226)
block b37(v234:readbuf,v235:mutbuf,v236:mutbuf)
  v240:u64 = call(v236) {"function":"qmodulec0_f38"}
  v241:u32 = int.cast(v240) {"mode":"wrap"}
  ret(v241)
block b38(v237:readbuf,v238:mutbuf,v239:mutbuf)
  v242:u64 = const() {"value":8}
  v243:u64 = call(v237,v242) {"function":"qmodulec0_f39"}
  v244:u64 = const() {"value":4096}
  v245:u64 = const() {"value":88}
  v246:u64 = int.add.wrap(v244,v245)
  v247:u64 = call(v239,v246) {"function":"qmodulec0_f41"}
  v248:bool = compare.ne(v243,v247)
  branch v248 b40(v237,v238,v239,v248) b39(v237,v238,v239)
block b39(v249:readbuf,v250:mutbuf,v251:mutbuf)
  v257:u64 = const() {"value":16}
  v258:u64 = call(v249,v257) {"function":"qmodulec0_f39"}
  v259:u64 = const() {"value":1}
  v260:bool = compare.gt(v258,v259)
  jump b40(v249,v250,v251,v260)
block b40(v253:readbuf,v254:mutbuf,v255:mutbuf,v256:bool)
  branch v256 b41(v253,v254,v255) b42(v253,v254,v255)
block b41(v261:readbuf,v262:mutbuf,v263:mutbuf)
  v267:u64 = call(v263) {"function":"qmodulec0_f38"}
  v268:u32 = int.cast(v267) {"mode":"wrap"}
  ret(v268)
block b42(v264:readbuf,v265:mutbuf,v266:mutbuf)
  v269:u64 = const() {"value":24}
  v270:u64 = call(v264,v269) {"function":"qmodulec0_f39"}
  v271:u64 = const() {"value":262144}
  v272:bool = compare.gt(v270,v271)
  branch v272 b44(v264,v265,v266,v270,v272) b43(v264,v265,v266,v270)
block b43(v273:readbuf,v274:mutbuf,v275:mutbuf,v276:u64)
  v283:usize = buffer.len(v273)
  v284:u64 = int.cast(v283) {"mode":"wrap"}
  v285:u64 = const() {"value":32}
  v286:u64 = const() {"value":8}
  v287:u64 = int.mul.wrap(v276,v286)
  v288:u64 = int.add.wrap(v285,v287)
  v289:bool = compare.ne(v284,v288)
  jump b44(v273,v274,v275,v276,v289)
block b44(v278:readbuf,v279:mutbuf,v280:mutbuf,v281:u64,v282:bool)
  branch v282 b45(v278,v279,v280) b46(v278,v279,v280,v281)
block b45(v290:readbuf,v291:mutbuf,v292:mutbuf)
  v298:u64 = call(v292) {"function":"qmodulec0_f38"}
  v299:u32 = int.cast(v298) {"mode":"wrap"}
  ret(v299)
block b46(v294:readbuf,v295:mutbuf,v296:mutbuf,v297:u64)
  v300:u64 = const() {"value":16}
  v301:u64 = call(v294,v300) {"function":"qmodulec0_f39"}
  v302:u64 = const() {"value":1}
  v303:bool = compare.eq(v301,v302)
  branch v303 b47(v294,v295,v296,v297) b48(v294,v295,v296,v297)
block b47(v304:readbuf,v305:mutbuf,v306:mutbuf,v307:u64)
  v312:u64 = const() {"value":0}
  v313:bool = compare.ne(v307,v312)
  branch v313 b49(v304,v305,v306) b50(v304,v305,v306)
block b48(v308:readbuf,v309:mutbuf,v310:mutbuf,v311:u64)
  v335:u64 = const() {"value":4096}
  v336:u64 = const() {"value":192}
  v337:u64 = int.add.wrap(v335,v336)
  v338:u64 = call(v310,v337) {"function":"qmodulec0_f41"}
  v339:u64 = call(v310,v338) {"function":"qmodulec0_f21"}
  v340:bool = compare.ne(v311,v339)
  branch v340 b51(v308,v309,v310) b52(v308,v309,v310,v311)
block b49(v314:readbuf,v315:mutbuf,v316:mutbuf)
  v322:u64 = call(v316) {"function":"qmodulec0_f38"}
  v323:u32 = int.cast(v322) {"mode":"wrap"}
  ret(v323)
block b50(v318:readbuf,v319:mutbuf,v320:mutbuf)
  v324:u64 = const() {"value":4096}
  v325:u64 = const() {"value":112}
  v326:u64 = int.add.wrap(v324,v325)
  v327:u64 = const() {"value":999}
  v328:u64 = call(v320,v326,v327) {"function":"qmodulec0_f40"}
  v329:u64 = const() {"value":312}
  v330:u64 = int.add.wrap(v324,v329)
  v331:u64 = const() {"value":0}
  v332:u64 = call(v320,v330,v331) {"function":"qmodulec0_f40"}
  v333:u64 = const() {"value":1}
  v334:u32 = call(v319,v320,v333) {"function":"qmodulea0_f1"}
  ret(v334)
block b51(v341:readbuf,v342:mutbuf,v343:mutbuf)
  v349:u64 = call(v343) {"function":"qmodulec0_f38"}
  v350:u32 = int.cast(v349) {"mode":"wrap"}
  ret(v350)
block b52(v345:readbuf,v346:mutbuf,v347:mutbuf,v348:u64)
  v351:u64 = const() {"value":8}
  v352:u64 = int.mul.wrap(v348,v351)
  v353:u64 = call(v347,v352) {"function":"qmodulec0_f42"}
  v354:u64 = const() {"value":0}
  jump b53(v345,v346,v347,v348,v353,v354)
block b53(v355:readbuf,v356:mutbuf,v357:mutbuf,v358:u64,v359:u64,v360:u64)
  v361:bool = compare.lt(v360,v358)
  branch v361 b54(v355,v356,v357,v358,v359,v360) b55(v355,v356,v357,v358,v359)
block b54(v362:readbuf,v363:mutbuf,v364:mutbuf,v365:u64,v366:u64,v367:u64)
  v374:u64 = const() {"value":32}
  v375:u64 = const() {"value":8}
  v376:u64 = int.mul.wrap(v367,v375)
  v377:u64 = int.add.wrap(v374,v376)
  v378:u64 = call(v362,v377) {"function":"qmodulec0_f39"}
  v379:u64 = const() {"value":0}
  v380:bool = compare.eq(v378,v379)
  v381:u64 = const() {"value":144}
  v382:bool = compare.gt(v378,v381)
  v383:bool = bool.or(v380,v382)
  branch v383 b56(v362,v363,v364) b57(v362,v363,v364,v365,v366,v367,v378)
block b55(v368:readbuf,v369:mutbuf,v370:mutbuf,v371:u64,v372:u64)
  v406:u64 = const() {"value":4096}
  v407:u64 = const() {"value":200}
  v408:u64 = int.add.wrap(v406,v407)
  v409:u64 = call(v370,v408,v372) {"function":"qmodulec0_f40"}
  v410:u64 = const() {"value":208}
  v411:u64 = int.add.wrap(v406,v410)
  v412:u64 = call(v370,v411,v371) {"function":"qmodulec0_f40"}
  v413:u64 = const() {"value":312}
  v414:u64 = int.add.wrap(v406,v413)
  v415:u64 = const() {"value":0}
  v416:u64 = call(v370,v414,v415) {"function":"qmodulec0_f40"}
  v417:u32 = call(v369,v370,v415) {"function":"qmodulea0_f1"}
  ret(v417)
block b56(v384:readbuf,v385:mutbuf,v386:mutbuf)
  v398:u64 = call(v386) {"function":"qmodulec0_f38"}
  v399:u32 = int.cast(v398) {"mode":"wrap"}
  ret(v399)
block b57(v391:readbuf,v392:mutbuf,v393:mutbuf,v394:u64,v395:u64,v396:u64,v397:u64)
  v400:u64 = const() {"value":8}
  v401:u64 = int.mul.wrap(v396,v400)
  v402:u64 = int.add.wrap(v395,v401)
  v403:u64 = call(v393,v402,v397) {"function":"qmodulec0_f40"}
  v404:u64 = const() {"value":1}
  v405:u64 = int.add.wrap(v396,v404)
  jump b53(v391,v392,v393,v394,v395,v405)
block b58(v422:readbuf,v423:mutbuf,v424:mutbuf)
  v430:usize = buffer.len(v422)
  v431:u64 = int.cast(v430) {"mode":"wrap"}
  v432:u64 = const() {"value":67108864}
  v433:bool = compare.gt(v431,v432)
  jump b59(v422,v423,v424,v433)
block b59(v426:readbuf,v427:mutbuf,v428:mutbuf,v429:bool)
  branch v429 b60(v426,v427,v428) b61(v426,v427,v428)
block b60(v434:readbuf,v435:mutbuf,v436:mutbuf)
  v440:u64 = call(v436) {"function":"qmodulec0_f38"}
  v441:u32 = int.cast(v440) {"mode":"wrap"}
  ret(v441)
block b61(v437:readbuf,v438:mutbuf,v439:mutbuf)
  v442:u64 = call(v437,v439) {"function":"qmodulec0_f37"}
  v443:u64 = const() {"value":0}
  v444:bool = compare.eq(v442,v443)
  branch v444 b62(v437,v438,v439) b63(v437,v438,v439)
block b62(v445:readbuf,v446:mutbuf,v447:mutbuf)
  v451:u64 = call(v447) {"function":"qmodulec0_f38"}
  v452:u32 = int.cast(v451) {"mode":"wrap"}
  ret(v452)
block b63(v448:readbuf,v449:mutbuf,v450:mutbuf)
  v453:u64 = const() {"value":0}
  jump b64(v448,v449,v450,v453)
block b64(v454:readbuf,v455:mutbuf,v456:mutbuf,v457:u64)
  v458:u64 = const() {"value":384}
  v459:bool = compare.lt(v457,v458)
  branch v459 b65(v454,v455,v456,v457) b66(v454,v455,v456)
block b65(v460:readbuf,v461:mutbuf,v462:mutbuf,v463:u64)
  v468:u64 = const() {"value":4096}
  v469:u64 = int.add.wrap(v468,v463)
  v470:u64 = const() {"value":0}
  v471:u64 = call(v462,v469,v470) {"function":"qmodulec0_f40"}
  v472:u64 = const() {"value":8}
  v473:u64 = int.add.wrap(v463,v472)
  jump b64(v460,v461,v462,v473)
block b66(v464:readbuf,v465:mutbuf,v466:mutbuf)
  v474:u64 = const() {"value":0}
  jump b67(v464,v465,v466,v474)
block b67(v475:readbuf,v476:mutbuf,v477:mutbuf,v478:u64)
  v479:usize = buffer.len(v475)
  v480:u64 = int.cast(v479) {"mode":"wrap"}
  v481:bool = compare.lt(v478,v480)
  branch v481 b68(v475,v476,v477,v478) b69(v475,v476,v477)
block b68(v482:readbuf,v483:mutbuf,v484:mutbuf,v485:u64)
  v490:u64 = const() {"value":65536}
  v491:u64 = int.add.wrap(v490,v485)
  v492:usize = int.cast(v485) {"mode":"wrap"}
  v493:u8 = buffer.load(v482,v492)
  v494:u64 = int.cast(v493) {"mode":"wrap"}
  v495:usize = int.cast(v491) {"mode":"wrap"}
  v496:u8 = int.cast(v494) {"mode":"wrap"}
  _ = buffer.store(v484,v495,v496)
  v497:u64 = const() {"value":1}
  v498:u64 = int.add.wrap(v485,v497)
  jump b67(v482,v483,v484,v498)
block b69(v486:readbuf,v487:mutbuf,v488:mutbuf)
  v499:u64 = const() {"value":4096}
  v500:u64 = const() {"value":3544424502391818568}
  v501:u64 = call(v488,v499,v500) {"function":"qmodulec0_f40"}
  v502:u64 = const() {"value":8}
  v503:u64 = int.add.wrap(v499,v502)
  v504:u64 = const() {"value":67174400}
  v505:u64 = call(v488,v503,v504) {"function":"qmodulec0_f40"}
  v506:u64 = const() {"value":16}
  v507:u64 = int.add.wrap(v499,v506)
  v508:usize = buffer.len(v486)
  v509:u64 = int.cast(v508) {"mode":"wrap"}
  v510:u64 = call(v488,v507,v509) {"function":"qmodulec0_f40"}
  v511:u64 = const() {"value":24}
  v512:u64 = int.add.wrap(v499,v511)
  v513:u64 = const() {"value":65536}
  v514:u64 = call(v488,v512,v513) {"function":"qmodulec0_f40"}
  v515:u64 = call(v488) {"function":"qmodulea0_f2"}
  v516:u64 = const() {"value":0}
  v517:bool = compare.eq(v515,v516)
  branch v517 b70(v486,v487,v488) b71(v486,v487,v488)
block b70(v518:readbuf,v519:mutbuf,v520:mutbuf)
  v526:u64 = call(v520) {"function":"qmodulec0_f38"}
  v527:u32 = int.cast(v526) {"mode":"wrap"}
  ret(v527)
block b71(v522:readbuf,v523:mutbuf,v524:mutbuf)
  v528:u64 = const() {"value":0}
  v529:u32 = call(v523,v524,v528) {"function":"qmodulea0_f1"}
  ret(v529)
end
fn qmodulea0_f1(v0:mutbuf,v1:mutbuf,v2:u64) -> (u32) effects(read,write,trap) entry(b0)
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
  v18:u64 = const() {"value":3544407953882827080}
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
  v34:u64 = const() {"value":72}
  v35:u64 = int.add.wrap(v23,v34)
  v36:u64 = call(v13,v35) {"function":"qmodulec0_f41"}
  v37:u64 = call(v12,v33,v36) {"function":"qmodulec0_f40"}
  v38:u64 = const() {"value":40}
  v39:u64 = const() {"value":80}
  v40:u64 = int.add.wrap(v23,v39)
  v41:u64 = call(v13,v40) {"function":"qmodulec0_f41"}
  v42:u64 = call(v12,v38,v41) {"function":"qmodulec0_f40"}
  v43:u64 = const() {"value":48}
  v44:u64 = const() {"value":88}
  v45:u64 = int.add.wrap(v23,v44)
  v46:u64 = call(v13,v45) {"function":"qmodulec0_f41"}
  v47:u64 = call(v12,v43,v46) {"function":"qmodulec0_f40"}
  v48:u64 = const() {"value":56}
  v49:u64 = call(v12,v48,v17) {"function":"qmodulec0_f40"}
  v50:u64 = const() {"value":64}
  v51:u32 = int.cast(v50) {"mode":"wrap"}
  ret(v51)
end
fn qmodulea0_f2(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":65536}
  v2:u64 = call(v0,v1) {"function":"qmodulec0_f19"}
  v3:u64 = const() {"value":5}
  v4:bool = compare.ne(v2,v3)
  branch v4 b2(v0,v1,v4) b1(v0,v1)
block b1(v5:mutbuf,v6:u64)
  v11:u64 = call(v5,v6) {"function":"qmodulec0_f21"}
  v12:u64 = const() {"value":7}
  v13:bool = compare.ne(v11,v12)
  jump b2(v5,v6,v13)
block b2(v8:mutbuf,v9:u64,v10:bool)
  branch v10 b3(v8) b4(v8,v9)
block b3(v14:mutbuf)
  v18:u64 = const() {"value":0}
  ret(v18)
block b4(v16:mutbuf,v17:u64)
  v19:u64 = const() {"value":0}
  v20:u64 = call(v16,v17,v19) {"function":"qmodulec0_f23"}
  v21:u64 = const() {"value":1}
  v22:u64 = call(v16,v17,v21) {"function":"qmodulec0_f23"}
  v23:u64 = const() {"value":3}
  v24:u64 = call(v16,v17,v23) {"function":"qmodulec0_f23"}
  v25:u64 = call(v16,v24) {"function":"qmodulea0_f25"}
  v26:u64 = const() {"value":4}
  v27:u64 = call(v16,v17,v26) {"function":"qmodulec0_f23"}
  v28:u64 = call(v16,v27) {"function":"qmodulea0_f25"}
  v29:u64 = const() {"value":5}
  v30:u64 = call(v16,v17,v29) {"function":"qmodulec0_f23"}
  v31:u64 = const() {"value":6}
  v32:u64 = call(v16,v17,v31) {"function":"qmodulec0_f23"}
  v33:u64 = call(v16,v32) {"function":"qmodulea0_f25"}
  v34:u64 = const() {"value":2}
  v35:u64 = call(v16,v20,v34) {"function":"qmodulea0_f23"}
  v36:u64 = const() {"value":8192}
  v37:bool = compare.gt(v25,v36)
  branch v37 b6(v16,v17,v20,v22,v25,v28,v30,v33,v35,v37) b5(v16,v17,v20,v22,v25,v28,v30,v33,v35)
block b5(v38:mutbuf,v39:u64,v40:u64,v41:u64,v42:u64,v43:u64,v44:u64,v45:u64,v46:u64)
  v58:u64 = const() {"value":134250496}
  v59:bool = compare.gt(v43,v58)
  jump b6(v38,v39,v40,v41,v42,v43,v44,v45,v46,v59)
block b6(v48:mutbuf,v49:u64,v50:u64,v51:u64,v52:u64,v53:u64,v54:u64,v55:u64,v56:u64,v57:bool)
  branch v57 b8(v48,v49,v50,v51,v52,v53,v54,v55,v56,v57) b7(v48,v49,v50,v51,v52,v53,v54,v55,v56)
block b7(v60:mutbuf,v61:u64,v62:u64,v63:u64,v64:u64,v65:u64,v66:u64,v67:u64,v68:u64)
  v80:u64 = call(v60,v66) {"function":"qmodulec0_f19"}
  v81:u64 = const() {"value":1}
  v82:bool = compare.ne(v80,v81)
  jump b8(v60,v61,v62,v63,v64,v65,v66,v67,v68,v82)
block b8(v70:mutbuf,v71:u64,v72:u64,v73:u64,v74:u64,v75:u64,v76:u64,v77:u64,v78:u64,v79:bool)
  branch v79 b9(v70) b10(v70,v71,v72,v73,v74,v75,v76,v77,v78)
block b9(v83:mutbuf)
  v101:u64 = const() {"value":0}
  ret(v101)
block b10(v92:mutbuf,v93:u64,v94:u64,v95:u64,v96:u64,v97:u64,v98:u64,v99:u64,v100:u64)
  v102:u64 = call(v92,v100) {"function":"qmodulec0_f19"}
  v103:u64 = const() {"value":5}
  v104:bool = compare.ne(v102,v103)
  branch v104 b12(v92,v93,v94,v95,v96,v97,v98,v99,v100,v104) b11(v92,v93,v94,v95,v96,v97,v98,v99,v100)
block b11(v105:mutbuf,v106:u64,v107:u64,v108:u64,v109:u64,v110:u64,v111:u64,v112:u64,v113:u64)
  v125:u64 = call(v105,v113) {"function":"qmodulec0_f21"}
  v126:bool = compare.ge(v112,v125)
  jump b12(v105,v106,v107,v108,v109,v110,v111,v112,v113,v126)
block b12(v115:mutbuf,v116:u64,v117:u64,v118:u64,v119:u64,v120:u64,v121:u64,v122:u64,v123:u64,v124:bool)
  branch v124 b14(v115,v116,v117,v118,v119,v120,v121,v122,v123,v124) b13(v115,v116,v117,v118,v119,v120,v121,v122,v123)
block b13(v127:mutbuf,v128:u64,v129:u64,v130:u64,v131:u64,v132:u64,v133:u64,v134:u64,v135:u64)
  v147:u64 = call(v127,v135) {"function":"qmodulec0_f21"}
  v148:u64 = const() {"value":1024}
  v149:bool = compare.gt(v147,v148)
  jump b14(v127,v128,v129,v130,v131,v132,v133,v134,v135,v149)
block b14(v137:mutbuf,v138:u64,v139:u64,v140:u64,v141:u64,v142:u64,v143:u64,v144:u64,v145:u64,v146:bool)
  branch v146 b15(v137) b16(v137,v138,v139,v140,v141,v142,v143,v144,v145)
block b15(v150:mutbuf)
  v168:u64 = const() {"value":0}
  ret(v168)
block b16(v159:mutbuf,v160:u64,v161:u64,v162:u64,v163:u64,v164:u64,v165:u64,v166:u64,v167:u64)
  v169:u64 = call(v159,v162) {"function":"qmodulec0_f19"}
  v170:u64 = const() {"value":5}
  v171:bool = compare.ne(v169,v170)
  branch v171 b18(v159,v160,v161,v162,v163,v164,v165,v166,v171) b17(v159,v160,v161,v162,v163,v164,v165,v166,v167)
block b17(v172:mutbuf,v173:u64,v174:u64,v175:u64,v176:u64,v177:u64,v178:u64,v179:u64,v180:u64)
  v192:u64 = call(v172,v175) {"function":"qmodulec0_f21"}
  v193:u64 = call(v172,v180) {"function":"qmodulec0_f21"}
  v194:bool = compare.ne(v192,v193)
  jump b18(v172,v173,v174,v175,v176,v177,v178,v179,v194)
block b18(v182:mutbuf,v183:u64,v184:u64,v185:u64,v186:u64,v187:u64,v188:u64,v189:u64,v191:bool)
  branch v191 b19(v182) b20(v182,v183,v184,v185,v186,v187,v188,v189)
block b19(v195:mutbuf)
  v213:u64 = const() {"value":0}
  ret(v213)
block b20(v204:mutbuf,v205:u64,v206:u64,v207:u64,v208:u64,v209:u64,v210:u64,v211:u64)
  v214:u64 = const() {"value":4096}
  v215:u64 = const() {"value":72}
  v216:u64 = int.add.wrap(v214,v215)
  v217:u64 = call(v204,v216,v208) {"function":"qmodulec0_f40"}
  v218:u64 = const() {"value":80}
  v219:u64 = int.add.wrap(v214,v218)
  v220:u64 = call(v204,v219,v209) {"function":"qmodulec0_f40"}
  v221:u64 = const() {"value":264}
  v222:u64 = int.add.wrap(v214,v221)
  v223:u64 = const() {"value":1}
  v224:u64 = call(v204,v206,v223) {"function":"qmodulea0_f23"}
  v225:u64 = call(v204,v224) {"function":"qmodulec0_f35"}
  v226:u64 = call(v204,v222,v225) {"function":"qmodulec0_f40"}
  v227:u64 = const() {"value":272}
  v228:u64 = int.add.wrap(v214,v227)
  v229:u64 = const() {"value":16}
  v230:u64 = int.add.wrap(v210,v229)
  v231:usize = int.cast(v230) {"mode":"wrap"}
  v232:u8 = buffer.load(v204,v231)
  v233:u64 = int.cast(v232) {"mode":"wrap"}
  v234:u64 = call(v204,v228,v233) {"function":"qmodulec0_f40"}
  v235:u64 = const() {"value":288}
  v236:u64 = int.add.wrap(v214,v235)
  v237:u64 = call(v204,v236,v207) {"function":"qmodulec0_f40"}
  v238:u64 = const() {"value":296}
  v239:u64 = int.add.wrap(v214,v238)
  v240:u64 = const() {"value":2}
  v241:u64 = call(v204,v205,v240) {"function":"qmodulec0_f23"}
  v242:u64 = call(v204,v239,v241) {"function":"qmodulec0_f40"}
  v243:u64 = const() {"value":352}
  v244:u64 = int.add.wrap(v214,v243)
  v245:u64 = call(v204,v244,v206) {"function":"qmodulec0_f40"}
  v246:u64 = call(v204,v222) {"function":"qmodulec0_f41"}
  v247:u64 = const() {"value":0}
  v248:bool = compare.eq(v246,v247)
  branch v248 b21(v204) b22(v204,v211)
block b21(v249:mutbuf)
  v267:u64 = const() {"value":0}
  ret(v267)
block b22(v258:mutbuf,v265:u64)
  v268:u64 = call(v258,v265) {"function":"qmodulea0_f3"}
  ret(v268)
end
fn qmodulea0_f3(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":4096}
  v3:u64 = const() {"value":352}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = call(v0,v4) {"function":"qmodulec0_f41"}
  v6:u64 = const() {"value":2}
  v7:u64 = call(v0,v5,v6) {"function":"qmodulea0_f23"}
  v8:u64 = call(v0,v7,v1) {"function":"qmodulec0_f23"}
  v9:u64 = const() {"value":288}
  v10:u64 = int.add.wrap(v2,v9)
  v11:u64 = call(v0,v10) {"function":"qmodulec0_f41"}
  v12:u64 = call(v0,v11,v1) {"function":"qmodulec0_f23"}
  v13:u64 = call(v0,v12) {"function":"qmodulec0_f19"}
  v14:u64 = const() {"value":5}
  v15:bool = compare.ne(v13,v14)
  branch v15 b2(v0,v1,v8,v12,v15) b1(v0,v1,v8,v12)
block b1(v16:mutbuf,v17:u64,v19:u64,v20:u64)
  v28:u64 = call(v16,v20) {"function":"qmodulec0_f21"}
  v29:u64 = const() {"value":3}
  v30:bool = compare.ne(v28,v29)
  jump b2(v16,v17,v19,v20,v30)
block b2(v22:mutbuf,v23:u64,v25:u64,v26:u64,v27:bool)
  branch v27 b3(v22) b4(v22,v23,v25,v26)
block b3(v31:mutbuf)
  v41:u64 = const() {"value":0}
  ret(v41)
block b4(v36:mutbuf,v37:u64,v39:u64,v40:u64)
  v42:u64 = const() {"value":4}
  v43:u64 = call(v36,v39,v42) {"function":"qmodulea0_f23"}
  v44:u64 = const() {"value":0}
  v45:u64 = call(v36,v40,v44) {"function":"qmodulec0_f23"}
  v46:u64 = call(v36,v43,v45) {"function":"qmodulec0_f28"}
  v47:bool = compare.eq(v46,v44)
  branch v47 b5(v36) b6(v36,v37,v39,v40)
block b5(v48:mutbuf)
  v58:u64 = const() {"value":0}
  ret(v58)
block b6(v53:mutbuf,v54:u64,v56:u64,v57:u64)
  v59:u64 = const() {"value":4096}
  v60:u64 = const() {"value":128}
  v61:u64 = int.add.wrap(v59,v60)
  v62:u64 = call(v53,v61,v56) {"function":"qmodulec0_f40"}
  v63:u64 = const() {"value":136}
  v64:u64 = int.add.wrap(v59,v63)
  v65:u64 = call(v53,v64,v57) {"function":"qmodulec0_f40"}
  v66:u64 = const() {"value":144}
  v67:u64 = int.add.wrap(v59,v66)
  v68:u64 = call(v53,v56,v60) {"function":"qmodulea0_f23"}
  v69:u64 = call(v53,v67,v68) {"function":"qmodulec0_f40"}
  v70:u64 = const() {"value":280}
  v71:u64 = int.add.wrap(v59,v70)
  v72:u64 = call(v53,v71,v54) {"function":"qmodulec0_f40"}
  v73:u64 = const() {"value":304}
  v74:u64 = int.add.wrap(v59,v73)
  v75:u64 = const() {"value":4}
  v76:u64 = call(v53,v56,v75) {"function":"qmodulea0_f23"}
  v77:u64 = call(v53,v74,v76) {"function":"qmodulec0_f40"}
  v78:u64 = const() {"value":232}
  v79:u64 = int.add.wrap(v59,v78)
  v80:u64 = const() {"value":8192}
  v81:u64 = const() {"value":16}
  v82:u64 = int.mul.wrap(v80,v81)
  v83:u64 = call(v53,v82) {"function":"qmodulec0_f42"}
  v84:u64 = call(v53,v79,v83) {"function":"qmodulec0_f40"}
  v85:u64 = const() {"value":240}
  v86:u64 = int.add.wrap(v59,v85)
  v87:u64 = const() {"value":262144}
  v88:u64 = int.mul.wrap(v87,v81)
  v89:u64 = call(v53,v88) {"function":"qmodulec0_f42"}
  v90:u64 = call(v53,v86,v89) {"function":"qmodulec0_f40"}
  v91:u64 = const() {"value":1}
  ret(v91)
end
fn qmodulea0_f4(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":8}
  v3:u64 = call(v0,v2) {"function":"qmodulec0_f39"}
  v4:u64 = const() {"value":0}
  v5:bool = compare.eq(v3,v4)
  branch v5 b2(v0,v1,v3,v5) b1(v0,v1,v3)
block b1(v6:readbuf,v7:mutbuf,v8:u64)
  v14:u64 = const() {"value":128}
  v15:bool = compare.gt(v8,v14)
  jump b2(v6,v7,v8,v15)
block b2(v10:readbuf,v11:mutbuf,v12:u64,v13:bool)
  branch v13 b4(v10,v11,v12,v13) b3(v10,v11,v12)
block b3(v16:readbuf,v17:mutbuf,v18:u64)
  v24:usize = buffer.len(v16)
  v25:u64 = int.cast(v24) {"mode":"wrap"}
  v26:u64 = const() {"value":16}
  v27:u64 = int.add.wrap(v26,v18)
  v28:bool = compare.ne(v25,v27)
  jump b4(v16,v17,v18,v28)
block b4(v20:readbuf,v21:mutbuf,v22:u64,v23:bool)
  branch v23 b5(v20,v21) b6(v20,v21,v22)
block b5(v29:readbuf,v30:mutbuf)
  v35:u64 = const() {"value":0}
  ret(v35)
block b6(v32:readbuf,v33:mutbuf,v34:u64)
  v36:u64 = const() {"value":4096}
  v37:u64 = const() {"value":120}
  v38:u64 = int.add.wrap(v36,v37)
  v39:u64 = call(v33,v38) {"function":"qmodulec0_f41"}
  v40:u64 = const() {"value":0}
  v41:bool = compare.eq(v39,v40)
  branch v41 b7(v32,v33,v34) b8(v32,v33,v34,v41)
block b7(v42:readbuf,v43:mutbuf,v44:u64)
  v50:u64 = const() {"value":4096}
  v51:u64 = const() {"value":88}
  v52:u64 = int.add.wrap(v50,v51)
  v53:u64 = call(v43,v52) {"function":"qmodulec0_f41"}
  v54:u64 = const() {"value":0}
  v55:bool = compare.eq(v53,v54)
  jump b8(v42,v43,v44,v55)
block b8(v46:readbuf,v47:mutbuf,v48:u64,v49:bool)
  v56:u64 = const() {"value":4096}
  v57:u64 = const() {"value":120}
  v58:u64 = int.add.wrap(v56,v57)
  v59:u64 = call(v47,v58) {"function":"qmodulec0_f41"}
  v60:u64 = const() {"value":2000}
  v61:bool = compare.eq(v59,v60)
  branch v61 b9(v46,v47,v48,v49) b10(v46,v47,v48,v49,v61)
block b9(v62:readbuf,v63:mutbuf,v64:u64,v65:bool)
  v72:u64 = const() {"value":4096}
  v73:u64 = const() {"value":48}
  v74:u64 = int.add.wrap(v72,v73)
  v75:u64 = call(v63,v74) {"function":"qmodulec0_f41"}
  v76:u64 = const() {"value":1}
  v77:bool = compare.eq(v75,v76)
  jump b10(v62,v63,v64,v65,v77)
block b10(v67:readbuf,v68:mutbuf,v69:u64,v70:bool,v71:bool)
  v78:bool = const() {"value":false}
  v79:bool = compare.eq(v70,v78)
  branch v79 b11(v67,v68,v69,v70,v71) b12(v67,v68,v69,v70,v79)
block b11(v80:readbuf,v81:mutbuf,v82:u64,v83:bool,v84:bool)
  v92:bool = const() {"value":false}
  v93:bool = compare.eq(v84,v92)
  jump b12(v80,v81,v82,v83,v93)
block b12(v86:readbuf,v87:mutbuf,v88:u64,v89:bool,v91:bool)
  branch v91 b13(v86,v87,v88,v89) b14(v86,v87,v88,v89,v91)
block b13(v94:readbuf,v95:mutbuf,v96:u64,v97:bool)
  v106:u64 = const() {"value":4096}
  v107:u64 = const() {"value":112}
  v108:u64 = int.add.wrap(v106,v107)
  v109:u64 = call(v95,v108) {"function":"qmodulec0_f41"}
  v110:u64 = const() {"value":0}
  v111:bool = compare.eq(v109,v110)
  jump b14(v94,v95,v96,v97,v111)
block b14(v100:readbuf,v101:mutbuf,v102:u64,v103:bool,v105:bool)
  branch v105 b15(v100,v101) b16(v100,v101,v102,v103)
block b15(v112:readbuf,v113:mutbuf)
  v122:u64 = const() {"value":0}
  ret(v122)
block b16(v117:readbuf,v118:mutbuf,v119:u64,v120:bool)
  v123:bool = const() {"value":false}
  v124:bool = compare.eq(v120,v123)
  branch v124 b17(v117,v118,v119) b18(v117,v118,v119,v124)
block b17(v125:readbuf,v126:mutbuf,v127:u64)
  v137:u64 = const() {"value":4096}
  v138:u64 = const() {"value":728}
  v139:u64 = int.add.wrap(v137,v138)
  v140:u64 = call(v126,v139) {"function":"qmodulec0_f41"}
  v141:u64 = const() {"value":1}
  v142:bool = compare.ne(v140,v141)
  jump b18(v125,v126,v127,v142)
block b18(v131:readbuf,v132:mutbuf,v133:u64,v136:bool)
  branch v136 b19(v131,v132) b20(v131,v132,v133)
block b19(v143:readbuf,v144:mutbuf)
  v153:u64 = const() {"value":0}
  ret(v153)
block b20(v148:readbuf,v149:mutbuf,v150:u64)
  v154:u64 = const() {"value":4096}
  v155:u64 = const() {"value":352}
  v156:u64 = int.add.wrap(v154,v155)
  v157:u64 = call(v149,v156) {"function":"qmodulec0_f41"}
  v158:u64 = const() {"value":2}
  v159:u64 = call(v149,v157,v158) {"function":"qmodulea0_f23"}
  v160:u64 = const() {"value":24}
  v161:u64 = int.add.wrap(v159,v160)
  v162:u64 = const() {"value":0}
  v163:u64 = const() {"value":18446744073709551615}
  jump b21(v148,v149,v150,v159,v161,v162,v163)
block b21(v164:readbuf,v165:mutbuf,v166:u64,v169:u64,v170:u64,v171:u64,v172:u64)
  v173:u64 = call(v165,v169) {"function":"qmodulec0_f21"}
  v174:bool = compare.lt(v171,v173)
  branch v174 b22(v164,v165,v166,v169,v170,v171,v172) b23(v164,v165,v172)
block b22(v175:readbuf,v176:mutbuf,v177:u64,v180:u64,v181:u64,v182:u64,v183:u64)
  v193:u64 = const() {"value":4}
  v194:u64 = call(v176,v181,v193) {"function":"qmodulea0_f23"}
  v195:u64 = call(v175,v176,v194,v177) {"function":"qmodulea0_f5"}
  v196:u64 = const() {"value":0}
  v197:bool = compare.ne(v195,v196)
  v198:u64 = select(v197,v182,v183)
  v199:u64 = call(v176,v181) {"function":"qmodulec0_f22"}
  v200:u64 = const() {"value":1}
  v201:u64 = int.add.wrap(v182,v200)
  jump b21(v175,v176,v177,v180,v199,v201,v198)
block b23(v184:readbuf,v185:mutbuf,v192:u64)
  v202:u64 = const() {"value":18446744073709551615}
  v203:bool = compare.eq(v192,v202)
  branch v203 b24(v184,v185) b25(v184,v185,v192)
block b24(v204:readbuf,v205:mutbuf)
  v222:u64 = const() {"value":0}
  ret(v222)
block b25(v213:readbuf,v214:mutbuf,v221:u64)
  v223:u64 = const() {"value":4096}
  v224:u64 = const() {"value":8}
  v225:u64 = int.add.wrap(v223,v224)
  v226:u64 = const() {"value":67174400}
  v227:u64 = call(v214,v225,v226) {"function":"qmodulec0_f40"}
  v228:u64 = const() {"value":32}
  v229:u64 = int.add.wrap(v223,v228)
  v230:u64 = const() {"value":40}
  v231:u64 = const() {"value":0}
  v232:usize = int.cast(v229) {"mode":"wrap"}
  v233:usize = int.cast(v230) {"mode":"wrap"}
  v234:u8 = int.cast(v231) {"mode":"wrap"}
  _ = buffer.fill_range(v214,v232,v233,v234)
  v235:u64 = const() {"value":104}
  v236:u64 = int.add.wrap(v223,v235)
  v237:u64 = const() {"value":160}
  v238:usize = int.cast(v236) {"mode":"wrap"}
  v239:usize = int.cast(v237) {"mode":"wrap"}
  _ = buffer.fill_range(v214,v238,v239,v234)
  v240:u64 = const() {"value":280}
  v241:u64 = int.add.wrap(v223,v240)
  v242:u64 = call(v214,v241,v231) {"function":"qmodulec0_f40"}
  v243:u64 = const() {"value":304}
  v244:u64 = int.add.wrap(v223,v243)
  v245:u64 = const() {"value":48}
  v246:usize = int.cast(v244) {"mode":"wrap"}
  v247:usize = int.cast(v245) {"mode":"wrap"}
  _ = buffer.fill_range(v214,v246,v247,v234)
  v248:u64 = const() {"value":360}
  v249:u64 = int.add.wrap(v223,v248)
  v250:u64 = const() {"value":688}
  v251:usize = int.cast(v249) {"mode":"wrap"}
  v252:usize = int.cast(v250) {"mode":"wrap"}
  _ = buffer.fill_range(v214,v251,v252,v234)
  v253:u64 = const() {"value":32768}
  v254:u64 = const() {"value":1024}
  v255:usize = int.cast(v253) {"mode":"wrap"}
  v256:usize = int.cast(v254) {"mode":"wrap"}
  _ = buffer.fill_range(v214,v255,v256,v234)
  v257:u64 = const() {"value":34816}
  v258:u64 = const() {"value":1160}
  v259:usize = int.cast(v257) {"mode":"wrap"}
  v260:usize = int.cast(v258) {"mode":"wrap"}
  _ = buffer.fill_range(v214,v259,v260,v234)
  v261:u64 = call(v214,v221) {"function":"qmodulea0_f3"}
  ret(v261)
end
fn qmodulea0_f5(v0:readbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = call(v1,v2) {"function":"qmodulec0_f19"}
  v5:u64 = const() {"value":4}
  v6:bool = compare.ne(v4,v5)
  branch v6 b2(v0,v1,v2,v3,v6) b1(v0,v1,v2,v3)
block b1(v7:readbuf,v8:mutbuf,v9:u64,v10:u64)
  v17:u64 = call(v8,v9) {"function":"qmodulec0_f20"}
  v18:bool = compare.ne(v17,v10)
  jump b2(v7,v8,v9,v10,v18)
block b2(v12:readbuf,v13:mutbuf,v14:u64,v15:u64,v16:bool)
  branch v16 b3(v12,v13) b4(v12,v13,v14,v15)
block b3(v19:readbuf,v20:mutbuf)
  v27:u64 = const() {"value":0}
  ret(v27)
block b4(v23:readbuf,v24:mutbuf,v25:u64,v26:u64)
  v28:u64 = const() {"value":0}
  jump b5(v23,v24,v25,v26,v28)
block b5(v29:readbuf,v30:mutbuf,v31:u64,v32:u64,v33:u64)
  v34:bool = compare.lt(v33,v32)
  branch v34 b6(v29,v30,v31,v32,v33) b7(v29,v30)
block b6(v35:readbuf,v36:mutbuf,v37:u64,v38:u64,v39:u64)
  v45:u64 = const() {"value":16}
  v46:u64 = int.add.wrap(v45,v39)
  v47:usize = int.cast(v46) {"mode":"wrap"}
  v48:u8 = buffer.load(v35,v47)
  v49:u64 = int.cast(v48) {"mode":"wrap"}
  v50:u64 = int.add.wrap(v37,v45)
  v51:u64 = int.add.wrap(v50,v39)
  v52:usize = int.cast(v51) {"mode":"wrap"}
  v53:u8 = buffer.load(v36,v52)
  v54:u64 = int.cast(v53) {"mode":"wrap"}
  v55:bool = compare.ne(v49,v54)
  branch v55 b8(v35,v36) b9(v35,v36,v37,v38,v39)
block b7(v40:readbuf,v41:mutbuf)
  v69:u64 = const() {"value":1}
  ret(v69)
block b8(v56:readbuf,v57:mutbuf)
  v66:u64 = const() {"value":0}
  ret(v66)
block b9(v61:readbuf,v62:mutbuf,v63:u64,v64:u64,v65:u64)
  v67:u64 = const() {"value":1}
  v68:u64 = int.add.wrap(v65,v67)
  jump b5(v61,v62,v63,v64,v68)
end
fn qmodulea0_f6(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  jump b1(v0,v1)
block b1(v2:readbuf,v3:mutbuf)
  v4:u64 = const() {"value":4096}
  v5:u64 = const() {"value":112}
  v6:u64 = int.add.wrap(v4,v5)
  v7:u64 = call(v3,v6) {"function":"qmodulec0_f41"}
  v8:u64 = const() {"value":0}
  v9:bool = compare.eq(v7,v8)
  branch v9 b2(v2,v3) b3(v2,v3,v9)
block b2(v10:readbuf,v11:mutbuf)
  v16:u64 = const() {"value":4096}
  v17:u64 = const() {"value":96}
  v18:u64 = int.add.wrap(v16,v17)
  v19:u64 = call(v11,v18) {"function":"qmodulec0_f41"}
  v20:u64 = const() {"value":0}
  v21:bool = compare.eq(v19,v20)
  jump b3(v10,v11,v21)
block b3(v13:readbuf,v14:mutbuf,v15:bool)
  branch v15 b4(v13,v14) b5(v13,v14)
block b4(v22:readbuf,v23:mutbuf)
  v26:u64 = const() {"value":4096}
  v27:u64 = const() {"value":120}
  v28:u64 = int.add.wrap(v26,v27)
  v29:u64 = call(v23,v28) {"function":"qmodulec0_f41"}
  v30:u64 = const() {"value":0}
  v31:bool = compare.eq(v29,v30)
  branch v31 b6(v22,v23) b7(v22,v23,v29)
block b5(v24:readbuf,v25:mutbuf)
  v352:u64 = const() {"value":1}
  ret(v352)
block b6(v32:readbuf,v33:mutbuf)
  v38:u64 = const() {"value":4096}
  v39:u64 = const() {"value":144}
  v40:u64 = int.add.wrap(v38,v39)
  v41:u64 = call(v33,v40) {"function":"qmodulec0_f41"}
  v42:u64 = call(v33,v41) {"function":"qmodulec0_f19"}
  v43:u64 = const() {"value":5}
  v44:bool = compare.ne(v42,v43)
  branch v44 b9(v32,v33,v41,v44) b8(v32,v33,v41)
block b7(v35:readbuf,v36:mutbuf,v37:u64)
  v95:u64 = const() {"value":1}
  v96:bool = compare.eq(v37,v95)
  branch v96 b14(v35,v36) b15(v35,v36,v37)
block b8(v45:readbuf,v46:mutbuf,v48:u64)
  v55:u64 = call(v46,v48) {"function":"qmodulec0_f21"}
  v56:u64 = const() {"value":0}
  v57:bool = compare.eq(v55,v56)
  jump b9(v45,v46,v48,v57)
block b9(v50:readbuf,v51:mutbuf,v53:u64,v54:bool)
  branch v54 b11(v50,v51,v53,v54) b10(v50,v51,v53)
block b10(v58:readbuf,v59:mutbuf,v61:u64)
  v68:u64 = call(v59,v61) {"function":"qmodulec0_f21"}
  v69:u64 = const() {"value":4096}
  v70:bool = compare.gt(v68,v69)
  jump b11(v58,v59,v61,v70)
block b11(v63:readbuf,v64:mutbuf,v66:u64,v67:bool)
  branch v67 b12(v63,v64) b13(v63,v64,v66)
block b12(v71:readbuf,v72:mutbuf)
  v79:u64 = const() {"value":1}
  v80:u64 = call(v72,v79) {"function":"qmodulea0_f7"}
  ret(v80)
block b13(v75:readbuf,v76:mutbuf,v78:u64)
  v81:u64 = const() {"value":4096}
  v82:u64 = const() {"value":152}
  v83:u64 = int.add.wrap(v81,v82)
  v84:u64 = const() {"value":24}
  v85:u64 = int.add.wrap(v78,v84)
  v86:u64 = call(v76,v83,v85) {"function":"qmodulec0_f40"}
  v87:u64 = const() {"value":160}
  v88:u64 = int.add.wrap(v81,v87)
  v89:u64 = call(v76,v78) {"function":"qmodulec0_f21"}
  v90:u64 = call(v76,v88,v89) {"function":"qmodulec0_f40"}
  v91:u64 = const() {"value":120}
  v92:u64 = int.add.wrap(v81,v91)
  v93:u64 = const() {"value":1}
  v94:u64 = call(v76,v92,v93) {"function":"qmodulec0_f40"}
  jump b1(v75,v76)
block b14(v97:readbuf,v98:mutbuf)
  v103:u64 = const() {"value":4096}
  v104:u64 = const() {"value":160}
  v105:u64 = int.add.wrap(v103,v104)
  v106:u64 = call(v98,v105) {"function":"qmodulec0_f41"}
  v107:u64 = const() {"value":0}
  v108:bool = compare.eq(v106,v107)
  branch v108 b16(v97,v98) b17(v97,v98)
block b15(v100:readbuf,v101:mutbuf,v102:u64)
  v138:u64 = const() {"value":2}
  v139:bool = compare.eq(v102,v138)
  branch v139 b20(v100,v101) b21(v100,v101,v102)
block b16(v109:readbuf,v110:mutbuf)
  v115:u64 = const() {"value":4096}
  v116:u64 = const() {"value":120}
  v117:u64 = int.add.wrap(v115,v116)
  v118:u64 = const() {"value":5}
  v119:u64 = call(v110,v117,v118) {"function":"qmodulec0_f40"}
  jump b1(v109,v110)
block b17(v112:readbuf,v113:mutbuf)
  v120:u64 = call(v113) {"function":"qmodulea0_f9"}
  v121:u64 = const() {"value":0}
  v122:bool = compare.eq(v120,v121)
  branch v122 b18(v112,v113) b19(v112,v113)
block b18(v123:readbuf,v124:mutbuf)
  v129:u64 = const() {"value":1}
  ret(v129)
block b19(v126:readbuf,v127:mutbuf)
  v130:u64 = const() {"value":4096}
  v131:u64 = const() {"value":152}
  v132:u64 = int.add.wrap(v130,v131)
  v133:u64 = call(v127,v132) {"function":"qmodulec0_f41"}
  v134:u64 = const() {"value":8}
  v135:u64 = call(v127,v133,v134) {"function":"qmodulea0_f23"}
  v136:u64 = const() {"value":2}
  v137:u64 = call(v127,v135,v136) {"function":"qmodulea0_f8"}
  ret(v137)
block b20(v140:readbuf,v141:mutbuf)
  v146:u64 = call(v140,v141) {"function":"qmodulea0_f10"}
  v147:u64 = const() {"value":0}
  v148:bool = compare.eq(v146,v147)
  branch v148 b22(v140,v141) b23(v140,v141)
block b21(v143:readbuf,v144:mutbuf,v145:u64)
  v200:u64 = const() {"value":3}
  v201:bool = compare.eq(v145,v200)
  branch v201 b28(v143,v144) b29(v143,v144,v145)
block b22(v149:readbuf,v150:mutbuf)
  v155:u64 = const() {"value":1}
  ret(v155)
block b23(v152:readbuf,v153:mutbuf)
  v156:u64 = const() {"value":1}
  v157:u64 = call(v152,v153,v156) {"function":"qmodulea0_f11"}
  v158:u64 = const() {"value":0}
  v159:bool = compare.eq(v157,v158)
  branch v159 b24(v152,v153) b25(v152,v153)
block b24(v160:readbuf,v161:mutbuf)
  v166:u64 = const() {"value":1}
  ret(v166)
block b25(v163:readbuf,v164:mutbuf)
  v167:u64 = const() {"value":4096}
  v168:u64 = const() {"value":152}
  v169:u64 = int.add.wrap(v167,v168)
  v170:u64 = call(v164,v169) {"function":"qmodulec0_f41"}
  v171:u64 = const() {"value":512}
  v172:u64 = call(v164,v170,v171) {"function":"qmodulea0_f23"}
  v173:u64 = call(v164,v172) {"function":"qmodulec0_f19"}
  v174:u64 = const() {"value":5}
  v175:bool = compare.ne(v173,v174)
  branch v175 b26(v163,v164) b27(v163,v164,v172)
block b26(v176:readbuf,v177:mutbuf)
  v184:u64 = const() {"value":6}
  v185:u64 = call(v177,v184) {"function":"qmodulea0_f7"}
  ret(v185)
block b27(v180:readbuf,v181:mutbuf,v183:u64)
  v186:u64 = const() {"value":4096}
  v187:u64 = const() {"value":176}
  v188:u64 = int.add.wrap(v186,v187)
  v189:u64 = const() {"value":24}
  v190:u64 = int.add.wrap(v183,v189)
  v191:u64 = call(v181,v188,v190) {"function":"qmodulec0_f40"}
  v192:u64 = const() {"value":184}
  v193:u64 = int.add.wrap(v186,v192)
  v194:u64 = call(v181,v183) {"function":"qmodulec0_f21"}
  v195:u64 = call(v181,v193,v194) {"function":"qmodulec0_f40"}
  v196:u64 = const() {"value":120}
  v197:u64 = int.add.wrap(v186,v196)
  v198:u64 = const() {"value":3}
  v199:u64 = call(v181,v197,v198) {"function":"qmodulec0_f40"}
  jump b1(v180,v181)
block b28(v202:readbuf,v203:mutbuf)
  v208:u64 = const() {"value":4096}
  v209:u64 = const() {"value":184}
  v210:u64 = int.add.wrap(v208,v209)
  v211:u64 = call(v203,v210) {"function":"qmodulec0_f41"}
  v212:u64 = const() {"value":0}
  v213:bool = compare.eq(v211,v212)
  branch v213 b30(v202,v203) b31(v202,v203)
block b29(v205:readbuf,v206:mutbuf,v207:u64)
  v267:u64 = const() {"value":4}
  v268:bool = compare.eq(v207,v267)
  branch v268 b36(v205,v206) b37(v205,v206,v207)
block b30(v214:readbuf,v215:mutbuf)
  v220:u64 = call(v215) {"function":"qmodulea0_f13"}
  v221:u64 = const() {"value":0}
  v222:bool = compare.eq(v220,v221)
  branch v222 b32(v214,v215) b33(v214,v215)
block b31(v217:readbuf,v218:mutbuf)
  v245:u64 = const() {"value":4096}
  v246:u64 = const() {"value":176}
  v247:u64 = int.add.wrap(v245,v246)
  v248:u64 = call(v218,v247) {"function":"qmodulec0_f41"}
  v249:u64 = call(v218,v248) {"function":"qmodulea0_f14"}
  v250:u64 = const() {"value":0}
  v251:bool = compare.eq(v249,v250)
  branch v251 b34(v217,v218) b35(v217,v218)
block b32(v223:readbuf,v224:mutbuf)
  v229:u64 = const() {"value":1}
  ret(v229)
block b33(v226:readbuf,v227:mutbuf)
  v230:u64 = const() {"value":4096}
  v231:u64 = const() {"value":152}
  v232:u64 = int.add.wrap(v230,v231)
  v233:u64 = call(v227,v232) {"function":"qmodulec0_f41"}
  v234:u64 = call(v227,v233) {"function":"qmodulec0_f22"}
  v235:u64 = call(v227,v232,v234) {"function":"qmodulec0_f40"}
  v236:u64 = const() {"value":160}
  v237:u64 = int.add.wrap(v230,v236)
  v238:u64 = call(v227,v237) {"function":"qmodulec0_f41"}
  v239:u64 = const() {"value":1}
  v240:u64 = int.sub.wrap(v238,v239)
  v241:u64 = call(v227,v237,v240) {"function":"qmodulec0_f40"}
  v242:u64 = const() {"value":120}
  v243:u64 = int.add.wrap(v230,v242)
  v244:u64 = call(v227,v243,v239) {"function":"qmodulec0_f40"}
  jump b1(v226,v227)
block b34(v252:readbuf,v253:mutbuf)
  v258:u64 = const() {"value":1}
  ret(v258)
block b35(v255:readbuf,v256:mutbuf)
  v259:u64 = const() {"value":4096}
  v260:u64 = const() {"value":176}
  v261:u64 = int.add.wrap(v259,v260)
  v262:u64 = call(v256,v261) {"function":"qmodulec0_f41"}
  v263:u64 = const() {"value":8192}
  v264:u64 = call(v256,v262,v263) {"function":"qmodulea0_f23"}
  v265:u64 = const() {"value":4}
  v266:u64 = call(v256,v264,v265) {"function":"qmodulea0_f8"}
  ret(v266)
block b36(v269:readbuf,v270:mutbuf)
  v275:u64 = call(v269,v270) {"function":"qmodulea0_f10"}
  v276:u64 = const() {"value":0}
  v277:bool = compare.eq(v275,v276)
  branch v277 b38(v269,v270) b39(v269,v270)
block b37(v272:readbuf,v273:mutbuf,v274:u64)
  v311:u64 = const() {"value":5}
  v312:bool = compare.eq(v274,v311)
  branch v312 b42(v272,v273) b43(v272,v273)
block b38(v278:readbuf,v279:mutbuf)
  v284:u64 = const() {"value":1}
  ret(v284)
block b39(v281:readbuf,v282:mutbuf)
  v285:u64 = const() {"value":0}
  v286:u64 = call(v281,v282,v285) {"function":"qmodulea0_f11"}
  v287:bool = compare.eq(v286,v285)
  branch v287 b40(v281,v282) b41(v281,v282)
block b40(v288:readbuf,v289:mutbuf)
  v294:u64 = const() {"value":1}
  ret(v294)
block b41(v291:readbuf,v292:mutbuf)
  v295:u64 = const() {"value":4096}
  v296:u64 = const() {"value":176}
  v297:u64 = int.add.wrap(v295,v296)
  v298:u64 = call(v292,v297) {"function":"qmodulec0_f41"}
  v299:u64 = call(v292,v298) {"function":"qmodulec0_f22"}
  v300:u64 = call(v292,v297,v299) {"function":"qmodulec0_f40"}
  v301:u64 = const() {"value":184}
  v302:u64 = int.add.wrap(v295,v301)
  v303:u64 = call(v292,v302) {"function":"qmodulec0_f41"}
  v304:u64 = const() {"value":1}
  v305:u64 = int.sub.wrap(v303,v304)
  v306:u64 = call(v292,v302,v305) {"function":"qmodulec0_f40"}
  v307:u64 = const() {"value":120}
  v308:u64 = int.add.wrap(v295,v307)
  v309:u64 = const() {"value":3}
  v310:u64 = call(v292,v308,v309) {"function":"qmodulec0_f40"}
  jump b1(v291,v292)
block b42(v313:readbuf,v314:mutbuf)
  v319:u64 = call(v314) {"function":"qmodulea0_f15"}
  v320:u64 = const() {"value":0}
  v321:bool = compare.eq(v319,v320)
  branch v321 b44(v313,v314) b45(v313,v314)
block b43(v316:readbuf,v317:mutbuf)
  v335:u64 = const() {"value":4096}
  v336:u64 = const() {"value":96}
  v337:u64 = int.add.wrap(v335,v336)
  v338:u64 = const() {"value":1}
  v339:u64 = call(v317,v337,v338) {"function":"qmodulec0_f40"}
  ret(v338)
block b44(v322:readbuf,v323:mutbuf)
  v328:u64 = const() {"value":1}
  ret(v328)
block b45(v325:readbuf,v326:mutbuf)
  v329:u64 = const() {"value":4096}
  v330:u64 = const() {"value":120}
  v331:u64 = int.add.wrap(v329,v330)
  v332:u64 = const() {"value":100}
  v333:u64 = call(v326,v331,v332) {"function":"qmodulec0_f40"}
  v334:u64 = const() {"value":10}
  ret(v334)
end
fn qmodulea0_f7(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":4096}
  v3:u64 = const() {"value":112}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = call(v0,v4) {"function":"qmodulec0_f41"}
  v6:u64 = const() {"value":0}
  v7:bool = compare.eq(v5,v6)
  branch v7 b1(v0,v1) b3(v0)
block b1(v8:mutbuf,v9:u64)
  v12:u64 = const() {"value":4096}
  v13:u64 = const() {"value":112}
  v14:u64 = int.add.wrap(v12,v13)
  v15:u64 = call(v8,v14,v9) {"function":"qmodulec0_f40"}
  jump b3(v8)
block b3(v16:mutbuf)
  v18:u64 = const() {"value":1}
  ret(v18)
end
fn qmodulea0_f8(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0) {"function":"qmodulec0_f48"}
  v4:u64 = const() {"value":2}
  v5:u64 = call(v0,v4) {"function":"qmodulec0_f45"}
  v6:u64 = call(v0,v3,v5) {"function":"qmodulec0_f50"}
  v7:u64 = call(v0,v1) {"function":"qmodulec0_f44"}
  v8:u64 = call(v0,v3,v7) {"function":"qmodulec0_f50"}
  v9:u64 = const() {"value":4096}
  v10:u64 = const() {"value":192}
  v11:u64 = int.add.wrap(v9,v10)
  v12:u64 = call(v0,v11,v1) {"function":"qmodulec0_f40"}
  v13:u64 = const() {"value":312}
  v14:u64 = int.add.wrap(v9,v13)
  v15:u64 = call(v0,v14,v4) {"function":"qmodulec0_f40"}
  v16:u64 = const() {"value":88}
  v17:u64 = int.add.wrap(v9,v16)
  v18:u64 = call(v0,v17) {"function":"qmodulec0_f41"}
  v19:u64 = const() {"value":1}
  v20:u64 = int.add.wrap(v18,v19)
  v21:u64 = call(v0,v17,v20) {"function":"qmodulec0_f40"}
  v22:u64 = const() {"value":120}
  v23:u64 = int.add.wrap(v9,v22)
  v24:u64 = call(v0,v23,v2) {"function":"qmodulec0_f40"}
  v25:u64 = call(v0,v3,v4) {"function":"qmodulec0_f51"}
  ret(v4)
end
fn qmodulea0_f9(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":4096}
  v2:u64 = const() {"value":152}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = call(v0,v3) {"function":"qmodulec0_f41"}
  v5:u64 = const() {"value":256}
  v6:u64 = const() {"value":8}
  v7:u64 = bit.or(v5,v6)
  v8:u64 = const() {"value":512}
  v9:u64 = bit.or(v7,v8)
  v10:u64 = const() {"value":1024}
  v11:u64 = bit.or(v9,v10)
  v12:u64 = call(v0,v4,v11) {"function":"qmodulea0_f24"}
  v13:u64 = const() {"value":0}
  v14:bool = compare.eq(v12,v13)
  branch v14 b1(v0) b2(v0,v4)
block b1(v15:mutbuf)
  v19:u64 = const() {"value":2}
  v20:u64 = call(v15,v19) {"function":"qmodulea0_f7"}
  v21:u64 = const() {"value":0}
  ret(v21)
block b2(v17:mutbuf,v18:u64)
  v22:u64 = const() {"value":256}
  v23:u64 = call(v17,v18,v22) {"function":"qmodulea0_f23"}
  v24:u64 = call(v17,v23) {"function":"qmodulec0_f29"}
  v25:u64 = const() {"value":0}
  v26:bool = compare.ne(v24,v25)
  branch v26 b3(v17,v24) b4(v17,v18,v23)
block b3(v27:mutbuf,v30:u64)
  v35:u64 = const() {"value":2}
  v36:bool = compare.eq(v30,v35)
  v37:u64 = const() {"value":4}
  v38:u64 = const() {"value":3}
  v39:u64 = select(v36,v37,v38)
  v40:u64 = call(v27,v39) {"function":"qmodulea0_f7"}
  v41:u64 = const() {"value":0}
  ret(v41)
block b4(v31:mutbuf,v32:u64,v33:u64)
  v42:u64 = const() {"value":4096}
  v43:u64 = const() {"value":232}
  v44:u64 = int.add.wrap(v42,v43)
  v45:u64 = call(v31,v44) {"function":"qmodulec0_f41"}
  v46:u64 = const() {"value":8191}
  v47:u64 = call(v31,v45,v46,v33) {"function":"qmodulec0_f32"}
  v48:u64 = const() {"value":0}
  v49:bool = compare.ne(v47,v48)
  branch v49 b5(v31) b6(v31,v32,v33)
block b5(v50:mutbuf)
  v58:u64 = const() {"value":5}
  v59:u64 = call(v50,v58) {"function":"qmodulea0_f7"}
  v60:u64 = const() {"value":0}
  ret(v60)
block b6(v54:mutbuf,v55:u64,v56:u64)
  v61:u64 = const() {"value":96}
  v62:u64 = call(v54,v61) {"function":"qmodulec0_f42"}
  v63:u64 = call(v54,v62,v56) {"function":"qmodulec0_f40"}
  v64:u64 = const() {"value":8}
  v65:u64 = int.add.wrap(v62,v64)
  v66:u64 = call(v54,v55,v64) {"function":"qmodulea0_f23"}
  v67:u64 = call(v54,v65,v66) {"function":"qmodulec0_f40"}
  v68:u64 = const() {"value":16}
  v69:u64 = int.add.wrap(v62,v68)
  v70:u64 = const() {"value":512}
  v71:u64 = call(v54,v55,v70) {"function":"qmodulea0_f23"}
  v72:u64 = call(v54,v69,v71) {"function":"qmodulec0_f40"}
  v73:u64 = const() {"value":24}
  v74:u64 = int.add.wrap(v62,v73)
  v75:u64 = const() {"value":1024}
  v76:u64 = call(v54,v55,v75) {"function":"qmodulea0_f23"}
  v77:u64 = call(v54,v74,v76) {"function":"qmodulec0_f40"}
  v78:u64 = const() {"value":48}
  v79:u64 = int.add.wrap(v62,v78)
  v80:u64 = call(v54) {"function":"qmodulec0_f48"}
  v81:u64 = call(v54,v79,v80) {"function":"qmodulec0_f40"}
  v82:u64 = const() {"value":72}
  v83:u64 = int.add.wrap(v62,v82)
  v84:u64 = call(v54,v83,v55) {"function":"qmodulec0_f40"}
  v85:u64 = const() {"value":4096}
  v86:u64 = const() {"value":224}
  v87:u64 = int.add.wrap(v85,v86)
  v88:u64 = call(v54,v87) {"function":"qmodulec0_f41"}
  v89:u64 = const() {"value":0}
  v90:bool = compare.eq(v88,v89)
  branch v90 b7(v54,v56,v62) b8(v54,v56,v62,v88)
block b7(v91:mutbuf,v93:u64,v95:u64)
  v103:u64 = const() {"value":4096}
  v104:u64 = const() {"value":216}
  v105:u64 = int.add.wrap(v103,v104)
  v106:u64 = call(v91,v105,v95) {"function":"qmodulec0_f40"}
  jump b9(v91,v93,v95)
block b8(v97:mutbuf,v99:u64,v101:u64,v102:u64)
  v107:u64 = const() {"value":80}
  v108:u64 = int.add.wrap(v102,v107)
  v109:u64 = call(v97,v108,v101) {"function":"qmodulec0_f40"}
  jump b9(v97,v99,v101)
block b9(v110:mutbuf,v112:u64,v114:u64)
  v116:u64 = const() {"value":4096}
  v117:u64 = const() {"value":224}
  v118:u64 = int.add.wrap(v116,v117)
  v119:u64 = call(v110,v118,v114) {"function":"qmodulec0_f40"}
  v120:u64 = const() {"value":168}
  v121:u64 = int.add.wrap(v116,v120)
  v122:u64 = call(v110,v121,v114) {"function":"qmodulec0_f40"}
  v123:u64 = const() {"value":232}
  v124:u64 = int.add.wrap(v116,v123)
  v125:u64 = call(v110,v124) {"function":"qmodulec0_f41"}
  v126:u64 = const() {"value":8191}
  v127:u64 = call(v110,v125,v126,v112,v114) {"function":"qmodulec0_f33"}
  v128:u64 = const() {"value":1}
  ret(v128)
end
fn qmodulea0_f10(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  v3:u64 = const() {"value":4096}
  v4:u64 = const() {"value":80}
  v5:u64 = int.add.wrap(v3,v4)
  v6:u64 = call(v1,v5) {"function":"qmodulec0_f41"}
  jump b1(v0,v1,v2,v6)
block b1(v7:readbuf,v8:mutbuf,v9:u64,v10:u64)
  v11:u64 = const() {"value":4096}
  v12:u64 = const() {"value":208}
  v13:u64 = int.add.wrap(v11,v12)
  v14:u64 = call(v8,v13) {"function":"qmodulec0_f41"}
  v15:bool = compare.lt(v9,v14)
  branch v15 b2(v7,v8,v9,v10) b3(v7,v8,v10)
block b2(v16:readbuf,v17:mutbuf,v18:u64,v19:u64)
  v24:u64 = const() {"value":4096}
  v25:u64 = const() {"value":200}
  v26:u64 = int.add.wrap(v24,v25)
  v27:u64 = call(v17,v26) {"function":"qmodulec0_f41"}
  v28:u64 = const() {"value":8}
  v29:u64 = int.mul.wrap(v18,v28)
  v30:u64 = int.add.wrap(v27,v29)
  v31:u64 = call(v17,v30) {"function":"qmodulec0_f41"}
  v32:u64 = call(v16,v31) {"function":"qmodulec0_f18"}
  v33:u64 = const() {"value":0}
  v34:bool = compare.eq(v32,v33)
  branch v34 b4(v16,v17) b5(v16,v17,v18,v19,v31)
block b3(v20:readbuf,v21:mutbuf,v23:u64)
  v58:u64 = const() {"value":4096}
  v59:u64 = const() {"value":80}
  v60:u64 = int.add.wrap(v58,v59)
  v61:u64 = call(v21,v60,v23) {"function":"qmodulec0_f40"}
  v62:u64 = const() {"value":32768}
  v63:bool = compare.gt(v23,v62)
  branch v63 b6(v20,v21) b7(v20,v21)
block b4(v35:readbuf,v36:mutbuf)
  v45:u64 = const() {"value":4096}
  v46:u64 = const() {"value":96}
  v47:u64 = int.add.wrap(v45,v46)
  v48:u64 = const() {"value":1}
  v49:u64 = call(v36,v47,v48) {"function":"qmodulec0_f40"}
  v50:u64 = const() {"value":0}
  ret(v50)
block b5(v40:readbuf,v41:mutbuf,v42:u64,v43:u64,v44:u64)
  v51:u64 = call(v44) {"function":"qmodulec0_f17"}
  v52:u64 = const() {"value":152}
  v53:u64 = int.add.wrap(v51,v52)
  v54:u64 = call(v40,v53) {"function":"qmodulec0_f39"}
  v55:u64 = int.add.wrap(v43,v54)
  v56:u64 = const() {"value":1}
  v57:u64 = int.add.wrap(v42,v56)
  jump b1(v40,v41,v57,v55)
block b6(v64:readbuf,v65:mutbuf)
  v72:u64 = const() {"value":17}
  v73:u64 = call(v65,v72) {"function":"qmodulea0_f7"}
  v74:u64 = const() {"value":0}
  ret(v74)
block b7(v68:readbuf,v69:mutbuf)
  v75:u64 = const() {"value":1}
  ret(v75)
end
fn qmodulea0_f11(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":4096}
  v4:u64 = const() {"value":168}
  v5:u64 = int.add.wrap(v3,v4)
  v6:u64 = call(v1,v5) {"function":"qmodulec0_f41"}
  v7:u64 = const() {"value":192}
  v8:u64 = int.add.wrap(v3,v7)
  v9:u64 = call(v1,v8) {"function":"qmodulec0_f41"}
  v10:u64 = const() {"value":24}
  v11:u64 = int.add.wrap(v9,v10)
  v12:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v6,v11,v12)
block b1(v13:readbuf,v14:mutbuf,v15:u64,v16:u64,v17:u64,v18:u64)
  v19:u64 = const() {"value":4096}
  v20:u64 = const() {"value":208}
  v21:u64 = int.add.wrap(v19,v20)
  v22:u64 = call(v14,v21) {"function":"qmodulec0_f41"}
  v23:bool = compare.lt(v18,v22)
  branch v23 b2(v13,v14,v15,v16,v17,v18) b3(v13,v14)
block b2(v24:readbuf,v25:mutbuf,v26:u64,v27:u64,v28:u64,v29:u64)
  v36:u64 = const() {"value":4096}
  v37:u64 = const() {"value":200}
  v38:u64 = int.add.wrap(v36,v37)
  v39:u64 = call(v25,v38) {"function":"qmodulec0_f41"}
  v40:u64 = const() {"value":8}
  v41:u64 = int.mul.wrap(v29,v40)
  v42:u64 = int.add.wrap(v39,v41)
  v43:u64 = call(v25,v42) {"function":"qmodulec0_f41"}
  v44:u64 = call(v43) {"function":"qmodulec0_f17"}
  v45:u64 = const() {"value":152}
  v46:u64 = int.add.wrap(v44,v45)
  v47:u64 = call(v24,v46) {"function":"qmodulec0_f39"}
  v48:u64 = const() {"value":80}
  v49:u64 = call(v25,v48) {"function":"qmodulec0_f42"}
  v50:u64 = const() {"value":4}
  v51:u64 = call(v25,v28,v50) {"function":"qmodulea0_f23"}
  v52:u64 = call(v25,v49,v51) {"function":"qmodulec0_f40"}
  v53:u64 = int.add.wrap(v49,v40)
  v54:u64 = call(v25,v53,v43) {"function":"qmodulec0_f40"}
  v55:u64 = const() {"value":24}
  v56:u64 = int.add.wrap(v49,v55)
  v57:u64 = call(v25,v56,v47) {"function":"qmodulec0_f40"}
  v58:u64 = const() {"value":56}
  v59:u64 = int.add.wrap(v49,v58)
  v60:u64 = call(v25,v59,v27) {"function":"qmodulec0_f40"}
  v61:u64 = const() {"value":72}
  v62:u64 = int.add.wrap(v49,v61)
  v63:u64 = call(v25,v62,v28) {"function":"qmodulec0_f40"}
  v64:u64 = const() {"value":64}
  v65:u64 = int.add.wrap(v27,v64)
  v66:u64 = call(v25,v65) {"function":"qmodulec0_f41"}
  v67:u64 = const() {"value":0}
  v68:bool = compare.eq(v66,v67)
  branch v68 b4(v24,v25,v26,v27,v28,v29,v43,v44,v47,v49) b5(v24,v25,v26,v27,v28,v29,v43,v44,v47,v49,v66)
block b3(v30:readbuf,v31:mutbuf)
  v353:u64 = const() {"value":1}
  ret(v353)
block b4(v69:readbuf,v70:mutbuf,v71:u64,v72:u64,v73:u64,v74:u64,v75:u64,v76:u64,v77:u64,v78:u64)
  v91:u64 = const() {"value":56}
  v92:u64 = int.add.wrap(v72,v91)
  v93:u64 = call(v70,v92,v78) {"function":"qmodulec0_f40"}
  jump b6(v69,v70,v71,v72,v73,v74,v75,v76,v77,v78)
block b5(v80:readbuf,v81:mutbuf,v82:u64,v83:u64,v84:u64,v85:u64,v86:u64,v87:u64,v88:u64,v89:u64,v90:u64)
  v94:u64 = const() {"value":48}
  v95:u64 = int.add.wrap(v90,v94)
  v96:u64 = call(v81,v95,v89) {"function":"qmodulec0_f40"}
  jump b6(v80,v81,v82,v83,v84,v85,v86,v87,v88,v89)
block b6(v97:readbuf,v98:mutbuf,v99:u64,v100:u64,v101:u64,v102:u64,v103:u64,v104:u64,v105:u64,v106:u64)
  v108:u64 = const() {"value":64}
  v109:u64 = int.add.wrap(v100,v108)
  v110:u64 = call(v98,v109,v106) {"function":"qmodulec0_f40"}
  v111:u64 = const() {"value":1}
  v112:bool = compare.eq(v99,v111)
  branch v112 b7(v97,v98,v99,v100,v101,v102,v103,v104,v105,v106) b19(v97,v98,v99,v100,v101,v102)
block b7(v113:readbuf,v114:mutbuf,v115:u64,v116:u64,v117:u64,v118:u64,v119:u64,v120:u64,v121:u64,v122:u64)
  v135:u64 = const() {"value":88}
  v136:u64 = int.add.wrap(v116,v135)
  v137:u64 = call(v114,v136) {"function":"qmodulec0_f41"}
  v138:u64 = const() {"value":1}
  v139:u64 = int.add.wrap(v137,v138)
  v140:u64 = call(v114,v136,v139) {"function":"qmodulec0_f40"}
  v141:u64 = const() {"value":64}
  v142:u64 = int.add.wrap(v122,v141)
  v143:u64 = call(v114,v142,v138) {"function":"qmodulec0_f40"}
  v144:u64 = const() {"value":37848}
  v145:u64 = int.add.wrap(v120,v144)
  v146:u64 = call(v113,v145) {"function":"qmodulec0_f39"}
  v147:u64 = const() {"value":0}
  v148:bool = compare.ne(v146,v147)
  branch v148 b9(v113,v114,v115,v116,v117,v118,v119,v120,v121,v122) b10(v113,v114,v115,v116,v117,v118,v119,v120,v121,v122,v148)
block b9(v149:readbuf,v150:mutbuf,v151:u64,v152:u64,v153:u64,v154:u64,v155:u64,v156:u64,v157:u64,v158:u64)
  v173:u64 = const() {"value":37856}
  v174:u64 = int.add.wrap(v156,v173)
  v175:u64 = call(v149,v174) {"function":"qmodulec0_f39"}
  v176:u64 = const() {"value":0}
  v177:bool = compare.eq(v175,v176)
  jump b10(v149,v150,v151,v152,v153,v154,v155,v156,v157,v158,v177)
block b10(v161:readbuf,v162:mutbuf,v163:u64,v164:u64,v165:u64,v166:u64,v167:u64,v168:u64,v169:u64,v170:u64,v172:bool)
  v178:u64 = const() {"value":1}
  v179:u64 = const() {"value":0}
  v180:u64 = select(v172,v178,v179)
  v181:u64 = const() {"value":32}
  v182:u64 = int.add.wrap(v170,v181)
  v183:u64 = call(v162,v182,v180) {"function":"qmodulec0_f40"}
  v184:u64 = const() {"value":8}
  v185:u64 = int.mul.wrap(v169,v184)
  v186:u64 = call(v162,v185) {"function":"qmodulec0_f42"}
  v187:u64 = const() {"value":16}
  v188:u64 = int.add.wrap(v170,v187)
  v189:u64 = call(v162,v188,v186) {"function":"qmodulec0_f40"}
  jump b11(v161,v162,v163,v164,v165,v166,v167,v168,v169,v170,v186,v179)
block b11(v190:readbuf,v191:mutbuf,v192:u64,v193:u64,v194:u64,v195:u64,v196:u64,v197:u64,v198:u64,v199:u64,v202:u64,v203:u64)
  v204:bool = compare.lt(v203,v198)
  branch v204 b12(v190,v191,v192,v193,v194,v195,v196,v197,v198,v199,v202,v203) b19(v190,v191,v192,v193,v194,v195)
block b12(v205:readbuf,v206:mutbuf,v207:u64,v208:u64,v209:u64,v210:u64,v211:u64,v212:u64,v213:u64,v214:u64,v217:u64,v218:u64)
  v233:u64 = const() {"value":0}
  v234:u64 = const() {"value":16}
  v235:bool = compare.le(v211,v234)
  branch v235 b14(v205,v206,v207,v208,v209,v210,v211,v212,v213,v214,v217,v218) b15(v205,v206,v207,v208,v209,v210,v211,v212,v213,v214,v217,v218)
block b14(v236:readbuf,v237:mutbuf,v238:u64,v239:u64,v240:u64,v241:u64,v242:u64,v243:u64,v244:u64,v245:u64,v248:u64,v249:u64)
  v266:u64 = call(v237,v245) {"function":"qmodulec0_f41"}
  v267:u64 = call(v237,v266) {"function":"qmodulec0_f44"}
  jump b18(v236,v237,v238,v239,v240,v241,v242,v243,v244,v245,v248,v249,v267)
block b15(v251:readbuf,v252:mutbuf,v253:u64,v254:u64,v255:u64,v256:u64,v257:u64,v258:u64,v259:u64,v260:u64,v263:u64,v264:u64)
  v268:u64 = call(v252) {"function":"qmodulea0_f12"}
  v269:u64 = const() {"value":0}
  v270:bool = compare.eq(v268,v269)
  branch v270 b16(v251,v252) b18(v251,v252,v253,v254,v255,v256,v257,v258,v259,v260,v263,v264,v268)
block b16(v271:readbuf,v272:mutbuf)
  v301:u64 = const() {"value":0}
  ret(v301)
block b18(v302:readbuf,v303:mutbuf,v304:u64,v305:u64,v306:u64,v307:u64,v308:u64,v309:u64,v310:u64,v311:u64,v314:u64,v315:u64,v316:u64)
  v317:u64 = const() {"value":8}
  v318:u64 = int.mul.wrap(v315,v317)
  v319:u64 = int.add.wrap(v314,v318)
  v320:u64 = call(v303,v319,v316) {"function":"qmodulec0_f40"}
  v321:u64 = call(v303) {"function":"qmodulea0_f50"}
  v322:u64 = const() {"value":3}
  v323:u64 = call(v303,v322) {"function":"qmodulea0_f36"}
  v324:u64 = call(v303,v321,v323,v316) {"function":"qmodulea0_f53"}
  v325:u64 = const() {"value":16}
  v326:u64 = call(v303,v325) {"function":"qmodulea0_f36"}
  v327:u64 = const() {"value":160}
  v328:u64 = int.add.wrap(v309,v327)
  v329:u64 = int.add.wrap(v328,v318)
  v330:u64 = call(v302,v329) {"function":"qmodulec0_f39"}
  v331:u64 = call(v303,v330) {"function":"qmodulea0_f37"}
  v332:u64 = call(v303,v321,v326,v331) {"function":"qmodulea0_f53"}
  v333:u64 = const() {"value":48}
  v334:u64 = int.add.wrap(v305,v333)
  v335:u64 = call(v303,v334) {"function":"qmodulec0_f41"}
  v336:u64 = call(v303,v335,v321) {"function":"qmodulec0_f50"}
  v337:u64 = const() {"value":1}
  v338:u64 = int.add.wrap(v315,v337)
  jump b11(v302,v303,v304,v305,v306,v307,v308,v309,v310,v311,v314,v338)
block b19(v339:readbuf,v340:mutbuf,v341:u64,v342:u64,v343:u64,v344:u64)
  v350:u64 = call(v340,v343) {"function":"qmodulec0_f22"}
  v351:u64 = const() {"value":1}
  v352:u64 = int.add.wrap(v344,v351)
  jump b1(v339,v340,v341,v342,v350,v352)
end
fn qmodulea0_f12(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":4096}
  v2:u64 = const() {"value":72}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = call(v0,v3) {"function":"qmodulec0_f41"}
  v5:u64 = const() {"value":8192}
  v6:bool = compare.ge(v4,v5)
  branch v6 b1(v0) b2(v0,v4)
block b1(v7:mutbuf)
  v11:u64 = const() {"value":16}
  v12:u64 = call(v7,v11) {"function":"qmodulea0_f7"}
  v13:u64 = const() {"value":0}
  ret(v13)
block b2(v9:mutbuf,v10:u64)
  v14:u64 = const() {"value":4096}
  v15:u64 = const() {"value":72}
  v16:u64 = int.add.wrap(v14,v15)
  v17:u64 = const() {"value":1}
  v18:u64 = int.add.wrap(v10,v17)
  v19:u64 = call(v9,v16,v18) {"function":"qmodulec0_f40"}
  v20:u64 = call(v9,v18) {"function":"qmodulea0_f55"}
  ret(v20)
end
fn qmodulea0_f13(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":4096}
  v2:u64 = const() {"value":168}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = call(v0,v3) {"function":"qmodulec0_f41"}
  v5:u64 = const() {"value":56}
  v6:u64 = int.add.wrap(v4,v5)
  v7:u64 = call(v0,v6) {"function":"qmodulec0_f41"}
  jump b1(v0,v7)
block b1(v8:mutbuf,v9:u64)
  v10:u64 = const() {"value":0}
  v11:bool = compare.ne(v9,v10)
  branch v11 b2(v8,v9) b3(v8)
block b2(v12:mutbuf,v13:u64)
  v16:u64 = call(v12,v13) {"function":"qmodulec0_f41"}
  v17:u64 = const() {"value":4096}
  v18:u64 = const() {"value":240}
  v19:u64 = int.add.wrap(v17,v18)
  v20:u64 = call(v12,v19) {"function":"qmodulec0_f41"}
  v21:u64 = const() {"value":262143}
  v22:u64 = call(v12,v20,v21,v16) {"function":"qmodulec0_f32"}
  v23:u64 = const() {"value":0}
  v24:bool = compare.ne(v22,v23)
  branch v24 b4(v12) b5(v12,v13,v16)
block b3(v14:mutbuf)
  v43:u64 = const() {"value":1}
  ret(v43)
block b4(v25:mutbuf)
  v31:u64 = const() {"value":12}
  v32:u64 = call(v25,v31) {"function":"qmodulea0_f7"}
  v33:u64 = const() {"value":0}
  ret(v33)
block b5(v28:mutbuf,v29:u64,v30:u64)
  v34:u64 = const() {"value":4096}
  v35:u64 = const() {"value":240}
  v36:u64 = int.add.wrap(v34,v35)
  v37:u64 = call(v28,v36) {"function":"qmodulec0_f41"}
  v38:u64 = const() {"value":262143}
  v39:u64 = call(v28,v37,v38,v30,v29) {"function":"qmodulec0_f33"}
  v40:u64 = const() {"value":48}
  v41:u64 = int.add.wrap(v29,v40)
  v42:u64 = call(v28,v41) {"function":"qmodulec0_f41"}
  jump b1(v28,v42)
end
fn qmodulea0_f14(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":2048}
  v3:u64 = const() {"value":4096}
  v4:u64 = bit.or(v2,v3)
  v5:u64 = const() {"value":8192}
  v6:u64 = bit.or(v4,v5)
  v7:u64 = const() {"value":16384}
  v8:u64 = bit.or(v6,v7)
  v9:u64 = call(v0,v1,v8) {"function":"qmodulea0_f24"}
  v10:u64 = const() {"value":0}
  v11:bool = compare.eq(v9,v10)
  branch v11 b1(v0) b2(v0,v1)
block b1(v12:mutbuf)
  v16:u64 = const() {"value":7}
  v17:u64 = call(v12,v16) {"function":"qmodulea0_f7"}
  v18:u64 = const() {"value":0}
  ret(v18)
block b2(v14:mutbuf,v15:u64)
  v19:u64 = const() {"value":2048}
  v20:u64 = call(v14,v15,v19) {"function":"qmodulea0_f23"}
  v21:u64 = call(v14,v20) {"function":"qmodulec0_f19"}
  v22:u64 = const() {"value":4}
  v23:bool = compare.ne(v21,v22)
  branch v23 b4(v14,v15,v20,v23) b3(v14,v15,v20)
block b3(v24:mutbuf,v25:u64,v26:u64)
  v32:u64 = const() {"value":16384}
  v33:u64 = call(v24,v25,v32) {"function":"qmodulea0_f23"}
  v34:u64 = call(v24,v33) {"function":"qmodulec0_f19"}
  v35:u64 = const() {"value":6}
  v36:bool = compare.ne(v34,v35)
  jump b4(v24,v25,v26,v36)
block b4(v28:mutbuf,v29:u64,v30:u64,v31:bool)
  branch v31 b5(v28) b6(v28,v29,v30)
block b5(v37:mutbuf)
  v43:u64 = const() {"value":8}
  v44:u64 = call(v37,v43) {"function":"qmodulea0_f7"}
  v45:u64 = const() {"value":0}
  ret(v45)
block b6(v40:mutbuf,v41:u64,v42:u64)
  v46:u64 = call(v40,v42) {"function":"qmodulea0_f34"}
  v47:u64 = const() {"value":0}
  v48:bool = compare.ne(v46,v47)
  branch v48 b7(v40,v41,v42) b8(v40,v41,v48)
block b7(v49:mutbuf,v50:u64,v51:u64)
  v57:u64 = call(v49,v51) {"function":"qmodulea0_f39"}
  v58:u64 = const() {"value":0}
  v59:bool = compare.eq(v57,v58)
  jump b8(v49,v50,v59)
block b8(v53:mutbuf,v54:u64,v56:bool)
  branch v56 b9(v53) b10(v53,v54)
block b9(v60:mutbuf)
  v66:u64 = const() {"value":9}
  v67:u64 = call(v60,v66) {"function":"qmodulea0_f7"}
  v68:u64 = const() {"value":0}
  ret(v68)
block b10(v63:mutbuf,v64:u64)
  v69:u64 = const() {"value":4096}
  v70:u64 = call(v63,v64,v69) {"function":"qmodulea0_f23"}
  v71:u64 = call(v63,v70) {"function":"qmodulec0_f19"}
  v72:u64 = const() {"value":5}
  v73:bool = compare.ne(v71,v72)
  branch v73 b11(v63) b12(v63,v70)
block b11(v74:mutbuf)
  v82:u64 = const() {"value":10}
  v83:u64 = call(v74,v82) {"function":"qmodulea0_f7"}
  v84:u64 = const() {"value":0}
  ret(v84)
block b12(v78:mutbuf,v81:u64)
  v85:u64 = const() {"value":24}
  v86:u64 = int.add.wrap(v81,v85)
  v87:u64 = const() {"value":0}
  jump b13(v78,v81,v86,v87)
block b13(v88:mutbuf,v91:u64,v92:u64,v93:u64)
  v94:u64 = call(v88,v91) {"function":"qmodulec0_f21"}
  v95:bool = compare.lt(v93,v94)
  branch v95 b14(v88,v91,v92,v93) b15(v88)
block b14(v96:mutbuf,v99:u64,v100:u64,v101:u64)
  v108:u64 = call(v96,v100) {"function":"qmodulec0_f29"}
  v109:u64 = const() {"value":1}
  v110:bool = compare.eq(v108,v109)
  branch v110 b16(v96) b17(v96,v99,v100,v101)
block b15(v102:mutbuf)
  v129:u64 = const() {"value":1}
  ret(v129)
block b16(v111:mutbuf)
  v123:u64 = const() {"value":11}
  v124:u64 = call(v111,v123) {"function":"qmodulea0_f7"}
  v125:u64 = const() {"value":0}
  ret(v125)
block b17(v117:mutbuf,v120:u64,v121:u64,v122:u64)
  v126:u64 = call(v117,v121) {"function":"qmodulec0_f22"}
  v127:u64 = const() {"value":1}
  v128:u64 = int.add.wrap(v122,v127)
  jump b13(v117,v120,v126,v128)
end
fn qmodulea0_f15(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":4096}
  v2:u64 = const() {"value":128}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = call(v0,v3) {"function":"qmodulec0_f41"}
  v5:u64 = const() {"value":64}
  v6:u64 = call(v0,v4,v5) {"function":"qmodulea0_f23"}
  v7:u64 = call(v0,v6) {"function":"qmodulec0_f29"}
  v8:u64 = const() {"value":0}
  v9:bool = compare.ne(v7,v8)
  branch v9 b1(v0,v7) b2(v0,v6)
block b1(v10:mutbuf,v12:u64)
  v16:u64 = const() {"value":2}
  v17:bool = compare.eq(v12,v16)
  v18:u64 = const() {"value":14}
  v19:u64 = const() {"value":13}
  v20:u64 = select(v17,v18,v19)
  v21:u64 = call(v10,v20) {"function":"qmodulea0_f7"}
  v22:u64 = const() {"value":0}
  ret(v22)
block b2(v13:mutbuf,v14:u64)
  v23:u64 = const() {"value":4096}
  v24:u64 = const() {"value":232}
  v25:u64 = int.add.wrap(v23,v24)
  v26:u64 = call(v13,v25) {"function":"qmodulec0_f41"}
  v27:u64 = const() {"value":8191}
  v28:u64 = call(v13,v26,v27,v14) {"function":"qmodulec0_f32"}
  v29:u64 = const() {"value":136}
  v30:u64 = int.add.wrap(v23,v29)
  v31:u64 = call(v13,v30) {"function":"qmodulec0_f41"}
  v32:u64 = const() {"value":1}
  v33:u64 = call(v13,v31,v32) {"function":"qmodulec0_f23"}
  v34:u64 = const() {"value":0}
  v35:bool = compare.eq(v28,v34)
  branch v35 b4(v13,v28,v33,v35) b3(v13,v28,v33)
block b3(v36:mutbuf,v39:u64,v40:u64)
  v48:u64 = call(v36,v40) {"function":"qmodulec0_f21"}
  v49:u64 = const() {"value":88}
  v50:u64 = int.add.wrap(v39,v49)
  v51:u64 = call(v36,v50) {"function":"qmodulec0_f41"}
  v52:bool = compare.ne(v48,v51)
  jump b4(v36,v39,v40,v52)
block b4(v42:mutbuf,v45:u64,v46:u64,v47:bool)
  branch v47 b5(v42) b6(v42,v45,v46)
block b5(v53:mutbuf)
  v63:u64 = const() {"value":15}
  v64:u64 = call(v53,v63) {"function":"qmodulea0_f7"}
  v65:u64 = const() {"value":0}
  ret(v65)
block b6(v58:mutbuf,v61:u64,v62:u64)
  v66:u64 = const() {"value":24}
  v67:u64 = int.add.wrap(v62,v66)
  v68:u64 = const() {"value":56}
  v69:u64 = int.add.wrap(v61,v68)
  v70:u64 = call(v58,v69) {"function":"qmodulec0_f41"}
  v71:u64 = const() {"value":0}
  jump b7(v58,v62,v67,v70,v71)
block b7(v72:mutbuf,v76:u64,v77:u64,v78:u64,v79:u64)
  v80:u64 = call(v72,v76) {"function":"qmodulec0_f21"}
  v81:bool = compare.lt(v79,v80)
  branch v81 b8(v72,v76,v77,v78,v79) b9(v72)
block b8(v82:mutbuf,v86:u64,v87:u64,v88:u64,v89:u64)
  v98:u64 = call(v82,v88) {"function":"qmodulec0_f41"}
  v99:u64 = const() {"value":0}
  v100:u64 = call(v82,v87,v99) {"function":"qmodulec0_f23"}
  v101:u64 = call(v82,v98,v100) {"function":"qmodulec0_f28"}
  v102:bool = compare.eq(v101,v99)
  branch v102 b11(v82,v86,v87,v88,v89,v102) b10(v82,v86,v87,v88,v89)
block b9(v90:mutbuf)
  v153:u64 = const() {"value":1}
  ret(v153)
block b10(v103:mutbuf,v107:u64,v108:u64,v109:u64,v110:u64)
  v121:u64 = const() {"value":8}
  v122:u64 = int.add.wrap(v109,v121)
  v123:u64 = call(v103,v122) {"function":"qmodulec0_f41"}
  v124:u64 = const() {"value":1}
  v125:u64 = call(v103,v108,v124) {"function":"qmodulec0_f23"}
  v126:u64 = call(v103,v125) {"function":"qmodulea0_f25"}
  v127:bool = compare.ne(v123,v126)
  jump b11(v103,v107,v108,v109,v110,v127)
block b11(v112:mutbuf,v116:u64,v117:u64,v118:u64,v119:u64,v120:bool)
  branch v120 b12(v112) b13(v112,v116,v117,v118,v119)
block b12(v128:mutbuf)
  v144:u64 = const() {"value":15}
  v145:u64 = call(v128,v144) {"function":"qmodulea0_f7"}
  v146:u64 = const() {"value":0}
  ret(v146)
block b13(v136:mutbuf,v140:u64,v141:u64,v142:u64,v143:u64)
  v147:u64 = call(v136,v141) {"function":"qmodulec0_f22"}
  v148:u64 = const() {"value":48}
  v149:u64 = int.add.wrap(v142,v148)
  v150:u64 = call(v136,v149) {"function":"qmodulec0_f41"}
  v151:u64 = const() {"value":1}
  v152:u64 = int.add.wrap(v143,v151)
  jump b7(v136,v140,v147,v150,v152)
end
fn qmodulea0_f23(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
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
  v34:u64 = call(v23,v26) {"function":"qmodulea0_f35"}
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
fn qmodulea0_f24(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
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
  v36:u64 = call(v24,v27) {"function":"qmodulea0_f35"}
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
fn qmodulea0_f25(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"qmodulec0_f19"}
  v3:u64 = const() {"value":2}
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
  v21:u64 = const() {"value":20}
  v22:bool = compare.gt(v20,v21)
  jump b4(v14,v15,v22)
block b4(v17:mutbuf,v18:u64,v19:bool)
  branch v19 b5(v17) b6(v17,v18)
block b5(v23:mutbuf)
  v27:u64 = const() {"value":18446744073709551615}
  ret(v27)
block b6(v25:mutbuf,v26:u64)
  v28:u64 = const() {"value":0}
  jump b7(v25,v26,v28,v28)
block b7(v29:mutbuf,v30:u64,v31:u64,v32:u64)
  v33:u64 = call(v29,v30) {"function":"qmodulec0_f20"}
  v34:bool = compare.lt(v31,v33)
  branch v34 b8(v29,v30,v31,v32) b9(v29,v32)
block b8(v35:mutbuf,v36:u64,v37:u64,v38:u64)
  v43:u64 = const() {"value":16}
  v44:u64 = int.add.wrap(v36,v43)
  v45:u64 = int.add.wrap(v44,v37)
  v46:usize = int.cast(v45) {"mode":"wrap"}
  v47:u8 = buffer.load(v35,v46)
  v48:u64 = int.cast(v47) {"mode":"wrap"}
  v49:u64 = const() {"value":48}
  v50:bool = compare.lt(v48,v49)
  v51:u64 = const() {"value":57}
  v52:bool = compare.gt(v48,v51)
  v53:bool = bool.or(v50,v52)
  v54:u64 = const() {"value":1844674407370955161}
  v55:bool = compare.gt(v38,v54)
  v56:bool = bool.or(v53,v55)
  branch v56 b10(v35) b11(v35,v36,v37,v38,v48)
block b9(v39:mutbuf,v42:u64)
  ret(v42)
block b10(v57:mutbuf)
  v67:u64 = const() {"value":18446744073709551615}
  ret(v67)
block b11(v62:mutbuf,v63:u64,v64:u64,v65:u64,v66:u64)
  v68:u64 = const() {"value":1844674407370955161}
  v69:bool = compare.eq(v65,v68)
  v70:u64 = const() {"value":53}
  v71:bool = compare.gt(v66,v70)
  v72:bool = bool.and(v69,v71)
  branch v72 b12(v62) b13(v62,v63,v64,v65,v66)
block b12(v73:mutbuf)
  v83:u64 = const() {"value":18446744073709551615}
  ret(v83)
block b13(v78:mutbuf,v79:u64,v80:u64,v81:u64,v82:u64)
  v84:u64 = const() {"value":10}
  v85:u64 = int.mul.wrap(v81,v84)
  v86:u64 = int.add.wrap(v85,v82)
  v87:u64 = const() {"value":48}
  v88:u64 = int.sub.wrap(v86,v87)
  v89:u64 = const() {"value":1}
  v90:u64 = int.add.wrap(v80,v89)
  jump b7(v78,v79,v90,v88)
end
fn qmodulea0_f34(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":7}
  v3:u64 = const() {"value":13058291586524530}
  v4:u64 = const() {"value":0}
  v5:u64 = call(v0,v1,v2,v3,v4,v4) {"function":"qmodulec0_f27"}
  v6:bool = compare.ne(v5,v4)
  branch v6 b2(v0,v1,v6) b1(v0,v1)
block b1(v7:mutbuf,v8:u64)
  v13:u64 = const() {"value":5}
  v14:u64 = const() {"value":199404908133}
  v15:u64 = const() {"value":0}
  v16:u64 = call(v7,v8,v13,v14,v15,v15) {"function":"qmodulec0_f27"}
  v17:bool = compare.ne(v16,v15)
  jump b2(v7,v8,v17)
block b2(v10:mutbuf,v11:u64,v12:bool)
  branch v12 b4(v10,v12) b3(v10,v11)
block b3(v18:mutbuf,v19:u64)
  v24:u64 = const() {"value":5}
  v25:u64 = const() {"value":199371219316}
  v26:u64 = const() {"value":0}
  v27:u64 = call(v18,v19,v24,v25,v26,v26) {"function":"qmodulec0_f27"}
  v28:bool = compare.ne(v27,v26)
  jump b4(v18,v28)
block b4(v21:mutbuf,v23:bool)
  v29:u64 = const() {"value":1}
  v30:u64 = const() {"value":0}
  v31:u64 = select(v23,v29,v30)
  ret(v31)
end
fn qmodulea0_f35(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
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
  v12:u64 = const() {"value":9}
  v13:u64 = const() {"value":7957695015192261990}
  v14:u64 = const() {"value":115}
  v15:u64 = const() {"value":0}
  v16:u64 = call(v9,v10,v12,v13,v14,v15) {"function":"qmodulec0_f26"}
  v17:bool = compare.ne(v16,v15)
  branch v17 b3(v9) b4(v9,v10)
block b3(v18:mutbuf)
  v22:u64 = const() {"value":2}
  ret(v22)
block b4(v20:mutbuf,v21:u64)
  v23:u64 = const() {"value":4}
  v24:u64 = const() {"value":1701667182}
  v25:u64 = const() {"value":0}
  v26:u64 = call(v20,v21,v23,v24,v25,v25) {"function":"qmodulec0_f26"}
  v27:bool = compare.ne(v26,v25)
  branch v27 b5(v20) b6(v20,v21)
block b5(v28:mutbuf)
  v32:u64 = const() {"value":4}
  ret(v32)
block b6(v30:mutbuf,v31:u64)
  v33:u64 = const() {"value":6}
  v34:u64 = const() {"value":126913623515504}
  v35:u64 = const() {"value":0}
  v36:u64 = call(v30,v31,v33,v34,v35,v35) {"function":"qmodulec0_f26"}
  v37:bool = compare.ne(v36,v35)
  branch v37 b7(v30) b8(v30,v31)
block b7(v38:mutbuf)
  v42:u64 = const() {"value":8}
  ret(v42)
block b8(v40:mutbuf,v41:u64)
  v43:u64 = const() {"value":7}
  v44:u64 = const() {"value":32491060197614962}
  v45:u64 = const() {"value":0}
  v46:u64 = call(v40,v41,v43,v44,v45,v45) {"function":"qmodulec0_f26"}
  v47:bool = compare.ne(v46,v45)
  branch v47 b9(v40) b10(v40,v41)
block b9(v48:mutbuf)
  v52:u64 = const() {"value":16}
  ret(v52)
block b10(v50:mutbuf,v51:u64)
  v53:u64 = const() {"value":7}
  v54:u64 = const() {"value":32497592573519461}
  v55:u64 = const() {"value":0}
  v56:u64 = call(v50,v51,v53,v54,v55,v55) {"function":"qmodulec0_f26"}
  v57:bool = compare.ne(v56,v55)
  branch v57 b11(v50) b12(v50,v51)
block b11(v58:mutbuf)
  v62:u64 = const() {"value":32}
  ret(v62)
block b12(v60:mutbuf,v61:u64)
  v63:u64 = const() {"value":5}
  v64:u64 = const() {"value":521611275877}
  v65:u64 = const() {"value":0}
  v66:u64 = call(v60,v61,v63,v64,v65,v65) {"function":"qmodulec0_f26"}
  v67:bool = compare.ne(v66,v65)
  branch v67 b13(v60) b14(v60,v61)
block b13(v68:mutbuf)
  v72:u64 = const() {"value":64}
  ret(v72)
block b14(v70:mutbuf,v71:u64)
  v73:u64 = const() {"value":6}
  v74:u64 = const() {"value":126905066941538}
  v75:u64 = const() {"value":0}
  v76:u64 = call(v70,v71,v73,v74,v75,v75) {"function":"qmodulec0_f26"}
  v77:bool = compare.ne(v76,v75)
  branch v77 b15(v70) b16(v70,v71)
block b15(v78:mutbuf)
  v82:u64 = const() {"value":128}
  ret(v82)
block b16(v80:mutbuf,v81:u64)
  v83:u64 = const() {"value":2}
  v84:u64 = const() {"value":25705}
  v85:u64 = const() {"value":0}
  v86:u64 = call(v80,v81,v83,v84,v85,v85) {"function":"qmodulec0_f26"}
  v87:bool = compare.ne(v86,v85)
  branch v87 b17(v80) b18(v80,v81)
block b17(v88:mutbuf)
  v92:u64 = const() {"value":256}
  ret(v92)
block b18(v90:mutbuf,v91:u64)
  v93:u64 = const() {"value":3}
  v94:u64 = const() {"value":7565423}
  v95:u64 = const() {"value":0}
  v96:u64 = call(v90,v91,v93,v94,v95,v95) {"function":"qmodulec0_f26"}
  v97:bool = compare.ne(v96,v95)
  branch v97 b19(v90) b20(v90,v91)
block b19(v98:mutbuf)
  v102:u64 = const() {"value":512}
  ret(v102)
block b20(v100:mutbuf,v101:u64)
  v103:u64 = const() {"value":4}
  v104:u64 = const() {"value":1836213620}
  v105:u64 = const() {"value":0}
  v106:u64 = call(v100,v101,v103,v104,v105,v105) {"function":"qmodulec0_f26"}
  v107:bool = compare.ne(v106,v105)
  branch v107 b21(v100) b22(v100,v101)
block b21(v108:mutbuf)
  v112:u64 = const() {"value":1024}
  ret(v112)
block b22(v110:mutbuf,v111:u64)
  v113:u64 = const() {"value":2}
  v114:u64 = const() {"value":28783}
  v115:u64 = const() {"value":0}
  v116:u64 = call(v110,v111,v113,v114,v115,v115) {"function":"qmodulec0_f26"}
  v117:bool = compare.ne(v116,v115)
  branch v117 b23(v110) b24(v110,v111)
block b23(v118:mutbuf)
  v122:u64 = const() {"value":2048}
  ret(v122)
block b24(v120:mutbuf,v121:u64)
  v123:u64 = const() {"value":4}
  v124:u64 = const() {"value":1936159329}
  v125:u64 = const() {"value":0}
  v126:u64 = call(v120,v121,v123,v124,v125,v125) {"function":"qmodulec0_f26"}
  v127:bool = compare.ne(v126,v125)
  branch v127 b25(v120) b26(v120,v121)
block b25(v128:mutbuf)
  v132:u64 = const() {"value":4096}
  ret(v132)
block b26(v130:mutbuf,v131:u64)
  v133:u64 = const() {"value":3}
  v134:u64 = const() {"value":7632239}
  v135:u64 = const() {"value":0}
  v136:u64 = call(v130,v131,v133,v134,v135,v135) {"function":"qmodulec0_f26"}
  v137:bool = compare.ne(v136,v135)
  branch v137 b27(v130) b28(v130,v131)
block b27(v138:mutbuf)
  v142:u64 = const() {"value":8192}
  ret(v142)
block b28(v140:mutbuf,v141:u64)
  v143:u64 = const() {"value":5}
  v144:u64 = const() {"value":495841473633}
  v145:u64 = const() {"value":0}
  v146:u64 = call(v140,v141,v143,v144,v145,v145) {"function":"qmodulec0_f26"}
  v147:bool = compare.ne(v146,v145)
  branch v147 b29(v140) b30(v140,v141)
block b29(v148:mutbuf)
  v152:u64 = const() {"value":16384}
  ret(v152)
block b30(v150:mutbuf,v151:u64)
  v153:u64 = const() {"value":4}
  v154:u64 = const() {"value":1701869940}
  v155:u64 = const() {"value":0}
  v156:u64 = call(v150,v151,v153,v154,v155,v155) {"function":"qmodulec0_f26"}
  v157:bool = compare.ne(v156,v155)
  branch v157 b31(v150) b32(v150,v151)
block b31(v158:mutbuf)
  v162:u64 = const() {"value":32768}
  ret(v162)
block b32(v160:mutbuf,v161:u64)
  v163:u64 = const() {"value":6}
  v164:u64 = const() {"value":127978876068212}
  v165:u64 = const() {"value":0}
  v166:u64 = call(v160,v161,v163,v164,v165,v165) {"function":"qmodulec0_f26"}
  v167:bool = compare.ne(v166,v165)
  branch v167 b33(v160) b34(v160,v161)
block b33(v168:mutbuf)
  v172:u64 = const() {"value":65536}
  ret(v172)
block b34(v170:mutbuf,v171:u64)
  v173:u64 = const() {"value":4}
  v174:u64 = const() {"value":1684959075}
  v175:u64 = const() {"value":0}
  v176:u64 = call(v170,v171,v173,v174,v175,v175) {"function":"qmodulec0_f26"}
  v177:bool = compare.ne(v176,v175)
  branch v177 b35(v170) b36(v170,v171)
block b35(v178:mutbuf)
  v182:u64 = const() {"value":131072}
  ret(v182)
block b36(v180:mutbuf,v181:u64)
  v183:u64 = const() {"value":4}
  v184:u64 = const() {"value":1852139636}
  v185:u64 = const() {"value":0}
  v186:u64 = call(v180,v181,v183,v184,v185,v185) {"function":"qmodulec0_f26"}
  v187:bool = compare.ne(v186,v185)
  branch v187 b37(v180) b38(v180,v181)
block b37(v188:mutbuf)
  v192:u64 = const() {"value":262144}
  ret(v192)
block b38(v190:mutbuf,v191:u64)
  v193:u64 = const() {"value":4}
  v194:u64 = const() {"value":1702063205}
  v195:u64 = const() {"value":0}
  v196:u64 = call(v190,v191,v193,v194,v195,v195) {"function":"qmodulec0_f26"}
  v197:bool = compare.ne(v196,v195)
  branch v197 b39(v190) b40(v190,v191)
block b39(v198:mutbuf)
  v202:u64 = const() {"value":524288}
  ret(v202)
block b40(v200:mutbuf,v201:u64)
  v203:u64 = const() {"value":6}
  v204:u64 = const() {"value":126879598928246}
  v205:u64 = const() {"value":0}
  v206:u64 = call(v200,v201,v203,v204,v205,v205) {"function":"qmodulec0_f26"}
  v207:bool = compare.ne(v206,v205)
  branch v207 b41(v200) b42(v200,v201)
block b41(v208:mutbuf)
  v212:u64 = const() {"value":1048576}
  ret(v212)
block b42(v210:mutbuf,v211:u64)
  v213:u64 = const() {"value":4}
  v214:u64 = const() {"value":1701080931}
  v215:u64 = const() {"value":0}
  v216:u64 = call(v210,v211,v213,v214,v215,v215) {"function":"qmodulec0_f26"}
  v217:bool = compare.ne(v216,v215)
  branch v217 b43(v210) b44(v210,v211)
block b43(v218:mutbuf)
  v222:u64 = const() {"value":2097152}
  ret(v222)
block b44(v220:mutbuf,v221:u64)
  v223:u64 = const() {"value":5}
  v224:u64 = const() {"value":435761734006}
  v225:u64 = const() {"value":0}
  v226:u64 = call(v220,v221,v223,v224,v225,v225) {"function":"qmodulec0_f26"}
  v227:bool = compare.ne(v226,v225)
  branch v227 b45(v220) b46(v220,v221)
block b45(v228:mutbuf)
  v232:u64 = const() {"value":4194304}
  ret(v232)
block b46(v230:mutbuf,v231:u64)
  v233:u64 = const() {"value":5}
  v234:u64 = const() {"value":495623299427}
  v235:u64 = const() {"value":0}
  v236:u64 = call(v230,v231,v233,v234,v235,v235) {"function":"qmodulec0_f26"}
  v237:bool = compare.ne(v236,v235)
  branch v237 b47(v230) b48(v230,v231)
block b47(v238:mutbuf)
  v242:u64 = const() {"value":8388608}
  ret(v242)
block b48(v240:mutbuf,v241:u64)
  v243:u64 = const() {"value":7}
  v244:u64 = const() {"value":32772461958422902}
  v245:u64 = const() {"value":0}
  v246:u64 = call(v240,v241,v243,v244,v245,v245) {"function":"qmodulec0_f26"}
  v247:bool = compare.ne(v246,v245)
  branch v247 b49(v240) b50(v240,v241)
block b49(v248:mutbuf)
  v252:u64 = const() {"value":16777216}
  ret(v252)
block b50(v250:mutbuf,v251:u64)
  v253:u64 = const() {"value":5}
  v254:u64 = const() {"value":431315315046}
  v255:u64 = const() {"value":0}
  v256:u64 = call(v250,v251,v253,v254,v255,v255) {"function":"qmodulec0_f26"}
  v257:bool = compare.ne(v256,v255)
  branch v257 b51(v250) b52(v250,v251)
block b51(v258:mutbuf)
  v262:u64 = const() {"value":33554432}
  ret(v262)
block b52(v260:mutbuf,v261:u64)
  v263:u64 = const() {"value":4}
  v264:u64 = const() {"value":1701080941}
  v265:u64 = const() {"value":0}
  v266:u64 = call(v260,v261,v263,v264,v265,v265) {"function":"qmodulec0_f26"}
  v267:bool = compare.ne(v266,v265)
  branch v267 b53(v260) b54(v260,v261)
block b53(v268:mutbuf)
  v272:u64 = const() {"value":67108864}
  ret(v272)
block b54(v270:mutbuf,v271:u64)
  v273:u64 = const() {"value":8}
  v274:u64 = const() {"value":7957695015192261990}
  v275:u64 = const() {"value":0}
  v276:u64 = call(v270,v271,v273,v274,v275,v275) {"function":"qmodulec0_f26"}
  v277:bool = compare.ne(v276,v275)
  branch v277 b55(v270) b56(v270,v271)
block b55(v278:mutbuf)
  v282:u64 = const() {"value":134217728}
  ret(v282)
block b56(v280:mutbuf,v281:u64)
  v283:u64 = const() {"value":12}
  v284:u64 = const() {"value":7809081716759618930}
  v285:u64 = const() {"value":1936613743}
  v286:u64 = const() {"value":0}
  v287:u64 = call(v280,v281,v283,v284,v285,v286) {"function":"qmodulec0_f26"}
  v288:bool = compare.ne(v287,v286)
  v289:u64 = const() {"value":268435456}
  v290:u64 = select(v288,v289,v286)
  ret(v290)
end
fn qmodulea0_f36(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":32768}
  v3:u64 = const() {"value":8}
  v4:u64 = int.mul.wrap(v1,v3)
  v5:u64 = int.add.wrap(v2,v4)
  v6:u64 = call(v0,v5) {"function":"qmodulec0_f41"}
  v7:u64 = const() {"value":0}
  v8:bool = compare.ne(v6,v7)
  branch v8 b1(v0,v6) b2(v0,v1,v6)
block b1(v9:mutbuf,v11:u64)
  ret(v11)
block b2(v12:mutbuf,v13:u64,v14:u64)
  v15:u64 = const() {"value":1}
  v16:bool = compare.eq(v13,v15)
  branch v16 b3(v12,v13) b5(v12,v13,v14)
block b3(v17:mutbuf,v18:u64)
  v23:u64 = const() {"value":6}
  v24:u64 = const() {"value":107122480669555}
  v25:u64 = const() {"value":0}
  v26:u64 = call(v17,v23,v24,v25,v25) {"function":"qmodulea0_f54"}
  jump b5(v17,v18,v26)
block b5(v27:mutbuf,v28:u64,v29:u64)
  v30:u64 = const() {"value":2}
  v31:bool = compare.eq(v28,v30)
  branch v31 b6(v27,v28) b8(v27,v28,v29)
block b6(v32:mutbuf,v33:u64)
  v38:u64 = const() {"value":9}
  v39:u64 = const() {"value":7957695015192261990}
  v40:u64 = const() {"value":115}
  v41:u64 = const() {"value":0}
  v42:u64 = call(v32,v38,v39,v40,v41) {"function":"qmodulea0_f54"}
  jump b8(v32,v33,v42)
block b8(v43:mutbuf,v44:u64,v45:u64)
  v46:u64 = const() {"value":3}
  v47:bool = compare.eq(v44,v46)
  branch v47 b9(v43,v44) b11(v43,v44,v45)
block b9(v48:mutbuf,v49:u64)
  v54:u64 = const() {"value":4}
  v55:u64 = const() {"value":1701667182}
  v56:u64 = const() {"value":0}
  v57:u64 = call(v48,v54,v55,v56,v56) {"function":"qmodulea0_f54"}
  jump b11(v48,v49,v57)
block b11(v58:mutbuf,v59:u64,v60:u64)
  v61:u64 = const() {"value":4}
  v62:bool = compare.eq(v59,v61)
  branch v62 b12(v58,v59) b14(v58,v59,v60)
block b12(v63:mutbuf,v64:u64)
  v69:u64 = const() {"value":6}
  v70:u64 = const() {"value":126913623515504}
  v71:u64 = const() {"value":0}
  v72:u64 = call(v63,v69,v70,v71,v71) {"function":"qmodulea0_f54"}
  jump b14(v63,v64,v72)
block b14(v73:mutbuf,v74:u64,v75:u64)
  v76:u64 = const() {"value":5}
  v77:bool = compare.eq(v74,v76)
  branch v77 b15(v73,v74) b17(v73,v74,v75)
block b15(v78:mutbuf,v79:u64)
  v84:u64 = const() {"value":7}
  v85:u64 = const() {"value":32491060197614962}
  v86:u64 = const() {"value":0}
  v87:u64 = call(v78,v84,v85,v86,v86) {"function":"qmodulea0_f54"}
  jump b17(v78,v79,v87)
block b17(v88:mutbuf,v89:u64,v90:u64)
  v91:u64 = const() {"value":6}
  v92:bool = compare.eq(v89,v91)
  branch v92 b18(v88,v89) b20(v88,v89,v90)
block b18(v93:mutbuf,v94:u64)
  v99:u64 = const() {"value":7}
  v100:u64 = const() {"value":32497592573519461}
  v101:u64 = const() {"value":0}
  v102:u64 = call(v93,v99,v100,v101,v101) {"function":"qmodulea0_f54"}
  jump b20(v93,v94,v102)
block b20(v103:mutbuf,v104:u64,v105:u64)
  v106:u64 = const() {"value":7}
  v107:bool = compare.eq(v104,v106)
  branch v107 b21(v103,v104) b23(v103,v104,v105)
block b21(v108:mutbuf,v109:u64)
  v114:u64 = const() {"value":5}
  v115:u64 = const() {"value":521611275877}
  v116:u64 = const() {"value":0}
  v117:u64 = call(v108,v114,v115,v116,v116) {"function":"qmodulea0_f54"}
  jump b23(v108,v109,v117)
block b23(v118:mutbuf,v119:u64,v120:u64)
  v121:u64 = const() {"value":8}
  v122:bool = compare.eq(v119,v121)
  branch v122 b24(v118,v119) b26(v118,v119,v120)
block b24(v123:mutbuf,v124:u64)
  v129:u64 = const() {"value":6}
  v130:u64 = const() {"value":126905066941538}
  v131:u64 = const() {"value":0}
  v132:u64 = call(v123,v129,v130,v131,v131) {"function":"qmodulea0_f54"}
  jump b26(v123,v124,v132)
block b26(v133:mutbuf,v134:u64,v135:u64)
  v136:u64 = const() {"value":9}
  v137:bool = compare.eq(v134,v136)
  branch v137 b27(v133,v134) b29(v133,v134,v135)
block b27(v138:mutbuf,v139:u64)
  v144:u64 = const() {"value":2}
  v145:u64 = const() {"value":25705}
  v146:u64 = const() {"value":0}
  v147:u64 = call(v138,v144,v145,v146,v146) {"function":"qmodulea0_f54"}
  jump b29(v138,v139,v147)
block b29(v148:mutbuf,v149:u64,v150:u64)
  v151:u64 = const() {"value":10}
  v152:bool = compare.eq(v149,v151)
  branch v152 b30(v148,v149) b32(v148,v149,v150)
block b30(v153:mutbuf,v154:u64)
  v159:u64 = const() {"value":3}
  v160:u64 = const() {"value":7565423}
  v161:u64 = const() {"value":0}
  v162:u64 = call(v153,v159,v160,v161,v161) {"function":"qmodulea0_f54"}
  jump b32(v153,v154,v162)
block b32(v163:mutbuf,v164:u64,v165:u64)
  v166:u64 = const() {"value":11}
  v167:bool = compare.eq(v164,v166)
  branch v167 b33(v163,v164) b35(v163,v164,v165)
block b33(v168:mutbuf,v169:u64)
  v174:u64 = const() {"value":4}
  v175:u64 = const() {"value":1836213620}
  v176:u64 = const() {"value":0}
  v177:u64 = call(v168,v174,v175,v176,v176) {"function":"qmodulea0_f54"}
  jump b35(v168,v169,v177)
block b35(v178:mutbuf,v179:u64,v180:u64)
  v181:u64 = const() {"value":12}
  v182:bool = compare.eq(v179,v181)
  branch v182 b36(v178,v179) b38(v178,v179,v180)
block b36(v183:mutbuf,v184:u64)
  v189:u64 = const() {"value":2}
  v190:u64 = const() {"value":28783}
  v191:u64 = const() {"value":0}
  v192:u64 = call(v183,v189,v190,v191,v191) {"function":"qmodulea0_f54"}
  jump b38(v183,v184,v192)
block b38(v193:mutbuf,v194:u64,v195:u64)
  v196:u64 = const() {"value":13}
  v197:bool = compare.eq(v194,v196)
  branch v197 b39(v193,v194) b41(v193,v194,v195)
block b39(v198:mutbuf,v199:u64)
  v204:u64 = const() {"value":4}
  v205:u64 = const() {"value":1936159329}
  v206:u64 = const() {"value":0}
  v207:u64 = call(v198,v204,v205,v206,v206) {"function":"qmodulea0_f54"}
  jump b41(v198,v199,v207)
block b41(v208:mutbuf,v209:u64,v210:u64)
  v211:u64 = const() {"value":14}
  v212:bool = compare.eq(v209,v211)
  branch v212 b42(v208,v209) b44(v208,v209,v210)
block b42(v213:mutbuf,v214:u64)
  v219:u64 = const() {"value":3}
  v220:u64 = const() {"value":7632239}
  v221:u64 = const() {"value":0}
  v222:u64 = call(v213,v219,v220,v221,v221) {"function":"qmodulea0_f54"}
  jump b44(v213,v214,v222)
block b44(v223:mutbuf,v224:u64,v225:u64)
  v226:u64 = const() {"value":15}
  v227:bool = compare.eq(v224,v226)
  branch v227 b45(v223,v224) b47(v223,v224,v225)
block b45(v228:mutbuf,v229:u64)
  v234:u64 = const() {"value":5}
  v235:u64 = const() {"value":495841473633}
  v236:u64 = const() {"value":0}
  v237:u64 = call(v228,v234,v235,v236,v236) {"function":"qmodulea0_f54"}
  jump b47(v228,v229,v237)
block b47(v238:mutbuf,v239:u64,v240:u64)
  v241:u64 = const() {"value":16}
  v242:bool = compare.eq(v239,v241)
  branch v242 b48(v238,v239) b50(v238,v239,v240)
block b48(v243:mutbuf,v244:u64)
  v249:u64 = const() {"value":4}
  v250:u64 = const() {"value":1701869940}
  v251:u64 = const() {"value":0}
  v252:u64 = call(v243,v249,v250,v251,v251) {"function":"qmodulea0_f54"}
  jump b50(v243,v244,v252)
block b50(v253:mutbuf,v254:u64,v255:u64)
  v256:u64 = const() {"value":17}
  v257:bool = compare.eq(v254,v256)
  branch v257 b51(v253,v254) b53(v253,v254,v255)
block b51(v258:mutbuf,v259:u64)
  v264:u64 = const() {"value":6}
  v265:u64 = const() {"value":127978876068212}
  v266:u64 = const() {"value":0}
  v267:u64 = call(v258,v264,v265,v266,v266) {"function":"qmodulea0_f54"}
  jump b53(v258,v259,v267)
block b53(v268:mutbuf,v269:u64,v270:u64)
  v271:u64 = const() {"value":18}
  v272:bool = compare.eq(v269,v271)
  branch v272 b54(v268,v269) b56(v268,v269,v270)
block b54(v273:mutbuf,v274:u64)
  v279:u64 = const() {"value":4}
  v280:u64 = const() {"value":1684959075}
  v281:u64 = const() {"value":0}
  v282:u64 = call(v273,v279,v280,v281,v281) {"function":"qmodulea0_f54"}
  jump b56(v273,v274,v282)
block b56(v283:mutbuf,v284:u64,v285:u64)
  v286:u64 = const() {"value":19}
  v287:bool = compare.eq(v284,v286)
  branch v287 b57(v283,v284) b59(v283,v284,v285)
block b57(v288:mutbuf,v289:u64)
  v294:u64 = const() {"value":4}
  v295:u64 = const() {"value":1852139636}
  v296:u64 = const() {"value":0}
  v297:u64 = call(v288,v294,v295,v296,v296) {"function":"qmodulea0_f54"}
  jump b59(v288,v289,v297)
block b59(v298:mutbuf,v299:u64,v300:u64)
  v301:u64 = const() {"value":20}
  v302:bool = compare.eq(v299,v301)
  branch v302 b60(v298,v299) b62(v298,v299,v300)
block b60(v303:mutbuf,v304:u64)
  v309:u64 = const() {"value":4}
  v310:u64 = const() {"value":1702063205}
  v311:u64 = const() {"value":0}
  v312:u64 = call(v303,v309,v310,v311,v311) {"function":"qmodulea0_f54"}
  jump b62(v303,v304,v312)
block b62(v313:mutbuf,v314:u64,v315:u64)
  v316:u64 = const() {"value":21}
  v317:bool = compare.eq(v314,v316)
  branch v317 b63(v313,v314) b65(v313,v314,v315)
block b63(v318:mutbuf,v319:u64)
  v324:u64 = const() {"value":6}
  v325:u64 = const() {"value":126879598928246}
  v326:u64 = const() {"value":0}
  v327:u64 = call(v318,v324,v325,v326,v326) {"function":"qmodulea0_f54"}
  jump b65(v318,v319,v327)
block b65(v328:mutbuf,v329:u64,v330:u64)
  v331:u64 = const() {"value":22}
  v332:bool = compare.eq(v329,v331)
  branch v332 b66(v328,v329) b68(v328,v329,v330)
block b66(v333:mutbuf,v334:u64)
  v339:u64 = const() {"value":4}
  v340:u64 = const() {"value":1701080931}
  v341:u64 = const() {"value":0}
  v342:u64 = call(v333,v339,v340,v341,v341) {"function":"qmodulea0_f54"}
  jump b68(v333,v334,v342)
block b68(v343:mutbuf,v344:u64,v345:u64)
  v346:u64 = const() {"value":23}
  v347:bool = compare.eq(v344,v346)
  branch v347 b69(v343,v344) b71(v343,v344,v345)
block b69(v348:mutbuf,v349:u64)
  v354:u64 = const() {"value":5}
  v355:u64 = const() {"value":435761734006}
  v356:u64 = const() {"value":0}
  v357:u64 = call(v348,v354,v355,v356,v356) {"function":"qmodulea0_f54"}
  jump b71(v348,v349,v357)
block b71(v358:mutbuf,v359:u64,v360:u64)
  v361:u64 = const() {"value":24}
  v362:bool = compare.eq(v359,v361)
  branch v362 b72(v358,v359) b74(v358,v359,v360)
block b72(v363:mutbuf,v364:u64)
  v369:u64 = const() {"value":5}
  v370:u64 = const() {"value":495623299427}
  v371:u64 = const() {"value":0}
  v372:u64 = call(v363,v369,v370,v371,v371) {"function":"qmodulea0_f54"}
  jump b74(v363,v364,v372)
block b74(v373:mutbuf,v374:u64,v375:u64)
  v376:u64 = const() {"value":25}
  v377:bool = compare.eq(v374,v376)
  branch v377 b75(v373,v374) b77(v373,v374,v375)
block b75(v378:mutbuf,v379:u64)
  v384:u64 = const() {"value":7}
  v385:u64 = const() {"value":32772461958422902}
  v386:u64 = const() {"value":0}
  v387:u64 = call(v378,v384,v385,v386,v386) {"function":"qmodulea0_f54"}
  jump b77(v378,v379,v387)
block b77(v388:mutbuf,v389:u64,v390:u64)
  v391:u64 = const() {"value":26}
  v392:bool = compare.eq(v389,v391)
  branch v392 b78(v388,v389) b80(v388,v389,v390)
block b78(v393:mutbuf,v394:u64)
  v399:u64 = const() {"value":5}
  v400:u64 = const() {"value":431315315046}
  v401:u64 = const() {"value":0}
  v402:u64 = call(v393,v399,v400,v401,v401) {"function":"qmodulea0_f54"}
  jump b80(v393,v394,v402)
block b80(v403:mutbuf,v404:u64,v405:u64)
  v406:u64 = const() {"value":27}
  v407:bool = compare.eq(v404,v406)
  branch v407 b81(v403,v404) b83(v403,v404,v405)
block b81(v408:mutbuf,v409:u64)
  v414:u64 = const() {"value":4}
  v415:u64 = const() {"value":1701080941}
  v416:u64 = const() {"value":0}
  v417:u64 = call(v408,v414,v415,v416,v416) {"function":"qmodulea0_f54"}
  jump b83(v408,v409,v417)
block b83(v418:mutbuf,v419:u64,v420:u64)
  v421:u64 = const() {"value":28}
  v422:bool = compare.eq(v419,v421)
  branch v422 b84(v418,v419) b86(v418,v419,v420)
block b84(v423:mutbuf,v424:u64)
  v429:u64 = const() {"value":8}
  v430:u64 = const() {"value":7957695015192261990}
  v431:u64 = const() {"value":0}
  v432:u64 = call(v423,v429,v430,v431,v431) {"function":"qmodulea0_f54"}
  jump b86(v423,v424,v432)
block b86(v433:mutbuf,v434:u64,v435:u64)
  v436:u64 = const() {"value":29}
  v437:bool = compare.eq(v434,v436)
  branch v437 b87(v433,v434) b89(v433,v434,v435)
block b87(v438:mutbuf,v439:u64)
  v444:u64 = const() {"value":12}
  v445:u64 = const() {"value":7809081716759618930}
  v446:u64 = const() {"value":1936613743}
  v447:u64 = const() {"value":0}
  v448:u64 = call(v438,v444,v445,v446,v447) {"function":"qmodulea0_f54"}
  jump b89(v438,v439,v448)
block b89(v449:mutbuf,v450:u64,v451:u64)
  v452:u64 = const() {"value":30}
  v453:bool = compare.eq(v450,v452)
  branch v453 b90(v449,v450) b92(v449,v450,v451)
block b90(v454:mutbuf,v455:u64)
  v460:u64 = const() {"value":4}
  v461:u64 = const() {"value":1819242338}
  v462:u64 = const() {"value":0}
  v463:u64 = call(v454,v460,v461,v462,v462) {"function":"qmodulea0_f54"}
  jump b92(v454,v455,v463)
block b92(v464:mutbuf,v465:u64,v466:u64)
  v467:u64 = const() {"value":31}
  v468:bool = compare.eq(v465,v467)
  branch v468 b93(v464,v465) b95(v464,v465,v466)
block b93(v469:mutbuf,v470:u64)
  v475:u64 = const() {"value":4}
  v476:u64 = const() {"value":1953066613}
  v477:u64 = const() {"value":0}
  v478:u64 = call(v469,v475,v476,v477,v477) {"function":"qmodulea0_f54"}
  jump b95(v469,v470,v478)
block b95(v479:mutbuf,v480:u64,v481:u64)
  v482:u64 = const() {"value":32}
  v483:bool = compare.eq(v480,v482)
  branch v483 b96(v479,v480) b98(v479,v480,v481)
block b96(v484:mutbuf,v485:u64)
  v490:u64 = const() {"value":2}
  v491:u64 = const() {"value":14441}
  v492:u64 = const() {"value":0}
  v493:u64 = call(v484,v490,v491,v492,v492) {"function":"qmodulea0_f54"}
  jump b98(v484,v485,v493)
block b98(v494:mutbuf,v495:u64,v496:u64)
  v497:u64 = const() {"value":33}
  v498:bool = compare.eq(v495,v497)
  branch v498 b99(v494,v495) b101(v494,v495,v496)
block b99(v499:mutbuf,v500:u64)
  v505:u64 = const() {"value":3}
  v506:u64 = const() {"value":3551593}
  v507:u64 = const() {"value":0}
  v508:u64 = call(v499,v505,v506,v507,v507) {"function":"qmodulea0_f54"}
  jump b101(v499,v500,v508)
block b101(v509:mutbuf,v510:u64,v511:u64)
  v512:u64 = const() {"value":34}
  v513:bool = compare.eq(v510,v512)
  branch v513 b102(v509,v510) b104(v509,v510,v511)
block b102(v514:mutbuf,v515:u64)
  v520:u64 = const() {"value":3}
  v521:u64 = const() {"value":3289961}
  v522:u64 = const() {"value":0}
  v523:u64 = call(v514,v520,v521,v522,v522) {"function":"qmodulea0_f54"}
  jump b104(v514,v515,v523)
block b104(v524:mutbuf,v525:u64,v526:u64)
  v527:u64 = const() {"value":35}
  v528:bool = compare.eq(v525,v527)
  branch v528 b105(v524,v525) b107(v524,v525,v526)
block b105(v529:mutbuf,v530:u64)
  v535:u64 = const() {"value":3}
  v536:u64 = const() {"value":3421801}
  v537:u64 = const() {"value":0}
  v538:u64 = call(v529,v535,v536,v537,v537) {"function":"qmodulea0_f54"}
  jump b107(v529,v530,v538)
block b107(v539:mutbuf,v540:u64,v541:u64)
  v542:u64 = const() {"value":36}
  v543:bool = compare.eq(v540,v542)
  branch v543 b108(v539,v540) b110(v539,v540,v541)
block b108(v544:mutbuf,v545:u64)
  v550:u64 = const() {"value":2}
  v551:u64 = const() {"value":14453}
  v552:u64 = const() {"value":0}
  v553:u64 = call(v544,v550,v551,v552,v552) {"function":"qmodulea0_f54"}
  jump b110(v544,v545,v553)
block b110(v554:mutbuf,v555:u64,v556:u64)
  v557:u64 = const() {"value":37}
  v558:bool = compare.eq(v555,v557)
  branch v558 b111(v554,v555) b113(v554,v555,v556)
block b111(v559:mutbuf,v560:u64)
  v565:u64 = const() {"value":3}
  v566:u64 = const() {"value":3551605}
  v567:u64 = const() {"value":0}
  v568:u64 = call(v559,v565,v566,v567,v567) {"function":"qmodulea0_f54"}
  jump b113(v559,v560,v568)
block b113(v569:mutbuf,v570:u64,v571:u64)
  v572:u64 = const() {"value":38}
  v573:bool = compare.eq(v570,v572)
  branch v573 b114(v569,v570) b116(v569,v570,v571)
block b114(v574:mutbuf,v575:u64)
  v580:u64 = const() {"value":3}
  v581:u64 = const() {"value":3289973}
  v582:u64 = const() {"value":0}
  v583:u64 = call(v574,v580,v581,v582,v582) {"function":"qmodulea0_f54"}
  jump b116(v574,v575,v583)
block b116(v584:mutbuf,v585:u64,v586:u64)
  v587:u64 = const() {"value":39}
  v588:bool = compare.eq(v585,v587)
  branch v588 b117(v584,v585) b119(v584,v585,v586)
block b117(v589:mutbuf,v590:u64)
  v595:u64 = const() {"value":3}
  v596:u64 = const() {"value":3421813}
  v597:u64 = const() {"value":0}
  v598:u64 = call(v589,v595,v596,v597,v597) {"function":"qmodulea0_f54"}
  jump b119(v589,v590,v598)
block b119(v599:mutbuf,v600:u64,v601:u64)
  v602:u64 = const() {"value":40}
  v603:bool = compare.eq(v600,v602)
  branch v603 b120(v599,v600) b122(v599,v600,v601)
block b120(v604:mutbuf,v605:u64)
  v610:u64 = const() {"value":5}
  v611:u64 = const() {"value":435845428073}
  v612:u64 = const() {"value":0}
  v613:u64 = call(v604,v610,v611,v612,v612) {"function":"qmodulea0_f54"}
  jump b122(v604,v605,v613)
block b122(v614:mutbuf,v615:u64,v616:u64)
  v617:u64 = const() {"value":41}
  v618:bool = compare.eq(v615,v617)
  branch v618 b123(v614,v615) b125(v614,v615,v616)
block b123(v619:mutbuf,v620:u64)
  v625:u64 = const() {"value":5}
  v626:u64 = const() {"value":435845428085}
  v627:u64 = const() {"value":0}
  v628:u64 = call(v619,v625,v626,v627,v627) {"function":"qmodulea0_f54"}
  jump b125(v619,v620,v628)
block b125(v629:mutbuf,v630:u64,v631:u64)
  v632:u64 = const() {"value":42}
  v633:bool = compare.eq(v630,v632)
  branch v633 b126(v629,v630) b128(v629,v630,v631)
block b126(v634:mutbuf,v635:u64)
  v640:u64 = const() {"value":6}
  v641:u64 = const() {"value":125779835254114}
  v642:u64 = const() {"value":0}
  v643:u64 = call(v634,v640,v641,v642,v642) {"function":"qmodulea0_f54"}
  jump b128(v634,v635,v643)
block b128(v644:mutbuf,v645:u64,v646:u64)
  v647:u64 = const() {"value":43}
  v648:bool = compare.eq(v645,v647)
  branch v648 b129(v644,v645) b131(v644,v645,v646)
block b129(v649:mutbuf,v650:u64)
  v655:u64 = const() {"value":7}
  v656:u64 = const() {"value":28839513075836274}
  v657:u64 = const() {"value":0}
  v658:u64 = call(v649,v655,v656,v657,v657) {"function":"qmodulea0_f54"}
  jump b131(v649,v650,v658)
block b131(v659:mutbuf,v660:u64,v661:u64)
  v662:u64 = const() {"value":44}
  v663:bool = compare.eq(v660,v662)
  branch v663 b132(v659,v660) b134(v659,v660,v661)
block b132(v664:mutbuf,v665:u64)
  v670:u64 = const() {"value":6}
  v671:u64 = const() {"value":112654349006189}
  v672:u64 = const() {"value":0}
  v673:u64 = call(v664,v670,v671,v672,v672) {"function":"qmodulea0_f54"}
  jump b134(v664,v665,v673)
block b134(v674:mutbuf,v675:u64,v676:u64)
  v677:u64 = const() {"value":45}
  v678:bool = compare.eq(v675,v677)
  branch v678 b135(v674,v675) b137(v674,v675,v676)
block b135(v679:mutbuf,v680:u64)
  v685:u64 = const() {"value":5}
  v686:u64 = const() {"value":474214393955}
  v687:u64 = const() {"value":0}
  v688:u64 = call(v679,v685,v686,v687,v687) {"function":"qmodulea0_f54"}
  jump b137(v679,v680,v688)
block b137(v689:mutbuf,v690:u64,v691:u64)
  v692:u64 = const() {"value":46}
  v693:bool = compare.eq(v690,v692)
  branch v693 b138(v689,v690) b140(v689,v690,v691)
block b138(v694:mutbuf,v695:u64)
  v700:u64 = const() {"value":11}
  v701:u64 = const() {"value":7867336041720669554}
  v702:u64 = const() {"value":6646625}
  v703:u64 = const() {"value":0}
  v704:u64 = call(v694,v700,v701,v702,v703) {"function":"qmodulea0_f54"}
  jump b140(v694,v695,v704)
block b140(v705:mutbuf,v706:u64,v707:u64)
  v708:u64 = const() {"value":47}
  v709:bool = compare.eq(v706,v708)
  branch v709 b141(v705,v706) b143(v705,v706,v707)
block b141(v710:mutbuf,v711:u64)
  v716:u64 = const() {"value":13}
  v717:u64 = const() {"value":8443796794024093042}
  v718:u64 = const() {"value":461228830830}
  v719:u64 = const() {"value":0}
  v720:u64 = call(v710,v716,v717,v718,v719) {"function":"qmodulea0_f54"}
  jump b143(v710,v711,v720)
block b143(v721:mutbuf,v722:u64,v723:u64)
  v724:u64 = const() {"value":48}
  v725:bool = compare.eq(v722,v724)
  branch v725 b144(v721,v722) b146(v721,v722,v723)
block b144(v726:mutbuf,v727:u64)
  v732:u64 = const() {"value":10}
  v733:u64 = const() {"value":7434990477493101938}
  v734:u64 = const() {"value":29797}
  v735:u64 = const() {"value":0}
  v736:u64 = call(v726,v732,v733,v734,v735) {"function":"qmodulea0_f54"}
  jump b146(v726,v727,v736)
block b146(v737:mutbuf,v738:u64,v739:u64)
  v740:u64 = const() {"value":49}
  v741:bool = compare.eq(v738,v740)
  branch v741 b147(v737,v738) b149(v737,v738,v739)
block b147(v742:mutbuf,v743:u64)
  v748:u64 = const() {"value":13}
  v749:u64 = const() {"value":7074702507303462258}
  v750:u64 = const() {"value":512970879599}
  v751:u64 = const() {"value":0}
  v752:u64 = call(v742,v748,v749,v750,v751) {"function":"qmodulea0_f54"}
  jump b149(v742,v743,v752)
block b149(v753:mutbuf,v754:u64,v755:u64)
  v756:u64 = const() {"value":50}
  v757:bool = compare.eq(v754,v756)
  branch v757 b150(v753,v754) b152(v753,v754,v755)
block b150(v758:mutbuf,v759:u64)
  v764:u64 = const() {"value":12}
  v765:u64 = const() {"value":7074702507303462258}
  v766:u64 = const() {"value":1852401509}
  v767:u64 = const() {"value":0}
  v768:u64 = call(v758,v764,v765,v766,v767) {"function":"qmodulea0_f54"}
  jump b152(v758,v759,v768)
block b152(v769:mutbuf,v770:u64,v771:u64)
  v772:u64 = const() {"value":51}
  v773:bool = compare.eq(v770,v772)
  branch v773 b153(v769,v770) b155(v769,v770,v771)
block b153(v774:mutbuf,v775:u64)
  v780:u64 = const() {"value":11}
  v781:u64 = const() {"value":8371739199986165106}
  v782:u64 = const() {"value":6646625}
  v783:u64 = const() {"value":0}
  v784:u64 = call(v774,v780,v781,v782,v783) {"function":"qmodulea0_f54"}
  jump b155(v774,v775,v784)
block b155(v785:mutbuf,v786:u64,v787:u64)
  v788:u64 = const() {"value":52}
  v789:bool = compare.eq(v786,v788)
  branch v789 b156(v785,v786) b158(v785,v786,v787)
block b156(v790:mutbuf,v791:u64)
  v796:u64 = const() {"value":13}
  v797:u64 = const() {"value":7579105665568957810}
  v798:u64 = const() {"value":500135457646}
  v799:u64 = const() {"value":0}
  v800:u64 = call(v790,v796,v797,v798,v799) {"function":"qmodulea0_f54"}
  jump b158(v790,v791,v800)
block b158(v801:mutbuf,v802:u64,v803:u64)
  v804:u64 = const() {"value":53}
  v805:bool = compare.eq(v802,v804)
  branch v805 b159(v801,v802) b161(v801,v802,v803)
block b159(v806:mutbuf,v807:u64)
  v812:u64 = const() {"value":13}
  v813:u64 = const() {"value":7362932883455174002}
  v814:u64 = const() {"value":448612888169}
  v815:u64 = const() {"value":0}
  v816:u64 = call(v806,v812,v813,v814,v815) {"function":"qmodulea0_f54"}
  jump b161(v806,v807,v816)
block b161(v817:mutbuf,v818:u64,v819:u64)
  v820:u64 = const() {"value":54}
  v821:bool = compare.eq(v818,v820)
  branch v821 b162(v817,v818) b164(v817,v818,v819)
block b162(v822:mutbuf,v823:u64)
  v828:u64 = const() {"value":14}
  v829:u64 = const() {"value":7002644913265534322}
  v830:u64 = const() {"value":121424705380706}
  v831:u64 = const() {"value":0}
  v832:u64 = call(v822,v828,v829,v830,v831) {"function":"qmodulea0_f54"}
  jump b164(v822,v823,v832)
block b164(v833:mutbuf,v834:u64,v835:u64)
  v836:u64 = const() {"value":55}
  v837:bool = compare.eq(v834,v836)
  branch v837 b165(v833,v834) b167(v833,v834,v835)
block b165(v838:mutbuf,v839:u64)
  v844:u64 = const() {"value":9}
  v845:u64 = const() {"value":7737585680971558501}
  v846:u64 = const() {"value":101}
  v847:u64 = const() {"value":0}
  v848:u64 = call(v838,v844,v845,v846,v847) {"function":"qmodulea0_f54"}
  jump b167(v838,v839,v848)
block b167(v849:mutbuf,v850:u64,v851:u64)
  v852:u64 = const() {"value":56}
  v853:bool = compare.eq(v850,v852)
  branch v853 b168(v849,v850) b170(v849,v850,v851)
block b168(v854:mutbuf,v855:u64)
  v860:u64 = const() {"value":8}
  v861:u64 = const() {"value":7449363001401241189}
  v862:u64 = const() {"value":0}
  v863:u64 = call(v854,v860,v861,v862,v862) {"function":"qmodulea0_f54"}
  jump b170(v854,v855,v863)
block b170(v864:mutbuf,v865:u64,v866:u64)
  v867:u64 = const() {"value":57}
  v868:bool = compare.eq(v865,v867)
  branch v868 b171(v864,v865) b173(v864,v865,v866)
block b171(v869:mutbuf,v870:u64)
  v875:u64 = const() {"value":11}
  v876:u64 = const() {"value":7310014196198105460}
  v877:u64 = const() {"value":6648929}
  v878:u64 = const() {"value":0}
  v879:u64 = call(v869,v875,v876,v877,v878) {"function":"qmodulea0_f54"}
  jump b173(v869,v870,v879)
block b173(v880:mutbuf,v881:u64,v882:u64)
  v883:u64 = const() {"value":58}
  v884:bool = compare.eq(v881,v883)
  branch v884 b174(v880,v881) b176(v880,v881,v882)
block b174(v885:mutbuf,v886:u64)
  v891:u64 = const() {"value":10}
  v892:u64 = const() {"value":7022364362185859444}
  v893:u64 = const() {"value":25972}
  v894:u64 = const() {"value":0}
  v895:u64 = call(v885,v891,v892,v893,v894) {"function":"qmodulea0_f54"}
  jump b176(v885,v886,v895)
block b176(v896:mutbuf,v897:u64,v898:u64)
  v899:u64 = const() {"value":59}
  v900:bool = compare.eq(v897,v899)
  branch v900 b177(v896,v897) b179(v896,v897,v898)
block b177(v901:mutbuf,v902:u64)
  v907:u64 = const() {"value":10}
  v908:u64 = const() {"value":7022364362185859444}
  v909:u64 = const() {"value":29810}
  v910:u64 = const() {"value":0}
  v911:u64 = call(v901,v907,v908,v909,v910) {"function":"qmodulea0_f54"}
  jump b179(v901,v902,v911)
block b179(v912:mutbuf,v913:u64,v914:u64)
  v915:u64 = const() {"value":60}
  v916:bool = compare.eq(v913,v915)
  branch v916 b180(v912,v913) b182(v912,v913,v914)
block b180(v917:mutbuf,v918:u64)
  v923:u64 = const() {"value":9}
  v924:u64 = const() {"value":7813587223184630132}
  v925:u64 = const() {"value":108}
  v926:u64 = const() {"value":0}
  v927:u64 = call(v917,v923,v924,v925,v926) {"function":"qmodulea0_f54"}
  jump b182(v917,v918,v927)
block b182(v928:mutbuf,v929:u64,v930:u64)
  v931:u64 = const() {"value":61}
  v932:bool = compare.eq(v929,v931)
  branch v932 b183(v928,v929) b185(v928,v929,v930)
block b183(v933:mutbuf,v934:u64)
  v939:u64 = const() {"value":11}
  v940:u64 = const() {"value":7953747467935375732}
  v941:u64 = const() {"value":7103843}
  v942:u64 = const() {"value":0}
  v943:u64 = call(v933,v939,v940,v941,v942) {"function":"qmodulea0_f54"}
  jump b185(v933,v934,v943)
block b185(v944:mutbuf,v945:u64,v946:u64)
  v947:u64 = const() {"value":62}
  v948:bool = compare.eq(v945,v947)
  branch v948 b186(v944,v945) b188(v944,v945,v946)
block b186(v949:mutbuf,v950:u64)
  v955:u64 = const() {"value":9}
  v956:u64 = const() {"value":7597407844001079668}
  v957:u64 = const() {"value":110}
  v958:u64 = const() {"value":0}
  v959:u64 = call(v949,v955,v956,v957,v958) {"function":"qmodulea0_f54"}
  jump b188(v949,v950,v959)
block b188(v960:mutbuf,v961:u64,v962:u64)
  v963:u64 = const() {"value":63}
  v964:bool = compare.eq(v961,v963)
  branch v964 b189(v960,v961) b191(v960,v961,v962)
block b189(v965:mutbuf,v966:u64)
  v971:u64 = const() {"value":10}
  v972:u64 = const() {"value":8028901286717120884}
  v973:u64 = const() {"value":25971}
  v974:u64 = const() {"value":0}
  v975:u64 = call(v965,v971,v972,v973,v974) {"function":"qmodulea0_f54"}
  jump b191(v965,v966,v975)
block b191(v976:mutbuf,v977:u64,v978:u64)
  v979:u64 = const() {"value":64}
  v980:bool = compare.eq(v977,v979)
  branch v980 b192(v976,v977) b194(v976,v977,v978)
block b192(v981:mutbuf,v982:u64)
  v987:u64 = const() {"value":4}
  v988:u64 = const() {"value":1819042147}
  v989:u64 = const() {"value":0}
  v990:u64 = call(v981,v987,v988,v989,v989) {"function":"qmodulea0_f54"}
  jump b194(v981,v982,v990)
block b194(v991:mutbuf,v992:u64,v993:u64)
  v994:u64 = const() {"value":65}
  v995:bool = compare.eq(v992,v994)
  branch v995 b195(v991,v992) b197(v991,v992,v993)
block b195(v996:mutbuf,v997:u64)
  v1002:u64 = const() {"value":5}
  v1003:u64 = const() {"value":500152823651}
  v1004:u64 = const() {"value":0}
  v1005:u64 = call(v996,v1002,v1003,v1004,v1004) {"function":"qmodulea0_f54"}
  jump b197(v996,v997,v1005)
block b197(v1006:mutbuf,v1007:u64,v1008:u64)
  v1009:u64 = const() {"value":66}
  v1010:bool = compare.eq(v1007,v1009)
  branch v1010 b198(v1006,v1007) b200(v1006,v1007,v1008)
block b198(v1011:mutbuf,v1012:u64)
  v1017:u64 = const() {"value":10}
  v1018:u64 = const() {"value":8029124779534350191}
  v1019:u64 = const() {"value":25974}
  v1020:u64 = const() {"value":0}
  v1021:u64 = call(v1011,v1017,v1018,v1019,v1020) {"function":"qmodulea0_f54"}
  jump b200(v1011,v1012,v1021)
block b200(v1022:mutbuf,v1023:u64,v1024:u64)
  v1025:u64 = const() {"value":67}
  v1026:bool = compare.eq(v1023,v1025)
  branch v1026 b201(v1022,v1023) b203(v1022,v1023,v1024)
block b201(v1027:mutbuf,v1028:u64)
  v1033:u64 = const() {"value":10}
  v1034:u64 = const() {"value":8242764286857738095}
  v1035:u64 = const() {"value":28783}
  v1036:u64 = const() {"value":0}
  v1037:u64 = call(v1027,v1033,v1034,v1035,v1036) {"function":"qmodulea0_f54"}
  jump b203(v1027,v1028,v1037)
block b203(v1038:mutbuf,v1039:u64,v1040:u64)
  v1041:u64 = const() {"value":68}
  v1042:bool = compare.eq(v1039,v1041)
  branch v1042 b204(v1038,v1039) b206(v1038,v1039,v1040)
block b204(v1043:mutbuf,v1044:u64)
  v1049:u64 = const() {"value":8}
  v1050:u64 = const() {"value":7236832901325746028}
  v1051:u64 = const() {"value":0}
  v1052:u64 = call(v1043,v1049,v1050,v1051,v1051) {"function":"qmodulea0_f54"}
  jump b206(v1043,v1044,v1052)
block b206(v1053:mutbuf,v1054:u64,v1055:u64)
  v1056:u64 = const() {"value":69}
  v1057:bool = compare.eq(v1054,v1056)
  branch v1057 b207(v1053,v1054) b209(v1053,v1054,v1055)
block b207(v1058:mutbuf,v1059:u64)
  v1064:u64 = const() {"value":14}
  v1065:u64 = const() {"value":8247267869371492451}
  v1066:u64 = const() {"value":114845100826489}
  v1067:u64 = const() {"value":0}
  v1068:u64 = call(v1058,v1064,v1065,v1066,v1067) {"function":"qmodulea0_f54"}
  jump b209(v1058,v1059,v1068)
block b209(v1069:mutbuf,v1070:u64,v1071:u64)
  v1072:u64 = const() {"value":70}
  v1073:bool = compare.eq(v1070,v1072)
  branch v1073 b210(v1069,v1070) b212(v1069,v1070,v1071)
block b210(v1074:mutbuf,v1075:u64)
  v1080:u64 = const() {"value":9}
  v1081:u64 = const() {"value":8029969187350866019}
  v1082:u64 = const() {"value":112}
  v1083:u64 = const() {"value":0}
  v1084:u64 = call(v1074,v1080,v1081,v1082,v1083) {"function":"qmodulea0_f54"}
  jump b212(v1074,v1075,v1084)
block b212(v1085:mutbuf,v1086:u64,v1087:u64)
  v1088:u64 = const() {"value":71}
  v1089:bool = compare.eq(v1086,v1088)
  branch v1089 b213(v1085,v1086) b215(v1085,v1086,v1087)
block b213(v1090:mutbuf,v1091:u64)
  v1096:u64 = const() {"value":14}
  v1097:u64 = const() {"value":8371754537163584866}
  v1098:u64 = const() {"value":131277527153010}
  v1099:u64 = const() {"value":0}
  v1100:u64 = call(v1090,v1096,v1097,v1098,v1099) {"function":"qmodulea0_f54"}
  jump b215(v1090,v1091,v1100)
block b215(v1101:mutbuf,v1102:u64,v1103:u64)
  v1104:u64 = const() {"value":72}
  v1105:bool = compare.eq(v1102,v1104)
  branch v1105 b216(v1101,v1102) b218(v1101,v1102,v1103)
block b216(v1106:mutbuf,v1107:u64)
  v1112:u64 = const() {"value":11}
  v1113:u64 = const() {"value":7882757774531192931}
  v1114:u64 = const() {"value":7959664}
  v1115:u64 = const() {"value":0}
  v1116:u64 = call(v1106,v1112,v1113,v1114,v1115) {"function":"qmodulea0_f54"}
  jump b218(v1106,v1107,v1116)
block b218(v1117:mutbuf,v1118:u64,v1119:u64)
  v1120:u64 = const() {"value":73}
  v1121:bool = compare.eq(v1118,v1120)
  branch v1121 b219(v1117,v1118) b221(v1117,v1118,v1119)
block b219(v1122:mutbuf,v1123:u64)
  v1128:u64 = const() {"value":11}
  v1129:u64 = const() {"value":8227644889797652322}
  v1130:u64 = const() {"value":6578533}
  v1131:u64 = const() {"value":0}
  v1132:u64 = call(v1122,v1128,v1129,v1130,v1131) {"function":"qmodulea0_f54"}
  jump b221(v1122,v1123,v1132)
block b221(v1133:mutbuf,v1134:u64,v1135:u64)
  v1136:u64 = const() {"value":74}
  v1137:bool = compare.eq(v1134,v1136)
  branch v1137 b222(v1133,v1134) b224(v1133,v1134,v1135)
block b222(v1138:mutbuf,v1139:u64)
  v1144:u64 = const() {"value":10}
  v1145:u64 = const() {"value":7867356919608012642}
  v1146:u64 = const() {"value":29813}
  v1147:u64 = const() {"value":0}
  v1148:u64 = call(v1138,v1144,v1145,v1146,v1147) {"function":"qmodulea0_f54"}
  jump b224(v1138,v1139,v1148)
block b224(v1149:mutbuf,v1150:u64,v1151:u64)
  v1152:u64 = const() {"value":75}
  v1153:bool = compare.eq(v1150,v1152)
  branch v1153 b225(v1149,v1150) b227(v1149,v1150,v1151)
block b225(v1154:mutbuf,v1155:u64)
  v1160:u64 = const() {"value":10}
  v1161:u64 = const() {"value":3343204061216075619}
  v1162:u64 = const() {"value":29029}
  v1163:u64 = const() {"value":0}
  v1164:u64 = call(v1154,v1160,v1161,v1162,v1163) {"function":"qmodulea0_f54"}
  jump b227(v1154,v1155,v1164)
block b227(v1165:mutbuf,v1166:u64,v1167:u64)
  v1168:u64 = const() {"value":76}
  v1169:bool = compare.eq(v1166,v1168)
  branch v1169 b228(v1165,v1166) b230(v1165,v1166,v1167)
block b228(v1170:mutbuf,v1171:u64)
  v1176:u64 = const() {"value":4}
  v1177:u64 = const() {"value":1886221674}
  v1178:u64 = const() {"value":0}
  v1179:u64 = call(v1170,v1176,v1177,v1178,v1178) {"function":"qmodulea0_f54"}
  jump b230(v1170,v1171,v1179)
block b230(v1180:mutbuf,v1181:u64,v1182:u64)
  v1183:u64 = const() {"value":77}
  v1184:bool = compare.eq(v1181,v1183)
  branch v1184 b231(v1180,v1181) b233(v1180,v1181,v1182)
block b231(v1185:mutbuf,v1186:u64)
  v1191:u64 = const() {"value":6}
  v1192:u64 = const() {"value":114776262931042}
  v1193:u64 = const() {"value":0}
  v1194:u64 = call(v1185,v1191,v1192,v1193,v1193) {"function":"qmodulea0_f54"}
  jump b233(v1185,v1186,v1194)
block b233(v1195:mutbuf,v1196:u64,v1197:u64)
  v1198:u64 = const() {"value":78}
  v1199:bool = compare.eq(v1196,v1198)
  branch v1199 b234(v1195,v1196) b236(v1195,v1196,v1197)
block b234(v1200:mutbuf,v1201:u64)
  v1206:u64 = const() {"value":3}
  v1207:u64 = const() {"value":7628146}
  v1208:u64 = const() {"value":0}
  v1209:u64 = call(v1200,v1206,v1207,v1208,v1208) {"function":"qmodulea0_f54"}
  jump b236(v1200,v1201,v1209)
block b236(v1210:mutbuf,v1211:u64,v1212:u64)
  v1213:u64 = const() {"value":79}
  v1214:bool = compare.eq(v1211,v1213)
  branch v1214 b237(v1210,v1211) b239(v1210,v1211,v1212)
block b237(v1215:mutbuf,v1216:u64)
  v1221:u64 = const() {"value":4}
  v1222:u64 = const() {"value":1885434484}
  v1223:u64 = const() {"value":0}
  v1224:u64 = call(v1215,v1221,v1222,v1223,v1223) {"function":"qmodulea0_f54"}
  jump b239(v1215,v1216,v1224)
block b239(v1225:mutbuf,v1226:u64,v1227:u64)
  v1228:u64 = const() {"value":80}
  v1229:bool = compare.eq(v1226,v1228)
  branch v1229 b240(v1225,v1226) b242(v1225,v1226,v1227)
block b240(v1230:mutbuf,v1231:u64)
  v1236:u64 = const() {"value":5}
  v1237:u64 = const() {"value":448345170285}
  v1238:u64 = const() {"value":0}
  v1239:u64 = call(v1230,v1236,v1237,v1238,v1238) {"function":"qmodulea0_f54"}
  jump b242(v1230,v1231,v1239)
block b242(v1240:mutbuf,v1241:u64,v1242:u64)
  v1243:u64 = const() {"value":81}
  v1244:bool = compare.eq(v1241,v1243)
  branch v1244 b243(v1240,v1241) b245(v1240,v1241,v1242)
block b243(v1245:mutbuf,v1246:u64)
  v1251:u64 = const() {"value":4}
  v1252:u64 = const() {"value":1919251317}
  v1253:u64 = const() {"value":0}
  v1254:u64 = call(v1245,v1251,v1252,v1253,v1253) {"function":"qmodulea0_f54"}
  jump b245(v1245,v1246,v1254)
block b245(v1255:mutbuf,v1256:u64,v1257:u64)
  v1258:u64 = const() {"value":82}
  v1259:bool = compare.eq(v1256,v1258)
  branch v1259 b246(v1255,v1256) b248(v1255,v1256,v1257)
block b246(v1260:mutbuf,v1261:u64)
  v1266:u64 = const() {"value":4}
  v1267:u64 = const() {"value":1684104562}
  v1268:u64 = const() {"value":0}
  v1269:u64 = call(v1260,v1266,v1267,v1268,v1268) {"function":"qmodulea0_f54"}
  jump b248(v1260,v1261,v1269)
block b248(v1270:mutbuf,v1271:u64,v1272:u64)
  v1273:u64 = const() {"value":83}
  v1274:bool = compare.eq(v1271,v1273)
  branch v1274 b249(v1270,v1271) b251(v1270,v1271,v1272)
block b249(v1275:mutbuf,v1276:u64)
  v1281:u64 = const() {"value":3}
  v1282:u64 = const() {"value":7632237}
  v1283:u64 = const() {"value":0}
  v1284:u64 = call(v1275,v1281,v1282,v1283,v1283) {"function":"qmodulea0_f54"}
  jump b251(v1275,v1276,v1284)
block b251(v1285:mutbuf,v1286:u64,v1287:u64)
  v1288:u64 = const() {"value":84}
  v1289:bool = compare.eq(v1286,v1288)
  branch v1289 b252(v1285,v1286) b254(v1285,v1286,v1287)
block b252(v1290:mutbuf,v1291:u64)
  v1296:u64 = const() {"value":5}
  v1297:u64 = const() {"value":500135195763}
  v1298:u64 = const() {"value":0}
  v1299:u64 = call(v1290,v1296,v1297,v1298,v1298) {"function":"qmodulea0_f54"}
  jump b254(v1290,v1291,v1299)
block b254(v1300:mutbuf,v1301:u64,v1302:u64)
  v1303:u64 = const() {"value":85}
  v1304:bool = compare.eq(v1301,v1303)
  branch v1304 b255(v1300,v1301) b257(v1300,v1301,v1302)
block b255(v1305:mutbuf,v1306:u64)
  v1311:u64 = const() {"value":4}
  v1312:u64 = const() {"value":1819045744}
  v1313:u64 = const() {"value":0}
  v1314:u64 = call(v1305,v1311,v1312,v1313,v1313) {"function":"qmodulea0_f54"}
  jump b257(v1305,v1306,v1314)
block b257(v1315:mutbuf,v1316:u64,v1317:u64)
  v1318:u64 = const() {"value":86}
  v1319:bool = compare.eq(v1316,v1318)
  branch v1319 b258(v1315,v1316) b260(v1315,v1316,v1317)
block b258(v1320:mutbuf,v1321:u64)
  v1326:u64 = const() {"value":6}
  v1327:u64 = const() {"value":119182715674979}
  v1328:u64 = const() {"value":0}
  v1329:u64 = call(v1320,v1326,v1327,v1328,v1328) {"function":"qmodulea0_f54"}
  jump b260(v1320,v1321,v1329)
block b260(v1330:mutbuf,v1331:u64,v1332:u64)
  v1333:u64 = const() {"value":87}
  v1334:bool = compare.eq(v1331,v1333)
  branch v1334 b261(v1330,v1331) b263(v1330,v1331,v1332)
block b261(v1335:mutbuf,v1336:u64)
  v1341:u64 = const() {"value":4}
  v1342:u64 = const() {"value":1852403562}
  v1343:u64 = const() {"value":0}
  v1344:u64 = call(v1335,v1341,v1342,v1343,v1343) {"function":"qmodulea0_f54"}
  jump b263(v1335,v1336,v1344)
block b263(v1345:mutbuf,v1346:u64,v1347:u64)
  v1348:u64 = const() {"value":88}
  v1349:bool = compare.eq(v1346,v1348)
  branch v1349 b264(v1345,v1346) b266(v1345,v1346,v1347)
block b264(v1350:mutbuf,v1351:u64)
  v1356:u64 = const() {"value":5}
  v1357:u64 = const() {"value":435728378979}
  v1358:u64 = const() {"value":0}
  v1359:u64 = call(v1350,v1356,v1357,v1358,v1358) {"function":"qmodulea0_f54"}
  jump b266(v1350,v1351,v1359)
block b266(v1360:mutbuf,v1361:u64,v1362:u64)
  v1363:u64 = const() {"value":0}
  v1364:bool = compare.eq(v1362,v1363)
  branch v1364 b267(v1360,v1361,v1362) b269(v1360,v1361,v1362)
block b267(v1365:mutbuf,v1366:u64,v1367:u64)
  v1371:u64 = const() {"value":4096}
  v1372:u64 = const() {"value":96}
  v1373:u64 = int.add.wrap(v1371,v1372)
  v1374:u64 = const() {"value":1}
  v1375:u64 = call(v1365,v1373,v1374) {"function":"qmodulec0_f40"}
  jump b269(v1365,v1366,v1367)
block b269(v1376:mutbuf,v1377:u64,v1378:u64)
  v1379:u64 = const() {"value":32768}
  v1380:u64 = const() {"value":8}
  v1381:u64 = int.mul.wrap(v1377,v1380)
  v1382:u64 = int.add.wrap(v1379,v1381)
  v1383:u64 = call(v1376,v1382,v1378) {"function":"qmodulec0_f40"}
  ret(v1378)
end
fn qmodulea0_f37(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":1}
  v3:bool = compare.eq(v1,v2)
  branch v3 b1(v0) b2(v0,v1)
block b1(v4:mutbuf)
  v8:u64 = const() {"value":30}
  v9:u64 = call(v4,v8) {"function":"qmodulea0_f36"}
  ret(v9)
block b2(v6:mutbuf,v7:u64)
  v10:u64 = const() {"value":2}
  v11:bool = compare.eq(v7,v10)
  branch v11 b3(v6) b4(v6,v7)
block b3(v12:mutbuf)
  v16:u64 = const() {"value":31}
  v17:u64 = call(v12,v16) {"function":"qmodulea0_f36"}
  ret(v17)
block b4(v14:mutbuf,v15:u64)
  v18:u64 = const() {"value":3}
  v19:bool = compare.eq(v15,v18)
  branch v19 b5(v14) b6(v14,v15)
block b5(v20:mutbuf)
  v24:u64 = const() {"value":32}
  v25:u64 = call(v20,v24) {"function":"qmodulea0_f36"}
  ret(v25)
block b6(v22:mutbuf,v23:u64)
  v26:u64 = const() {"value":4}
  v27:bool = compare.eq(v23,v26)
  branch v27 b7(v22) b8(v22,v23)
block b7(v28:mutbuf)
  v32:u64 = const() {"value":33}
  v33:u64 = call(v28,v32) {"function":"qmodulea0_f36"}
  ret(v33)
block b8(v30:mutbuf,v31:u64)
  v34:u64 = const() {"value":5}
  v35:bool = compare.eq(v31,v34)
  branch v35 b9(v30) b10(v30,v31)
block b9(v36:mutbuf)
  v40:u64 = const() {"value":34}
  v41:u64 = call(v36,v40) {"function":"qmodulea0_f36"}
  ret(v41)
block b10(v38:mutbuf,v39:u64)
  v42:u64 = const() {"value":6}
  v43:bool = compare.eq(v39,v42)
  branch v43 b11(v38) b12(v38,v39)
block b11(v44:mutbuf)
  v48:u64 = const() {"value":35}
  v49:u64 = call(v44,v48) {"function":"qmodulea0_f36"}
  ret(v49)
block b12(v46:mutbuf,v47:u64)
  v50:u64 = const() {"value":7}
  v51:bool = compare.eq(v47,v50)
  branch v51 b13(v46) b14(v46,v47)
block b13(v52:mutbuf)
  v56:u64 = const() {"value":36}
  v57:u64 = call(v52,v56) {"function":"qmodulea0_f36"}
  ret(v57)
block b14(v54:mutbuf,v55:u64)
  v58:u64 = const() {"value":8}
  v59:bool = compare.eq(v55,v58)
  branch v59 b15(v54) b16(v54,v55)
block b15(v60:mutbuf)
  v64:u64 = const() {"value":37}
  v65:u64 = call(v60,v64) {"function":"qmodulea0_f36"}
  ret(v65)
block b16(v62:mutbuf,v63:u64)
  v66:u64 = const() {"value":9}
  v67:bool = compare.eq(v63,v66)
  branch v67 b17(v62) b18(v62,v63)
block b17(v68:mutbuf)
  v72:u64 = const() {"value":38}
  v73:u64 = call(v68,v72) {"function":"qmodulea0_f36"}
  ret(v73)
block b18(v70:mutbuf,v71:u64)
  v74:u64 = const() {"value":10}
  v75:bool = compare.eq(v71,v74)
  branch v75 b19(v70) b20(v70,v71)
block b19(v76:mutbuf)
  v80:u64 = const() {"value":39}
  v81:u64 = call(v76,v80) {"function":"qmodulea0_f36"}
  ret(v81)
block b20(v78:mutbuf,v79:u64)
  v82:u64 = const() {"value":11}
  v83:bool = compare.eq(v79,v82)
  branch v83 b21(v78) b22(v78,v79)
block b21(v84:mutbuf)
  v88:u64 = const() {"value":40}
  v89:u64 = call(v84,v88) {"function":"qmodulea0_f36"}
  ret(v89)
block b22(v86:mutbuf,v87:u64)
  v90:u64 = const() {"value":12}
  v91:bool = compare.eq(v87,v90)
  branch v91 b23(v86) b24(v86,v87)
block b23(v92:mutbuf)
  v96:u64 = const() {"value":41}
  v97:u64 = call(v92,v96) {"function":"qmodulea0_f36"}
  ret(v97)
block b24(v94:mutbuf,v95:u64)
  v98:u64 = const() {"value":13}
  v99:bool = compare.eq(v95,v98)
  branch v99 b25(v94) b26(v94,v95)
block b25(v100:mutbuf)
  v104:u64 = const() {"value":42}
  v105:u64 = call(v100,v104) {"function":"qmodulea0_f36"}
  ret(v105)
block b26(v102:mutbuf,v103:u64)
  v106:u64 = const() {"value":14}
  v107:bool = compare.eq(v103,v106)
  branch v107 b27(v102) b28(v102,v103)
block b27(v108:mutbuf)
  v112:u64 = const() {"value":43}
  v113:u64 = call(v108,v112) {"function":"qmodulea0_f36"}
  ret(v113)
block b28(v110:mutbuf,v111:u64)
  v114:u64 = const() {"value":15}
  v115:bool = compare.eq(v111,v114)
  branch v115 b29(v110) b30(v110,v111)
block b29(v116:mutbuf)
  v120:u64 = const() {"value":44}
  v121:u64 = call(v116,v120) {"function":"qmodulea0_f36"}
  ret(v121)
block b30(v118:mutbuf,v119:u64)
  v122:u64 = const() {"value":16}
  v123:bool = compare.eq(v119,v122)
  branch v123 b31(v118) b32(v118)
block b31(v124:mutbuf)
  v128:u64 = const() {"value":45}
  v129:u64 = call(v124,v128) {"function":"qmodulea0_f36"}
  ret(v129)
block b32(v126:mutbuf)
  v130:u64 = const() {"value":4096}
  v131:u64 = const() {"value":96}
  v132:u64 = int.add.wrap(v130,v131)
  v133:u64 = const() {"value":1}
  v134:u64 = call(v126,v132,v133) {"function":"qmodulec0_f40"}
  v135:u64 = const() {"value":0}
  ret(v135)
end
fn qmodulea0_f39(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":11}
  v3:u64 = const() {"value":7867336041720669554}
  v4:u64 = const() {"value":6646625}
  v5:u64 = const() {"value":0}
  v6:u64 = call(v0,v1,v2,v3,v4,v5) {"function":"qmodulec0_f26"}
  v7:bool = compare.ne(v6,v5)
  branch v7 b1(v0) b2(v0,v1)
block b1(v8:mutbuf)
  v12:u64 = const() {"value":1}
  ret(v12)
block b2(v10:mutbuf,v11:u64)
  v13:u64 = const() {"value":13}
  v14:u64 = const() {"value":8443796794024093042}
  v15:u64 = const() {"value":461228830830}
  v16:u64 = const() {"value":0}
  v17:u64 = call(v10,v11,v13,v14,v15,v16) {"function":"qmodulec0_f26"}
  v18:bool = compare.ne(v17,v16)
  branch v18 b3(v10) b4(v10,v11)
block b3(v19:mutbuf)
  v23:u64 = const() {"value":1}
  ret(v23)
block b4(v21:mutbuf,v22:u64)
  v24:u64 = const() {"value":10}
  v25:u64 = const() {"value":7434990477493101938}
  v26:u64 = const() {"value":29797}
  v27:u64 = const() {"value":0}
  v28:u64 = call(v21,v22,v24,v25,v26,v27) {"function":"qmodulec0_f26"}
  v29:bool = compare.ne(v28,v27)
  branch v29 b5(v21) b6(v21,v22)
block b5(v30:mutbuf)
  v34:u64 = const() {"value":1}
  ret(v34)
block b6(v32:mutbuf,v33:u64)
  v35:u64 = const() {"value":9}
  v36:u64 = const() {"value":7737585680971558501}
  v37:u64 = const() {"value":101}
  v38:u64 = const() {"value":0}
  v39:u64 = call(v32,v33,v35,v36,v37,v38) {"function":"qmodulec0_f26"}
  v40:bool = compare.ne(v39,v38)
  branch v40 b7(v32) b8(v32,v33)
block b7(v41:mutbuf)
  v45:u64 = const() {"value":1}
  ret(v45)
block b8(v43:mutbuf,v44:u64)
  v46:u64 = const() {"value":8}
  v47:u64 = const() {"value":7449363001401241189}
  v48:u64 = const() {"value":0}
  v49:u64 = call(v43,v44,v46,v47,v48,v48) {"function":"qmodulec0_f26"}
  v50:bool = compare.ne(v49,v48)
  branch v50 b9(v43) b10(v43,v44)
block b9(v51:mutbuf)
  v55:u64 = const() {"value":1}
  ret(v55)
block b10(v53:mutbuf,v54:u64)
  v56:u64 = const() {"value":11}
  v57:u64 = const() {"value":7310014196198105460}
  v58:u64 = const() {"value":6648929}
  v59:u64 = const() {"value":0}
  v60:u64 = call(v53,v54,v56,v57,v58,v59) {"function":"qmodulec0_f26"}
  v61:bool = compare.ne(v60,v59)
  branch v61 b11(v53) b12(v53,v54)
block b11(v62:mutbuf)
  v66:u64 = const() {"value":1}
  ret(v66)
block b12(v64:mutbuf,v65:u64)
  v67:u64 = const() {"value":10}
  v68:u64 = const() {"value":7022364362185859444}
  v69:u64 = const() {"value":25972}
  v70:u64 = const() {"value":0}
  v71:u64 = call(v64,v65,v67,v68,v69,v70) {"function":"qmodulec0_f26"}
  v72:bool = compare.ne(v71,v70)
  branch v72 b13(v64) b14(v64,v65)
block b13(v73:mutbuf)
  v77:u64 = const() {"value":1}
  ret(v77)
block b14(v75:mutbuf,v76:u64)
  v78:u64 = const() {"value":10}
  v79:u64 = const() {"value":7022364362185859444}
  v80:u64 = const() {"value":29810}
  v81:u64 = const() {"value":0}
  v82:u64 = call(v75,v76,v78,v79,v80,v81) {"function":"qmodulec0_f26"}
  v83:bool = compare.ne(v82,v81)
  branch v83 b15(v75) b16(v75,v76)
block b15(v84:mutbuf)
  v88:u64 = const() {"value":1}
  ret(v88)
block b16(v86:mutbuf,v87:u64)
  v89:u64 = const() {"value":9}
  v90:u64 = const() {"value":7813587223184630132}
  v91:u64 = const() {"value":108}
  v92:u64 = const() {"value":0}
  v93:u64 = call(v86,v87,v89,v90,v91,v92) {"function":"qmodulec0_f26"}
  v94:bool = compare.ne(v93,v92)
  branch v94 b17(v86) b18(v86,v87)
block b17(v95:mutbuf)
  v99:u64 = const() {"value":1}
  ret(v99)
block b18(v97:mutbuf,v98:u64)
  v100:u64 = const() {"value":11}
  v101:u64 = const() {"value":7953747467935375732}
  v102:u64 = const() {"value":7103843}
  v103:u64 = const() {"value":0}
  v104:u64 = call(v97,v98,v100,v101,v102,v103) {"function":"qmodulec0_f26"}
  v105:bool = compare.ne(v104,v103)
  branch v105 b19(v97) b20(v97,v98)
block b19(v106:mutbuf)
  v110:u64 = const() {"value":1}
  ret(v110)
block b20(v108:mutbuf,v109:u64)
  v111:u64 = const() {"value":9}
  v112:u64 = const() {"value":7597407844001079668}
  v113:u64 = const() {"value":110}
  v114:u64 = const() {"value":0}
  v115:u64 = call(v108,v109,v111,v112,v113,v114) {"function":"qmodulec0_f26"}
  v116:bool = compare.ne(v115,v114)
  branch v116 b21(v108) b22(v108,v109)
block b21(v117:mutbuf)
  v121:u64 = const() {"value":1}
  ret(v121)
block b22(v119:mutbuf,v120:u64)
  v122:u64 = const() {"value":10}
  v123:u64 = const() {"value":8028901286717120884}
  v124:u64 = const() {"value":25971}
  v125:u64 = const() {"value":0}
  v126:u64 = call(v119,v120,v122,v123,v124,v125) {"function":"qmodulec0_f26"}
  v127:bool = compare.ne(v126,v125)
  branch v127 b23(v119) b24(v119,v120)
block b23(v128:mutbuf)
  v132:u64 = const() {"value":1}
  ret(v132)
block b24(v130:mutbuf,v131:u64)
  v133:u64 = const() {"value":4096}
  v134:u64 = const() {"value":272}
  v135:u64 = int.add.wrap(v133,v134)
  v136:u64 = call(v130,v135) {"function":"qmodulec0_f41"}
  v137:u64 = const() {"value":0}
  v138:bool = compare.ne(v136,v137)
  branch v138 b25(v130) b26(v130,v131)
block b25(v139:mutbuf)
  v143:u64 = const() {"value":0}
  ret(v143)
block b26(v141:mutbuf,v142:u64)
  v144:u64 = const() {"value":13}
  v145:u64 = const() {"value":7074702507303462258}
  v146:u64 = const() {"value":512970879599}
  v147:u64 = const() {"value":0}
  v148:u64 = call(v141,v142,v144,v145,v146,v147) {"function":"qmodulec0_f26"}
  v149:bool = compare.ne(v148,v147)
  branch v149 b27(v141) b28(v141,v142)
block b27(v150:mutbuf)
  v154:u64 = const() {"value":1}
  ret(v154)
block b28(v152:mutbuf,v153:u64)
  v155:u64 = const() {"value":4096}
  v156:u64 = const() {"value":264}
  v157:u64 = int.add.wrap(v155,v156)
  v158:u64 = call(v152,v157) {"function":"qmodulec0_f41"}
  v159:u64 = const() {"value":3}
  v160:bool = compare.lt(v158,v159)
  branch v160 b29(v152) b30(v152,v153)
block b29(v161:mutbuf)
  v165:u64 = const() {"value":0}
  ret(v165)
block b30(v163:mutbuf,v164:u64)
  v166:u64 = const() {"value":12}
  v167:u64 = const() {"value":7074702507303462258}
  v168:u64 = const() {"value":1852401509}
  v169:u64 = const() {"value":0}
  v170:u64 = call(v163,v164,v166,v167,v168,v169) {"function":"qmodulec0_f26"}
  v171:bool = compare.ne(v170,v169)
  branch v171 b31(v163) b32(v163,v164)
block b31(v172:mutbuf)
  v176:u64 = const() {"value":1}
  ret(v176)
block b32(v174:mutbuf,v175:u64)
  v177:u64 = const() {"value":11}
  v178:u64 = const() {"value":8371739199986165106}
  v179:u64 = const() {"value":6646625}
  v180:u64 = const() {"value":0}
  v181:u64 = call(v174,v175,v177,v178,v179,v180) {"function":"qmodulec0_f26"}
  v182:bool = compare.ne(v181,v180)
  branch v182 b33(v174) b34(v174,v175)
block b33(v183:mutbuf)
  v187:u64 = const() {"value":1}
  ret(v187)
block b34(v185:mutbuf,v186:u64)
  v188:u64 = const() {"value":13}
  v189:u64 = const() {"value":7579105665568957810}
  v190:u64 = const() {"value":500135457646}
  v191:u64 = const() {"value":0}
  v192:u64 = call(v185,v186,v188,v189,v190,v191) {"function":"qmodulec0_f26"}
  v193:bool = compare.ne(v192,v191)
  branch v193 b35(v185) b36(v185,v186)
block b35(v194:mutbuf)
  v198:u64 = const() {"value":1}
  ret(v198)
block b36(v196:mutbuf,v197:u64)
  v199:u64 = const() {"value":13}
  v200:u64 = const() {"value":7362932883455174002}
  v201:u64 = const() {"value":448612888169}
  v202:u64 = const() {"value":0}
  v203:u64 = call(v196,v197,v199,v200,v201,v202) {"function":"qmodulec0_f26"}
  v204:bool = compare.ne(v203,v202)
  branch v204 b37(v196) b38(v196,v197)
block b37(v205:mutbuf)
  v209:u64 = const() {"value":1}
  ret(v209)
block b38(v207:mutbuf,v208:u64)
  v210:u64 = const() {"value":14}
  v211:u64 = const() {"value":7002644913265534322}
  v212:u64 = const() {"value":121424705380706}
  v213:u64 = const() {"value":0}
  v214:u64 = call(v207,v208,v210,v211,v212,v213) {"function":"qmodulec0_f26"}
  v215:bool = compare.ne(v214,v213)
  v216:u64 = const() {"value":1}
  v217:u64 = select(v215,v216,v213)
  ret(v217)
end
fn qmodulea0_f50(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":6}
  v2:u64 = const() {"value":0}
  v3:u64 = call(v0,v1,v2,v2,v2) {"function":"qmodulec0_f43"}
  ret(v3)
end
fn qmodulea0_f53(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = const() {"value":24}
  v5:u64 = call(v0,v4) {"function":"qmodulec0_f42"}
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v5,v6)
  v8:u64 = call(v0,v7,v2) {"function":"qmodulec0_f40"}
  v9:u64 = const() {"value":16}
  v10:u64 = int.add.wrap(v5,v9)
  v11:u64 = call(v0,v10,v3) {"function":"qmodulec0_f40"}
  v12:u64 = int.add.wrap(v1,v9)
  v13:u64 = call(v0,v12) {"function":"qmodulec0_f41"}
  v14:u64 = const() {"value":0}
  v15:bool = compare.eq(v13,v14)
  branch v15 b1(v0,v1,v5) b2(v0,v1,v5,v13)
block b1(v16:mutbuf,v17:u64,v20:u64)
  v28:u64 = const() {"value":8}
  v29:u64 = int.add.wrap(v17,v28)
  v30:u64 = call(v16,v29,v20) {"function":"qmodulec0_f40"}
  jump b3(v16,v17,v20)
block b2(v22:mutbuf,v23:u64,v26:u64,v27:u64)
  v31:u64 = call(v22,v27,v26) {"function":"qmodulec0_f40"}
  jump b3(v22,v23,v26)
block b3(v32:mutbuf,v33:u64,v36:u64)
  v38:u64 = const() {"value":16}
  v39:u64 = int.add.wrap(v33,v38)
  v40:u64 = call(v32,v39,v36) {"function":"qmodulec0_f40"}
  v41:u64 = const() {"value":24}
  v42:u64 = int.add.wrap(v33,v41)
  v43:u64 = call(v32,v42) {"function":"qmodulec0_f41"}
  v44:u64 = const() {"value":1}
  v45:u64 = int.add.wrap(v43,v44)
  v46:u64 = call(v32,v42,v45) {"function":"qmodulec0_f40"}
  v47:u64 = const() {"value":0}
  ret(v47)
end
fn qmodulea0_f54(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64)
  v5:u64 = call(v0,v1) {"function":"qmodulec0_f42"}
  v6:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4,v5,v6)
block b1(v7:mutbuf,v8:u64,v9:u64,v10:u64,v11:u64,v12:u64,v13:u64)
  v14:bool = compare.lt(v13,v8)
  branch v14 b2(v7,v8,v9,v10,v11,v12,v13) b3(v7,v8,v12)
block b2(v15:mutbuf,v16:u64,v17:u64,v18:u64,v19:u64,v20:u64,v21:u64)
  v29:u64 = const() {"value":8}
  v30:u64 = int.mul.wrap(v21,v29)
  v31:bool = compare.ge(v21,v29)
  branch v31 b4(v15,v16,v17,v18,v19,v20,v21) b6(v15,v16,v17,v18,v19,v20,v21,v17,v30)
block b3(v22:mutbuf,v23:u64,v27:u64)
  v103:u64 = const() {"value":1}
  v104:u64 = const() {"value":0}
  v105:u64 = call(v22,v103,v27,v23,v104) {"function":"qmodulec0_f43"}
  ret(v105)
block b4(v32:mutbuf,v33:u64,v34:u64,v35:u64,v36:u64,v37:u64,v38:u64)
  v50:u64 = const() {"value":8}
  v51:u64 = int.sub.wrap(v38,v50)
  v52:u64 = int.mul.wrap(v51,v50)
  jump b6(v32,v33,v34,v35,v36,v37,v38,v35,v52)
block b6(v53:mutbuf,v54:u64,v55:u64,v56:u64,v57:u64,v58:u64,v59:u64,v60:u64,v61:u64)
  v62:u64 = const() {"value":16}
  v63:bool = compare.ge(v59,v62)
  branch v63 b7(v53,v54,v55,v56,v57,v58,v59) b9(v53,v54,v55,v56,v57,v58,v59,v60,v61)
block b7(v64:mutbuf,v65:u64,v66:u64,v67:u64,v68:u64,v69:u64,v70:u64)
  v82:u64 = const() {"value":16}
  v83:u64 = int.sub.wrap(v70,v82)
  v84:u64 = const() {"value":8}
  v85:u64 = int.mul.wrap(v83,v84)
  jump b9(v64,v65,v66,v67,v68,v69,v70,v68,v85)
block b9(v86:mutbuf,v87:u64,v88:u64,v89:u64,v90:u64,v91:u64,v92:u64,v93:u64,v94:u64)
  v95:u64 = int.add.wrap(v91,v92)
  v96:u64 = int.shr.checked(v93,v94)
  v97:u64 = const() {"value":255}
  v98:u64 = bit.and(v96,v97)
  v99:usize = int.cast(v95) {"mode":"wrap"}
  v100:u8 = int.cast(v98) {"mode":"wrap"}
  _ = buffer.store(v86,v99,v100)
  v101:u64 = const() {"value":1}
  v102:u64 = int.add.wrap(v92,v101)
  jump b1(v86,v87,v88,v89,v90,v91,v102)
end
fn qmodulea0_f55(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":32}
  v3:u64 = call(v0,v2) {"function":"qmodulec0_f42"}
  v4:u64 = const() {"value":7958535042260087400}
  v5:u64 = call(v0,v3,v4) {"function":"qmodulec0_f40"}
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v3,v6)
  v8:u64 = const() {"value":97}
  v9:usize = int.cast(v7) {"mode":"wrap"}
  v10:u8 = int.cast(v8) {"mode":"wrap"}
  _ = buffer.store(v0,v9,v10)
  v11:u64 = const() {"value":9}
  v12:u64 = int.add.wrap(v3,v11)
  v13:u64 = const() {"value":108}
  v14:usize = int.cast(v12) {"mode":"wrap"}
  v15:u8 = int.cast(v13) {"mode":"wrap"}
  _ = buffer.store(v0,v14,v15)
  v16:u64 = const() {"value":10}
  v17:u64 = int.add.wrap(v3,v16)
  v18:u64 = const() {"value":95}
  v19:usize = int.cast(v17) {"mode":"wrap"}
  v20:u8 = int.cast(v18) {"mode":"wrap"}
  _ = buffer.store(v0,v19,v20)
  v21:u64 = const() {"value":1000}
  v22:bool = compare.lt(v1,v21)
  v23:u64 = const() {"value":100}
  v24:u64 = select(v22,v23,v21)
  v25:bool = compare.lt(v1,v23)
  v26:u64 = select(v25,v16,v24)
  v27:bool = compare.lt(v1,v16)
  v28:u64 = const() {"value":1}
  v29:u64 = select(v27,v28,v26)
  v30:u64 = const() {"value":11}
  jump b1(v0,v1,v3,v29,v30)
block b1(v31:mutbuf,v32:u64,v33:u64,v34:u64,v35:u64)
  v36:u64 = const() {"value":0}
  v37:bool = compare.ne(v34,v36)
  branch v37 b2(v31,v32,v33,v34,v35) b3(v31,v33,v35)
block b2(v38:mutbuf,v39:u64,v40:u64,v41:u64,v42:u64)
  v48:u64 = const() {"value":0}
  jump b4(v38,v39,v40,v41,v42,v48)
block b3(v43:mutbuf,v45:u64,v47:u64)
  v125:u64 = const() {"value":1}
  v126:u64 = const() {"value":0}
  v127:u64 = call(v43,v125,v45,v47,v126) {"function":"qmodulec0_f43"}
  ret(v127)
block b4(v49:mutbuf,v50:u64,v51:u64,v52:u64,v53:u64,v54:u64)
  v55:bool = compare.ge(v50,v52)
  branch v55 b5(v49,v50,v51,v52,v53,v54) b6(v49,v50,v51,v52,v53,v54)
block b5(v56:mutbuf,v57:u64,v58:u64,v59:u64,v60:u64,v61:u64)
  v68:u64 = int.sub.wrap(v57,v59)
  v69:u64 = const() {"value":1}
  v70:u64 = int.add.wrap(v61,v69)
  jump b4(v56,v68,v58,v59,v60,v70)
block b6(v62:mutbuf,v63:u64,v64:u64,v65:u64,v66:u64,v67:u64)
  v71:u64 = int.add.wrap(v64,v66)
  v72:u64 = const() {"value":48}
  v73:u64 = int.add.wrap(v72,v67)
  v74:usize = int.cast(v71) {"mode":"wrap"}
  v75:u8 = int.cast(v73) {"mode":"wrap"}
  _ = buffer.store(v62,v74,v75)
  v76:u64 = const() {"value":1000}
  v77:bool = compare.eq(v65,v76)
  branch v77 b7(v62,v63,v64,v66) b8(v62,v63,v64,v65,v66)
block b7(v78:mutbuf,v79:u64,v80:u64,v82:u64)
  v90:u64 = const() {"value":100}
  jump b12(v78,v79,v80,v90,v82)
block b8(v84:mutbuf,v85:u64,v86:u64,v87:u64,v88:u64)
  v91:u64 = const() {"value":100}
  v92:bool = compare.eq(v87,v91)
  branch v92 b9(v84,v85,v86,v88) b10(v84,v85,v86,v87,v88)
block b9(v93:mutbuf,v94:u64,v95:u64,v97:u64)
  v105:u64 = const() {"value":10}
  jump b12(v93,v94,v95,v105,v97)
block b10(v99:mutbuf,v100:u64,v101:u64,v102:u64,v103:u64)
  v106:u64 = const() {"value":10}
  v107:bool = compare.eq(v102,v106)
  v108:u64 = const() {"value":1}
  v109:u64 = const() {"value":0}
  v110:u64 = select(v107,v108,v109)
  jump b12(v99,v100,v101,v110,v103)
block b12(v117:mutbuf,v118:u64,v119:u64,v120:u64,v121:u64)
  v123:u64 = const() {"value":1}
  v124:u64 = int.add.wrap(v121,v123)
  jump b1(v117,v118,v119,v120,v124)
end
fn qb0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v2)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":83886080}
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
  v41:u64 = const() {"value":4096}
  v42:u64 = call(v38,v41) {"function":"qmodulec0_f41"}
  v43:u64 = const() {"value":0}
  v44:bool = compare.eq(v42,v43)
  branch v44 b7(v36,v37,v38) b8(v36,v37,v38)
block b7(v45:readbuf,v46:mutbuf,v47:mutbuf)
  v51:usize = buffer.len(v45)
  v52:u64 = int.cast(v51) {"mode":"wrap"}
  v53:u64 = const() {"value":67108864}
  v54:bool = compare.gt(v52,v53)
  branch v54 b10(v45,v46,v47,v54) b9(v45,v46,v47)
block b8(v48:readbuf,v49:mutbuf,v50:mutbuf)
  v151:u64 = const() {"value":4096}
  v152:u64 = call(v50,v151) {"function":"qmodulec0_f41"}
  v153:u64 = const() {"value":3544424528312617288}
  v154:bool = compare.ne(v152,v153)
  branch v154 b22(v48,v49,v50,v154) b21(v48,v49,v50)
block b9(v55:readbuf,v56:mutbuf,v57:mutbuf)
  v63:u64 = call(v55,v57) {"function":"qmodulec0_f37"}
  v64:u64 = const() {"value":0}
  v65:bool = compare.eq(v63,v64)
  jump b10(v55,v56,v57,v65)
block b10(v59:readbuf,v60:mutbuf,v61:mutbuf,v62:bool)
  branch v62 b11(v59,v60,v61) b12(v59,v60,v61)
block b11(v66:readbuf,v67:mutbuf,v68:mutbuf)
  v72:u64 = call(v68) {"function":"qmodulec0_f38"}
  v73:u32 = int.cast(v72) {"mode":"wrap"}
  ret(v73)
block b12(v69:readbuf,v70:mutbuf,v71:mutbuf)
  v74:u64 = const() {"value":0}
  jump b13(v69,v70,v71,v74)
block b13(v75:readbuf,v76:mutbuf,v77:mutbuf,v78:u64)
  v79:u64 = const() {"value":384}
  v80:bool = compare.lt(v78,v79)
  branch v80 b14(v75,v76,v77,v78) b15(v75,v76,v77)
block b14(v81:readbuf,v82:mutbuf,v83:mutbuf,v84:u64)
  v89:u64 = const() {"value":4096}
  v90:u64 = int.add.wrap(v89,v84)
  v91:u64 = const() {"value":0}
  v92:u64 = call(v83,v90,v91) {"function":"qmodulec0_f40"}
  v93:u64 = const() {"value":8}
  v94:u64 = int.add.wrap(v84,v93)
  jump b13(v81,v82,v83,v94)
block b15(v85:readbuf,v86:mutbuf,v87:mutbuf)
  v95:u64 = const() {"value":0}
  jump b16(v85,v86,v87,v95)
block b16(v96:readbuf,v97:mutbuf,v98:mutbuf,v99:u64)
  v100:usize = buffer.len(v96)
  v101:u64 = int.cast(v100) {"mode":"wrap"}
  v102:bool = compare.lt(v99,v101)
  branch v102 b17(v96,v97,v98,v99) b18(v96,v97,v98)
block b17(v103:readbuf,v104:mutbuf,v105:mutbuf,v106:u64)
  v111:u64 = const() {"value":65536}
  v112:u64 = int.add.wrap(v111,v106)
  v113:usize = int.cast(v106) {"mode":"wrap"}
  v114:u8 = buffer.load(v103,v113)
  v115:u64 = int.cast(v114) {"mode":"wrap"}
  v116:usize = int.cast(v112) {"mode":"wrap"}
  v117:u8 = int.cast(v115) {"mode":"wrap"}
  _ = buffer.store(v105,v116,v117)
  v118:u64 = const() {"value":1}
  v119:u64 = int.add.wrap(v106,v118)
  jump b16(v103,v104,v105,v119)
block b18(v107:readbuf,v108:mutbuf,v109:mutbuf)
  v120:u64 = const() {"value":4096}
  v121:u64 = const() {"value":3544424528312617288}
  v122:u64 = call(v109,v120,v121) {"function":"qmodulec0_f40"}
  v123:u64 = const() {"value":8}
  v124:u64 = int.add.wrap(v120,v123)
  v125:u64 = const() {"value":67174400}
  v126:u64 = call(v109,v124,v125) {"function":"qmodulec0_f40"}
  v127:u64 = const() {"value":16}
  v128:u64 = int.add.wrap(v120,v127)
  v129:usize = buffer.len(v107)
  v130:u64 = int.cast(v129) {"mode":"wrap"}
  v131:u64 = call(v109,v128,v130) {"function":"qmodulec0_f40"}
  v132:u64 = const() {"value":24}
  v133:u64 = int.add.wrap(v120,v132)
  v134:u64 = const() {"value":65536}
  v135:u64 = call(v109,v133,v134) {"function":"qmodulec0_f40"}
  v136:u64 = call(v109) {"function":"qmoduleb0_f3"}
  v137:u64 = const() {"value":0}
  v138:bool = compare.eq(v136,v137)
  branch v138 b19(v107,v108,v109) b20(v107,v108,v109)
block b19(v139:readbuf,v140:mutbuf,v141:mutbuf)
  v147:u64 = call(v141) {"function":"qmodulec0_f38"}
  v148:u32 = int.cast(v147) {"mode":"wrap"}
  ret(v148)
block b20(v143:readbuf,v144:mutbuf,v145:mutbuf)
  v149:u64 = const() {"value":0}
  v150:u32 = call(v144,v145,v149,v149) {"function":"qmoduleb0_f1"}
  ret(v150)
block b21(v155:readbuf,v156:mutbuf,v157:mutbuf)
  v163:u64 = const() {"value":4096}
  v164:u64 = const() {"value":120}
  v165:u64 = int.add.wrap(v163,v164)
  v166:u64 = call(v157,v165) {"function":"qmodulec0_f41"}
  v167:u64 = const() {"value":2000}
  v168:bool = compare.eq(v166,v167)
  jump b22(v155,v156,v157,v168)
block b22(v159:readbuf,v160:mutbuf,v161:mutbuf,v162:bool)
  branch v162 b23(v159,v160,v161) b24(v159,v160,v161)
block b23(v169:readbuf,v170:mutbuf,v171:mutbuf)
  v175:u64 = call(v171) {"function":"qmodulec0_f38"}
  v176:u32 = int.cast(v175) {"mode":"wrap"}
  ret(v176)
block b24(v172:readbuf,v173:mutbuf,v174:mutbuf)
  v177:usize = buffer.len(v172)
  v178:u64 = int.cast(v177) {"mode":"wrap"}
  v179:u64 = const() {"value":96}
  v180:bool = compare.eq(v178,v179)
  branch v180 b25(v172,v173,v174) b26(v172,v173,v174)
block b25(v181:readbuf,v182:mutbuf,v183:mutbuf)
  v187:u64 = const() {"value":0}
  v188:u64 = call(v181,v187) {"function":"qmodulec0_f39"}
  v189:u64 = const() {"value":3544412433684711752}
  v190:bool = compare.ne(v188,v189)
  branch v190 b28(v181,v182,v183,v190) b27(v181,v182,v183)
block b26(v184:readbuf,v185:mutbuf,v186:mutbuf)
  v229:usize = buffer.len(v184)
  v230:u64 = int.cast(v229) {"mode":"wrap"}
  v231:u64 = const() {"value":32}
  v232:bool = compare.eq(v230,v231)
  branch v232 b33(v184,v185,v186) b34(v184,v185,v186)
block b27(v191:readbuf,v192:mutbuf,v193:mutbuf)
  v199:u64 = const() {"value":8}
  v200:u64 = call(v191,v199) {"function":"qmodulec0_f39"}
  v201:u64 = const() {"value":4096}
  v202:u64 = const() {"value":88}
  v203:u64 = int.add.wrap(v201,v202)
  v204:u64 = call(v193,v203) {"function":"qmodulec0_f41"}
  v205:bool = compare.ne(v200,v204)
  jump b28(v191,v192,v193,v205)
block b28(v195:readbuf,v196:mutbuf,v197:mutbuf,v198:bool)
  branch v198 b30(v195,v196,v197,v198) b29(v195,v196,v197)
block b29(v206:readbuf,v207:mutbuf,v208:mutbuf)
  v214:u64 = const() {"value":4096}
  v215:u64 = const() {"value":120}
  v216:u64 = int.add.wrap(v214,v215)
  v217:u64 = call(v208,v216) {"function":"qmodulec0_f41"}
  v218:u64 = const() {"value":22}
  v219:bool = compare.ne(v217,v218)
  jump b30(v206,v207,v208,v219)
block b30(v210:readbuf,v211:mutbuf,v212:mutbuf,v213:bool)
  branch v213 b31(v210,v211,v212) b32(v210,v211,v212)
block b31(v220:readbuf,v221:mutbuf,v222:mutbuf)
  v226:u64 = call(v222) {"function":"qmodulec0_f38"}
  v227:u32 = int.cast(v226) {"mode":"wrap"}
  ret(v227)
block b32(v223:readbuf,v224:mutbuf,v225:mutbuf)
  v228:u32 = call(v223,v224,v225) {"function":"qmoduleb0_f8"}
  ret(v228)
block b33(v233:readbuf,v234:mutbuf,v235:mutbuf)
  v239:u64 = const() {"value":8}
  v240:u64 = call(v233,v239) {"function":"qmodulec0_f39"}
  v241:u64 = const() {"value":4096}
  v242:u64 = const() {"value":88}
  v243:u64 = int.add.wrap(v241,v242)
  v244:u64 = call(v235,v243) {"function":"qmodulec0_f41"}
  v245:bool = compare.ne(v240,v244)
  branch v245 b35(v233,v234,v235) b36(v233,v234,v235)
block b34(v236:readbuf,v237:mutbuf,v238:mutbuf)
  v401:usize = buffer.len(v236)
  v402:u64 = int.cast(v401) {"mode":"wrap"}
  v403:u64 = const() {"value":134217728}
  v404:bool = compare.eq(v402,v403)
  branch v404 b58(v236,v237,v238) b59(v236,v237,v238)
block b35(v246:readbuf,v247:mutbuf,v248:mutbuf)
  v252:u64 = call(v248) {"function":"qmodulec0_f38"}
  v253:u32 = int.cast(v252) {"mode":"wrap"}
  ret(v253)
block b36(v249:readbuf,v250:mutbuf,v251:mutbuf)
  v254:u64 = const() {"value":0}
  v255:u64 = call(v249,v254) {"function":"qmodulec0_f39"}
  v256:u64 = const() {"value":3544410234661456200}
  v257:bool = compare.eq(v255,v256)
  branch v257 b37(v249,v250,v251) b38(v249,v250,v251)
block b37(v258:readbuf,v259:mutbuf,v260:mutbuf)
  v264:u64 = const() {"value":4096}
  v265:u64 = const() {"value":120}
  v266:u64 = int.add.wrap(v264,v265)
  v267:u64 = call(v260,v266) {"function":"qmodulec0_f41"}
  v268:u64 = const() {"value":10}
  v269:bool = compare.ne(v267,v268)
  branch v269 b40(v258,v259,v260,v269) b39(v258,v259,v260)
block b38(v261:readbuf,v262:mutbuf,v263:mutbuf)
  v304:u64 = const() {"value":0}
  v305:u64 = call(v261,v304) {"function":"qmodulec0_f39"}
  v306:u64 = const() {"value":3544404737103317320}
  v307:bool = compare.ne(v305,v306)
  branch v307 b46(v261,v262,v263,v307) b45(v261,v262,v263)
block b39(v270:readbuf,v271:mutbuf,v272:mutbuf)
  v278:u64 = const() {"value":16}
  v279:u64 = call(v270,v278) {"function":"qmodulec0_f39"}
  v280:u64 = const() {"value":0}
  v281:bool = compare.ne(v279,v280)
  jump b40(v270,v271,v272,v281)
block b40(v274:readbuf,v275:mutbuf,v276:mutbuf,v277:bool)
  branch v277 b42(v274,v275,v276,v277) b41(v274,v275,v276)
block b41(v282:readbuf,v283:mutbuf,v284:mutbuf)
  v290:u64 = const() {"value":24}
  v291:u64 = call(v282,v290) {"function":"qmodulec0_f39"}
  v292:u64 = const() {"value":0}
  v293:bool = compare.ne(v291,v292)
  jump b42(v282,v283,v284,v293)
block b42(v286:readbuf,v287:mutbuf,v288:mutbuf,v289:bool)
  branch v289 b43(v286,v287,v288) b44(v286,v287,v288)
block b43(v294:readbuf,v295:mutbuf,v296:mutbuf)
  v300:u64 = call(v296) {"function":"qmodulec0_f38"}
  v301:u32 = int.cast(v300) {"mode":"wrap"}
  ret(v301)
block b44(v297:readbuf,v298:mutbuf,v299:mutbuf)
  v302:u64 = const() {"value":999}
  v303:u32 = call(v298,v299,v302) {"function":"qmoduleb0_f2"}
  ret(v303)
block b45(v308:readbuf,v309:mutbuf,v310:mutbuf)
  v316:u64 = const() {"value":24}
  v317:u64 = call(v308,v316) {"function":"qmodulec0_f39"}
  v318:u64 = const() {"value":4096}
  v319:u64 = const() {"value":272}
  v320:u64 = int.add.wrap(v318,v319)
  v321:u64 = call(v310,v320) {"function":"qmodulec0_f41"}
  v322:bool = compare.ne(v317,v321)
  jump b46(v308,v309,v310,v322)
block b46(v312:readbuf,v313:mutbuf,v314:mutbuf,v315:bool)
  branch v315 b47(v312,v313,v314) b48(v312,v313,v314)
block b47(v323:readbuf,v324:mutbuf,v325:mutbuf)
  v329:u64 = call(v325) {"function":"qmodulec0_f38"}
  v330:u32 = int.cast(v329) {"mode":"wrap"}
  ret(v330)
block b48(v326:readbuf,v327:mutbuf,v328:mutbuf)
  v331:u64 = const() {"value":4096}
  v332:u64 = const() {"value":120}
  v333:u64 = int.add.wrap(v331,v332)
  v334:u64 = call(v328,v333) {"function":"qmodulec0_f41"}
  v335:u64 = const() {"value":11}
  v336:bool = compare.eq(v334,v335)
  branch v336 b49(v326,v327,v328,v334) b50(v326,v327,v328,v334,v336)
block b49(v337:readbuf,v338:mutbuf,v339:mutbuf,v340:u64)
  v347:u64 = const() {"value":16}
  v348:u64 = call(v337,v347) {"function":"qmodulec0_f39"}
  v349:u64 = const() {"value":1}
  v350:bool = compare.eq(v348,v349)
  jump b50(v337,v338,v339,v340,v350)
block b50(v342:readbuf,v343:mutbuf,v344:mutbuf,v345:u64,v346:bool)
  branch v346 b51(v342,v343,v344) b52(v342,v343,v344,v345)
block b51(v351:readbuf,v352:mutbuf,v353:mutbuf)
  v359:u64 = const() {"value":4096}
  v360:u64 = const() {"value":120}
  v361:u64 = int.add.wrap(v359,v360)
  v362:u64 = const() {"value":0}
  v363:u64 = call(v353,v361,v362) {"function":"qmodulec0_f40"}
  jump b57(v351,v352,v353)
block b52(v355:readbuf,v356:mutbuf,v357:mutbuf,v358:u64)
  v364:u64 = const() {"value":21}
  v365:bool = compare.eq(v358,v364)
  branch v365 b53(v355,v356,v357) b54(v355,v356,v357,v365)
block b53(v366:readbuf,v367:mutbuf,v368:mutbuf)
  v376:u64 = const() {"value":16}
  v377:u64 = call(v366,v376) {"function":"qmodulec0_f39"}
  v378:u64 = const() {"value":2}
  v379:bool = compare.eq(v377,v378)
  jump b54(v366,v367,v368,v379)
block b54(v371:readbuf,v372:mutbuf,v373:mutbuf,v375:bool)
  branch v375 b55(v371,v372,v373) b56(v371,v372,v373)
block b55(v380:readbuf,v381:mutbuf,v382:mutbuf)
  v388:u64 = const() {"value":4096}
  v389:u64 = const() {"value":120}
  v390:u64 = int.add.wrap(v388,v389)
  v391:u64 = const() {"value":10}
  v392:u64 = call(v382,v390,v391) {"function":"qmodulec0_f40"}
  jump b57(v380,v381,v382)
block b56(v384:readbuf,v385:mutbuf,v386:mutbuf)
  v393:u64 = call(v386) {"function":"qmodulec0_f38"}
  v394:u32 = int.cast(v393) {"mode":"wrap"}
  ret(v394)
block b57(v395:readbuf,v396:mutbuf,v397:mutbuf)
  v399:u64 = const() {"value":0}
  v400:u32 = call(v396,v397,v399,v399) {"function":"qmoduleb0_f1"}
  ret(v400)
block b58(v405:readbuf,v406:mutbuf,v407:mutbuf)
  v411:u64 = const() {"value":4096}
  v412:u64 = const() {"value":120}
  v413:u64 = int.add.wrap(v411,v412)
  v414:u64 = call(v407,v413) {"function":"qmodulec0_f41"}
  v415:u64 = const() {"value":0}
  v416:bool = compare.ne(v414,v415)
  branch v416 b61(v405,v406,v407,v416) b60(v405,v406,v407)
block b59(v408:readbuf,v409:mutbuf,v410:mutbuf)
  v452:usize = buffer.len(v408)
  v453:u64 = int.cast(v452) {"mode":"wrap"}
  v454:u64 = const() {"value":201326592}
  v455:bool = compare.eq(v453,v454)
  branch v455 b66(v408,v409,v410) b67(v408,v409,v410)
block b60(v417:readbuf,v418:mutbuf,v419:mutbuf)
  v425:u64 = const() {"value":100663296}
  v426:u64 = call(v417,v425) {"function":"qmodulec0_f39"}
  v427:u64 = const() {"value":3544424549871339848}
  v428:bool = compare.ne(v426,v427)
  jump b61(v417,v418,v419,v428)
block b61(v421:readbuf,v422:mutbuf,v423:mutbuf,v424:bool)
  branch v424 b63(v421,v422,v423,v424) b62(v421,v422,v423)
block b62(v429:readbuf,v430:mutbuf,v431:mutbuf)
  v437:u64 = const() {"value":100663296}
  v438:u64 = const() {"value":48}
  v439:u64 = int.add.wrap(v437,v438)
  v440:u64 = call(v429,v439) {"function":"qmodulec0_f39"}
  v441:u64 = const() {"value":1}
  v442:bool = compare.ne(v440,v441)
  jump b63(v429,v430,v431,v442)
block b63(v433:readbuf,v434:mutbuf,v435:mutbuf,v436:bool)
  branch v436 b64(v433,v434,v435) b65(v433,v434,v435)
block b64(v443:readbuf,v444:mutbuf,v445:mutbuf)
  v449:u64 = call(v445) {"function":"qmodulec0_f38"}
  v450:u32 = int.cast(v449) {"mode":"wrap"}
  ret(v450)
block b65(v446:readbuf,v447:mutbuf,v448:mutbuf)
  v451:u32 = call(v446,v447,v448) {"function":"qmoduleb0_f4"}
  ret(v451)
block b66(v456:readbuf,v457:mutbuf,v458:mutbuf)
  v462:u64 = const() {"value":4096}
  v463:u64 = const() {"value":120}
  v464:u64 = int.add.wrap(v462,v463)
  v465:u64 = call(v458,v464) {"function":"qmodulec0_f41"}
  v466:u64 = const() {"value":10}
  v467:bool = compare.ne(v465,v466)
  branch v467 b69(v456,v457,v458,v467) b68(v456,v457,v458)
block b67(v459:readbuf,v460:mutbuf,v461:mutbuf)
  v571:usize = buffer.len(v459)
  v572:u64 = int.cast(v571) {"mode":"wrap"}
  v573:u64 = const() {"value":2097152}
  v574:bool = compare.eq(v572,v573)
  branch v574 b84(v459,v460,v461) b85(v459,v460,v461)
block b68(v468:readbuf,v469:mutbuf,v470:mutbuf)
  v476:u64 = call(v468,v470) {"function":"qmoduleb0_f5"}
  v477:u64 = const() {"value":0}
  v478:bool = compare.eq(v476,v477)
  jump b69(v468,v469,v470,v478)
block b69(v472:readbuf,v473:mutbuf,v474:mutbuf,v475:bool)
  branch v475 b70(v472,v473,v474) b71(v472,v473,v474)
block b70(v479:readbuf,v480:mutbuf,v481:mutbuf)
  v485:u64 = call(v481) {"function":"qmodulec0_f38"}
  v486:u32 = int.cast(v485) {"mode":"wrap"}
  ret(v486)
block b71(v482:readbuf,v483:mutbuf,v484:mutbuf)
  v487:u64 = const() {"value":4096}
  v488:u64 = const() {"value":120}
  v489:u64 = int.add.wrap(v487,v488)
  v490:u64 = call(v482,v489) {"function":"qmodulec0_f39"}
  v491:u64 = const() {"value":212}
  v492:bool = compare.eq(v490,v491)
  branch v492 b72(v482,v483,v484) b73(v482,v483,v484,v492)
block b72(v493:readbuf,v494:mutbuf,v495:mutbuf)
  v501:u64 = const() {"value":4096}
  v502:u64 = const() {"value":312}
  v503:u64 = int.add.wrap(v501,v502)
  v504:u64 = call(v493,v503) {"function":"qmodulec0_f39"}
  v505:u64 = const() {"value":6}
  v506:bool = compare.eq(v504,v505)
  jump b73(v493,v494,v495,v506)
block b73(v497:readbuf,v498:mutbuf,v499:mutbuf,v500:bool)
  branch v500 b74(v497,v498,v499) b75(v497,v498,v499,v500)
block b74(v507:readbuf,v508:mutbuf,v509:mutbuf)
  v515:u64 = const() {"value":4096}
  v516:u64 = const() {"value":728}
  v517:u64 = int.add.wrap(v515,v516)
  v518:u64 = call(v507,v517) {"function":"qmodulec0_f39"}
  v519:u64 = const() {"value":0}
  v520:bool = compare.eq(v518,v519)
  jump b75(v507,v508,v509,v520)
block b75(v511:readbuf,v512:mutbuf,v513:mutbuf,v514:bool)
  branch v514 b76(v511,v512,v513) b77(v511,v512,v513)
block b76(v521:readbuf,v522:mutbuf,v523:mutbuf)
  v527:u32 = call(v521,v522,v523) {"function":"qmoduleb0_f6"}
  ret(v527)
block b77(v524:readbuf,v525:mutbuf,v526:mutbuf)
  v528:u64 = const() {"value":4096}
  v529:u64 = const() {"value":120}
  v530:u64 = int.add.wrap(v528,v529)
  v531:u64 = call(v524,v530) {"function":"qmodulec0_f39"}
  v532:u64 = const() {"value":2000}
  v533:bool = compare.eq(v531,v532)
  branch v533 b78(v524,v525,v526) b79(v524,v525,v526,v533)
block b78(v534:readbuf,v535:mutbuf,v536:mutbuf)
  v542:u64 = const() {"value":4096}
  v543:u64 = const() {"value":312}
  v544:u64 = int.add.wrap(v542,v543)
  v545:u64 = call(v534,v544) {"function":"qmodulec0_f39"}
  v546:u64 = const() {"value":0}
  v547:bool = compare.eq(v545,v546)
  jump b79(v534,v535,v536,v547)
block b79(v538:readbuf,v539:mutbuf,v540:mutbuf,v541:bool)
  branch v541 b80(v538,v539,v540) b81(v538,v539,v540,v541)
block b80(v548:readbuf,v549:mutbuf,v550:mutbuf)
  v556:u64 = const() {"value":4096}
  v557:u64 = const() {"value":728}
  v558:u64 = int.add.wrap(v556,v557)
  v559:u64 = call(v548,v558) {"function":"qmodulec0_f39"}
  v560:u64 = const() {"value":1}
  v561:bool = compare.eq(v559,v560)
  jump b81(v548,v549,v550,v561)
block b81(v552:readbuf,v553:mutbuf,v554:mutbuf,v555:bool)
  branch v555 b82(v552,v553,v554) b83(v552,v553,v554)
block b82(v562:readbuf,v563:mutbuf,v564:mutbuf)
  v568:u32 = call(v562,v563,v564) {"function":"qmoduleb0_f11"}
  ret(v568)
block b83(v565:readbuf,v566:mutbuf,v567:mutbuf)
  v569:u64 = call(v567) {"function":"qmodulec0_f38"}
  v570:u32 = int.cast(v569) {"mode":"wrap"}
  ret(v570)
block b84(v575:readbuf,v576:mutbuf,v577:mutbuf)
  v581:u64 = const() {"value":4096}
  v582:u64 = const() {"value":120}
  v583:u64 = int.add.wrap(v581,v582)
  v584:u64 = call(v577,v583) {"function":"qmodulec0_f41"}
  v585:u64 = const() {"value":20}
  v586:bool = compare.ne(v584,v585)
  branch v586 b86(v575,v576,v577) b87(v575,v576,v577)
block b85(v578:readbuf,v579:mutbuf,v580:mutbuf)
  v596:u64 = call(v580) {"function":"qmodulec0_f38"}
  v597:u32 = int.cast(v596) {"mode":"wrap"}
  ret(v597)
block b86(v587:readbuf,v588:mutbuf,v589:mutbuf)
  v593:u64 = call(v589) {"function":"qmodulec0_f38"}
  v594:u32 = int.cast(v593) {"mode":"wrap"}
  ret(v594)
block b87(v590:readbuf,v591:mutbuf,v592:mutbuf)
  v595:u32 = call(v590,v591,v592) {"function":"qmoduleb0_f7"}
  ret(v595)
end
fn qmoduleb0_f1(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":4096}
  v5:u64 = const() {"value":96}
  v6:u64 = int.add.wrap(v4,v5)
  v7:u64 = call(v1,v6) {"function":"qmodulec0_f41"}
  v8:u64 = const() {"value":0}
  v9:bool = compare.ne(v7,v8)
  branch v9 b1(v0,v1) b2(v0,v1,v2,v3)
block b1(v10:mutbuf,v11:mutbuf)
  v18:u64 = const() {"value":4294967281}
  v19:u32 = int.cast(v18) {"mode":"wrap"}
  ret(v19)
block b2(v14:mutbuf,v15:mutbuf,v16:u64,v17:u64)
  v20:u64 = const() {"value":0}
  v21:u64 = const() {"value":3544423428800989512}
  v22:u64 = call(v14,v20,v21) {"function":"qmodulec0_f40"}
  v23:u64 = const() {"value":8}
  v24:u64 = call(v14,v23,v16) {"function":"qmodulec0_f40"}
  v25:u64 = const() {"value":16}
  v26:u64 = const() {"value":4096}
  v27:u64 = const() {"value":112}
  v28:u64 = int.add.wrap(v26,v27)
  v29:u64 = call(v15,v28) {"function":"qmodulec0_f41"}
  v30:u64 = call(v14,v25,v29) {"function":"qmodulec0_f40"}
  v31:u64 = const() {"value":24}
  v32:u64 = const() {"value":120}
  v33:u64 = int.add.wrap(v26,v32)
  v34:u64 = call(v15,v33) {"function":"qmodulec0_f41"}
  v35:u64 = call(v14,v31,v34) {"function":"qmodulec0_f40"}
  v36:u64 = const() {"value":32}
  v37:u64 = const() {"value":88}
  v38:u64 = int.add.wrap(v26,v37)
  v39:u64 = call(v15,v38) {"function":"qmodulec0_f41"}
  v40:u64 = call(v14,v36,v39) {"function":"qmodulec0_f40"}
  v41:u64 = const() {"value":40}
  v42:u64 = call(v14,v41,v17) {"function":"qmodulec0_f40"}
  v43:u64 = const() {"value":48}
  v44:u64 = const() {"value":160}
  v45:u64 = int.add.wrap(v26,v44)
  v46:u64 = call(v15,v45) {"function":"qmodulec0_f41"}
  v47:u64 = call(v14,v43,v46) {"function":"qmodulec0_f40"}
  v48:u64 = const() {"value":56}
  v49:u64 = const() {"value":216}
  v50:u64 = int.add.wrap(v26,v49)
  v51:u64 = call(v15,v50) {"function":"qmodulec0_f41"}
  v52:u64 = call(v14,v48,v51) {"function":"qmodulec0_f40"}
  v53:u64 = const() {"value":64}
  v54:u32 = int.cast(v53) {"mode":"wrap"}
  ret(v54)
end
fn qmoduleb0_f2(v0:mutbuf,v1:mutbuf,v2:u64) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":4096}
  v4:u64 = const() {"value":112}
  v5:u64 = int.add.wrap(v3,v4)
  v6:u64 = call(v1,v5,v2) {"function":"qmodulec0_f40"}
  v7:u64 = const() {"value":120}
  v8:u64 = int.add.wrap(v3,v7)
  v9:u64 = const() {"value":2000}
  v10:u64 = call(v1,v8,v9) {"function":"qmodulec0_f40"}
  v11:u64 = const() {"value":1}
  v12:u64 = const() {"value":0}
  v13:u32 = call(v0,v1,v11,v12) {"function":"qmoduleb0_f1"}
  ret(v13)
end
fn qmoduleb0_f3(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":65536}
  v2:u64 = call(v0,v1) {"function":"qmodulec0_f19"}
  v3:u64 = const() {"value":5}
  v4:bool = compare.ne(v2,v3)
  branch v4 b2(v0,v1,v4) b1(v0,v1)
block b1(v5:mutbuf,v6:u64)
  v11:u64 = call(v5,v6) {"function":"qmodulec0_f21"}
  v12:u64 = const() {"value":6}
  v13:bool = compare.ne(v11,v12)
  jump b2(v5,v6,v13)
block b2(v8:mutbuf,v9:u64,v10:bool)
  branch v10 b3(v8) b4(v8,v9)
block b3(v14:mutbuf)
  v18:u64 = const() {"value":0}
  ret(v18)
block b4(v16:mutbuf,v17:u64)
  v19:u64 = const() {"value":0}
  v20:u64 = call(v16,v17,v19) {"function":"qmodulec0_f23"}
  v21:u64 = const() {"value":1}
  v22:u64 = call(v16,v17,v21) {"function":"qmodulec0_f23"}
  v23:u64 = const() {"value":2}
  v24:u64 = call(v16,v17,v23) {"function":"qmodulec0_f23"}
  v25:u64 = call(v16,v24) {"function":"qmodulea0_f25"}
  v26:bool = compare.ne(v25,v19)
  branch v26 b6(v16,v17,v20,v22,v26) b5(v16,v17,v20,v22)
block b5(v27:mutbuf,v28:u64,v29:u64,v30:u64)
  v37:u64 = const() {"value":3}
  v38:u64 = call(v27,v28,v37) {"function":"qmodulec0_f23"}
  v39:u64 = call(v27,v38) {"function":"qmodulea0_f25"}
  v40:u64 = const() {"value":0}
  v41:bool = compare.ne(v39,v40)
  jump b6(v27,v28,v29,v30,v41)
block b6(v32:mutbuf,v33:u64,v34:u64,v35:u64,v36:bool)
  branch v36 b7(v32) b8(v32,v33,v34,v35)
block b7(v42:mutbuf)
  v50:u64 = const() {"value":0}
  ret(v50)
block b8(v46:mutbuf,v47:u64,v48:u64,v49:u64)
  v51:u64 = const() {"value":4}
  v52:u64 = call(v46,v47,v51) {"function":"qmodulec0_f23"}
  v53:u64 = const() {"value":5}
  v54:u64 = call(v46,v47,v53) {"function":"qmodulec0_f23"}
  v55:u64 = call(v46,v52) {"function":"qmodulec0_f19"}
  v56:bool = compare.ne(v55,v53)
  branch v56 b10(v46,v48,v49,v54,v56) b9(v46,v48,v49,v52,v54)
block b9(v57:mutbuf,v59:u64,v60:u64,v61:u64,v62:u64)
  v71:u64 = call(v57,v61) {"function":"qmodulec0_f21"}
  v72:u64 = const() {"value":0}
  v73:bool = compare.ne(v71,v72)
  jump b10(v57,v59,v60,v62,v73)
block b10(v64:mutbuf,v66:u64,v67:u64,v69:u64,v70:bool)
  branch v70 b12(v64,v66,v67,v69,v70) b11(v64,v66,v67,v69)
block b11(v74:mutbuf,v76:u64,v77:u64,v79:u64)
  v88:u64 = call(v74,v79) {"function":"qmodulec0_f19"}
  v89:u64 = const() {"value":5}
  v90:bool = compare.ne(v88,v89)
  jump b12(v74,v76,v77,v79,v90)
block b12(v81:mutbuf,v83:u64,v84:u64,v86:u64,v87:bool)
  branch v87 b14(v81,v83,v84,v87) b13(v81,v83,v84,v86)
block b13(v91:mutbuf,v93:u64,v94:u64,v96:u64)
  v105:u64 = call(v91,v96) {"function":"qmodulec0_f21"}
  v106:u64 = const() {"value":0}
  v107:bool = compare.ne(v105,v106)
  jump b14(v91,v93,v94,v107)
block b14(v98:mutbuf,v100:u64,v101:u64,v104:bool)
  branch v104 b15(v98) b16(v98,v100,v101)
block b15(v108:mutbuf)
  v120:u64 = const() {"value":0}
  ret(v120)
block b16(v114:mutbuf,v116:u64,v117:u64)
  v121:u64 = const() {"value":4}
  v122:u64 = call(v114,v116,v121) {"function":"qmoduleb0_f23"}
  v123:u64 = call(v114,v122) {"function":"qmodulec0_f21"}
  v124:u64 = const() {"value":1}
  v125:u64 = call(v114,v116,v124) {"function":"qmoduleb0_f23"}
  v126:u64 = call(v114,v125) {"function":"qmodulec0_f35"}
  v127:u64 = const() {"value":0}
  v128:bool = compare.eq(v126,v127)
  branch v128 b18(v114,v116,v117,v122,v123,v126,v128) b17(v114,v116,v117,v122,v123,v126)
block b17(v129:mutbuf,v131:u64,v132:u64,v135:u64,v136:u64,v137:u64)
  v149:u64 = call(v129,v135) {"function":"qmodulec0_f19"}
  v150:u64 = const() {"value":5}
  v151:bool = compare.ne(v149,v150)
  jump b18(v129,v131,v132,v135,v136,v137,v151)
block b18(v139:mutbuf,v141:u64,v142:u64,v145:u64,v146:u64,v147:u64,v148:bool)
  branch v148 b20(v139,v141,v142,v145,v146,v147,v148) b19(v139,v141,v142,v145,v146,v147)
block b19(v152:mutbuf,v154:u64,v155:u64,v158:u64,v159:u64,v160:u64)
  v172:u64 = const() {"value":0}
  v173:bool = compare.eq(v159,v172)
  jump b20(v152,v154,v155,v158,v159,v160,v173)
block b20(v162:mutbuf,v164:u64,v165:u64,v168:u64,v169:u64,v170:u64,v171:bool)
  branch v171 b22(v162,v164,v165,v168,v169,v170,v171) b21(v162,v164,v165,v168,v169,v170)
block b21(v174:mutbuf,v176:u64,v177:u64,v180:u64,v181:u64,v182:u64)
  v194:u64 = const() {"value":1024}
  v195:bool = compare.gt(v181,v194)
  jump b22(v174,v176,v177,v180,v181,v182,v195)
block b22(v184:mutbuf,v186:u64,v187:u64,v190:u64,v191:u64,v192:u64,v193:bool)
  branch v193 b23(v184) b24(v184,v186,v187,v190,v191,v192)
block b23(v196:mutbuf)
  v214:u64 = const() {"value":0}
  ret(v214)
block b24(v205:mutbuf,v207:u64,v208:u64,v211:u64,v212:u64,v213:u64)
  v215:u64 = call(v205,v208) {"function":"qmodulec0_f19"}
  v216:u64 = const() {"value":5}
  v217:bool = compare.ne(v215,v216)
  branch v217 b26(v205,v207,v208,v211,v212,v213,v217) b25(v205,v207,v208,v211,v212,v213)
block b25(v218:mutbuf,v220:u64,v221:u64,v224:u64,v225:u64,v226:u64)
  v238:u64 = call(v218,v221) {"function":"qmodulec0_f21"}
  v239:bool = compare.ne(v238,v225)
  jump b26(v218,v220,v221,v224,v225,v226,v239)
block b26(v228:mutbuf,v230:u64,v231:u64,v234:u64,v235:u64,v236:u64,v237:bool)
  branch v237 b27(v228) b28(v228,v230,v231,v234,v235,v236)
block b27(v240:mutbuf)
  v258:u64 = const() {"value":0}
  ret(v258)
block b28(v249:mutbuf,v251:u64,v252:u64,v255:u64,v256:u64,v257:u64)
  v259:u64 = const() {"value":4096}
  v260:u64 = const() {"value":128}
  v261:u64 = int.add.wrap(v259,v260)
  v262:u64 = call(v249,v261,v251) {"function":"qmodulec0_f40"}
  v263:u64 = const() {"value":136}
  v264:u64 = int.add.wrap(v259,v263)
  v265:u64 = call(v249,v264,v252) {"function":"qmodulec0_f40"}
  v266:u64 = const() {"value":144}
  v267:u64 = int.add.wrap(v259,v266)
  v268:u64 = call(v249,v267,v255) {"function":"qmodulec0_f40"}
  v269:u64 = const() {"value":152}
  v270:u64 = int.add.wrap(v259,v269)
  v271:u64 = const() {"value":24}
  v272:u64 = int.add.wrap(v255,v271)
  v273:u64 = call(v249,v270,v272) {"function":"qmodulec0_f40"}
  v274:u64 = const() {"value":168}
  v275:u64 = int.add.wrap(v259,v274)
  v276:u64 = call(v249,v275,v256) {"function":"qmodulec0_f40"}
  v277:u64 = const() {"value":176}
  v278:u64 = int.add.wrap(v259,v277)
  v279:u64 = int.add.wrap(v252,v271)
  v280:u64 = call(v249,v278,v279) {"function":"qmodulec0_f40"}
  v281:u64 = const() {"value":184}
  v282:u64 = int.add.wrap(v259,v281)
  v283:u64 = call(v249,v282,v257) {"function":"qmodulec0_f40"}
  v284:u64 = const() {"value":200}
  v285:u64 = int.add.wrap(v259,v284)
  v286:u64 = call(v249) {"function":"qmoduleb0_f39"}
  v287:u64 = call(v249,v285,v286) {"function":"qmodulec0_f40"}
  v288:u64 = const() {"value":208}
  v289:u64 = int.add.wrap(v259,v288)
  v290:u64 = call(v249) {"function":"qmoduleb0_f39"}
  v291:u64 = call(v249,v289,v290) {"function":"qmodulec0_f40"}
  v292:u64 = const() {"value":232}
  v293:u64 = int.add.wrap(v259,v292)
  v294:u64 = const() {"value":720}
  v295:u64 = int.mul.wrap(v294,v271)
  v296:u64 = call(v249,v295) {"function":"qmoduleb0_f35"}
  v297:u64 = call(v249,v293,v296) {"function":"qmodulec0_f40"}
  v298:u64 = const() {"value":296}
  v299:u64 = int.add.wrap(v259,v298)
  v300:u64 = const() {"value":8}
  v301:u64 = int.mul.wrap(v256,v300)
  v302:u64 = call(v249,v301) {"function":"qmoduleb0_f35"}
  v303:u64 = call(v249,v299,v302) {"function":"qmodulec0_f40"}
  v304:u64 = const() {"value":1}
  ret(v304)
end
fn qmoduleb0_f4(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:u64 = const() {"value":4096}
  v4:u64 = const() {"value":160}
  v5:u64 = int.add.wrap(v3,v4)
  v6:u64 = call(v2,v5) {"function":"qmodulec0_f41"}
  v7:u64 = const() {"value":168}
  v8:u64 = int.add.wrap(v3,v7)
  v9:u64 = call(v2,v8) {"function":"qmodulec0_f41"}
  v10:bool = compare.eq(v6,v9)
  branch v10 b1(v0,v1,v2) b2(v0,v1,v2)
block b1(v11:readbuf,v12:mutbuf,v13:mutbuf)
  v17:u32 = call(v11,v12,v13) {"function":"qmoduleb0_f15"}
  ret(v17)
block b2(v14:readbuf,v15:mutbuf,v16:mutbuf)
  v18:u64 = const() {"value":4096}
  v19:u64 = const() {"value":152}
  v20:u64 = int.add.wrap(v18,v19)
  v21:u64 = call(v16,v20) {"function":"qmodulec0_f41"}
  v22:u64 = const() {"value":176}
  v23:u64 = int.add.wrap(v18,v22)
  v24:u64 = call(v16,v23) {"function":"qmodulec0_f41"}
  v25:u64 = call(v16,v24) {"function":"qmodulec0_f19"}
  v26:u64 = const() {"value":5}
  v27:bool = compare.ne(v25,v26)
  branch v27 b4(v14,v15,v16,v21,v24,v27) b3(v14,v15,v16,v21,v24)
block b3(v28:readbuf,v29:mutbuf,v30:mutbuf,v31:u64,v32:u64)
  v40:u64 = call(v30,v32) {"function":"qmodulec0_f21"}
  v41:u64 = const() {"value":3}
  v42:bool = compare.ne(v40,v41)
  jump b4(v28,v29,v30,v31,v32,v42)
block b4(v34:readbuf,v35:mutbuf,v36:mutbuf,v37:u64,v38:u64,v39:bool)
  branch v39 b5(v34,v35,v36) b6(v34,v35,v36,v37,v38)
block b5(v43:readbuf,v44:mutbuf,v45:mutbuf)
  v53:u64 = call(v45) {"function":"qmodulec0_f38"}
  v54:u32 = int.cast(v53) {"mode":"wrap"}
  ret(v54)
block b6(v48:readbuf,v49:mutbuf,v50:mutbuf,v51:u64,v52:u64)
  v55:u64 = const() {"value":8}
  v56:u64 = call(v50,v51,v55) {"function":"qmoduleb0_f23"}
  v57:u64 = const() {"value":0}
  v58:u64 = call(v50,v52,v57) {"function":"qmodulec0_f23"}
  v59:u64 = call(v50,v56,v58) {"function":"qmodulec0_f28"}
  v60:bool = compare.eq(v59,v57)
  branch v60 b7(v48,v49,v50) b8(v48,v49,v50,v51)
block b7(v61:readbuf,v62:mutbuf,v63:mutbuf)
  v71:u64 = call(v63) {"function":"qmodulec0_f38"}
  v72:u32 = int.cast(v71) {"mode":"wrap"}
  ret(v72)
block b8(v66:readbuf,v67:mutbuf,v68:mutbuf,v69:u64)
  v73:u64 = call(v68) {"function":"qmoduleb0_f39"}
  v74:u64 = const() {"value":1}
  v75:u64 = call(v68,v74) {"function":"qmoduleb0_f38"}
  v76:u64 = call(v68,v73,v75) {"function":"qmoduleb0_f42"}
  v77:u64 = call(v68,v69) {"function":"qmoduleb0_f37"}
  v78:u64 = call(v68,v73,v77) {"function":"qmoduleb0_f42"}
  v79:u64 = const() {"value":4096}
  v80:u64 = const() {"value":88}
  v81:u64 = int.add.wrap(v79,v80)
  v82:u64 = call(v68,v81) {"function":"qmodulec0_f41"}
  v83:u64 = int.add.wrap(v82,v74)
  v84:u64 = call(v68,v81,v83) {"function":"qmodulec0_f40"}
  v85:u64 = const() {"value":120}
  v86:u64 = int.add.wrap(v79,v85)
  v87:u64 = const() {"value":10}
  v88:u64 = call(v68,v86,v87) {"function":"qmodulec0_f40"}
  v89:u64 = const() {"value":224}
  v90:u64 = int.add.wrap(v79,v89)
  v91:u64 = const() {"value":216}
  v92:u64 = int.add.wrap(v79,v91)
  v93:u64 = call(v68,v92) {"function":"qmodulec0_f41"}
  v94:u64 = call(v68,v90,v93) {"function":"qmodulec0_f40"}
  v95:u64 = call(v68,v73,v74) {"function":"qmodulec0_f51"}
  v96:u64 = const() {"value":2}
  v97:u64 = const() {"value":0}
  v98:u32 = call(v67,v68,v96,v97) {"function":"qmoduleb0_f1"}
  ret(v98)
end
fn qmoduleb0_f5(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":4096}
  v3:u64 = call(v0,v2) {"function":"qmodulec0_f39"}
  v4:u64 = const() {"value":3544424502391818568}
  v5:bool = compare.ne(v3,v4)
  branch v5 b2(v0,v1,v5) b1(v0,v1)
block b1(v6:readbuf,v7:mutbuf)
  v12:u64 = const() {"value":4096}
  v13:u64 = const() {"value":96}
  v14:u64 = int.add.wrap(v12,v13)
  v15:u64 = call(v6,v14) {"function":"qmodulec0_f39"}
  v16:u64 = const() {"value":0}
  v17:bool = compare.ne(v15,v16)
  jump b2(v6,v7,v17)
block b2(v9:readbuf,v10:mutbuf,v11:bool)
  branch v11 b4(v9,v10,v11) b3(v9,v10)
block b3(v18:readbuf,v19:mutbuf)
  v24:u64 = const() {"value":4096}
  v25:u64 = const() {"value":112}
  v26:u64 = int.add.wrap(v24,v25)
  v27:u64 = call(v18,v26) {"function":"qmodulec0_f39"}
  v28:u64 = const() {"value":0}
  v29:bool = compare.ne(v27,v28)
  jump b4(v18,v19,v29)
block b4(v21:readbuf,v22:mutbuf,v23:bool)
  branch v23 b5(v21,v22) b6(v21,v22)
block b5(v30:readbuf,v31:mutbuf)
  v34:u64 = const() {"value":0}
  ret(v34)
block b6(v32:readbuf,v33:mutbuf)
  v35:u64 = const() {"value":4096}
  v36:u64 = const() {"value":280}
  v37:u64 = int.add.wrap(v35,v36)
  v38:u64 = call(v32,v37) {"function":"qmodulec0_f39"}
  v39:u64 = const() {"value":160}
  v40:u64 = int.add.wrap(v35,v39)
  v41:u64 = call(v33,v40) {"function":"qmodulec0_f41"}
  v42:bool = compare.ne(v38,v41)
  branch v42 b8(v32,v33,v42) b7(v32,v33)
block b7(v43:readbuf,v44:mutbuf)
  v49:u64 = const() {"value":4096}
  v50:u64 = const() {"value":16}
  v51:u64 = int.add.wrap(v49,v50)
  v52:u64 = call(v43,v51) {"function":"qmodulec0_f39"}
  v53:bool = compare.lt(v52,v50)
  jump b8(v43,v44,v53)
block b8(v46:readbuf,v47:mutbuf,v48:bool)
  branch v48 b10(v46,v47,v48) b9(v46,v47)
block b9(v54:readbuf,v55:mutbuf)
  v60:u64 = const() {"value":4096}
  v61:u64 = const() {"value":16}
  v62:u64 = int.add.wrap(v60,v61)
  v63:u64 = call(v54,v62) {"function":"qmodulec0_f39"}
  v64:u64 = const() {"value":67108864}
  v65:bool = compare.gt(v63,v64)
  jump b10(v54,v55,v65)
block b10(v57:readbuf,v58:mutbuf,v59:bool)
  branch v59 b11(v57,v58) b12(v57,v58)
block b11(v66:readbuf,v67:mutbuf)
  v70:u64 = const() {"value":0}
  ret(v70)
block b12(v68:readbuf,v69:mutbuf)
  v71:u64 = const() {"value":4096}
  v72:u64 = const() {"value":352}
  v73:u64 = int.add.wrap(v71,v72)
  v74:u64 = call(v68,v73) {"function":"qmodulec0_f39"}
  v75:u64 = const() {"value":65536}
  v76:bool = compare.lt(v74,v75)
  branch v76 b14(v68,v69,v74,v76) b13(v68,v69,v74)
block b13(v77:readbuf,v78:mutbuf,v79:u64)
  v85:u64 = const() {"value":65536}
  v86:u64 = const() {"value":4096}
  v87:u64 = const() {"value":16}
  v88:u64 = int.add.wrap(v86,v87)
  v89:u64 = call(v77,v88) {"function":"qmodulec0_f39"}
  v90:u64 = int.add.wrap(v85,v89)
  v91:u64 = int.sub.wrap(v90,v87)
  v92:bool = compare.gt(v79,v91)
  jump b14(v77,v78,v79,v92)
block b14(v81:readbuf,v82:mutbuf,v83:u64,v84:bool)
  branch v84 b15(v81,v82) b16(v81,v82,v83)
block b15(v93:readbuf,v94:mutbuf)
  v99:u64 = const() {"value":0}
  ret(v99)
block b16(v96:readbuf,v97:mutbuf,v98:u64)
  v100:u64 = const() {"value":8}
  v101:u64 = int.add.wrap(v98,v100)
  v102:u64 = call(v96,v101) {"function":"qmodulec0_f39"}
  v103:u64 = const() {"value":65536}
  v104:u64 = const() {"value":4096}
  v105:u64 = const() {"value":16}
  v106:u64 = int.add.wrap(v104,v105)
  v107:u64 = call(v96,v106) {"function":"qmodulec0_f39"}
  v108:u64 = int.add.wrap(v103,v107)
  v109:u64 = int.sub.wrap(v108,v98)
  v110:u64 = int.sub.wrap(v109,v105)
  v111:bool = compare.gt(v102,v110)
  branch v111 b17(v96,v97) b18(v96,v97,v98)
block b17(v112:readbuf,v113:mutbuf)
  v118:u64 = const() {"value":0}
  ret(v118)
block b18(v115:readbuf,v116:mutbuf,v117:u64)
  v119:u64 = const() {"value":16}
  v120:u64 = const() {"value":8}
  v121:u64 = int.add.wrap(v117,v120)
  v122:u64 = call(v115,v121) {"function":"qmodulec0_f39"}
  v123:u64 = int.add.wrap(v119,v122)
  v124:u64 = const() {"value":4096}
  v125:u64 = const() {"value":128}
  v126:u64 = int.add.wrap(v124,v125)
  v127:u64 = call(v116,v126) {"function":"qmodulec0_f41"}
  v128:u64 = call(v116,v127) {"function":"qmodulec0_f20"}
  v129:u64 = int.add.wrap(v119,v128)
  v130:bool = compare.ne(v123,v129)
  branch v130 b20(v115,v116,v117,v123,v127,v130) b19(v115,v116,v117,v123,v127)
block b19(v131:readbuf,v132:mutbuf,v133:u64,v134:u64,v135:u64)
  v143:u64 = const() {"value":65536}
  v144:u64 = const() {"value":4096}
  v145:u64 = const() {"value":16}
  v146:u64 = int.add.wrap(v144,v145)
  v147:u64 = call(v131,v146) {"function":"qmodulec0_f39"}
  v148:u64 = int.add.wrap(v143,v147)
  v149:u64 = int.sub.wrap(v148,v133)
  v150:bool = compare.gt(v134,v149)
  jump b20(v131,v132,v133,v134,v135,v150)
block b20(v137:readbuf,v138:mutbuf,v139:u64,v140:u64,v141:u64,v142:bool)
  branch v142 b21(v137,v138) b22(v137,v138,v139,v140,v141)
block b21(v151:readbuf,v152:mutbuf)
  v161:u64 = const() {"value":0}
  ret(v161)
block b22(v156:readbuf,v157:mutbuf,v158:u64,v159:u64,v160:u64)
  v162:u64 = const() {"value":4096}
  v163:u64 = const() {"value":288}
  v164:u64 = int.add.wrap(v162,v163)
  v165:u64 = call(v157,v164) {"function":"qmodulec0_f41"}
  v166:u64 = const() {"value":0}
  v167:bool = compare.eq(v165,v166)
  branch v167 b23(v156,v157,v158,v159,v160) b24(v156,v157,v158)
block b23(v168:readbuf,v169:mutbuf,v170:u64,v171:u64,v172:u64)
  v178:u64 = const() {"value":0}
  jump b25(v168,v169,v170,v171,v172,v178)
block b24(v173:readbuf,v174:mutbuf,v175:u64)
  v236:u64 = const() {"value":4096}
  v237:u64 = const() {"value":312}
  v238:u64 = int.add.wrap(v236,v237)
  v239:u64 = call(v174,v238) {"function":"qmodulec0_f41"}
  v240:bool = compare.ne(v175,v239)
  branch v240 b31(v173,v174,v240) b30(v173,v174)
block b25(v179:readbuf,v180:mutbuf,v181:u64,v182:u64,v183:u64,v184:u64)
  v185:bool = compare.lt(v184,v182)
  branch v185 b26(v179,v180,v181,v182,v183,v184) b27(v179,v180,v181)
block b26(v186:readbuf,v187:mutbuf,v188:u64,v189:u64,v190:u64,v191:u64)
  v198:u64 = int.add.wrap(v188,v191)
  v199:usize = int.cast(v198) {"mode":"wrap"}
  v200:u8 = buffer.load(v186,v199)
  v201:u64 = int.cast(v200) {"mode":"wrap"}
  v202:u64 = int.add.wrap(v190,v191)
  v203:usize = int.cast(v202) {"mode":"wrap"}
  v204:u8 = buffer.load(v187,v203)
  v205:u64 = int.cast(v204) {"mode":"wrap"}
  v206:bool = compare.ne(v201,v205)
  branch v206 b28(v186,v187) b29(v186,v187,v188,v189,v190,v191)
block b27(v192:readbuf,v193:mutbuf,v194:u64)
  v222:u64 = const() {"value":4096}
  v223:u64 = const() {"value":288}
  v224:u64 = int.add.wrap(v222,v223)
  v225:u64 = const() {"value":1}
  v226:u64 = call(v193,v224,v225) {"function":"qmodulec0_f40"}
  v227:u64 = const() {"value":312}
  v228:u64 = int.add.wrap(v222,v227)
  v229:u64 = call(v193,v228,v194) {"function":"qmodulec0_f40"}
  v230:u64 = const() {"value":320}
  v231:u64 = int.add.wrap(v222,v230)
  v232:u64 = const() {"value":16}
  v233:u64 = int.add.wrap(v222,v232)
  v234:u64 = call(v192,v233) {"function":"qmodulec0_f39"}
  v235:u64 = call(v193,v231,v234) {"function":"qmodulec0_f40"}
  jump b34(v192,v193)
block b28(v207:readbuf,v208:mutbuf)
  v219:u64 = const() {"value":0}
  ret(v219)
block b29(v213:readbuf,v214:mutbuf,v215:u64,v216:u64,v217:u64,v218:u64)
  v220:u64 = const() {"value":1}
  v221:u64 = int.add.wrap(v218,v220)
  jump b25(v213,v214,v215,v216,v217,v221)
block b30(v241:readbuf,v242:mutbuf)
  v253:u64 = const() {"value":4096}
  v254:u64 = const() {"value":16}
  v255:u64 = int.add.wrap(v253,v254)
  v256:u64 = call(v241,v255) {"function":"qmodulec0_f39"}
  v257:u64 = const() {"value":320}
  v258:u64 = int.add.wrap(v253,v257)
  v259:u64 = call(v242,v258) {"function":"qmodulec0_f41"}
  v260:bool = compare.ne(v256,v259)
  jump b31(v241,v242,v260)
block b31(v247:readbuf,v248:mutbuf,v252:bool)
  branch v252 b32(v247,v248) b34(v247,v248)
block b32(v261:readbuf,v262:mutbuf)
  v271:u64 = const() {"value":0}
  ret(v271)
block b34(v272:readbuf,v273:mutbuf)
  v277:u64 = const() {"value":1}
  ret(v277)
end
fn qmoduleb0_f6(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:u64 = const() {"value":4096}
  v4:u64 = const() {"value":88}
  v5:u64 = int.add.wrap(v3,v4)
  v6:u64 = call(v0,v5) {"function":"qmodulec0_f39"}
  v7:u64 = const() {"value":640}
  v8:u64 = int.add.wrap(v3,v7)
  v9:u64 = call(v0,v8) {"function":"qmodulec0_f39"}
  v10:u64 = const() {"value":256}
  v11:u64 = int.add.wrap(v3,v10)
  v12:u64 = call(v2,v11) {"function":"qmodulec0_f41"}
  v13:bool = compare.le(v6,v12)
  branch v13 b2(v0,v1,v2,v6,v9,v13) b1(v0,v1,v2,v6,v9)
block b1(v14:readbuf,v15:mutbuf,v16:mutbuf,v17:u64,v18:u64)
  v26:u64 = const() {"value":4096}
  v27:u64 = const() {"value":72}
  v28:u64 = int.add.wrap(v26,v27)
  v29:u64 = call(v14,v28) {"function":"qmodulec0_f39"}
  v30:bool = compare.ne(v18,v29)
  jump b2(v14,v15,v16,v17,v18,v30)
block b2(v20:readbuf,v21:mutbuf,v22:mutbuf,v23:u64,v24:u64,v25:bool)
  branch v25 b4(v20,v21,v22,v23,v24,v25) b3(v20,v21,v22,v23,v24)
block b3(v31:readbuf,v32:mutbuf,v33:mutbuf,v34:u64,v35:u64)
  v43:u64 = const() {"value":4096}
  v44:u64 = const() {"value":264}
  v45:u64 = int.add.wrap(v43,v44)
  v46:u64 = call(v33,v45) {"function":"qmodulec0_f41"}
  v47:bool = compare.lt(v35,v46)
  jump b4(v31,v32,v33,v34,v35,v47)
block b4(v37:readbuf,v38:mutbuf,v39:mutbuf,v40:u64,v41:u64,v42:bool)
  branch v42 b6(v37,v38,v39,v40,v41,v42) b5(v37,v38,v39,v40,v41)
block b5(v48:readbuf,v49:mutbuf,v50:mutbuf,v51:u64,v52:u64)
  v60:u64 = const() {"value":8192}
  v61:bool = compare.gt(v52,v60)
  jump b6(v48,v49,v50,v51,v52,v61)
block b6(v54:readbuf,v55:mutbuf,v56:mutbuf,v57:u64,v58:u64,v59:bool)
  branch v59 b7(v54,v55,v56) b8(v54,v55,v56,v57,v58)
block b7(v62:readbuf,v63:mutbuf,v64:mutbuf)
  v72:u64 = call(v64) {"function":"qmodulec0_f38"}
  v73:u32 = int.cast(v72) {"mode":"wrap"}
  ret(v73)
block b8(v67:readbuf,v68:mutbuf,v69:mutbuf,v70:u64,v71:u64)
  v74:u64 = const() {"value":4096}
  v75:u64 = const() {"value":240}
  v76:u64 = int.add.wrap(v74,v75)
  v77:u64 = call(v69,v76,v70) {"function":"qmodulec0_f40"}
  v78:u64 = const() {"value":248}
  v79:u64 = int.add.wrap(v74,v78)
  v80:u64 = call(v69,v79,v71) {"function":"qmodulec0_f40"}
  v81:u64 = const() {"value":256}
  v82:u64 = int.add.wrap(v74,v81)
  v83:u64 = call(v69,v82,v70) {"function":"qmodulec0_f40"}
  v84:u64 = const() {"value":120}
  v85:u64 = int.add.wrap(v74,v84)
  v86:u64 = const() {"value":20}
  v87:u64 = call(v69,v85,v86) {"function":"qmodulec0_f40"}
  v88:u64 = const() {"value":3}
  v89:u64 = const() {"value":0}
  v90:u32 = call(v68,v69,v88,v89) {"function":"qmoduleb0_f1"}
  ret(v90)
end
fn qmoduleb0_f7(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:u64 = const() {"value":4096}
  v4:u64 = const() {"value":8}
  v5:u64 = int.add.wrap(v3,v4)
  v6:u64 = call(v0,v5) {"function":"qmodulec0_f39"}
  v7:u64 = call(v0,v3) {"function":"qmodulec0_f39"}
  v8:u64 = const() {"value":248}
  v9:u64 = int.add.wrap(v3,v8)
  v10:u64 = call(v2,v9) {"function":"qmodulec0_f41"}
  v11:u64 = const() {"value":56}
  v12:u64 = int.add.wrap(v3,v11)
  v13:u64 = call(v0,v12) {"function":"qmodulec0_f39"}
  v14:u64 = const() {"value":3}
  v15:bool = compare.gt(v6,v14)
  branch v15 b2(v0,v1,v2,v6,v7,v10,v13,v15) b1(v0,v1,v2,v6,v7,v10,v13)
block b1(v16:readbuf,v17:mutbuf,v18:mutbuf,v19:u64,v20:u64,v21:u64,v22:u64)
  v32:u64 = const() {"value":4096}
  v33:u64 = const() {"value":32}
  v34:u64 = int.add.wrap(v32,v33)
  v35:u64 = call(v16,v34) {"function":"qmodulec0_f39"}
  v36:u64 = const() {"value":0}
  v37:bool = compare.ne(v35,v36)
  jump b2(v16,v17,v18,v19,v20,v21,v22,v37)
block b2(v24:readbuf,v25:mutbuf,v26:mutbuf,v27:u64,v28:u64,v29:u64,v30:u64,v31:bool)
  branch v31 b4(v24,v25,v26,v27,v28,v29,v30,v31) b3(v24,v25,v26,v27,v28,v29,v30)
block b3(v38:readbuf,v39:mutbuf,v40:mutbuf,v41:u64,v42:u64,v43:u64,v44:u64)
  v54:bool = compare.lt(v42,v43)
  jump b4(v38,v39,v40,v41,v42,v43,v44,v54)
block b4(v46:readbuf,v47:mutbuf,v48:mutbuf,v49:u64,v50:u64,v51:u64,v52:u64,v53:bool)
  branch v53 b6(v46,v47,v48,v49,v50,v51,v52,v53) b5(v46,v47,v48,v49,v50,v51,v52)
block b5(v55:readbuf,v56:mutbuf,v57:mutbuf,v58:u64,v59:u64,v60:u64,v61:u64)
  v71:u64 = const() {"value":8192}
  v72:bool = compare.gt(v59,v71)
  jump b6(v55,v56,v57,v58,v59,v60,v61,v72)
block b6(v63:readbuf,v64:mutbuf,v65:mutbuf,v66:u64,v67:u64,v68:u64,v69:u64,v70:bool)
  branch v70 b7(v63,v64,v65) b8(v63,v64,v65,v66,v67,v68,v69)
block b7(v73:readbuf,v74:mutbuf,v75:mutbuf)
  v87:u64 = call(v75) {"function":"qmodulec0_f38"}
  v88:u32 = int.cast(v87) {"mode":"wrap"}
  ret(v88)
block b8(v80:readbuf,v81:mutbuf,v82:mutbuf,v83:u64,v84:u64,v85:u64,v86:u64)
  v89:u64 = const() {"value":1}
  v90:u64 = int.add.wrap(v85,v89)
  v91:u64 = const() {"value":8192}
  v92:bool = compare.eq(v85,v91)
  v93:u64 = const() {"value":0}
  v94:u64 = select(v92,v93,v90)
  v95:bool = compare.ne(v86,v94)
  v96:bool = compare.eq(v83,v89)
  v97:bool = compare.ne(v84,v91)
  v98:bool = bool.and(v96,v97)
  v99:bool = bool.or(v95,v98)
  branch v99 b9(v80,v81,v82) b10(v80,v81,v82,v83,v84,v86)
block b9(v100:readbuf,v101:mutbuf,v102:mutbuf)
  v116:u64 = call(v102) {"function":"qmodulec0_f38"}
  v117:u32 = int.cast(v116) {"mode":"wrap"}
  ret(v117)
block b10(v108:readbuf,v109:mutbuf,v110:mutbuf,v111:u64,v112:u64,v114:u64)
  v118:u64 = const() {"value":1}
  v119:bool = compare.ne(v111,v118)
  v120:u64 = const() {"value":0}
  v121:bool = compare.eq(v114,v120)
  v122:bool = compare.lt(v112,v114)
  v123:bool = bool.or(v121,v122)
  v124:bool = bool.and(v119,v123)
  branch v124 b11(v108,v109,v110) b12(v108,v109,v110,v111,v112,v114)
block b11(v125:readbuf,v126:mutbuf,v127:mutbuf)
  v141:u64 = call(v127) {"function":"qmodulec0_f38"}
  v142:u32 = int.cast(v141) {"mode":"wrap"}
  ret(v142)
block b12(v133:readbuf,v134:mutbuf,v135:mutbuf,v136:u64,v137:u64,v139:u64)
  v143:u64 = const() {"value":4096}
  v144:u64 = const() {"value":24}
  v145:u64 = int.add.wrap(v143,v144)
  v146:u64 = call(v133,v145) {"function":"qmodulec0_f39"}
  v147:u64 = const() {"value":64}
  v148:bool = compare.lt(v146,v147)
  v149:u64 = const() {"value":4194304}
  v150:bool = compare.gt(v146,v149)
  v151:bool = bool.or(v148,v150)
  branch v151 b13(v133,v134,v135) b14(v133,v134,v135,v136,v137,v139,v146)
block b13(v152:readbuf,v153:mutbuf,v154:mutbuf)
  v170:u64 = call(v154) {"function":"qmodulec0_f38"}
  v171:u32 = int.cast(v170) {"mode":"wrap"}
  ret(v171)
block b14(v161:readbuf,v162:mutbuf,v163:mutbuf,v164:u64,v165:u64,v167:u64,v169:u64)
  v172:u64 = const() {"value":4096}
  v173:u64 = const() {"value":328}
  v174:u64 = int.add.wrap(v172,v173)
  v175:u64 = call(v163,v174,v164) {"function":"qmodulec0_f40"}
  v176:u64 = const() {"value":336}
  v177:u64 = int.add.wrap(v172,v176)
  v178:u64 = call(v163,v177,v165) {"function":"qmodulec0_f40"}
  v179:u64 = const() {"value":344}
  v180:u64 = int.add.wrap(v172,v179)
  v181:u64 = call(v163,v180,v167) {"function":"qmodulec0_f40"}
  v182:u64 = const() {"value":352}
  v183:u64 = int.add.wrap(v172,v182)
  v184:u64 = const() {"value":40}
  v185:u64 = int.add.wrap(v172,v184)
  v186:u64 = call(v161,v185) {"function":"qmodulec0_f39"}
  v187:u64 = call(v163,v183,v186) {"function":"qmodulec0_f40"}
  v188:u64 = const() {"value":360}
  v189:u64 = int.add.wrap(v172,v188)
  v190:u64 = call(v163,v189,v169) {"function":"qmodulec0_f40"}
  v191:u64 = const() {"value":120}
  v192:u64 = int.add.wrap(v172,v191)
  v193:u64 = const() {"value":22}
  v194:u64 = call(v163,v192,v193) {"function":"qmodulec0_f40"}
  v195:u64 = const() {"value":7}
  v196:u64 = const() {"value":0}
  v197:u32 = call(v162,v163,v195,v196) {"function":"qmoduleb0_f1"}
  ret(v197)
end
fn qmoduleb0_f8(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:u64 = const() {"value":16}
  v4:u64 = call(v0,v3) {"function":"qmodulec0_f39"}
  v5:u64 = const() {"value":4096}
  v6:u64 = const() {"value":360}
  v7:u64 = int.add.wrap(v5,v6)
  v8:u64 = call(v2,v7) {"function":"qmodulec0_f41"}
  v9:bool = compare.ne(v4,v8)
  branch v9 b2(v0,v1,v2,v9) b1(v0,v1,v2)
block b1(v10:readbuf,v11:mutbuf,v12:mutbuf)
  v18:u64 = const() {"value":24}
  v19:u64 = call(v10,v18) {"function":"qmodulec0_f39"}
  v20:u64 = const() {"value":4194304}
  v21:bool = compare.ne(v19,v20)
  jump b2(v10,v11,v12,v21)
block b2(v14:readbuf,v15:mutbuf,v16:mutbuf,v17:bool)
  branch v17 b3(v14,v15,v16) b4(v14,v15,v16)
block b3(v22:readbuf,v23:mutbuf,v24:mutbuf)
  v28:u64 = call(v24) {"function":"qmodulec0_f38"}
  v29:u32 = int.cast(v28) {"mode":"wrap"}
  ret(v29)
block b4(v25:readbuf,v26:mutbuf,v27:mutbuf)
  v30:u64 = const() {"value":32}
  v31:u64 = call(v25,v30) {"function":"qmodulec0_f39"}
  v32:u64 = const() {"value":3544421178322012488}
  v33:bool = compare.ne(v31,v32)
  branch v33 b6(v25,v26,v27,v33) b5(v25,v26,v27)
block b5(v34:readbuf,v35:mutbuf,v36:mutbuf)
  v42:u64 = const() {"value":40}
  v43:u64 = call(v34,v42) {"function":"qmodulec0_f39"}
  v44:u64 = const() {"value":4096}
  v45:u64 = const() {"value":328}
  v46:u64 = int.add.wrap(v44,v45)
  v47:u64 = call(v36,v46) {"function":"qmodulec0_f41"}
  v48:bool = compare.ne(v43,v47)
  jump b6(v34,v35,v36,v48)
block b6(v38:readbuf,v39:mutbuf,v40:mutbuf,v41:bool)
  branch v41 b7(v38,v39,v40) b8(v38,v39,v40)
block b7(v49:readbuf,v50:mutbuf,v51:mutbuf)
  v55:u64 = call(v51) {"function":"qmodulec0_f38"}
  v56:u32 = int.cast(v55) {"mode":"wrap"}
  ret(v56)
block b8(v52:readbuf,v53:mutbuf,v54:mutbuf)
  v57:u64 = const() {"value":48}
  v58:u64 = call(v52,v57) {"function":"qmodulec0_f39"}
  v59:u64 = const() {"value":4096}
  v60:u64 = const() {"value":336}
  v61:u64 = int.add.wrap(v59,v60)
  v62:u64 = call(v54,v61) {"function":"qmodulec0_f41"}
  v63:bool = compare.ne(v58,v62)
  branch v63 b10(v52,v53,v54,v63) b9(v52,v53,v54)
block b9(v64:readbuf,v65:mutbuf,v66:mutbuf)
  v72:u64 = const() {"value":56}
  v73:u64 = call(v64,v72) {"function":"qmodulec0_f39"}
  v74:u64 = const() {"value":4096}
  v75:u64 = const() {"value":344}
  v76:u64 = int.add.wrap(v74,v75)
  v77:u64 = call(v66,v76) {"function":"qmodulec0_f41"}
  v78:bool = compare.ne(v73,v77)
  jump b10(v64,v65,v66,v78)
block b10(v68:readbuf,v69:mutbuf,v70:mutbuf,v71:bool)
  branch v71 b11(v68,v69,v70) b12(v68,v69,v70)
block b11(v79:readbuf,v80:mutbuf,v81:mutbuf)
  v85:u64 = call(v81) {"function":"qmodulec0_f38"}
  v86:u32 = int.cast(v85) {"mode":"wrap"}
  ret(v86)
block b12(v82:readbuf,v83:mutbuf,v84:mutbuf)
  v87:u64 = const() {"value":64}
  v88:u64 = call(v82,v87) {"function":"qmodulec0_f39"}
  v89:u64 = const() {"value":4096}
  v90:u64 = const() {"value":360}
  v91:u64 = int.add.wrap(v89,v90)
  v92:u64 = call(v84,v91) {"function":"qmodulec0_f41"}
  v93:u64 = int.sub.wrap(v92,v87)
  v94:bool = compare.ne(v88,v93)
  branch v94 b14(v82,v83,v84,v94) b13(v82,v83,v84)
block b13(v95:readbuf,v96:mutbuf,v97:mutbuf)
  v103:u64 = const() {"value":72}
  v104:u64 = call(v95,v103) {"function":"qmodulec0_f39"}
  v105:u64 = const() {"value":0}
  v106:bool = compare.ne(v104,v105)
  jump b14(v95,v96,v97,v106)
block b14(v99:readbuf,v100:mutbuf,v101:mutbuf,v102:bool)
  branch v102 b16(v99,v100,v101,v102) b15(v99,v100,v101)
block b15(v107:readbuf,v108:mutbuf,v109:mutbuf)
  v115:u64 = const() {"value":80}
  v116:u64 = call(v107,v115) {"function":"qmodulec0_f39"}
  v117:u64 = const() {"value":0}
  v118:bool = compare.ne(v116,v117)
  jump b16(v107,v108,v109,v118)
block b16(v111:readbuf,v112:mutbuf,v113:mutbuf,v114:bool)
  branch v114 b18(v111,v112,v113,v114) b17(v111,v112,v113)
block b17(v119:readbuf,v120:mutbuf,v121:mutbuf)
  v127:u64 = const() {"value":88}
  v128:u64 = call(v119,v127) {"function":"qmodulec0_f39"}
  v129:u64 = const() {"value":0}
  v130:bool = compare.ne(v128,v129)
  jump b18(v119,v120,v121,v130)
block b18(v123:readbuf,v124:mutbuf,v125:mutbuf,v126:bool)
  branch v126 b19(v123,v124,v125) b20(v123,v124,v125)
block b19(v131:readbuf,v132:mutbuf,v133:mutbuf)
  v137:u64 = call(v133) {"function":"qmodulec0_f38"}
  v138:u32 = int.cast(v137) {"mode":"wrap"}
  ret(v138)
block b20(v134:readbuf,v135:mutbuf,v136:mutbuf)
  v139:u64 = const() {"value":4096}
  v140:u64 = const() {"value":328}
  v141:u64 = int.add.wrap(v139,v140)
  v142:u64 = call(v136,v141) {"function":"qmodulec0_f41"}
  v143:u64 = const() {"value":264}
  v144:u64 = int.add.wrap(v139,v143)
  v145:u64 = const() {"value":336}
  v146:u64 = int.add.wrap(v139,v145)
  v147:u64 = call(v136,v146) {"function":"qmodulec0_f41"}
  v148:u64 = call(v136,v144,v147) {"function":"qmodulec0_f40"}
  v149:u64 = const() {"value":0}
  v150:bool = compare.ne(v142,v149)
  branch v150 b21(v134,v135,v136) b22(v134,v135,v136)
block b21(v151:readbuf,v152:mutbuf,v153:mutbuf)
  v159:u64 = const() {"value":4096}
  v160:u64 = const() {"value":120}
  v161:u64 = int.add.wrap(v159,v160)
  v162:u64 = const() {"value":10}
  v163:u64 = call(v153,v161,v162) {"function":"qmodulec0_f40"}
  v164:u64 = const() {"value":6}
  v165:u64 = const() {"value":0}
  v166:u32 = call(v152,v153,v164,v165) {"function":"qmoduleb0_f1"}
  ret(v166)
block b22(v155:readbuf,v156:mutbuf,v157:mutbuf)
  v167:u64 = const() {"value":4096}
  v168:u64 = const() {"value":352}
  v169:u64 = int.add.wrap(v167,v168)
  v170:u64 = call(v157,v169) {"function":"qmodulec0_f41"}
  v171:u64 = const() {"value":216}
  v172:u64 = int.add.wrap(v167,v171)
  v173:u64 = call(v157,v172) {"function":"qmodulec0_f41"}
  v174:u64 = const() {"value":2}
  v175:bool = compare.lt(v170,v174)
  v176:u64 = const() {"value":5}
  v177:bool = compare.gt(v170,v176)
  v178:bool = bool.or(v175,v177)
  v179:u64 = const() {"value":720}
  v180:bool = compare.ge(v173,v179)
  v181:bool = bool.or(v178,v180)
  branch v181 b23(v155,v156,v157) b24(v155,v156,v157,v170,v173)
block b23(v182:readbuf,v183:mutbuf,v184:mutbuf)
  v194:u64 = call(v184) {"function":"qmodulec0_f38"}
  v195:u32 = int.cast(v194) {"mode":"wrap"}
  ret(v195)
block b24(v188:readbuf,v189:mutbuf,v190:mutbuf,v192:u64,v193:u64)
  v196:u64 = const() {"value":9223372036854775808}
  v197:u64 = const() {"value":1024}
  v198:u64 = int.add.wrap(v196,v197)
  v199:u64 = int.add.wrap(v198,v193)
  v200:u64 = const() {"value":4096}
  v201:u64 = const() {"value":232}
  v202:u64 = int.add.wrap(v200,v201)
  v203:u64 = call(v190,v202) {"function":"qmodulec0_f41"}
  v204:u64 = const() {"value":24}
  v205:u64 = int.mul.wrap(v193,v204)
  v206:u64 = int.add.wrap(v203,v205)
  v207:u64 = const() {"value":240}
  v208:u64 = int.add.wrap(v200,v207)
  v209:u64 = call(v190,v208) {"function":"qmodulec0_f41"}
  v210:u64 = call(v190,v206,v209) {"function":"qmodulec0_f40"}
  v211:u64 = const() {"value":8}
  v212:u64 = int.add.wrap(v206,v211)
  v213:u64 = call(v190,v212,v192) {"function":"qmodulec0_f40"}
  v214:u64 = const() {"value":16}
  v215:u64 = int.add.wrap(v206,v214)
  v216:u64 = call(v190,v215,v199) {"function":"qmodulec0_f40"}
  v217:u64 = const() {"value":208}
  v218:u64 = int.add.wrap(v200,v217)
  v219:u64 = call(v190,v218) {"function":"qmodulec0_f41"}
  v220:u64 = const() {"value":0}
  v221:u64 = call(v190,v220,v199,v220,v220) {"function":"qmoduleb0_f36"}
  v222:u64 = call(v190,v219,v221) {"function":"qmoduleb0_f42"}
  v223:u64 = const() {"value":216}
  v224:u64 = int.add.wrap(v200,v223)
  v225:u64 = const() {"value":1}
  v226:u64 = int.add.wrap(v193,v225)
  v227:u64 = call(v190,v224,v226) {"function":"qmodulec0_f40"}
  v228:u64 = const() {"value":192}
  v229:u64 = int.add.wrap(v200,v228)
  v230:u64 = call(v190,v229) {"function":"qmodulec0_f41"}
  v231:bool = compare.gt(v192,v230)
  branch v231 b25(v188,v189,v190,v192,v199) b27(v188,v189,v190,v199)
block b25(v232:readbuf,v233:mutbuf,v234:mutbuf,v236:u64,v238:u64)
  v248:u64 = const() {"value":4096}
  v249:u64 = const() {"value":192}
  v250:u64 = int.add.wrap(v248,v249)
  v251:u64 = call(v234,v250,v236) {"function":"qmodulec0_f40"}
  jump b27(v232,v233,v234,v238)
block b27(v252:readbuf,v253:mutbuf,v254:mutbuf,v258:u64)
  v260:u64 = const() {"value":4096}
  v261:u64 = const() {"value":272}
  v262:u64 = int.add.wrap(v260,v261)
  v263:u64 = call(v254,v262,v258) {"function":"qmodulec0_f40"}
  v264:u64 = const() {"value":120}
  v265:u64 = int.add.wrap(v260,v264)
  v266:u64 = const() {"value":21}
  v267:u64 = call(v254,v265,v266) {"function":"qmodulec0_f40"}
  v268:u64 = const() {"value":5}
  v269:u32 = call(v253,v254,v268,v258) {"function":"qmoduleb0_f1"}
  ret(v269)
end
fn qmoduleb0_f9(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":4096}
  v4:u64 = const() {"value":8}
  v5:u64 = int.add.wrap(v3,v4)
  v6:u64 = call(v0,v5) {"function":"qmodulec0_f39"}
  v7:u64 = const() {"value":67174400}
  v8:bool = compare.lt(v6,v7)
  v9:u64 = const() {"value":201326592}
  v10:bool = compare.gt(v6,v9)
  v11:bool = bool.or(v8,v10)
  v12:bool = compare.lt(v1,v7)
  v13:bool = bool.or(v11,v12)
  v14:bool = compare.gt(v1,v6)
  v15:bool = bool.or(v13,v14)
  branch v15 b1(v0) b2(v0,v1,v2,v6)
block b1(v16:readbuf)
  v24:u64 = const() {"value":0}
  ret(v24)
block b2(v20:readbuf,v21:u64,v22:u64,v23:u64)
  v25:u64 = int.sub.wrap(v23,v21)
  v26:bool = compare.le(v22,v25)
  v27:u64 = const() {"value":1}
  v28:u64 = const() {"value":0}
  v29:u64 = select(v26,v27,v28)
  ret(v29)
end
fn qmoduleb0_f10(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":4096}
  v3:u64 = const() {"value":720}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = call(v0,v4) {"function":"qmodulec0_f39"}
  v6:u64 = const() {"value":32}
  v7:u64 = call(v0,v5,v6) {"function":"qmoduleb0_f9"}
  v8:u64 = const() {"value":0}
  v9:bool = compare.eq(v7,v8)
  branch v9 b2(v0,v1,v5,v9) b1(v0,v1,v5)
block b1(v10:readbuf,v11:mutbuf,v12:u64)
  v18:u64 = call(v10,v12) {"function":"qmodulec0_f39"}
  v19:u64 = const() {"value":5}
  v20:bool = compare.ne(v18,v19)
  jump b2(v10,v11,v12,v20)
block b2(v14:readbuf,v15:mutbuf,v16:u64,v17:bool)
  branch v17 b3(v14,v15) b4(v14,v15,v16)
block b3(v21:readbuf,v22:mutbuf)
  v27:u64 = const() {"value":0}
  ret(v27)
block b4(v24:readbuf,v25:mutbuf,v26:u64)
  v28:u64 = const() {"value":4096}
  v29:u64 = const() {"value":216}
  v30:u64 = int.add.wrap(v28,v29)
  v31:u64 = call(v25,v30) {"function":"qmodulec0_f41"}
  v32:u64 = const() {"value":224}
  v33:u64 = int.add.wrap(v28,v32)
  v34:u64 = call(v25,v33) {"function":"qmodulec0_f41"}
  v35:u64 = int.sub.wrap(v31,v34)
  v36:u64 = const() {"value":24}
  v37:u64 = int.add.wrap(v26,v36)
  v38:u64 = call(v24,v37) {"function":"qmodulec0_f39"}
  v39:bool = compare.ne(v38,v35)
  branch v39 b5(v24,v25) b6(v24,v25,v26,v35)
block b5(v40:readbuf,v41:mutbuf)
  v48:u64 = const() {"value":0}
  ret(v48)
block b6(v44:readbuf,v45:mutbuf,v46:u64,v47:u64)
  v49:u64 = const() {"value":8}
  v50:u64 = int.add.wrap(v46,v49)
  v51:u64 = call(v44,v50) {"function":"qmodulec0_f39"}
  v52:u64 = const() {"value":0}
  jump b7(v44,v45,v47,v51,v52)
block b7(v53:readbuf,v54:mutbuf,v56:u64,v57:u64,v58:u64)
  v59:bool = compare.lt(v58,v56)
  branch v59 b8(v53,v54,v56,v57,v58) b9(v53,v54,v57)
block b8(v60:readbuf,v61:mutbuf,v63:u64,v64:u64,v65:u64)
  v72:u64 = const() {"value":32}
  v73:u64 = call(v60,v64,v72) {"function":"qmoduleb0_f9"}
  v74:u64 = const() {"value":0}
  v75:bool = compare.eq(v73,v74)
  branch v75 b11(v60,v61,v63,v64,v65,v75) b10(v60,v61,v63,v64,v65)
block b9(v66:readbuf,v67:mutbuf,v70:u64)
  v204:u64 = const() {"value":0}
  v205:bool = compare.eq(v70,v204)
  v206:u64 = const() {"value":1}
  v207:u64 = select(v205,v206,v204)
  ret(v207)
block b10(v76:readbuf,v77:mutbuf,v79:u64,v80:u64,v81:u64)
  v90:u64 = const() {"value":8}
  v91:u64 = int.add.wrap(v80,v90)
  v92:u64 = call(v76,v91) {"function":"qmodulec0_f39"}
  v93:u64 = const() {"value":0}
  v94:bool = compare.ne(v92,v93)
  jump b11(v76,v77,v79,v80,v81,v94)
block b11(v83:readbuf,v84:mutbuf,v86:u64,v87:u64,v88:u64,v89:bool)
  branch v89 b13(v83,v84,v86,v87,v88,v89) b12(v83,v84,v86,v87,v88)
block b12(v95:readbuf,v96:mutbuf,v98:u64,v99:u64,v100:u64)
  v109:u64 = const() {"value":24}
  v110:u64 = int.add.wrap(v99,v109)
  v111:u64 = call(v95,v110) {"function":"qmodulec0_f39"}
  v112:u64 = const() {"value":1}
  v113:bool = compare.ne(v111,v112)
  jump b13(v95,v96,v98,v99,v100,v113)
block b13(v102:readbuf,v103:mutbuf,v105:u64,v106:u64,v107:u64,v108:bool)
  branch v108 b14(v102,v103) b15(v102,v103,v105,v106,v107)
block b14(v114:readbuf,v115:mutbuf)
  v126:u64 = const() {"value":0}
  ret(v126)
block b15(v120:readbuf,v121:mutbuf,v123:u64,v124:u64,v125:u64)
  v127:u64 = const() {"value":16}
  v128:u64 = int.add.wrap(v124,v127)
  v129:u64 = call(v120,v128) {"function":"qmodulec0_f39"}
  v130:u64 = const() {"value":32}
  v131:u64 = call(v120,v129,v130) {"function":"qmoduleb0_f9"}
  v132:u64 = const() {"value":0}
  v133:bool = compare.eq(v131,v132)
  branch v133 b17(v120,v121,v123,v124,v125,v129,v133) b16(v120,v121,v123,v124,v125,v129)
block b16(v134:readbuf,v135:mutbuf,v137:u64,v138:u64,v139:u64,v140:u64)
  v150:u64 = call(v134,v140) {"function":"qmodulec0_f39"}
  v151:u64 = const() {"value":2}
  v152:bool = compare.ne(v150,v151)
  jump b17(v134,v135,v137,v138,v139,v140,v152)
block b17(v142:readbuf,v143:mutbuf,v145:u64,v146:u64,v147:u64,v148:u64,v149:bool)
  branch v149 b18(v142,v143) b19(v142,v143,v145,v146,v147,v148)
block b18(v153:readbuf,v154:mutbuf)
  v167:u64 = const() {"value":0}
  ret(v167)
block b19(v160:readbuf,v161:mutbuf,v163:u64,v164:u64,v165:u64,v166:u64)
  v168:u64 = const() {"value":4096}
  v169:u64 = const() {"value":232}
  v170:u64 = int.add.wrap(v168,v169)
  v171:u64 = call(v161,v170) {"function":"qmodulec0_f41"}
  v172:u64 = const() {"value":224}
  v173:u64 = int.add.wrap(v168,v172)
  v174:u64 = call(v161,v173) {"function":"qmodulec0_f41"}
  v175:u64 = int.add.wrap(v174,v165)
  v176:u64 = const() {"value":24}
  v177:u64 = int.mul.wrap(v175,v176)
  v178:u64 = int.add.wrap(v171,v177)
  v179:u64 = const() {"value":8}
  v180:u64 = int.add.wrap(v166,v179)
  v181:u64 = call(v160,v180) {"function":"qmodulec0_f39"}
  v182:u64 = call(v161,v178) {"function":"qmodulec0_f41"}
  v183:bool = compare.ne(v181,v182)
  branch v183 b20(v160,v161) b21(v160,v161,v163,v164,v165)
block b20(v184:readbuf,v185:mutbuf)
  v200:u64 = const() {"value":0}
  ret(v200)
block b21(v192:readbuf,v193:mutbuf,v195:u64,v196:u64,v197:u64)
  v201:u64 = call(v192,v196) {"function":"qmodulec0_f39"}
  v202:u64 = const() {"value":1}
  v203:u64 = int.add.wrap(v197,v202)
  jump b7(v192,v193,v195,v201,v203)
end
fn qmoduleb0_f11(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:u64 = const() {"value":4096}
  v4:u64 = const() {"value":48}
  v5:u64 = int.add.wrap(v3,v4)
  v6:u64 = call(v0,v5) {"function":"qmodulec0_f39"}
  v7:u64 = const() {"value":1}
  v8:bool = compare.ne(v6,v7)
  branch v8 b2(v0,v1,v2,v8) b1(v0,v1,v2)
block b1(v9:readbuf,v10:mutbuf,v11:mutbuf)
  v17:u64 = call(v9,v11) {"function":"qmoduleb0_f10"}
  v18:u64 = const() {"value":0}
  v19:bool = compare.eq(v17,v18)
  jump b2(v9,v10,v11,v19)
block b2(v13:readbuf,v14:mutbuf,v15:mutbuf,v16:bool)
  branch v16 b3(v13,v14,v15) b4(v13,v14,v15)
block b3(v20:readbuf,v21:mutbuf,v22:mutbuf)
  v26:u64 = call(v22) {"function":"qmodulec0_f38"}
  v27:u32 = int.cast(v26) {"mode":"wrap"}
  ret(v27)
block b4(v23:readbuf,v24:mutbuf,v25:mutbuf)
  v28:u64 = const() {"value":4096}
  v29:u64 = const() {"value":392}
  v30:u64 = int.add.wrap(v28,v29)
  v31:u64 = call(v23,v30) {"function":"qmodulec0_f39"}
  v32:u64 = const() {"value":32}
  v33:u64 = call(v23,v31,v32) {"function":"qmoduleb0_f9"}
  v34:u64 = const() {"value":0}
  v35:bool = compare.eq(v33,v34)
  branch v35 b6(v23,v24,v25,v31,v35) b5(v23,v24,v25,v31)
block b5(v36:readbuf,v37:mutbuf,v38:mutbuf,v39:u64)
  v46:u64 = call(v36,v39) {"function":"qmodulec0_f39"}
  v47:u64 = const() {"value":5}
  v48:bool = compare.ne(v46,v47)
  jump b6(v36,v37,v38,v39,v48)
block b6(v41:readbuf,v42:mutbuf,v43:mutbuf,v44:u64,v45:bool)
  branch v45 b7(v41,v42,v43) b8(v41,v42,v43,v44)
block b7(v49:readbuf,v50:mutbuf,v51:mutbuf)
  v57:u64 = call(v51) {"function":"qmodulec0_f38"}
  v58:u32 = int.cast(v57) {"mode":"wrap"}
  ret(v58)
block b8(v53:readbuf,v54:mutbuf,v55:mutbuf,v56:u64)
  v59:u64 = const() {"value":24}
  v60:u64 = int.add.wrap(v56,v59)
  v61:u64 = call(v53,v60) {"function":"qmodulec0_f39"}
  v62:u64 = const() {"value":4096}
  v63:u64 = const() {"value":192}
  v64:u64 = int.add.wrap(v62,v63)
  v65:u64 = call(v55,v64) {"function":"qmodulec0_f41"}
  v66:bool = compare.gt(v61,v65)
  branch v66 b9(v53,v54,v55,v61) b11(v53,v54,v55)
block b9(v67:readbuf,v68:mutbuf,v69:mutbuf,v71:u64)
  v77:u64 = const() {"value":4096}
  v78:u64 = const() {"value":192}
  v79:u64 = int.add.wrap(v77,v78)
  v80:u64 = call(v69,v79,v71) {"function":"qmodulec0_f40"}
  jump b11(v67,v68,v69)
block b11(v81:readbuf,v82:mutbuf,v83:mutbuf)
  v86:u64 = const() {"value":4096}
  v87:u64 = const() {"value":72}
  v88:u64 = int.add.wrap(v86,v87)
  v89:u64 = call(v81,v88) {"function":"qmodulec0_f39"}
  v90:u64 = const() {"value":264}
  v91:u64 = int.add.wrap(v86,v90)
  v92:u64 = call(v83,v91) {"function":"qmodulec0_f41"}
  v93:bool = compare.lt(v89,v92)
  branch v93 b13(v81,v82,v83,v93) b12(v81,v82,v83)
block b12(v94:readbuf,v95:mutbuf,v96:mutbuf)
  v106:u64 = const() {"value":4096}
  v107:u64 = const() {"value":72}
  v108:u64 = int.add.wrap(v106,v107)
  v109:u64 = call(v94,v108) {"function":"qmodulec0_f39"}
  v110:u64 = const() {"value":8192}
  v111:bool = compare.gt(v109,v110)
  jump b13(v94,v95,v96,v111)
block b13(v100:readbuf,v101:mutbuf,v102:mutbuf,v105:bool)
  branch v105 b14(v100,v101,v102) b15(v100,v101,v102)
block b14(v112:readbuf,v113:mutbuf,v114:mutbuf)
  v122:u64 = call(v114) {"function":"qmodulec0_f38"}
  v123:u32 = int.cast(v122) {"mode":"wrap"}
  ret(v123)
block b15(v117:readbuf,v118:mutbuf,v119:mutbuf)
  v124:u64 = const() {"value":4096}
  v125:u64 = const() {"value":264}
  v126:u64 = int.add.wrap(v124,v125)
  v127:u64 = const() {"value":72}
  v128:u64 = int.add.wrap(v124,v127)
  v129:u64 = call(v117,v128) {"function":"qmodulec0_f39"}
  v130:u64 = call(v119,v126,v129) {"function":"qmodulec0_f40"}
  v131:u64 = const() {"value":9223372036854775808}
  v132:u64 = const() {"value":160}
  v133:u64 = int.add.wrap(v124,v132)
  v134:u64 = call(v119,v133) {"function":"qmodulec0_f41"}
  v135:u64 = int.add.wrap(v131,v134)
  v136:u64 = const() {"value":200}
  v137:u64 = int.add.wrap(v124,v136)
  v138:u64 = call(v119,v137) {"function":"qmodulec0_f41"}
  v139:u64 = const() {"value":0}
  v140:u64 = call(v119,v139,v135,v139,v139) {"function":"qmoduleb0_f36"}
  v141:u64 = call(v119,v138,v140) {"function":"qmoduleb0_f42"}
  v142:u64 = const() {"value":152}
  v143:u64 = int.add.wrap(v124,v142)
  v144:u64 = call(v119,v143) {"function":"qmodulec0_f41"}
  v145:u64 = call(v119,v144) {"function":"qmodulec0_f22"}
  v146:u64 = call(v119,v143,v145) {"function":"qmodulec0_f40"}
  v147:u64 = const() {"value":176}
  v148:u64 = int.add.wrap(v124,v147)
  v149:u64 = call(v119,v148) {"function":"qmodulec0_f41"}
  v150:u64 = call(v119,v149) {"function":"qmodulec0_f22"}
  v151:u64 = call(v119,v148,v150) {"function":"qmodulec0_f40"}
  v152:u64 = call(v119,v133) {"function":"qmodulec0_f41"}
  v153:u64 = const() {"value":1}
  v154:u64 = int.add.wrap(v152,v153)
  v155:u64 = call(v119,v133,v154) {"function":"qmodulec0_f40"}
  v156:u64 = const() {"value":272}
  v157:u64 = int.add.wrap(v124,v156)
  v158:u64 = call(v119,v157,v135) {"function":"qmodulec0_f40"}
  v159:u64 = const() {"value":120}
  v160:u64 = int.add.wrap(v124,v159)
  v161:u64 = const() {"value":11}
  v162:u64 = call(v119,v160,v161) {"function":"qmodulec0_f40"}
  v163:u64 = const() {"value":4}
  v164:u32 = call(v118,v119,v163,v135) {"function":"qmoduleb0_f1"}
  ret(v164)
end
fn qmoduleb0_f12(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"qmodulec0_f18"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.eq(v2,v3)
  branch v4 b1(v0) b2(v0,v1)
block b1(v5:readbuf)
  v9:u64 = const() {"value":18446744073709551615}
  ret(v9)
block b2(v7:readbuf,v8:u64)
  v10:u64 = call(v8) {"function":"qmodulec0_f17"}
  v11:u64 = call(v7,v10) {"function":"qmodulec0_f39"}
  v12:u64 = const() {"value":0}
  v13:bool = compare.eq(v11,v12)
  branch v13 b3(v7,v8) b4(v7,v13)
block b3(v14:readbuf,v15:u64)
  v20:u64 = const() {"value":12}
  v21:bool = compare.le(v15,v20)
  jump b4(v14,v21)
block b4(v17:readbuf,v19:bool)
  v22:u64 = const() {"value":1}
  v23:u64 = const() {"value":0}
  v24:u64 = select(v19,v22,v23)
  ret(v24)
end
fn qmoduleb0_f13(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":1}
  v4:u64 = call(v1,v2,v3) {"function":"qmodulec0_f23"}
  v5:u64 = const() {"value":2}
  v6:u64 = call(v1,v2,v5) {"function":"qmodulec0_f23"}
  v7:u64 = call(v1,v4) {"function":"qmodulec0_f19"}
  v8:u64 = const() {"value":5}
  v9:bool = compare.ne(v7,v8)
  branch v9 b2(v0,v1,v4,v6,v9) b1(v0,v1,v4,v6)
block b1(v10:readbuf,v11:mutbuf,v13:u64,v14:u64)
  v22:u64 = call(v11,v14) {"function":"qmodulec0_f19"}
  v23:u64 = const() {"value":5}
  v24:bool = compare.ne(v22,v23)
  jump b2(v10,v11,v13,v14,v24)
block b2(v16:readbuf,v17:mutbuf,v19:u64,v20:u64,v21:bool)
  branch v21 b3(v16,v17) b4(v16,v17,v19,v20)
block b3(v25:readbuf,v26:mutbuf)
  v35:u64 = const() {"value":18446744073709551615}
  ret(v35)
block b4(v30:readbuf,v31:mutbuf,v33:u64,v34:u64)
  v36:u64 = const() {"value":24}
  v37:u64 = int.add.wrap(v33,v36)
  v38:u64 = const() {"value":0}
  v39:u64 = const() {"value":1}
  jump b5(v30,v31,v33,v34,v37,v38,v39)
block b5(v40:readbuf,v41:mutbuf,v43:u64,v44:u64,v45:u64,v46:u64,v47:u64)
  v48:u64 = call(v41,v43) {"function":"qmodulec0_f21"}
  v49:bool = compare.lt(v46,v48)
  branch v49 b6(v40,v41,v43,v44,v45,v46,v47) b7(v40,v41,v44,v47)
block b6(v50:readbuf,v51:mutbuf,v53:u64,v54:u64,v55:u64,v56:u64,v57:u64)
  v66:u64 = call(v51,v55) {"function":"qmodulec0_f19"}
  v67:u64 = const() {"value":5}
  v68:bool = compare.ne(v66,v67)
  branch v68 b9(v50,v51,v53,v54,v55,v56,v57,v68) b8(v50,v51,v53,v54,v55,v56,v57)
block b7(v58:readbuf,v59:mutbuf,v62:u64,v65:u64)
  v136:u64 = const() {"value":24}
  v137:u64 = int.add.wrap(v62,v136)
  v138:u64 = const() {"value":0}
  jump b14(v58,v59,v62,v137,v138,v65)
block b8(v69:readbuf,v70:mutbuf,v72:u64,v73:u64,v74:u64,v75:u64,v76:u64)
  v87:u64 = call(v70,v74) {"function":"qmodulec0_f21"}
  v88:u64 = const() {"value":2}
  v89:bool = compare.ne(v87,v88)
  jump b9(v69,v70,v72,v73,v74,v75,v76,v89)
block b9(v78:readbuf,v79:mutbuf,v81:u64,v82:u64,v83:u64,v84:u64,v85:u64,v86:bool)
  branch v86 b10(v78,v79) b11(v78,v79,v81,v82,v83,v84,v85)
block b10(v90:readbuf,v91:mutbuf)
  v106:u64 = const() {"value":18446744073709551615}
  ret(v106)
block b11(v98:readbuf,v99:mutbuf,v101:u64,v102:u64,v103:u64,v104:u64,v105:u64)
  v107:u64 = const() {"value":1}
  v108:u64 = call(v99,v103,v107) {"function":"qmodulec0_f23"}
  v109:u64 = call(v99,v108) {"function":"qmodulea0_f25"}
  v110:u64 = call(v98,v109) {"function":"qmoduleb0_f12"}
  v111:u64 = const() {"value":18446744073709551615}
  v112:bool = compare.eq(v110,v111)
  branch v112 b12(v98,v99) b13(v98,v99,v101,v102,v103,v104,v105,v110)
block b12(v113:readbuf,v114:mutbuf)
  v131:u64 = const() {"value":18446744073709551615}
  ret(v131)
block b13(v122:readbuf,v123:mutbuf,v125:u64,v126:u64,v127:u64,v128:u64,v129:u64,v130:u64)
  v132:u64 = bit.and(v129,v130)
  v133:u64 = call(v123,v127) {"function":"qmodulec0_f22"}
  v134:u64 = const() {"value":1}
  v135:u64 = int.add.wrap(v128,v134)
  jump b5(v122,v123,v125,v126,v133,v135,v132)
block b14(v139:readbuf,v140:mutbuf,v143:u64,v144:u64,v145:u64,v146:u64)
  v147:u64 = call(v140,v143) {"function":"qmodulec0_f21"}
  v148:bool = compare.lt(v145,v147)
  branch v148 b15(v139,v140,v143,v144,v145,v146) b16(v139,v140,v146)
block b15(v149:readbuf,v150:mutbuf,v153:u64,v154:u64,v155:u64,v156:u64)
  v165:u64 = call(v150,v154) {"function":"qmodulea0_f25"}
  v166:u64 = call(v149,v165) {"function":"qmoduleb0_f12"}
  v167:u64 = const() {"value":18446744073709551615}
  v168:bool = compare.eq(v166,v167)
  branch v168 b17(v149,v150) b18(v149,v150,v153,v154,v155,v156,v166)
block b16(v157:readbuf,v158:mutbuf,v164:u64)
  ret(v164)
block b17(v169:readbuf,v170:mutbuf)
  v187:u64 = const() {"value":18446744073709551615}
  ret(v187)
block b18(v178:readbuf,v179:mutbuf,v182:u64,v183:u64,v184:u64,v185:u64,v186:u64)
  v188:u64 = bit.and(v185,v186)
  v189:u64 = call(v179,v183) {"function":"qmodulec0_f22"}
  v190:u64 = const() {"value":1}
  v191:u64 = int.add.wrap(v184,v190)
  jump b14(v178,v179,v182,v189,v191,v188)
end
fn qmoduleb0_f14(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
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
  branch v13 b3(v10) b4(v10,v11,v12)
block b3(v17:mutbuf)
  v23:u64 = call(v17) {"function":"qmodulec0_f38"}
  v24:u64 = const() {"value":0}
  ret(v24)
block b4(v20:mutbuf,v21:u64,v22:u64)
  v25:u64 = const() {"value":0}
  jump b5(v20,v21,v22,v25)
block b5(v26:mutbuf,v27:u64,v28:u64,v29:u64)
  v30:u64 = call(v26,v27) {"function":"qmodulec0_f20"}
  v31:bool = compare.lt(v29,v30)
  branch v31 b6(v26,v27,v28,v29) b7(v26,v27,v28,v29,v31)
block b6(v32:mutbuf,v33:u64,v34:u64,v35:u64)
  v42:u64 = call(v32,v34) {"function":"qmodulec0_f20"}
  v43:bool = compare.lt(v35,v42)
  jump b7(v32,v33,v34,v35,v43)
block b7(v37:mutbuf,v38:u64,v39:u64,v40:u64,v41:bool)
  branch v41 b8(v37,v38,v39,v40) b9(v37,v38,v39)
block b8(v44:mutbuf,v45:u64,v46:u64,v47:u64)
  v52:u64 = const() {"value":16}
  v53:u64 = int.add.wrap(v45,v52)
  v54:u64 = int.add.wrap(v53,v47)
  v55:usize = int.cast(v54) {"mode":"wrap"}
  v56:u8 = buffer.load(v44,v55)
  v57:u64 = int.cast(v56) {"mode":"wrap"}
  v58:u64 = int.add.wrap(v46,v52)
  v59:u64 = int.add.wrap(v58,v47)
  v60:usize = int.cast(v59) {"mode":"wrap"}
  v61:u8 = buffer.load(v44,v60)
  v62:u64 = int.cast(v61) {"mode":"wrap"}
  v63:bool = compare.ne(v57,v62)
  branch v63 b10(v44,v57,v62) b11(v44,v45,v46,v47)
block b9(v48:mutbuf,v49:u64,v50:u64)
  v82:u64 = call(v48,v49) {"function":"qmodulec0_f20"}
  v83:u64 = call(v48,v50) {"function":"qmodulec0_f20"}
  v84:bool = compare.lt(v82,v83)
  v85:u64 = const() {"value":1}
  v86:u64 = const() {"value":0}
  v87:u64 = select(v84,v85,v86)
  ret(v87)
block b10(v64:mutbuf,v68:u64,v69:u64)
  v76:bool = compare.lt(v68,v69)
  v77:u64 = const() {"value":1}
  v78:u64 = const() {"value":0}
  v79:u64 = select(v76,v77,v78)
  ret(v79)
block b11(v70:mutbuf,v71:u64,v72:u64,v73:u64)
  v80:u64 = const() {"value":1}
  v81:u64 = int.add.wrap(v73,v80)
  jump b5(v70,v71,v72,v81)
end
fn qmoduleb0_f15(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:u64 = const() {"value":4096}
  v4:u64 = const() {"value":168}
  v5:u64 = int.add.wrap(v3,v4)
  v6:u64 = call(v2,v5) {"function":"qmodulec0_f41"}
  v7:u64 = const() {"value":216}
  v8:u64 = int.add.wrap(v3,v7)
  v9:u64 = call(v2,v8) {"function":"qmodulec0_f41"}
  v10:u64 = int.add.wrap(v6,v9)
  v11:u64 = const() {"value":1024}
  v12:bool = compare.gt(v10,v11)
  branch v12 b2(v0,v1,v2,v12) b1(v0,v1,v2)
block b1(v13:readbuf,v14:mutbuf,v15:mutbuf)
  v21:u64 = const() {"value":4096}
  v22:u64 = const() {"value":192}
  v23:u64 = int.add.wrap(v21,v22)
  v24:u64 = call(v15,v23) {"function":"qmodulec0_f41"}
  v25:bool = compare.gt(v24,v21)
  jump b2(v13,v14,v15,v25)
block b2(v17:readbuf,v18:mutbuf,v19:mutbuf,v20:bool)
  branch v20 b3(v17,v18,v19) b4(v17,v18,v19)
block b3(v26:readbuf,v27:mutbuf,v28:mutbuf)
  v32:u64 = const() {"value":1}
  v33:u32 = call(v27,v28,v32) {"function":"qmoduleb0_f2"}
  ret(v33)
block b4(v29:readbuf,v30:mutbuf,v31:mutbuf)
  v34:u64 = const() {"value":4096}
  v35:u64 = const() {"value":136}
  v36:u64 = int.add.wrap(v34,v35)
  v37:u64 = call(v31,v36) {"function":"qmodulec0_f41"}
  v38:u64 = const() {"value":24}
  v39:u64 = int.add.wrap(v37,v38)
  v40:u64 = const() {"value":0}
  v41:u64 = const() {"value":296}
  v42:u64 = int.add.wrap(v34,v41)
  v43:u64 = call(v31,v42) {"function":"qmodulec0_f41"}
  jump b5(v29,v30,v31,v39,v40,v40,v43)
block b5(v44:readbuf,v45:mutbuf,v46:mutbuf,v48:u64,v49:u64,v50:u64,v51:u64)
  v52:u64 = const() {"value":4096}
  v53:u64 = const() {"value":168}
  v54:u64 = int.add.wrap(v52,v53)
  v55:u64 = call(v46,v54) {"function":"qmodulec0_f41"}
  v56:bool = compare.lt(v49,v55)
  branch v56 b6(v44,v45,v46,v48,v49,v50,v51) b7(v44,v45,v46,v50,v51)
block b6(v57:readbuf,v58:mutbuf,v59:mutbuf,v61:u64,v62:u64,v63:u64,v64:u64)
  v73:u64 = call(v57,v59,v61) {"function":"qmoduleb0_f13"}
  v74:u64 = const() {"value":18446744073709551615}
  v75:bool = compare.eq(v73,v74)
  branch v75 b8(v57,v58,v59) b9(v57,v58,v59,v61,v62,v63,v64,v73)
block b7(v65:readbuf,v66:mutbuf,v67:mutbuf,v71:u64,v72:u64)
  v231:u64 = call(v67) {"function":"qmoduleb0_f39"}
  v232:u64 = const() {"value":0}
  jump b19(v65,v66,v67,v232,v71,v72,v231)
block b8(v76:readbuf,v77:mutbuf,v78:mutbuf)
  v94:u64 = call(v78) {"function":"qmodulec0_f38"}
  v95:u32 = int.cast(v94) {"mode":"wrap"}
  ret(v95)
block b9(v85:readbuf,v86:mutbuf,v87:mutbuf,v89:u64,v90:u64,v91:u64,v92:u64,v93:u64)
  v96:u64 = const() {"value":1}
  v97:bool = compare.eq(v93,v96)
  branch v97 b10(v85,v86,v87,v89,v90,v91,v92) b18(v85,v86,v87,v89,v90,v91,v92)
block b10(v98:readbuf,v99:mutbuf,v100:mutbuf,v102:u64,v103:u64,v104:u64,v105:u64)
  v116:u64 = const() {"value":0}
  v117:u64 = call(v100,v102,v116) {"function":"qmodulec0_f23"}
  v118:bool = const() {"value":true}
  jump b12(v98,v99,v100,v102,v103,v104,v105,v117,v104,v118)
block b12(v119:readbuf,v120:mutbuf,v121:mutbuf,v123:u64,v124:u64,v125:u64,v126:u64,v128:u64,v129:u64,v130:bool)
  v131:u64 = const() {"value":0}
  v132:bool = compare.gt(v129,v131)
  v133:bool = bool.and(v132,v130)
  branch v133 b13(v119,v120,v121,v123,v124,v125,v126,v128,v129,v130) b14(v119,v120,v121,v123,v124,v125,v126,v128,v129)
block b13(v134:readbuf,v135:mutbuf,v136:mutbuf,v138:u64,v139:u64,v140:u64,v141:u64,v143:u64,v144:u64,v145:bool)
  v158:u64 = const() {"value":1}
  v159:u64 = int.sub.wrap(v144,v158)
  v160:u64 = const() {"value":8}
  v161:u64 = int.mul.wrap(v159,v160)
  v162:u64 = int.add.wrap(v141,v161)
  v163:u64 = call(v136,v162) {"function":"qmodulec0_f41"}
  v164:u64 = call(v136,v143,v163) {"function":"qmoduleb0_f14"}
  v165:u64 = const() {"value":0}
  v166:bool = compare.eq(v164,v165)
  branch v166 b15(v134,v135,v136,v138,v139,v140,v141,v143,v144) b16(v134,v135,v136,v138,v139,v140,v141,v143,v144,v145,v163)
block b14(v146:readbuf,v147:mutbuf,v148:mutbuf,v150:u64,v151:u64,v152:u64,v153:u64,v155:u64,v156:u64)
  v213:u64 = const() {"value":8}
  v214:u64 = int.mul.wrap(v156,v213)
  v215:u64 = int.add.wrap(v153,v214)
  v216:u64 = call(v148,v215,v155) {"function":"qmodulec0_f40"}
  v217:u64 = const() {"value":1}
  v218:u64 = int.add.wrap(v152,v217)
  jump b18(v146,v147,v148,v150,v151,v218,v153)
block b15(v167:readbuf,v168:mutbuf,v169:mutbuf,v171:u64,v172:u64,v173:u64,v174:u64,v176:u64,v177:u64)
  v193:bool = const() {"value":false}
  jump b12(v167,v168,v169,v171,v172,v173,v174,v176,v177,v193)
block b16(v180:readbuf,v181:mutbuf,v182:mutbuf,v184:u64,v185:u64,v186:u64,v187:u64,v189:u64,v190:u64,v191:bool,v192:u64)
  v194:u64 = const() {"value":8}
  v195:u64 = int.mul.wrap(v190,v194)
  v196:u64 = int.add.wrap(v187,v195)
  v197:u64 = call(v182,v196,v192) {"function":"qmodulec0_f40"}
  v198:u64 = const() {"value":1}
  v199:u64 = int.sub.wrap(v190,v198)
  jump b12(v180,v181,v182,v184,v185,v186,v187,v189,v199,v191)
block b18(v219:readbuf,v220:mutbuf,v221:mutbuf,v223:u64,v224:u64,v225:u64,v226:u64)
  v228:u64 = call(v221,v223) {"function":"qmodulec0_f22"}
  v229:u64 = const() {"value":1}
  v230:u64 = int.add.wrap(v224,v229)
  jump b5(v219,v220,v221,v228,v230,v225,v226)
block b19(v233:readbuf,v234:mutbuf,v235:mutbuf,v238:u64,v239:u64,v240:u64,v241:u64)
  v242:bool = compare.lt(v238,v239)
  branch v242 b20(v233,v234,v235,v238,v239,v240,v241) b21(v233,v234,v235,v241)
block b20(v243:readbuf,v244:mutbuf,v245:mutbuf,v248:u64,v249:u64,v250:u64,v251:u64)
  v261:u64 = const() {"value":8}
  v262:u64 = int.mul.wrap(v248,v261)
  v263:u64 = int.add.wrap(v250,v262)
  v264:u64 = call(v245,v263) {"function":"qmodulec0_f41"}
  v265:u64 = call(v245,v264) {"function":"qmoduleb0_f37"}
  v266:u64 = call(v245,v251,v265) {"function":"qmoduleb0_f42"}
  v267:u64 = const() {"value":1}
  v268:u64 = int.add.wrap(v248,v267)
  jump b19(v243,v244,v245,v268,v249,v250,v251)
block b21(v252:readbuf,v253:mutbuf,v254:mutbuf,v260:u64)
  v269:u64 = const() {"value":4096}
  v270:u64 = const() {"value":200}
  v271:u64 = int.add.wrap(v269,v270)
  v272:u64 = call(v254,v271) {"function":"qmodulec0_f41"}
  v273:u64 = const() {"value":208}
  v274:u64 = int.add.wrap(v269,v273)
  v275:u64 = call(v254,v274) {"function":"qmodulec0_f41"}
  v276:u64 = const() {"value":8}
  v277:u64 = int.add.wrap(v275,v276)
  v278:u64 = call(v254,v277) {"function":"qmodulec0_f41"}
  jump b22(v252,v253,v254,v260,v272,v278)
block b22(v279:readbuf,v280:mutbuf,v281:mutbuf,v287:u64,v288:u64,v289:u64)
  v290:u64 = const() {"value":0}
  v291:bool = compare.ne(v289,v290)
  branch v291 b23(v279,v280,v281,v287,v288,v289) b24(v279,v280,v281,v287,v288)
block b23(v292:readbuf,v293:mutbuf,v294:mutbuf,v300:u64,v301:u64,v302:u64)
  v314:u64 = const() {"value":16}
  v315:u64 = int.add.wrap(v302,v314)
  v316:u64 = call(v294,v315) {"function":"qmodulec0_f41"}
  v317:u64 = call(v294,v301,v316) {"function":"qmoduleb0_f42"}
  v318:u64 = call(v294,v302) {"function":"qmodulec0_f41"}
  jump b22(v292,v293,v294,v300,v301,v318)
block b24(v303:readbuf,v304:mutbuf,v305:mutbuf,v311:u64,v312:u64)
  v319:u64 = call(v305) {"function":"qmoduleb0_f40"}
  v320:u64 = const() {"value":20}
  v321:u64 = const() {"value":7595371767660569960}
  v322:u64 = const() {"value":7021788497383009889}
  v323:u64 = const() {"value":930492013}
  v324:u64 = call(v305,v320,v321,v322,v323) {"function":"qmoduleb0_f44"}
  v325:u64 = const() {"value":4096}
  v326:u64 = const() {"value":184}
  v327:u64 = int.add.wrap(v325,v326)
  v328:u64 = call(v305,v327) {"function":"qmodulec0_f41"}
  v329:u64 = const() {"value":1}
  v330:bool = compare.eq(v328,v329)
  branch v330 b25(v303,v304,v305,v311,v312,v319) b27(v303,v304,v305,v311,v312,v319,v324)
block b25(v331:readbuf,v332:mutbuf,v333:mutbuf,v339:u64,v340:u64,v342:u64)
  v357:u64 = const() {"value":20}
  v358:u64 = const() {"value":7595371767660569960}
  v359:u64 = const() {"value":7021788497383009889}
  v360:u64 = const() {"value":913714797}
  v361:u64 = call(v333,v357,v358,v359,v360) {"function":"qmoduleb0_f44"}
  jump b27(v331,v332,v333,v339,v340,v342,v361)
block b27(v362:readbuf,v363:mutbuf,v364:mutbuf,v370:u64,v371:u64,v373:u64,v374:u64)
  v375:u64 = const() {"value":4096}
  v376:u64 = const() {"value":184}
  v377:u64 = int.add.wrap(v375,v376)
  v378:u64 = call(v364,v377) {"function":"qmodulec0_f41"}
  v379:u64 = const() {"value":4}
  v380:bool = compare.eq(v378,v379)
  branch v380 b28(v362,v363,v364,v370,v371,v373) b30(v362,v363,v364,v370,v371,v373,v374)
block b28(v381:readbuf,v382:mutbuf,v383:mutbuf,v389:u64,v390:u64,v392:u64)
  v407:u64 = const() {"value":20}
  v408:u64 = const() {"value":7595371767660569960}
  v409:u64 = const() {"value":7021788497383009889}
  v410:u64 = const() {"value":947269229}
  v411:u64 = call(v383,v407,v408,v409,v410) {"function":"qmoduleb0_f44"}
  jump b30(v381,v382,v383,v389,v390,v392,v411)
block b30(v412:readbuf,v413:mutbuf,v414:mutbuf,v420:u64,v421:u64,v423:u64,v424:u64)
  v425:u64 = const() {"value":6}
  v426:u64 = const() {"value":107122480669555}
  v427:u64 = const() {"value":0}
  v428:u64 = call(v414,v425,v426,v427,v427) {"function":"qmoduleb0_f44"}
  v429:u64 = call(v414,v423,v428,v424) {"function":"qmoduleb0_f43"}
  v430:u64 = const() {"value":111516500389741}
  v431:u64 = call(v414,v425,v430,v427,v427) {"function":"qmoduleb0_f44"}
  v432:u64 = const() {"value":4096}
  v433:u64 = const() {"value":128}
  v434:u64 = int.add.wrap(v432,v433)
  v435:u64 = call(v414,v434) {"function":"qmodulec0_f41"}
  v436:u64 = const() {"value":2}
  v437:u64 = call(v414,v435,v436) {"function":"qmoduleb0_f23"}
  v438:u64 = call(v414,v437) {"function":"qmoduleb0_f37"}
  v439:u64 = call(v414,v423,v431,v438) {"function":"qmoduleb0_f43"}
  v440:u64 = const() {"value":7}
  v441:u64 = const() {"value":32497657166461029}
  v442:u64 = call(v414,v440,v441,v427,v427) {"function":"qmoduleb0_f44"}
  v443:u64 = call(v414,v423,v442,v420) {"function":"qmoduleb0_f43"}
  v444:u64 = const() {"value":9}
  v445:u64 = const() {"value":7957695015192261990}
  v446:u64 = const() {"value":115}
  v447:u64 = call(v414,v444,v445,v446,v427) {"function":"qmoduleb0_f44"}
  v448:u64 = call(v414,v423,v447,v421) {"function":"qmoduleb0_f43"}
  v449:u64 = const() {"value":120}
  v450:u64 = int.add.wrap(v432,v449)
  v451:u64 = const() {"value":2000}
  v452:u64 = call(v414,v450,v451) {"function":"qmodulec0_f40"}
  v453:u64 = call(v414,v423,v427) {"function":"qmodulec0_f51"}
  v454:u32 = call(v413,v414,v436,v427) {"function":"qmoduleb0_f1"}
  ret(v454)
end
fn qmoduleb0_f23(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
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
  v34:u64 = call(v23,v26) {"function":"qmoduleb0_f28"}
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
fn qmoduleb0_f28(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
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
  v22:u64 = const() {"value":9}
  v23:u64 = const() {"value":7957695015192261990}
  v24:u64 = const() {"value":115}
  v25:u64 = const() {"value":0}
  v26:u64 = call(v19,v20,v22,v23,v24,v25) {"function":"qmodulec0_f26"}
  v27:bool = compare.ne(v26,v25)
  branch v27 b5(v19) b6(v19,v20)
block b5(v28:mutbuf)
  v32:u64 = const() {"value":4}
  ret(v32)
block b6(v30:mutbuf,v31:u64)
  v33:u64 = const() {"value":4}
  v34:u64 = const() {"value":1701667182}
  v35:u64 = const() {"value":0}
  v36:u64 = call(v30,v31,v33,v34,v35,v35) {"function":"qmodulec0_f26"}
  v37:bool = compare.ne(v36,v35)
  v38:u64 = const() {"value":8}
  v39:u64 = select(v37,v38,v35)
  ret(v39)
end
fn qmoduleb0_f35(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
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
  v12:u64 = const() {"value":83886080}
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
fn qmoduleb0_f36(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":32}
  v6:u64 = call(v0,v5) {"function":"qmoduleb0_f35"}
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
fn qmoduleb0_f37(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = const() {"value":65536}
  v4:u64 = int.sub.wrap(v1,v3)
  v5:u64 = call(v0,v2,v4,v2,v2) {"function":"qmoduleb0_f36"}
  ret(v5)
end
fn qmoduleb0_f38(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":2}
  v3:u64 = const() {"value":0}
  v4:u64 = call(v0,v2,v1,v3,v3) {"function":"qmoduleb0_f36"}
  ret(v4)
end
fn qmoduleb0_f39(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":5}
  v2:u64 = const() {"value":0}
  v3:u64 = call(v0,v1,v2,v2,v2) {"function":"qmoduleb0_f36"}
  ret(v3)
end
fn qmoduleb0_f40(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":6}
  v2:u64 = const() {"value":0}
  v3:u64 = call(v0,v1,v2,v2,v2) {"function":"qmoduleb0_f36"}
  ret(v3)
end
fn qmoduleb0_f41(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":0}
  v6:bool = compare.eq(v4,v5)
  branch v6 b1(v0) b2(v0,v1,v2,v3,v4)
block b1(v7:mutbuf)
  v17:u64 = const() {"value":0}
  ret(v17)
block b2(v12:mutbuf,v13:u64,v14:u64,v15:u64,v16:u64)
  v18:u64 = const() {"value":32}
  v19:u64 = call(v12,v18) {"function":"qmoduleb0_f35"}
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
fn qmoduleb0_f42(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":0}
  v4:u64 = const() {"value":1}
  v5:u64 = call(v0,v1,v3,v2,v4) {"function":"qmoduleb0_f41"}
  ret(v5)
end
fn qmoduleb0_f43(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = const() {"value":24}
  v5:u64 = call(v0,v4) {"function":"qmoduleb0_f35"}
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v5,v6)
  v8:u64 = call(v0,v7,v2) {"function":"qmodulec0_f40"}
  v9:u64 = const() {"value":16}
  v10:u64 = int.add.wrap(v5,v9)
  v11:u64 = call(v0,v10,v3) {"function":"qmodulec0_f40"}
  v12:u64 = int.add.wrap(v1,v9)
  v13:u64 = call(v0,v12) {"function":"qmodulec0_f41"}
  v14:u64 = const() {"value":0}
  v15:bool = compare.eq(v13,v14)
  branch v15 b1(v0,v1,v5) b2(v0,v1,v5,v13)
block b1(v16:mutbuf,v17:u64,v20:u64)
  v28:u64 = const() {"value":8}
  v29:u64 = int.add.wrap(v17,v28)
  v30:u64 = call(v16,v29,v20) {"function":"qmodulec0_f40"}
  jump b3(v16,v17,v20)
block b2(v22:mutbuf,v23:u64,v26:u64,v27:u64)
  v31:u64 = call(v22,v27,v26) {"function":"qmodulec0_f40"}
  jump b3(v22,v23,v26)
block b3(v32:mutbuf,v33:u64,v36:u64)
  v38:u64 = const() {"value":16}
  v39:u64 = int.add.wrap(v33,v38)
  v40:u64 = call(v32,v39,v36) {"function":"qmodulec0_f40"}
  v41:u64 = const() {"value":24}
  v42:u64 = int.add.wrap(v33,v41)
  v43:u64 = call(v32,v42) {"function":"qmodulec0_f41"}
  v44:u64 = const() {"value":1}
  v45:u64 = int.add.wrap(v43,v44)
  v46:u64 = call(v32,v42,v45) {"function":"qmodulec0_f40"}
  v47:u64 = const() {"value":0}
  ret(v47)
end
fn qmoduleb0_f44(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64)
  v5:u64 = call(v0,v1) {"function":"qmoduleb0_f35"}
  v6:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4,v5,v6)
block b1(v7:mutbuf,v8:u64,v9:u64,v10:u64,v11:u64,v12:u64,v13:u64)
  v14:bool = compare.lt(v13,v8)
  branch v14 b2(v7,v8,v9,v10,v11,v12,v13) b3(v7,v8,v12)
block b2(v15:mutbuf,v16:u64,v17:u64,v18:u64,v19:u64,v20:u64,v21:u64)
  v29:u64 = const() {"value":8}
  v30:u64 = int.mul.wrap(v21,v29)
  v31:bool = compare.ge(v21,v29)
  branch v31 b4(v15,v16,v17,v18,v19,v20,v21) b6(v15,v16,v17,v18,v19,v20,v21,v17,v30)
block b3(v22:mutbuf,v23:u64,v27:u64)
  v103:u64 = const() {"value":1}
  v104:u64 = const() {"value":0}
  v105:u64 = call(v22,v103,v27,v23,v104) {"function":"qmoduleb0_f36"}
  ret(v105)
block b4(v32:mutbuf,v33:u64,v34:u64,v35:u64,v36:u64,v37:u64,v38:u64)
  v50:u64 = const() {"value":8}
  v51:u64 = int.sub.wrap(v38,v50)
  v52:u64 = int.mul.wrap(v51,v50)
  jump b6(v32,v33,v34,v35,v36,v37,v38,v35,v52)
block b6(v53:mutbuf,v54:u64,v55:u64,v56:u64,v57:u64,v58:u64,v59:u64,v60:u64,v61:u64)
  v62:u64 = const() {"value":16}
  v63:bool = compare.ge(v59,v62)
  branch v63 b7(v53,v54,v55,v56,v57,v58,v59) b9(v53,v54,v55,v56,v57,v58,v59,v60,v61)
block b7(v64:mutbuf,v65:u64,v66:u64,v67:u64,v68:u64,v69:u64,v70:u64)
  v82:u64 = const() {"value":16}
  v83:u64 = int.sub.wrap(v70,v82)
  v84:u64 = const() {"value":8}
  v85:u64 = int.mul.wrap(v83,v84)
  jump b9(v64,v65,v66,v67,v68,v69,v70,v68,v85)
block b9(v86:mutbuf,v87:u64,v88:u64,v89:u64,v90:u64,v91:u64,v92:u64,v93:u64,v94:u64)
  v95:u64 = int.add.wrap(v91,v92)
  v96:u64 = int.shr.checked(v93,v94)
  v97:u64 = const() {"value":255}
  v98:u64 = bit.and(v96,v97)
  v99:usize = int.cast(v95) {"mode":"wrap"}
  v100:u8 = int.cast(v98) {"mode":"wrap"}
  _ = buffer.store(v86,v99,v100)
  v101:u64 = const() {"value":1}
  v102:u64 = int.add.wrap(v92,v101)
  jump b1(v86,v87,v88,v89,v90,v91,v102)
end
fn qx0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v2)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":83886080}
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
  v29:u64 = const() {"value":3544424528312617288}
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
  v147:u64 = const() {"value":3544415732219595080}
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
fn qy0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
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
  v29:u64 = const() {"value":3544424502391818568}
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
  v147:u64 = const() {"value":3544406910205774152}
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
