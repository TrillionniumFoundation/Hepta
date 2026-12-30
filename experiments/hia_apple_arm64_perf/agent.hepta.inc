hia-asm.v1 hepta.hia.program.v9 m5_agent
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":56}
  v6:bool = compare.ne(v4,v5)
  branch v6 b2(v0,v1,v2,v6) b1(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v15:usize = buffer.len(v8)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":480}
  v18:bool = compare.lt(v16,v17)
  jump b2(v7,v8,v9,v18)
block b2(v11:readbuf,v12:mutbuf,v13:mutbuf,v14:bool)
  branch v14 b3(v11,v12,v13) b4(v11,v12,v13)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf)
  v25:u64 = const() {"value":4294967295}
  v26:u32 = int.cast(v25) {"mode":"wrap"}
  ret(v26)
block b4(v22:readbuf,v23:mutbuf,v24:mutbuf)
  v27:u64 = const() {"value":0}
  v28:usize = int.cast(v27) {"mode":"wrap"}
  v29:u64 = buffer.load.u64.le(v22,v28)
  v30:u64 = const() {"value":1}
  v31:bool = compare.gt(v29,v30)
  branch v31 b5(v22,v23,v24) b6(v22,v23,v24,v29)
block b5(v32:readbuf,v33:mutbuf,v34:mutbuf)
  v40:u64 = const() {"value":4294967295}
  v41:u32 = int.cast(v40) {"mode":"wrap"}
  ret(v41)
block b6(v36:readbuf,v37:mutbuf,v38:mutbuf,v39:u64)
  v42:u64 = const() {"value":24}
  v43:usize = int.cast(v42) {"mode":"wrap"}
  v44:u64 = buffer.load.u64.le(v36,v43)
  v45:u64 = const() {"value":32}
  v46:u64 = int.shr.checked(v44,v45)
  v47:u64 = const() {"value":4292870175}
  v48:u64 = bit.and(v46,v47)
  v49:u64 = const() {"value":1384120331}
  v50:bool = compare.ne(v48,v49)
  branch v50 b7(v36,v37,v38) b8(v36,v37,v38,v39,v46)
block b7(v51:readbuf,v52:mutbuf,v53:mutbuf)
  v61:u64 = const() {"value":4294967295}
  v62:u32 = int.cast(v61) {"mode":"wrap"}
  ret(v62)
block b8(v56:readbuf,v57:mutbuf,v58:mutbuf,v59:u64,v60:u64)
  v63:u64 = const() {"value":5}
  v64:u64 = int.shr.checked(v60,v63)
  v65:u64 = const() {"value":65535}
  v66:u64 = bit.and(v64,v65)
  v67:u64 = const() {"value":1}
  jump b9(v56,v57,v58,v59,v60,v66,v67)
block b9(v68:readbuf,v69:mutbuf,v70:mutbuf,v71:u64,v72:u64,v73:u64,v74:u64)
  v75:u64 = const() {"value":4}
  v76:bool = compare.le(v74,v75)
  branch v76 b10(v68,v69,v70,v71,v72,v73,v74) b11(v68,v69,v70,v71,v72,v73,v74,v76)
block b10(v77:readbuf,v78:mutbuf,v79:mutbuf,v80:u64,v81:u64,v82:u64,v83:u64)
  v93:u64 = const() {"value":1}
  v94:u64 = int.shl.checked(v93,v83)
  v95:u64 = int.add.wrap(v94,v93)
  v96:bool = compare.ne(v82,v95)
  jump b11(v77,v78,v79,v80,v81,v82,v83,v96)
block b11(v85:readbuf,v86:mutbuf,v87:mutbuf,v88:u64,v89:u64,v90:u64,v91:u64,v92:bool)
  branch v92 b12(v85,v86,v87,v88,v89,v90,v91) b13(v85,v86,v87,v88,v89,v91)
block b12(v97:readbuf,v98:mutbuf,v99:mutbuf,v100:u64,v101:u64,v102:u64,v103:u64)
  v111:u64 = const() {"value":1}
  v112:u64 = int.add.wrap(v103,v111)
  jump b9(v97,v98,v99,v100,v101,v102,v112)
block b13(v104:readbuf,v105:mutbuf,v106:mutbuf,v107:u64,v108:u64,v110:u64)
  v113:u64 = const() {"value":4}
  v114:bool = compare.gt(v110,v113)
  branch v114 b14(v104,v105,v106) b15(v104,v105,v106,v107,v108,v110)
block b14(v115:readbuf,v116:mutbuf,v117:mutbuf)
  v129:u64 = const() {"value":4294967295}
  v130:u32 = int.cast(v129) {"mode":"wrap"}
  ret(v130)
block b15(v122:readbuf,v123:mutbuf,v124:mutbuf,v125:u64,v126:u64,v128:u64)
  v131:u64 = const() {"value":185139497}
  v132:u64 = const() {"value":10}
  v133:u64 = int.shl.checked(v128,v132)
  v134:u64 = bit.or(v131,v133)
  v135:u64 = const() {"value":8}
  v136:usize = int.cast(v135) {"mode":"wrap"}
  v137:u64 = buffer.load.u64.le(v122,v136)
  v138:u64 = const() {"value":3098759294917542889}
  v139:bool = compare.ne(v137,v138)
  branch v139 b16(v122,v123,v124) b17(v122,v123,v124,v125,v126,v134)
block b16(v140:readbuf,v141:mutbuf,v142:mutbuf)
  v156:u64 = const() {"value":4294967295}
  v157:u32 = int.cast(v156) {"mode":"wrap"}
  ret(v157)
block b17(v148:readbuf,v149:mutbuf,v150:mutbuf,v151:u64,v152:u64,v155:u64)
  v158:u64 = const() {"value":16}
  v159:usize = int.cast(v158) {"mode":"wrap"}
  v160:u64 = buffer.load.u64.le(v148,v159)
  v161:u64 = const() {"value":7710445455078851562}
  v162:bool = compare.ne(v160,v161)
  branch v162 b18(v148,v149,v150) b19(v148,v149,v150,v151,v152,v155)
block b18(v163:readbuf,v164:mutbuf,v165:mutbuf)
  v179:u64 = const() {"value":4294967295}
  v180:u32 = int.cast(v179) {"mode":"wrap"}
  ret(v180)
block b19(v171:readbuf,v172:mutbuf,v173:mutbuf,v174:u64,v175:u64,v178:u64)
  v181:u64 = const() {"value":24}
  v182:usize = int.cast(v181) {"mode":"wrap"}
  v183:u64 = buffer.load.u64.le(v171,v182)
  v184:u64 = const() {"value":1242169641}
  v185:u64 = const() {"value":32}
  v186:u64 = int.shl.checked(v175,v185)
  v187:u64 = bit.or(v184,v186)
  v188:bool = compare.ne(v183,v187)
  branch v188 b20(v171,v172,v173) b21(v171,v172,v173,v174,v175,v178)
block b20(v189:readbuf,v190:mutbuf,v191:mutbuf)
  v205:u64 = const() {"value":4294967295}
  v206:u32 = int.cast(v205) {"mode":"wrap"}
  ret(v206)
block b21(v197:readbuf,v198:mutbuf,v199:mutbuf,v200:u64,v201:u64,v204:u64)
  v207:u64 = const() {"value":32}
  v208:usize = int.cast(v207) {"mode":"wrap"}
  v209:u64 = buffer.load.u64.le(v197,v208)
  v210:u64 = const() {"value":3098477819689925929}
  v211:bool = compare.ne(v209,v210)
  branch v211 b22(v197,v198,v199) b23(v197,v198,v199,v200,v201,v204)
block b22(v212:readbuf,v213:mutbuf,v214:mutbuf)
  v228:u64 = const() {"value":4294967295}
  v229:u32 = int.cast(v228) {"mode":"wrap"}
  ret(v229)
block b23(v220:readbuf,v221:mutbuf,v222:mutbuf,v223:u64,v224:u64,v227:u64)
  v230:u64 = const() {"value":40}
  v231:usize = int.cast(v230) {"mode":"wrap"}
  v232:u64 = buffer.load.u64.le(v220,v231)
  v233:u64 = const() {"value":3028956486232506665}
  v234:bool = compare.ne(v232,v233)
  branch v234 b24(v220,v221,v222) b25(v220,v221,v222,v223,v224,v227)
block b24(v235:readbuf,v236:mutbuf,v237:mutbuf)
  v251:u64 = const() {"value":4294967295}
  v252:u32 = int.cast(v251) {"mode":"wrap"}
  ret(v252)
block b25(v243:readbuf,v244:mutbuf,v245:mutbuf,v246:u64,v247:u64,v250:u64)
  v253:u64 = const() {"value":48}
  v254:usize = int.cast(v253) {"mode":"wrap"}
  v255:u64 = buffer.load.u64.le(v243,v254)
  v256:u64 = const() {"value":3596551104}
  v257:bool = compare.ne(v255,v256)
  branch v257 b26(v243,v244,v245) b27(v243,v244,v245,v246,v247,v250)
block b26(v258:readbuf,v259:mutbuf,v260:mutbuf)
  v274:u64 = const() {"value":4294967295}
  v275:u32 = int.cast(v274) {"mode":"wrap"}
  ret(v275)
block b27(v266:readbuf,v267:mutbuf,v268:mutbuf,v269:u64,v270:u64,v273:u64)
  v276:u64 = const() {"value":0}
  v277:u64 = const() {"value":480}
  v278:usize = int.cast(v276) {"mode":"wrap"}
  v279:usize = int.cast(v277) {"mode":"wrap"}
  v280:u8 = int.cast(v276) {"mode":"wrap"}
  _ = buffer.fill_range(v267,v278,v279,v280)
  v281:u64 = const() {"value":44}
  v282:u64 = const() {"value":112}
  v283:bool = compare.eq(v269,v276)
  branch v283 b28(v266,v267,v268,v270,v281,v282) b29(v266,v267,v268,v273)
block b28(v284:readbuf,v285:mutbuf,v286:mutbuf,v288:u64,v292:u64,v293:u64)
  v304:u64 = const() {"value":320}
  v305:u64 = const() {"value":3098759294917542889}
  v306:usize = int.cast(v304) {"mode":"wrap"}
  _ = buffer.store.u64.le(v285,v306,v305)
  v307:u64 = const() {"value":328}
  v308:u64 = const() {"value":7710445455078851562}
  v309:usize = int.cast(v307) {"mode":"wrap"}
  _ = buffer.store.u64.le(v285,v309,v308)
  v310:u64 = const() {"value":336}
  v311:u64 = const() {"value":1242169641}
  v312:u64 = const() {"value":32}
  v313:u64 = int.shl.checked(v288,v312)
  v314:u64 = bit.or(v311,v313)
  v315:usize = int.cast(v310) {"mode":"wrap"}
  _ = buffer.store.u64.le(v285,v315,v314)
  v316:u64 = const() {"value":344}
  v317:u64 = const() {"value":3098477819689925929}
  v318:usize = int.cast(v316) {"mode":"wrap"}
  _ = buffer.store.u64.le(v285,v318,v317)
  v319:u64 = const() {"value":352}
  v320:u64 = const() {"value":3028956486232506665}
  v321:usize = int.cast(v319) {"mode":"wrap"}
  _ = buffer.store.u64.le(v285,v321,v320)
  v322:u64 = const() {"value":360}
  v323:u64 = const() {"value":3026704697363727296}
  v324:usize = int.cast(v322) {"mode":"wrap"}
  _ = buffer.store.u64.le(v285,v324,v323)
  v325:u64 = const() {"value":368}
  v326:u64 = const() {"value":3746996824091656193}
  v327:usize = int.cast(v325) {"mode":"wrap"}
  _ = buffer.store.u64.le(v285,v327,v326)
  v328:u64 = const() {"value":376}
  v329:usize = int.cast(v328) {"mode":"wrap"}
  _ = buffer.store.u64.le(v285,v329,v305)
  v330:u64 = const() {"value":384}
  v331:usize = int.cast(v330) {"mode":"wrap"}
  _ = buffer.store.u64.le(v285,v331,v308)
  v332:u64 = const() {"value":392}
  v333:u64 = int.shl.checked(v288,v312)
  v334:u64 = bit.or(v311,v333)
  v335:usize = int.cast(v332) {"mode":"wrap"}
  _ = buffer.store.u64.le(v285,v335,v334)
  v336:u64 = const() {"value":400}
  v337:usize = int.cast(v336) {"mode":"wrap"}
  _ = buffer.store.u64.le(v285,v337,v317)
  v338:u64 = const() {"value":408}
  v339:usize = int.cast(v338) {"mode":"wrap"}
  _ = buffer.store.u64.le(v285,v339,v320)
  v340:u64 = const() {"value":416}
  v341:u64 = const() {"value":7710725782879863841}
  v342:usize = int.cast(v340) {"mode":"wrap"}
  _ = buffer.store.u64.le(v285,v342,v341)
  v343:u64 = const() {"value":424}
  v344:u64 = const() {"value":15447069371498757763}
  v345:usize = int.cast(v343) {"mode":"wrap"}
  _ = buffer.store.u64.le(v285,v345,v344)
  jump b30(v284,v285,v286,v292,v293)
block b29(v294:readbuf,v295:mutbuf,v296:mutbuf,v301:u64)
  v346:u64 = const() {"value":28}
  v347:u64 = const() {"value":80}
  v348:u64 = const() {"value":320}
  v349:u64 = const() {"value":5404601070955593737}
  v350:usize = int.cast(v348) {"mode":"wrap"}
  _ = buffer.store.u64.le(v295,v350,v349)
  v351:u64 = const() {"value":328}
  v352:u64 = const() {"value":1242169641}
  v353:u64 = const() {"value":32}
  v354:u64 = int.shl.checked(v301,v353)
  v355:u64 = bit.or(v352,v354)
  v356:usize = int.cast(v351) {"mode":"wrap"}
  _ = buffer.store.u64.le(v295,v356,v355)
  v357:u64 = const() {"value":336}
  v358:u64 = const() {"value":5332544670918508841}
  v359:usize = int.cast(v357) {"mode":"wrap"}
  _ = buffer.store.u64.le(v295,v359,v358)
  v360:u64 = const() {"value":344}
  v361:u64 = const() {"value":3026704697363727296}
  v362:usize = int.cast(v360) {"mode":"wrap"}
  _ = buffer.store.u64.le(v295,v362,v361)
  v363:u64 = const() {"value":352}
  v364:u64 = const() {"value":3746996274335842305}
  v365:usize = int.cast(v363) {"mode":"wrap"}
  _ = buffer.store.u64.le(v295,v365,v364)
  v366:u64 = const() {"value":360}
  v367:usize = int.cast(v366) {"mode":"wrap"}
  _ = buffer.store.u64.le(v295,v367,v349)
  v368:u64 = const() {"value":368}
  v369:u64 = int.shl.checked(v301,v353)
  v370:u64 = bit.or(v352,v369)
  v371:usize = int.cast(v368) {"mode":"wrap"}
  _ = buffer.store.u64.le(v295,v371,v370)
  v372:u64 = const() {"value":376}
  v373:usize = int.cast(v372) {"mode":"wrap"}
  _ = buffer.store.u64.le(v295,v373,v358)
  v374:u64 = const() {"value":384}
  v375:u64 = const() {"value":7710725782879863841}
  v376:usize = int.cast(v374) {"mode":"wrap"}
  _ = buffer.store.u64.le(v295,v376,v375)
  v377:u64 = const() {"value":392}
  v378:u64 = const() {"value":15447069371498757891}
  v379:usize = int.cast(v377) {"mode":"wrap"}
  _ = buffer.store.u64.le(v295,v379,v378)
  jump b30(v294,v295,v296,v346,v347)
block b30(v380:readbuf,v381:mutbuf,v382:mutbuf,v388:u64,v389:u64)
  v390:u64 = const() {"value":320}
  v391:u64 = int.add.wrap(v389,v390)
  v392:u64 = const() {"value":32}
  v393:u64 = int.add.wrap(v391,v392)
  v394:u64 = const() {"value":0}
  v395:u64 = const() {"value":72057649854544591}
  v396:usize = int.cast(v394) {"mode":"wrap"}
  _ = buffer.store.u64.le(v381,v396,v395)
  v397:u64 = const() {"value":8}
  v398:u64 = const() {"value":1}
  v399:u64 = int.shl.checked(v398,v392)
  v400:usize = int.cast(v397) {"mode":"wrap"}
  _ = buffer.store.u64.le(v381,v400,v399)
  v401:u64 = const() {"value":16}
  v402:u64 = const() {"value":4}
  v403:u64 = const() {"value":280}
  v404:u64 = int.shl.checked(v403,v392)
  v405:u64 = bit.or(v402,v404)
  v406:usize = int.cast(v401) {"mode":"wrap"}
  _ = buffer.store.u64.le(v381,v406,v405)
  v407:u64 = const() {"value":25}
  v408:u64 = const() {"value":152}
  v409:u64 = int.shl.checked(v408,v392)
  v410:u64 = bit.or(v407,v409)
  v411:usize = int.cast(v392) {"mode":"wrap"}
  _ = buffer.store.u64.le(v381,v411,v410)
  v412:u64 = const() {"value":64}
  v413:usize = int.cast(v412) {"mode":"wrap"}
  _ = buffer.store.u64.le(v381,v413,v389)
  v414:u64 = const() {"value":72}
  v415:usize = int.cast(v414) {"mode":"wrap"}
  _ = buffer.store.u64.le(v381,v415,v390)
  v416:u64 = const() {"value":80}
  v417:usize = int.cast(v416) {"mode":"wrap"}
  _ = buffer.store.u64.le(v381,v417,v389)
  v418:u64 = const() {"value":88}
  v419:u64 = const() {"value":7}
  v420:u64 = int.shl.checked(v419,v392)
  v421:u64 = bit.or(v419,v420)
  v422:usize = int.cast(v418) {"mode":"wrap"}
  _ = buffer.store.u64.le(v381,v422,v421)
  v423:u64 = const() {"value":96}
  v424:usize = int.cast(v423) {"mode":"wrap"}
  _ = buffer.store.u64.le(v381,v424,v398)
  v425:u64 = const() {"value":104}
  v426:u64 = const() {"value":128060447022943}
  v427:usize = int.cast(v425) {"mode":"wrap"}
  _ = buffer.store.u64.le(v381,v427,v426)
  v428:u64 = const() {"value":120}
  v429:u64 = const() {"value":92738097012575}
  v430:usize = int.cast(v428) {"mode":"wrap"}
  _ = buffer.store.u64.le(v381,v430,v429)
  v431:u64 = const() {"value":144}
  v432:usize = int.cast(v431) {"mode":"wrap"}
  _ = buffer.store.u64.le(v381,v432,v389)
  v433:u64 = int.shl.checked(v402,v392)
  v434:u64 = bit.or(v390,v433)
  v435:usize = int.cast(v408) {"mode":"wrap"}
  _ = buffer.store.u64.le(v381,v435,v434)
  v436:u64 = const() {"value":160}
  v437:usize = int.cast(v436) {"mode":"wrap"}
  _ = buffer.store.u64.le(v381,v437,v391)
  v438:u64 = const() {"value":168}
  v439:u64 = const() {"value":2147484672}
  v440:usize = int.cast(v438) {"mode":"wrap"}
  _ = buffer.store.u64.le(v381,v440,v439)
  v441:u64 = const() {"value":184}
  v442:u64 = const() {"value":50}
  v443:u64 = const() {"value":24}
  v444:u64 = int.shl.checked(v443,v392)
  v445:u64 = bit.or(v442,v444)
  v446:usize = int.cast(v441) {"mode":"wrap"}
  _ = buffer.store.u64.le(v381,v446,v445)
  v447:u64 = const() {"value":192}
  v448:u64 = const() {"value":13}
  v449:u64 = const() {"value":48}
  v450:u64 = int.shl.checked(v448,v449)
  v451:u64 = bit.or(v398,v450)
  v452:usize = int.cast(v447) {"mode":"wrap"}
  _ = buffer.store.u64.le(v381,v452,v451)
  v453:u64 = const() {"value":208}
  v454:u64 = const() {"value":2}
  v455:u64 = int.shl.checked(v443,v392)
  v456:u64 = bit.or(v454,v455)
  v457:usize = int.cast(v453) {"mode":"wrap"}
  _ = buffer.store.u64.le(v381,v457,v456)
  v458:u64 = const() {"value":216}
  v459:u64 = int.shl.checked(v454,v392)
  v460:u64 = bit.or(v391,v459)
  v461:usize = int.cast(v458) {"mode":"wrap"}
  _ = buffer.store.u64.le(v381,v461,v460)
  v462:u64 = const() {"value":224}
  v463:u64 = int.shl.checked(v401,v392)
  v464:u64 = bit.or(v393,v463)
  v465:usize = int.cast(v462) {"mode":"wrap"}
  _ = buffer.store.u64.le(v381,v465,v464)
  v466:u64 = const() {"value":232}
  v467:u64 = const() {"value":11}
  v468:u64 = int.shl.checked(v416,v392)
  v469:u64 = bit.or(v467,v468)
  v470:usize = int.cast(v466) {"mode":"wrap"}
  _ = buffer.store.u64.le(v381,v470,v469)
  v471:u64 = const() {"value":248}
  v472:u64 = int.shl.checked(v454,v392)
  v473:usize = int.cast(v471) {"mode":"wrap"}
  _ = buffer.store.u64.le(v381,v473,v472)
  v474:u64 = const() {"value":256}
  v475:usize = int.cast(v474) {"mode":"wrap"}
  _ = buffer.store.u64.le(v381,v475,v454)
  v476:u64 = const() {"value":15}
  v477:u64 = int.shl.checked(v476,v392)
  v478:u64 = bit.or(v398,v477)
  v479:u64 = const() {"value":40}
  v480:u64 = int.shl.checked(v398,v479)
  v481:u64 = bit.or(v478,v480)
  v482:usize = int.cast(v391) {"mode":"wrap"}
  _ = buffer.store.u64.le(v381,v482,v481)
  v483:u64 = int.add.wrap(v391,v401)
  v484:u64 = int.shl.checked(v476,v392)
  v485:u64 = bit.or(v419,v484)
  v486:u64 = int.shl.checked(v398,v479)
  v487:u64 = bit.or(v485,v486)
  v488:usize = int.cast(v483) {"mode":"wrap"}
  _ = buffer.store.u64.le(v381,v488,v487)
  v489:u64 = int.add.wrap(v391,v443)
  v490:usize = int.cast(v489) {"mode":"wrap"}
  _ = buffer.store.u64.le(v381,v490,v388)
  v491:u64 = const() {"value":6845595014650879744}
  v492:usize = int.cast(v393) {"mode":"wrap"}
  _ = buffer.store.u64.le(v381,v492,v491)
  v493:u64 = int.add.wrap(v393,v397)
  v494:u64 = const() {"value":7630696}
  v495:usize = int.cast(v493) {"mode":"wrap"}
  _ = buffer.store.u64.le(v381,v495,v494)
  v496:u64 = int.add.wrap(v393,v401)
  v497:u32 = int.cast(v496) {"mode":"wrap"}
  ret(v497)
end
