hia-asm.v1 hepta.hia.program.v9 darwin_host
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":8}
  v6:bool = compare.lt(v4,v5)
  branch v6 b2(v0,v1,v2,v4,v6) b1(v0,v1,v2,v4)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf,v10:u64)
  v17:u64 = const() {"value":8388608}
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
  v60:u64 = const() {"value":3544419035099777352}
  v61:bool = compare.eq(v59,v60)
  v62:u64 = const() {"value":3616476629137705288}
  v63:bool = compare.eq(v59,v62)
  v64:bool = bool.or(v61,v63)
  branch v64 b9(v51,v52,v53,v54,v59) b10(v51,v52,v53,v54)
block b9(v65:readbuf,v66:mutbuf,v67:mutbuf,v68:u64,v69:u64)
  v75:u64 = const() {"value":16}
  v76:bool = compare.lt(v68,v75)
  v77:u64 = const() {"value":1048584}
  v78:bool = compare.gt(v68,v77)
  v79:bool = bool.or(v76,v78)
  branch v79 b11(v65,v66,v67) b12(v65,v66,v67,v68,v69)
block b10(v70:readbuf,v71:mutbuf,v72:mutbuf,v73:u64)
  v117:u64 = const() {"value":0}
  v118:u64 = const() {"value":1048576}
  v119:u64 = call(v70,v71,v72,v117,v73,v118) {"function":"f7"}
  v120:u64 = const() {"value":1}
  v121:bool = compare.ne(v119,v120)
  v122:u64 = const() {"value":3}
  v123:bool = compare.ne(v119,v122)
  v124:bool = bool.and(v121,v123)
  v125:u64 = const() {"value":16}
  v126:bool = compare.ne(v119,v125)
  v127:bool = bool.and(v124,v126)
  v128:u64 = const() {"value":35}
  v129:bool = compare.ne(v119,v128)
  v130:bool = bool.and(v127,v129)
  v131:u64 = const() {"value":48}
  v132:bool = compare.ne(v119,v131)
  v133:bool = bool.and(v130,v132)
  branch v133 b15(v70,v71,v72) b16(v70,v71,v72,v73,v119)
block b11(v80:readbuf,v81:mutbuf,v82:mutbuf)
  v90:u64 = const() {"value":4294967295}
  v91:u32 = int.cast(v90) {"mode":"wrap"}
  ret(v91)
block b12(v85:readbuf,v86:mutbuf,v87:mutbuf,v88:u64,v89:u64)
  v92:u64 = const() {"value":8}
  v93:u64 = int.sub.wrap(v88,v92)
  v94:u64 = const() {"value":2097152}
  v95:u64 = call(v85,v86,v87,v92,v93,v94) {"function":"f8"}
  v96:u64 = const() {"value":0}
  v97:bool = compare.eq(v95,v96)
  v98:u64 = const() {"value":1048576}
  v99:bool = compare.gt(v95,v98)
  v100:bool = bool.or(v97,v99)
  branch v100 b13(v85,v86,v87) b14(v85,v86,v87,v89,v95)
block b13(v101:readbuf,v102:mutbuf,v103:mutbuf)
  v113:u64 = const() {"value":4294967295}
  v114:u32 = int.cast(v113) {"mode":"wrap"}
  ret(v114)
block b14(v107:readbuf,v108:mutbuf,v109:mutbuf,v111:u64,v112:u64)
  v115:u64 = const() {"value":2097152}
  v116:u32 = call(v108,v109,v111,v115,v112) {"function":"f1"}
  ret(v116)
block b15(v134:readbuf,v135:mutbuf,v136:mutbuf)
  v146:u64 = const() {"value":4294967295}
  v147:u32 = int.cast(v146) {"mode":"wrap"}
  ret(v147)
block b16(v140:readbuf,v141:mutbuf,v142:mutbuf,v143:u64,v145:u64)
  v148:u64 = const() {"value":8192}
  v149:u64 = const() {"value":32}
  v150:bool = compare.gt(v145,v149)
  branch v150 b17(v140,v141,v142,v143,v145) b19(v140,v141,v142,v143,v145,v145,v148)
block b17(v151:readbuf,v152:mutbuf,v153:mutbuf,v154:u64,v156:u64)
  v167:u64 = const() {"value":32}
  v168:u64 = int.sub.wrap(v156,v167)
  v169:u64 = const() {"value":320}
  jump b19(v151,v152,v153,v154,v156,v168,v169)
block b19(v170:readbuf,v171:mutbuf,v172:mutbuf,v173:u64,v175:u64,v176:u64,v177:u64)
  v178:u64 = const() {"value":1048832}
  v179:u64 = const() {"value":3549210637970262344}
  v180:usize = int.cast(v178) {"mode":"wrap"}
  _ = buffer.store.u64.le(v172,v180,v179)
  v181:u64 = const() {"value":0}
  jump b20(v170,v171,v172,v173,v175,v176,v177,v181)
block b20(v182:readbuf,v183:mutbuf,v184:mutbuf,v185:u64,v187:u64,v188:u64,v190:u64,v191:u64)
  v192:bool = compare.lt(v191,v188)
  branch v192 b21(v182,v183,v184,v185,v187,v188,v190,v191) b22(v182,v183,v184,v187,v188,v190)
block b21(v193:readbuf,v194:mutbuf,v195:mutbuf,v196:u64,v198:u64,v199:u64,v201:u64,v202:u64)
  v213:u64 = const() {"value":1048576}
  v214:u64 = const() {"value":16}
  v215:u64 = int.mul.wrap(v214,v202)
  v216:u64 = int.add.wrap(v213,v215)
  v217:usize = int.cast(v216) {"mode":"wrap"}
  v218:u64 = buffer.load.u64.le(v195,v217)
  v219:u64 = const() {"value":1048584}
  v220:u64 = int.add.wrap(v219,v215)
  v221:usize = int.cast(v220) {"mode":"wrap"}
  v222:u64 = buffer.load.u64.le(v195,v221)
  v223:bool = compare.gt(v218,v196)
  v224:u64 = int.sub.wrap(v196,v218)
  v225:bool = compare.gt(v222,v224)
  v226:bool = bool.or(v223,v225)
  v227:bool = compare.gt(v222,v213)
  v228:bool = bool.or(v226,v227)
  branch v228 b23(v193,v194,v195) b24(v193,v194,v195,v196,v198,v199,v201,v202,v218,v222)
block b22(v203:readbuf,v204:mutbuf,v205:mutbuf,v208:u64,v209:u64,v211:u64)
  v386:u64 = const() {"value":32}
  v387:bool = compare.gt(v208,v386)
  branch v387 b31(v203,v204,v205,v209,v211) b32(v203,v204,v205,v209,v211)
block b23(v229:readbuf,v230:mutbuf,v231:mutbuf)
  v253:u64 = const() {"value":4294967295}
  v254:u32 = int.cast(v253) {"mode":"wrap"}
  ret(v254)
block b24(v241:readbuf,v242:mutbuf,v243:mutbuf,v244:u64,v246:u64,v247:u64,v249:u64,v250:u64,v251:u64,v252:u64)
  v255:u64 = const() {"value":0}
  v256:u64 = const() {"value":1048576}
  v257:usize = int.cast(v255) {"mode":"wrap"}
  v258:usize = int.cast(v256) {"mode":"wrap"}
  v259:u8 = int.cast(v255) {"mode":"wrap"}
  _ = buffer.fill_range(v243,v257,v258,v259)
  v260:u64 = const() {"value":1}
  v261:bool = compare.eq(v247,v260)
  branch v261 b25(v241,v242,v243,v251,v252) b26(v241,v242,v243,v244,v246,v247,v249,v250,v251,v252)
block b25(v262:readbuf,v263:mutbuf,v264:mutbuf,v272:u64,v273:u64)
  v286:u64 = const() {"value":0}
  v287:u64 = call(v262,v263,v264,v272,v273,v286) {"function":"f9"}
  v288:bool = compare.eq(v287,v286)
  v289:u64 = const() {"value":1048576}
  v290:bool = compare.gt(v287,v289)
  v291:bool = bool.or(v288,v290)
  v292:u64 = const() {"value":4294967295}
  v293:u32 = int.cast(v292) {"mode":"wrap"}
  v294:u32 = int.cast(v287) {"mode":"wrap"}
  v295:u32 = select(v291,v293,v294)
  ret(v295)
block b26(v274:readbuf,v275:mutbuf,v276:mutbuf,v277:u64,v279:u64,v280:u64,v282:u64,v283:u64,v284:u64,v285:u64)
  v296:u64 = const() {"value":2097152}
  v297:u64 = const() {"value":1048576}
  v298:u64 = const() {"value":0}
  v299:usize = int.cast(v296) {"mode":"wrap"}
  v300:usize = int.cast(v297) {"mode":"wrap"}
  v301:u8 = int.cast(v298) {"mode":"wrap"}
  _ = buffer.fill_range(v276,v299,v300,v301)
  v302:u64 = call(v274,v275,v276,v284,v285,v296) {"function":"f8"}
  v303:bool = compare.eq(v302,v298)
  v304:bool = compare.gt(v302,v297)
  v305:bool = bool.or(v303,v304)
  v306:u64 = const() {"value":13631488}
  v307:bool = compare.gt(v282,v306)
  v308:bool = bool.or(v305,v307)
  branch v308 b27(v274,v275,v276) b28(v274,v275,v276,v277,v279,v280,v282,v283,v302)
block b27(v309:readbuf,v310:mutbuf,v311:mutbuf)
  v335:u64 = const() {"value":4294967295}
  v336:u32 = int.cast(v335) {"mode":"wrap"}
  ret(v336)
block b28(v322:readbuf,v323:mutbuf,v324:mutbuf,v325:u64,v327:u64,v328:u64,v330:u64,v331:u64,v334:u64)
  v337:u64 = const() {"value":2097152}
  v338:u64 = call(v322,v323,v324,v337,v334,v330) {"function":"f10"}
  v339:u64 = const() {"value":0}
  v340:bool = compare.eq(v338,v339)
  v341:u64 = const() {"value":786432}
  v342:bool = compare.gt(v338,v341)
  v343:bool = bool.or(v340,v342)
  v344:u64 = const() {"value":3}
  v345:u64 = bit.and(v338,v344)
  v346:bool = compare.ne(v345,v339)
  v347:bool = bool.or(v343,v346)
  branch v347 b29(v322,v323,v324) b30(v322,v323,v324,v325,v327,v328,v330,v331,v338)
block b29(v348:readbuf,v349:mutbuf,v350:mutbuf)
  v376:u64 = const() {"value":4294967295}
  v377:u32 = int.cast(v376) {"mode":"wrap"}
  ret(v377)
block b30(v362:readbuf,v363:mutbuf,v364:mutbuf,v365:u64,v367:u64,v368:u64,v370:u64,v371:u64,v375:u64)
  v378:u64 = const() {"value":1048840}
  v379:u64 = const() {"value":8}
  v380:u64 = int.mul.wrap(v379,v371)
  v381:u64 = int.add.wrap(v378,v380)
  v382:usize = int.cast(v381) {"mode":"wrap"}
  _ = buffer.store.u64.le(v364,v382,v375)
  v383:u64 = int.add.wrap(v370,v375)
  v384:u64 = const() {"value":1}
  v385:u64 = int.add.wrap(v371,v384)
  jump b20(v362,v363,v364,v365,v367,v368,v383,v385)
block b31(v388:readbuf,v389:mutbuf,v390:mutbuf,v394:u64,v396:u64)
  v408:u64 = const() {"value":1048832}
  v409:u64 = const() {"value":8}
  v410:u64 = int.mul.wrap(v409,v394)
  v411:u64 = int.add.wrap(v409,v410)
  v412:u64 = const() {"value":3145728}
  v413:u64 = call(v388,v389,v390,v408,v411,v412) {"function":"f11"}
  v414:u64 = const() {"value":320}
  v415:bool = compare.lt(v413,v414)
  v416:u64 = const() {"value":1024}
  v417:bool = compare.gt(v413,v416)
  v418:bool = bool.or(v415,v417)
  v419:u64 = int.sub.wrap(v413,v414)
  v420:u64 = const() {"value":14680064}
  v421:u64 = int.sub.wrap(v420,v396)
  v422:bool = compare.gt(v419,v421)
  v423:bool = bool.or(v418,v422)
  branch v423 b33(v388,v389,v390) b34(v388,v389,v390,v396,v413)
block b32(v398:readbuf,v399:mutbuf,v400:mutbuf,v404:u64,v406:u64)
  v541:u64 = const() {"value":1048840}
  v542:u64 = const() {"value":8}
  v543:u64 = int.mul.wrap(v542,v404)
  v544:u64 = const() {"value":0}
  v545:u64 = call(v398,v399,v400,v541,v543,v544) {"function":"f10"}
  v546:u64 = const() {"value":8192}
  v547:bool = compare.ne(v545,v546)
  branch v547 b41(v398,v399,v400) b42(v398,v399,v400,v406)
block b33(v424:readbuf,v425:mutbuf,v426:mutbuf)
  v446:u64 = const() {"value":4294967295}
  v447:u32 = int.cast(v446) {"mode":"wrap"}
  ret(v447)
block b34(v435:readbuf,v436:mutbuf,v437:mutbuf,v443:u64,v445:u64)
  v448:u64 = const() {"value":0}
  jump b35(v435,v436,v437,v443,v448,v445)
block b35(v449:readbuf,v450:mutbuf,v451:mutbuf,v457:u64,v458:u64,v459:u64)
  v460:u64 = const() {"value":320}
  v461:bool = compare.lt(v458,v460)
  branch v461 b36(v449,v450,v451,v457,v458,v459) b38(v449,v450,v451,v457,v458,v459)
block b36(v462:readbuf,v463:mutbuf,v464:mutbuf,v470:u64,v471:u64,v472:u64)
  v484:u64 = const() {"value":3145728}
  v485:u64 = int.add.wrap(v484,v471)
  v486:usize = int.cast(v485) {"mode":"wrap"}
  v487:u64 = buffer.load.u64.le(v464,v486)
  v488:usize = int.cast(v471) {"mode":"wrap"}
  _ = buffer.store.u64.le(v463,v488,v487)
  v489:u64 = const() {"value":8}
  v490:u64 = int.add.wrap(v471,v489)
  jump b35(v462,v463,v464,v470,v490,v472)
block b38(v491:readbuf,v492:mutbuf,v493:mutbuf,v499:u64,v500:u64,v501:u64)
  v502:bool = compare.lt(v500,v501)
  branch v502 b39(v491,v492,v493,v499,v500,v501) b40(v491,v492,v493,v499,v501)
block b39(v503:readbuf,v504:mutbuf,v505:mutbuf,v511:u64,v512:u64,v513:u64)
  v525:u64 = int.add.wrap(v511,v512)
  v526:u64 = const() {"value":320}
  v527:u64 = int.sub.wrap(v525,v526)
  v528:u64 = const() {"value":3145728}
  v529:u64 = int.add.wrap(v528,v512)
  v530:usize = int.cast(v529) {"mode":"wrap"}
  v531:u8 = buffer.load(v505,v530)
  v532:u64 = int.cast(v531) {"mode":"wrap"}
  v533:usize = int.cast(v527) {"mode":"wrap"}
  v534:u8 = int.cast(v532) {"mode":"wrap"}
  _ = buffer.store(v504,v533,v534)
  v535:u64 = const() {"value":1}
  v536:u64 = int.add.wrap(v512,v535)
  jump b38(v503,v504,v505,v511,v536,v513)
block b40(v514:readbuf,v515:mutbuf,v516:mutbuf,v522:u64,v524:u64)
  v537:u64 = int.add.wrap(v522,v524)
  v538:u64 = const() {"value":320}
  v539:u64 = int.sub.wrap(v537,v538)
  v540:u32 = int.cast(v539) {"mode":"wrap"}
  ret(v540)
block b41(v548:readbuf,v549:mutbuf,v550:mutbuf)
  v568:u64 = const() {"value":4294967295}
  v569:u32 = int.cast(v568) {"mode":"wrap"}
  ret(v569)
block b42(v558:readbuf,v559:mutbuf,v560:mutbuf,v566:u64)
  v570:u64 = const() {"value":128}
  v571:usize = int.cast(v570) {"mode":"wrap"}
  v572:u64 = buffer.load.u64.le(v559,v571)
  v573:bool = compare.lt(v572,v566)
  v574:u64 = const() {"value":14680064}
  v575:bool = compare.gt(v572,v574)
  v576:bool = bool.or(v573,v575)
  v577:u64 = const() {"value":4294967295}
  v578:u32 = int.cast(v577) {"mode":"wrap"}
  v579:u32 = int.cast(v572) {"mode":"wrap"}
  v580:u32 = select(v576,v578,v579)
  ret(v580)
end
fn f1(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":3544419035099777352}
  v6:bool = compare.ne(v2,v5)
  v7:u64 = const() {"value":3616476629137705288}
  v8:bool = compare.ne(v2,v7)
  v9:bool = bool.and(v6,v8)
  branch v9 b1(v0,v1) b2(v0,v1,v2,v3,v4)
block b1(v10:mutbuf,v11:mutbuf)
  v20:u64 = const() {"value":4294967295}
  v21:u32 = int.cast(v20) {"mode":"wrap"}
  ret(v21)
block b2(v15:mutbuf,v16:mutbuf,v17:u64,v18:u64,v19:u64)
  v22:u64 = const() {"value":8192}
  v23:bool = compare.lt(v19,v22)
  v24:u64 = const() {"value":1048576}
  v25:bool = compare.gt(v19,v24)
  v26:bool = bool.or(v23,v25)
  v27:u64 = const() {"value":7}
  v28:u64 = bit.and(v19,v27)
  v29:u64 = const() {"value":0}
  v30:bool = compare.ne(v28,v29)
  v31:bool = bool.or(v26,v30)
  branch v31 b3(v15,v16) b4(v15,v16,v17,v18,v19)
block b3(v32:mutbuf,v33:mutbuf)
  v42:u64 = const() {"value":4294967295}
  v43:u32 = int.cast(v42) {"mode":"wrap"}
  ret(v43)
block b4(v37:mutbuf,v38:mutbuf,v39:u64,v40:u64,v41:u64)
  v44:usize = int.cast(v40) {"mode":"wrap"}
  v45:u64 = buffer.load.u64.le(v38,v44)
  v46:u64 = const() {"value":282584257676671}
  v47:bool = compare.ne(v45,v46)
  branch v47 b5(v37,v38) b6(v37,v38,v39,v40,v41)
block b5(v48:mutbuf,v49:mutbuf)
  v58:u64 = const() {"value":4294967295}
  v59:u32 = int.cast(v58) {"mode":"wrap"}
  ret(v59)
block b6(v53:mutbuf,v54:mutbuf,v55:u64,v56:u64,v57:u64)
  v60:u64 = const() {"value":96}
  v61:u64 = int.add.wrap(v56,v60)
  v62:usize = int.cast(v61) {"mode":"wrap"}
  v63:u64 = buffer.load.u64.le(v54,v62)
  v64:u64 = const() {"value":8192}
  v65:bool = compare.le(v63,v64)
  v66:bool = compare.gt(v63,v57)
  v67:bool = bool.or(v65,v66)
  v68:u64 = const() {"value":3}
  v69:u64 = bit.and(v63,v68)
  v70:u64 = const() {"value":0}
  v71:bool = compare.ne(v69,v70)
  v72:bool = bool.or(v67,v71)
  branch v72 b7(v53,v54) b8(v53,v54,v55,v56,v63)
block b7(v73:mutbuf,v74:mutbuf)
  v85:u64 = const() {"value":4294967295}
  v86:u32 = int.cast(v85) {"mode":"wrap"}
  ret(v86)
block b8(v79:mutbuf,v80:mutbuf,v81:u64,v82:u64,v84:u64)
  v87:u64 = const() {"value":3544419035099777352}
  v88:bool = compare.eq(v81,v87)
  v89:u64 = const() {"value":5}
  v90:u64 = const() {"value":16}
  v91:u64 = select(v88,v89,v90)
  v92:u64 = const() {"value":3}
  v93:u64 = select(v88,v92,v90)
  v94:u64 = const() {"value":8192}
  v95:u64 = int.sub.wrap(v84,v94)
  v96:u64 = const() {"value":136}
  v97:u64 = int.mul.wrap(v96,v91)
  v98:bool = compare.le(v95,v97)
  v99:u64 = const() {"value":786432}
  v100:bool = compare.gt(v95,v99)
  v101:bool = bool.or(v98,v100)
  branch v101 b9(v79,v80) b10(v79,v80,v81,v82,v91,v93,v95)
block b9(v102:mutbuf,v103:mutbuf)
  v120:u64 = const() {"value":4294967295}
  v121:u32 = int.cast(v120) {"mode":"wrap"}
  ret(v121)
block b10(v111:mutbuf,v112:mutbuf,v113:u64,v114:u64,v117:u64,v118:u64,v119:u64)
  v122:u64 = const() {"value":0}
  v123:u64 = const() {"value":2048}
  v124:u64 = int.add.wrap(v119,v123)
  v125:usize = int.cast(v122) {"mode":"wrap"}
  v126:usize = int.cast(v124) {"mode":"wrap"}
  v127:u8 = int.cast(v122) {"mode":"wrap"}
  _ = buffer.fill_range(v111,v125,v126,v127)
  v128:u64 = call(v111,v119) {"function":"f2"}
  v129:u64 = const() {"value":327}
  v130:u64 = int.add.wrap(v119,v129)
  v131:u64 = const() {"value":4294967288}
  v132:u64 = bit.and(v130,v131)
  v133:u64 = const() {"value":8}
  v134:u64 = int.mul.wrap(v133,v117)
  v135:u64 = int.add.wrap(v132,v134)
  v136:u64 = const() {"value":1}
  v137:u64 = int.add.wrap(v118,v136)
  v138:u64 = const() {"value":16}
  v139:u64 = int.mul.wrap(v137,v138)
  v140:u64 = int.add.wrap(v135,v139)
  jump b11(v111,v112,v113,v114,v117,v118,v119,v132,v135,v140,v122)
block b11(v141:mutbuf,v142:mutbuf,v143:u64,v144:u64,v147:u64,v148:u64,v149:u64,v150:u64,v151:u64,v152:u64,v153:u64)
  v154:bool = compare.lt(v153,v149)
  branch v154 b12(v141,v142,v143,v144,v147,v148,v149,v150,v151,v152,v153) b13(v141,v142,v143,v147,v148,v149,v150,v151,v152)
block b12(v155:mutbuf,v156:mutbuf,v157:u64,v158:u64,v161:u64,v162:u64,v163:u64,v164:u64,v165:u64,v166:u64,v167:u64)
  v181:u64 = const() {"value":320}
  v182:u64 = int.add.wrap(v181,v167)
  v183:u64 = const() {"value":8192}
  v184:u64 = int.add.wrap(v158,v183)
  v185:u64 = int.add.wrap(v184,v167)
  v186:usize = int.cast(v185) {"mode":"wrap"}
  v187:u64 = buffer.load.u64.le(v156,v186)
  v188:usize = int.cast(v182) {"mode":"wrap"}
  _ = buffer.store.u64.le(v155,v188,v187)
  v189:u64 = const() {"value":8}
  v190:u64 = int.add.wrap(v167,v189)
  jump b11(v155,v156,v157,v158,v161,v162,v163,v164,v165,v166,v190)
block b13(v168:mutbuf,v169:mutbuf,v170:u64,v174:u64,v175:u64,v176:u64,v177:u64,v178:u64,v179:u64)
  v191:u64 = const() {"value":7}
  v192:u64 = bit.and(v176,v191)
  v193:u64 = const() {"value":0}
  v194:bool = compare.ne(v192,v193)
  branch v194 b14(v168,v169,v170,v174,v175,v176,v177,v178,v179) b16(v168,v169,v170,v174,v175,v176,v177,v178,v179)
block b14(v195:mutbuf,v196:mutbuf,v197:u64,v201:u64,v202:u64,v203:u64,v204:u64,v205:u64,v206:u64)
  v221:u64 = const() {"value":320}
  v222:u64 = int.add.wrap(v203,v221)
  v223:u64 = const() {"value":0}
  v224:usize = int.cast(v222) {"mode":"wrap"}
  _ = buffer.store.u64.le(v195,v224,v223)
  jump b16(v195,v196,v197,v201,v202,v203,v204,v205,v206)
block b16(v225:mutbuf,v226:mutbuf,v227:u64,v231:u64,v232:u64,v233:u64,v234:u64,v235:u64,v236:u64)
  v238:u64 = const() {"value":320}
  v239:u64 = int.add.wrap(v238,v233)
  v240:u64 = const() {"value":136}
  v241:u64 = int.mul.wrap(v240,v231)
  v242:u64 = int.sub.wrap(v239,v241)
  v243:u64 = const() {"value":0}
  jump b17(v225,v226,v227,v231,v232,v234,v235,v236,v243,v242)
block b17(v244:mutbuf,v245:mutbuf,v246:u64,v250:u64,v251:u64,v253:u64,v254:u64,v255:u64,v256:u64,v257:u64)
  v258:bool = compare.lt(v256,v250)
  branch v258 b18(v244,v245,v246,v250,v251,v253,v254,v255,v256,v257) b19(v244,v245,v246,v250,v251,v253,v254,v255,v257)
block b18(v259:mutbuf,v260:mutbuf,v261:u64,v265:u64,v266:u64,v268:u64,v269:u64,v270:u64,v271:u64,v272:u64)
  v287:u64 = const() {"value":136}
  v288:u64 = int.mul.wrap(v287,v271)
  v289:u64 = int.add.wrap(v272,v288)
  v290:u64 = call(v259,v289,v271) {"function":"f3"}
  v291:u64 = const() {"value":0}
  v292:bool = compare.eq(v290,v291)
  branch v292 b20(v259,v260) b21(v259,v260,v261,v265,v266,v268,v269,v270,v271,v272,v289)
block b19(v273:mutbuf,v274:mutbuf,v275:u64,v279:u64,v280:u64,v282:u64,v283:u64,v284:u64,v286:u64)
  v328:u64 = const() {"value":3544419035099777352}
  v329:bool = compare.eq(v275,v328)
  branch v329 b22(v273,v274,v279,v280,v282,v283,v284,v286) b23(v273,v274,v279,v280,v282,v283,v284,v286)
block b20(v293:mutbuf,v294:mutbuf)
  v323:u64 = const() {"value":4294967295}
  v324:u32 = int.cast(v323) {"mode":"wrap"}
  ret(v324)
block b21(v308:mutbuf,v309:mutbuf,v310:u64,v314:u64,v315:u64,v317:u64,v318:u64,v319:u64,v320:u64,v321:u64,v322:u64)
  v325:u64 = call(v308,v322) {"function":"f4"}
  v326:u64 = const() {"value":1}
  v327:u64 = int.add.wrap(v320,v326)
  jump b17(v308,v309,v310,v314,v315,v317,v318,v319,v327,v321)
block b22(v330:mutbuf,v331:mutbuf,v336:u64,v337:u64,v339:u64,v340:u64,v341:u64,v343:u64)
  v358:u64 = call(v330,v343,v339,v340,v341) {"function":"f5"}
  jump b24(v330,v331,v336,v337,v339,v340,v341,v358)
block b23(v344:mutbuf,v345:mutbuf,v350:u64,v351:u64,v353:u64,v354:u64,v355:u64,v357:u64)
  v359:u64 = call(v344,v357,v353,v354,v355) {"function":"f6"}
  jump b24(v344,v345,v350,v351,v353,v354,v355,v359)
block b24(v360:mutbuf,v361:mutbuf,v366:u64,v367:u64,v369:u64,v370:u64,v371:u64,v374:u64)
  v375:u64 = const() {"value":160}
  v376:u64 = const() {"value":32}
  v377:u64 = int.shl.checked(v366,v376)
  v378:u64 = bit.or(v369,v377)
  v379:usize = int.cast(v375) {"mode":"wrap"}
  _ = buffer.store.u64.le(v360,v379,v378)
  v380:u64 = const() {"value":216}
  v381:u64 = const() {"value":1}
  v382:u64 = int.add.wrap(v367,v381)
  v383:u64 = int.shl.checked(v382,v376)
  v384:u64 = bit.or(v370,v383)
  v385:usize = int.cast(v380) {"mode":"wrap"}
  _ = buffer.store.u64.le(v360,v385,v384)
  v386:u64 = const() {"value":224}
  v387:u64 = int.shl.checked(v374,v376)
  v388:u64 = bit.or(v371,v387)
  v389:usize = int.cast(v386) {"mode":"wrap"}
  _ = buffer.store.u64.le(v360,v389,v388)
  v390:u64 = const() {"value":256}
  v391:u64 = int.shl.checked(v367,v376)
  v392:u64 = bit.or(v381,v391)
  v393:usize = int.cast(v390) {"mode":"wrap"}
  _ = buffer.store.u64.le(v360,v393,v392)
  v394:u64 = const() {"value":15}
  v395:u64 = int.shl.checked(v394,v376)
  v396:u64 = bit.or(v381,v395)
  v397:u64 = const() {"value":40}
  v398:u64 = int.shl.checked(v381,v397)
  v399:u64 = bit.or(v396,v398)
  v400:usize = int.cast(v370) {"mode":"wrap"}
  _ = buffer.store.u64.le(v360,v400,v399)
  v401:u64 = int.add.wrap(v371,v374)
  v402:u32 = int.cast(v401) {"mode":"wrap"}
  ret(v402)
end
fn f2(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = const() {"value":72057649854544591}
  v4:usize = int.cast(v2) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v4,v3)
  v5:u64 = const() {"value":8}
  v6:u64 = const() {"value":1}
  v7:u64 = const() {"value":32}
  v8:u64 = int.shl.checked(v6,v7)
  v9:usize = int.cast(v5) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v9,v8)
  v10:u64 = const() {"value":16}
  v11:u64 = const() {"value":4}
  v12:u64 = const() {"value":280}
  v13:u64 = int.shl.checked(v12,v7)
  v14:u64 = bit.or(v11,v13)
  v15:usize = int.cast(v10) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v15,v14)
  v16:u64 = const() {"value":25}
  v17:u64 = const() {"value":152}
  v18:u64 = int.shl.checked(v17,v7)
  v19:u64 = bit.or(v16,v18)
  v20:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v20,v19)
  v21:u64 = const() {"value":64}
  v22:usize = int.cast(v21) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v22,v1)
  v23:u64 = const() {"value":72}
  v24:u64 = const() {"value":320}
  v25:usize = int.cast(v23) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v25,v24)
  v26:u64 = const() {"value":80}
  v27:usize = int.cast(v26) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v27,v1)
  v28:u64 = const() {"value":88}
  v29:u64 = const() {"value":7}
  v30:u64 = int.shl.checked(v29,v7)
  v31:u64 = bit.or(v29,v30)
  v32:usize = int.cast(v28) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v32,v31)
  v33:u64 = const() {"value":96}
  v34:usize = int.cast(v33) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v34,v6)
  v35:u64 = const() {"value":104}
  v36:u64 = const() {"value":128060447022943}
  v37:usize = int.cast(v35) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v37,v36)
  v38:u64 = const() {"value":120}
  v39:u64 = const() {"value":92738097012575}
  v40:usize = int.cast(v38) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v40,v39)
  v41:u64 = const() {"value":144}
  v42:usize = int.cast(v41) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v42,v1)
  v43:u64 = int.shl.checked(v11,v7)
  v44:u64 = bit.or(v24,v43)
  v45:usize = int.cast(v17) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v45,v44)
  v46:u64 = const() {"value":168}
  v47:u64 = const() {"value":2147484672}
  v48:usize = int.cast(v46) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v48,v47)
  v49:u64 = const() {"value":184}
  v50:u64 = const() {"value":50}
  v51:u64 = const() {"value":24}
  v52:u64 = int.shl.checked(v51,v7)
  v53:u64 = bit.or(v50,v52)
  v54:usize = int.cast(v49) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v54,v53)
  v55:u64 = const() {"value":192}
  v56:u64 = const() {"value":13}
  v57:u64 = const() {"value":48}
  v58:u64 = int.shl.checked(v56,v57)
  v59:u64 = bit.or(v6,v58)
  v60:usize = int.cast(v55) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v60,v59)
  v61:u64 = const() {"value":208}
  v62:u64 = const() {"value":2}
  v63:u64 = int.shl.checked(v51,v7)
  v64:u64 = bit.or(v62,v63)
  v65:usize = int.cast(v61) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v65,v64)
  v66:u64 = const() {"value":232}
  v67:u64 = const() {"value":11}
  v68:u64 = int.shl.checked(v26,v7)
  v69:u64 = bit.or(v67,v68)
  v70:usize = int.cast(v66) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v70,v69)
  v71:u64 = const() {"value":248}
  v72:u64 = int.shl.checked(v6,v7)
  v73:usize = int.cast(v71) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v73,v72)
  ret(v2)
end
fn f3(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":0}
  v4:u64 = int.add.wrap(v1,v3)
  v5:usize = int.cast(v4) {"mode":"wrap"}
  v6:u64 = buffer.load.u64.le(v0,v5)
  v7:u64 = const() {"value":10448355523509058557}
  v8:bool = compare.ne(v6,v7)
  branch v8 b1(v0) b2(v0,v1,v2)
block b1(v9:mutbuf)
  v15:u64 = const() {"value":0}
  ret(v15)
block b2(v12:mutbuf,v13:u64,v14:u64)
  v16:u64 = const() {"value":8}
  v17:u64 = int.add.wrap(v13,v16)
  v18:usize = int.cast(v17) {"mode":"wrap"}
  v19:u64 = buffer.load.u64.le(v12,v18)
  v20:u64 = const() {"value":17960355356118885375}
  v21:bool = compare.ne(v19,v20)
  branch v21 b3(v12) b4(v12,v13,v14)
block b3(v22:mutbuf)
  v28:u64 = const() {"value":0}
  ret(v28)
block b4(v25:mutbuf,v26:u64,v27:u64)
  v29:u64 = const() {"value":16}
  v30:u64 = int.add.wrap(v26,v29)
  v31:usize = int.cast(v30) {"mode":"wrap"}
  v32:u64 = buffer.load.u64.le(v25,v31)
  v33:u64 = const() {"value":17942908168841462794}
  v34:bool = compare.ne(v32,v33)
  branch v34 b5(v25) b6(v25,v26,v27)
block b5(v35:mutbuf)
  v41:u64 = const() {"value":0}
  ret(v41)
block b6(v38:mutbuf,v39:u64,v40:u64)
  v42:u64 = const() {"value":24}
  v43:u64 = int.add.wrap(v39,v42)
  v44:usize = int.cast(v43) {"mode":"wrap"}
  v45:u64 = buffer.load.u64.le(v38,v44)
  v46:u64 = const() {"value":17960364152878925802}
  v47:bool = compare.ne(v45,v46)
  branch v47 b7(v38) b8(v38,v39,v40)
block b7(v48:mutbuf)
  v54:u64 = const() {"value":0}
  ret(v54)
block b8(v51:mutbuf,v52:u64,v53:u64)
  v55:u64 = const() {"value":32}
  v56:u64 = int.add.wrap(v52,v55)
  v57:usize = int.cast(v56) {"mode":"wrap"}
  v58:u64 = buffer.load.u64.le(v51,v57)
  v59:u64 = const() {"value":17942916964934487050}
  v60:bool = compare.ne(v58,v59)
  branch v60 b9(v51) b10(v51,v52,v53)
block b9(v61:mutbuf)
  v67:u64 = const() {"value":0}
  ret(v67)
block b10(v64:mutbuf,v65:u64,v66:u64)
  v68:u64 = const() {"value":40}
  v69:u64 = int.add.wrap(v65,v68)
  v70:usize = int.cast(v69) {"mode":"wrap"}
  v71:u64 = buffer.load.u64.le(v64,v70)
  v72:u64 = const() {"value":17960372948971950058}
  v73:bool = compare.ne(v71,v72)
  branch v73 b11(v64) b12(v64,v65,v66)
block b11(v74:mutbuf)
  v80:u64 = const() {"value":0}
  ret(v80)
block b12(v77:mutbuf,v78:u64,v79:u64)
  v81:u64 = const() {"value":48}
  v82:u64 = int.add.wrap(v78,v81)
  v83:usize = int.cast(v82) {"mode":"wrap"}
  v84:u64 = buffer.load.u64.le(v77,v83)
  v85:u64 = const() {"value":17942925761027511306}
  v86:bool = compare.ne(v84,v85)
  branch v86 b13(v77) b14(v77,v78,v79)
block b13(v87:mutbuf)
  v93:u64 = const() {"value":0}
  ret(v93)
block b14(v90:mutbuf,v91:u64,v92:u64)
  v94:u64 = const() {"value":56}
  v95:u64 = int.add.wrap(v91,v94)
  v96:usize = int.cast(v95) {"mode":"wrap"}
  v97:u64 = buffer.load.u64.le(v90,v96)
  v98:u64 = const() {"value":17960381745064974314}
  v99:bool = compare.ne(v97,v98)
  branch v99 b15(v90) b16(v90,v91,v92)
block b15(v100:mutbuf)
  v106:u64 = const() {"value":0}
  ret(v106)
block b16(v103:mutbuf,v104:u64,v105:u64)
  v107:u64 = const() {"value":64}
  v108:u64 = int.add.wrap(v104,v107)
  v109:usize = int.cast(v108) {"mode":"wrap"}
  v110:u64 = buffer.load.u64.le(v103,v109)
  v111:u64 = const() {"value":17942934557120535562}
  v112:bool = compare.ne(v110,v111)
  branch v112 b17(v103) b18(v103,v104,v105)
block b17(v113:mutbuf)
  v119:u64 = const() {"value":0}
  ret(v119)
block b18(v116:mutbuf,v117:u64,v118:u64)
  v120:u64 = const() {"value":72}
  v121:u64 = int.add.wrap(v117,v120)
  v122:usize = int.cast(v121) {"mode":"wrap"}
  v123:u64 = buffer.load.u64.le(v116,v122)
  v124:u64 = const() {"value":17960390541157998570}
  v125:bool = compare.ne(v123,v124)
  branch v125 b19(v116) b20(v116,v117,v118)
block b19(v126:mutbuf)
  v132:u64 = const() {"value":0}
  ret(v132)
block b20(v129:mutbuf,v130:u64,v131:u64)
  v133:u64 = const() {"value":80}
  v134:u64 = int.add.wrap(v130,v133)
  v135:usize = int.cast(v134) {"mode":"wrap"}
  v136:u64 = buffer.load.u64.le(v129,v135)
  v137:u64 = const() {"value":17942943353213559818}
  v138:bool = compare.ne(v136,v137)
  branch v138 b21(v129) b22(v129,v130,v131)
block b21(v139:mutbuf)
  v145:u64 = const() {"value":0}
  ret(v145)
block b22(v142:mutbuf,v143:u64,v144:u64)
  v146:u64 = const() {"value":88}
  v147:u64 = int.add.wrap(v143,v146)
  v148:usize = int.cast(v147) {"mode":"wrap"}
  v149:u64 = buffer.load.u64.le(v142,v148)
  v150:u64 = const() {"value":17960399337251022826}
  v151:bool = compare.ne(v149,v150)
  branch v151 b23(v142) b24(v142,v143,v144)
block b23(v152:mutbuf)
  v158:u64 = const() {"value":0}
  ret(v158)
block b24(v155:mutbuf,v156:u64,v157:u64)
  v159:u64 = const() {"value":96}
  v160:u64 = int.add.wrap(v156,v159)
  v161:usize = int.cast(v160) {"mode":"wrap"}
  v162:u64 = buffer.load.u64.le(v155,v161)
  v163:u64 = const() {"value":17942952149306584074}
  v164:bool = compare.ne(v162,v163)
  branch v164 b25(v155) b26(v155,v156,v157)
block b25(v165:mutbuf)
  v171:u64 = const() {"value":0}
  ret(v171)
block b26(v168:mutbuf,v169:u64,v170:u64)
  v172:u64 = const() {"value":104}
  v173:u64 = int.add.wrap(v169,v172)
  v174:usize = int.cast(v173) {"mode":"wrap"}
  v175:u64 = buffer.load.u64.le(v168,v174)
  v176:u64 = const() {"value":15174316037303840746}
  v177:u64 = const() {"value":37}
  v178:u64 = int.shl.checked(v170,v177)
  v179:u64 = int.add.wrap(v176,v178)
  v180:bool = compare.ne(v175,v179)
  branch v180 b27(v168) b28(v168,v169)
block b27(v181:mutbuf)
  v187:u64 = const() {"value":0}
  ret(v187)
block b28(v184:mutbuf,v185:u64)
  v188:u64 = const() {"value":112}
  v189:u64 = int.add.wrap(v185,v188)
  v190:usize = int.cast(v189) {"mode":"wrap"}
  v191:u64 = buffer.load.u64.le(v184,v190)
  v192:u64 = const() {"value":17942965437931336681}
  v193:bool = compare.ne(v191,v192)
  branch v193 b29(v184) b30(v184,v185)
block b29(v194:mutbuf)
  v200:u64 = const() {"value":0}
  ret(v200)
block b30(v197:mutbuf,v198:u64)
  v201:u64 = const() {"value":120}
  v202:u64 = int.add.wrap(v198,v201)
  v203:usize = int.cast(v202) {"mode":"wrap"}
  v204:u64 = buffer.load.u64.le(v197,v203)
  v205:u64 = const() {"value":10448355258555053024}
  v206:bool = compare.ne(v204,v205)
  branch v206 b31(v197) b32(v197,v198)
block b31(v207:mutbuf)
  v213:u64 = const() {"value":0}
  ret(v213)
block b32(v210:mutbuf,v211:u64)
  v214:u64 = const() {"value":128}
  v215:u64 = int.add.wrap(v211,v214)
  v216:usize = int.cast(v215) {"mode":"wrap"}
  v217:u64 = buffer.load.u64.le(v210,v216)
  v218:u64 = const() {"value":15447069372903947261}
  v219:bool = compare.ne(v217,v218)
  v220:u64 = const() {"value":0}
  v221:u64 = const() {"value":1}
  v222:u64 = select(v219,v220,v221)
  ret(v222)
end
fn f4(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = const() {"value":12249795284262943728}
  v5:usize = int.cast(v3) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v5,v4)
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v1,v6)
  v8:u64 = const() {"value":12196061163162704128}
  v9:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v9,v8)
  v10:u64 = const() {"value":16}
  v11:u64 = int.add.wrap(v1,v10)
  v12:u64 = const() {"value":17960382843238618372}
  v13:usize = int.cast(v11) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v13,v12)
  v14:u64 = const() {"value":24}
  v15:u64 = int.add.wrap(v1,v14)
  v16:u64 = const() {"value":17960400441061679361}
  v17:usize = int.cast(v15) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v17,v16)
  v18:u64 = const() {"value":32}
  v19:u64 = int.add.wrap(v1,v18)
  v20:u64 = const() {"value":15177132994040168963}
  v21:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v21,v20)
  v22:u64 = const() {"value":40}
  v23:u64 = int.add.wrap(v1,v22)
  v24:u64 = const() {"value":6052840136511979839}
  v25:usize = int.cast(v23) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v25,v24)
  v26:u64 = const() {"value":48}
  v27:u64 = int.add.wrap(v1,v26)
  v28:u64 = const() {"value":16935223722762633414}
  v29:usize = int.cast(v27) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v29,v28)
  v30:u64 = const() {"value":56}
  v31:u64 = int.add.wrap(v1,v30)
  v32:u64 = const() {"value":16935506432692847016}
  v33:usize = int.cast(v31) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v33,v32)
  v34:u64 = const() {"value":64}
  v35:u64 = int.add.wrap(v1,v34)
  v36:u64 = const() {"value":14630507333013209448}
  v37:usize = int.cast(v35) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v37,v36)
  v38:u64 = const() {"value":72}
  v39:u64 = int.add.wrap(v1,v38)
  v40:u64 = const() {"value":6052839037000417407}
  v41:usize = int.cast(v39) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v41,v40)
  v42:u64 = const() {"value":80}
  v43:u64 = int.add.wrap(v1,v42)
  v44:u64 = const() {"value":6052838762122379647}
  v45:usize = int.cast(v43) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v45,v44)
  v46:u64 = const() {"value":88}
  v47:u64 = int.add.wrap(v1,v46)
  v48:u64 = const() {"value":10018820606839554048}
  v49:usize = int.cast(v47) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v49,v48)
  v50:u64 = const() {"value":96}
  v51:u64 = int.add.wrap(v1,v50)
  v52:u64 = const() {"value":10664523920466183141}
  v53:usize = int.cast(v51) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v53,v52)
  v54:u64 = const() {"value":104}
  v55:u64 = int.add.wrap(v1,v54)
  v56:u64 = const() {"value":1333065490037211138}
  v57:usize = int.cast(v55) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v57,v56)
  v58:u64 = const() {"value":112}
  v59:u64 = int.add.wrap(v1,v58)
  v60:u64 = const() {"value":15447069372903947248}
  v61:usize = int.cast(v59) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v61,v60)
  v62:u64 = const() {"value":120}
  v63:u64 = int.add.wrap(v1,v62)
  v64:u64 = const() {"value":15349147276098609183}
  v65:usize = int.cast(v63) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v65,v64)
  v66:u64 = const() {"value":128}
  v67:u64 = int.add.wrap(v1,v66)
  v68:usize = int.cast(v67) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v68,v64)
  ret(v2)
end
fn f5(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":16}
  v6:u64 = int.add.wrap(v3,v5)
  v7:u64 = const() {"value":4294967308}
  v8:usize = int.cast(v6) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v8,v7)
  v9:u64 = const() {"value":32}
  v10:u64 = int.add.wrap(v3,v9)
  v11:u64 = const() {"value":4294967322}
  v12:usize = int.cast(v10) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v12,v11)
  v13:u64 = const() {"value":48}
  v14:u64 = int.add.wrap(v3,v13)
  v15:u64 = const() {"value":4294967334}
  v16:usize = int.cast(v14) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v16,v15)
  v17:u64 = const() {"value":0}
  v18:u64 = int.add.wrap(v4,v17)
  v19:u64 = const() {"value":7954869188804763392}
  v20:usize = int.cast(v18) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v20,v19)
  v21:u64 = const() {"value":8}
  v22:u64 = int.add.wrap(v4,v21)
  v23:u64 = const() {"value":7019256251472769652}
  v24:usize = int.cast(v22) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v24,v23)
  v25:u64 = int.add.wrap(v4,v5)
  v26:u64 = const() {"value":7308332226908742495}
  v27:usize = int.cast(v25) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v27,v26)
  v28:u64 = const() {"value":24}
  v29:u64 = int.add.wrap(v4,v28)
  v30:u64 = const() {"value":7232606631930822770}
  v31:usize = int.cast(v29) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v31,v30)
  v32:u64 = int.add.wrap(v4,v9)
  v33:u64 = const() {"value":7520730376947855969}
  v34:usize = int.cast(v32) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v34,v33)
  v35:u64 = const() {"value":40}
  v36:u64 = int.add.wrap(v4,v35)
  v37:u64 = const() {"value":31078174685094249}
  v38:usize = int.cast(v36) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v38,v37)
  v39:u64 = int.add.wrap(v1,v21)
  v40:u64 = const() {"value":12196342638139414784}
  v41:usize = int.cast(v39) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v41,v40)
  v42:u64 = int.add.wrap(v2,v9)
  v43:u64 = const() {"value":320}
  v44:u64 = int.sub.wrap(v1,v43)
  v45:u64 = const() {"value":100}
  v46:u64 = int.add.wrap(v44,v45)
  v47:u64 = const() {"value":3242591740296691712}
  v48:u64 = bit.or(v46,v47)
  v49:usize = int.cast(v42) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v49,v48)
  v50:u64 = const() {"value":144}
  v51:u64 = int.add.wrap(v1,v50)
  v52:usize = int.cast(v51) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v52,v40)
  v53:u64 = int.add.wrap(v2,v28)
  v54:u64 = const() {"value":236}
  v55:u64 = int.add.wrap(v44,v54)
  v56:u64 = const() {"value":3242591736001724416}
  v57:u64 = bit.or(v55,v56)
  v58:usize = int.cast(v53) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v58,v57)
  v59:u64 = const() {"value":280}
  v60:u64 = int.add.wrap(v1,v59)
  v61:u64 = const() {"value":12196061163162704128}
  v62:usize = int.cast(v60) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v62,v61)
  v63:u64 = int.add.wrap(v2,v5)
  v64:u64 = const() {"value":372}
  v65:u64 = int.add.wrap(v44,v64)
  v66:u64 = bit.or(v65,v56)
  v67:usize = int.cast(v63) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v67,v66)
  v68:u64 = const() {"value":416}
  v69:u64 = int.add.wrap(v1,v68)
  v70:u64 = const() {"value":12196061163162835200}
  v71:usize = int.cast(v69) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v71,v70)
  v72:u64 = int.add.wrap(v2,v21)
  v73:u64 = const() {"value":508}
  v74:u64 = int.add.wrap(v44,v73)
  v75:u64 = const() {"value":3242591744591659008}
  v76:u64 = bit.or(v74,v75)
  v77:usize = int.cast(v72) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v77,v76)
  v78:u64 = const() {"value":552}
  v79:u64 = int.add.wrap(v1,v78)
  v80:u64 = const() {"value":12196342638139545856}
  v81:usize = int.cast(v79) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v81,v80)
  v82:u64 = int.add.wrap(v2,v17)
  v83:u64 = const() {"value":644}
  v84:u64 = int.add.wrap(v44,v83)
  v85:u64 = bit.or(v84,v47)
  v86:usize = int.cast(v82) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v86,v85)
  ret(v13)
end
fn f6(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":16}
  v6:u64 = int.add.wrap(v3,v5)
  v7:u64 = const() {"value":4294967308}
  v8:usize = int.cast(v6) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v8,v7)
  v9:u64 = const() {"value":32}
  v10:u64 = int.add.wrap(v3,v9)
  v11:u64 = const() {"value":4294967320}
  v12:usize = int.cast(v10) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v12,v11)
  v13:u64 = const() {"value":48}
  v14:u64 = int.add.wrap(v3,v13)
  v15:u64 = const() {"value":4294967330}
  v16:usize = int.cast(v14) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v16,v15)
  v17:u64 = const() {"value":64}
  v18:u64 = int.add.wrap(v3,v17)
  v19:u64 = const() {"value":4294967342}
  v20:usize = int.cast(v18) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v20,v19)
  v21:u64 = const() {"value":80}
  v22:u64 = int.add.wrap(v3,v21)
  v23:u64 = const() {"value":4294967352}
  v24:usize = int.cast(v22) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v24,v23)
  v25:u64 = const() {"value":96}
  v26:u64 = int.add.wrap(v3,v25)
  v27:u64 = const() {"value":4294967366}
  v28:usize = int.cast(v26) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v28,v27)
  v29:u64 = const() {"value":112}
  v30:u64 = int.add.wrap(v3,v29)
  v31:u64 = const() {"value":4294967377}
  v32:usize = int.cast(v30) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v32,v31)
  v33:u64 = const() {"value":128}
  v34:u64 = int.add.wrap(v3,v33)
  v35:u64 = const() {"value":4294967390}
  v36:usize = int.cast(v34) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v36,v35)
  v37:u64 = const() {"value":144}
  v38:u64 = int.add.wrap(v3,v37)
  v39:u64 = const() {"value":4294967404}
  v40:usize = int.cast(v38) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v40,v39)
  v41:u64 = const() {"value":160}
  v42:u64 = int.add.wrap(v3,v41)
  v43:u64 = const() {"value":4294967415}
  v44:usize = int.cast(v42) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v44,v43)
  v45:u64 = const() {"value":176}
  v46:u64 = int.add.wrap(v3,v45)
  v47:u64 = const() {"value":4294967426}
  v48:usize = int.cast(v46) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v48,v47)
  v49:u64 = const() {"value":192}
  v50:u64 = int.add.wrap(v3,v49)
  v51:u64 = const() {"value":4294967436}
  v52:usize = int.cast(v50) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v52,v51)
  v53:u64 = const() {"value":208}
  v54:u64 = int.add.wrap(v3,v53)
  v55:u64 = const() {"value":4294967445}
  v56:usize = int.cast(v54) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v56,v55)
  v57:u64 = const() {"value":224}
  v58:u64 = int.add.wrap(v3,v57)
  v59:u64 = const() {"value":4294967455}
  v60:usize = int.cast(v58) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v60,v59)
  v61:u64 = const() {"value":240}
  v62:u64 = int.add.wrap(v3,v61)
  v63:u64 = const() {"value":4294967465}
  v64:usize = int.cast(v62) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v64,v63)
  v65:u64 = const() {"value":256}
  v66:u64 = int.add.wrap(v3,v65)
  v67:u64 = const() {"value":4294967477}
  v68:usize = int.cast(v66) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v68,v67)
  v69:u64 = const() {"value":0}
  v70:u64 = int.add.wrap(v4,v69)
  v71:u64 = const() {"value":7954869188804763392}
  v72:usize = int.cast(v70) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v72,v71)
  v73:u64 = const() {"value":8}
  v74:u64 = int.add.wrap(v4,v73)
  v75:u64 = const() {"value":7019256251472769652}
  v76:usize = int.cast(v74) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v76,v75)
  v77:u64 = int.add.wrap(v4,v5)
  v78:u64 = const() {"value":30227109702230367}
  v79:usize = int.cast(v77) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v79,v78)
  v80:u64 = const() {"value":24}
  v81:u64 = int.add.wrap(v4,v80)
  v82:u64 = const() {"value":7310012207459821663}
  v83:usize = int.cast(v81) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v83,v82)
  v84:u64 = int.add.wrap(v4,v9)
  v85:u64 = const() {"value":7088491443854966887}
  v86:usize = int.cast(v84) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v86,v85)
  v87:u64 = const() {"value":40}
  v88:u64 = int.add.wrap(v4,v87)
  v89:u64 = const() {"value":7520730394059499125}
  v90:usize = int.cast(v88) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v90,v89)
  v91:u64 = int.add.wrap(v4,v13)
  v92:u64 = const() {"value":33618033593246057}
  v93:usize = int.cast(v91) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v93,v92)
  v94:u64 = const() {"value":56}
  v95:u64 = int.add.wrap(v4,v94)
  v96:u64 = const() {"value":8030593645397239903}
  v97:usize = int.cast(v95) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v97,v96)
  v98:u64 = int.add.wrap(v4,v17)
  v99:u64 = const() {"value":7520730334080889966}
  v100:usize = int.cast(v98) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v100,v99)
  v101:u64 = const() {"value":72}
  v102:u64 = int.add.wrap(v4,v101)
  v103:u64 = const() {"value":7306080448468181353}
  v104:usize = int.cast(v102) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v104,v103)
  v105:u64 = int.add.wrap(v4,v21)
  v106:u64 = const() {"value":8461524146883944192}
  v107:usize = int.cast(v105) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v107,v106)
  v108:u64 = const() {"value":88}
  v109:u64 = int.add.wrap(v4,v108)
  v110:u64 = const() {"value":7520730338342101364}
  v111:usize = int.cast(v109) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v111,v110)
  v112:u64 = int.add.wrap(v4,v25)
  v113:u64 = const() {"value":7092162739117711721}
  v114:usize = int.cast(v112) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v114,v113)
  v115:u64 = const() {"value":104}
  v116:u64 = int.add.wrap(v4,v115)
  v117:u64 = const() {"value":7019256251471848289}
  v118:usize = int.cast(v116) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v118,v117)
  v119:u64 = int.add.wrap(v4,v29)
  v120:u64 = const() {"value":6845582984464003679}
  v121:usize = int.cast(v119) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v121,v120)
  v122:u64 = const() {"value":120}
  v123:u64 = int.add.wrap(v4,v122)
  v124:u64 = const() {"value":7161113147336649064}
  v125:usize = int.cast(v123) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v125,v124)
  v126:u64 = int.add.wrap(v4,v33)
  v127:u64 = const() {"value":8601700918651453547}
  v128:usize = int.cast(v126) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v128,v127)
  v129:u64 = const() {"value":136}
  v130:u64 = int.add.wrap(v4,v129)
  v131:u64 = const() {"value":7019256251471525218}
  v132:usize = int.cast(v130) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v132,v131)
  v133:u64 = int.add.wrap(v4,v37)
  v134:u64 = const() {"value":7595425227017385823}
  v135:usize = int.cast(v133) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v135,v134)
  v136:u64 = const() {"value":152}
  v137:u64 = int.add.wrap(v4,v136)
  v138:u64 = const() {"value":6845599481299689313}
  v139:usize = int.cast(v137) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v139,v138)
  v140:u64 = int.add.wrap(v4,v41)
  v141:u64 = const() {"value":7450487015581247848}
  v142:usize = int.cast(v140) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v142,v141)
  v143:u64 = const() {"value":168}
  v144:u64 = int.add.wrap(v4,v143)
  v145:u64 = const() {"value":7167583678945058560}
  v146:usize = int.cast(v144) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v146,v145)
  v147:u64 = int.add.wrap(v4,v45)
  v148:u64 = const() {"value":7595425226966656360}
  v149:usize = int.cast(v147) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v149,v148)
  v150:u64 = const() {"value":184}
  v151:u64 = int.add.wrap(v4,v150)
  v152:u64 = const() {"value":113685409849185}
  v153:usize = int.cast(v151) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v153,v152)
  v154:u64 = int.add.wrap(v1,v73)
  v155:u64 = const() {"value":12196342638139414784}
  v156:usize = int.cast(v154) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v156,v155)
  v157:u64 = int.add.wrap(v2,v122)
  v158:u64 = const() {"value":320}
  v159:u64 = int.sub.wrap(v1,v158)
  v160:u64 = const() {"value":100}
  v161:u64 = int.add.wrap(v159,v160)
  v162:u64 = const() {"value":3242591770361462784}
  v163:u64 = bit.or(v161,v162)
  v164:usize = int.cast(v157) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v164,v163)
  v165:u64 = int.add.wrap(v1,v37)
  v166:u64 = const() {"value":12196342638139545856}
  v167:usize = int.cast(v165) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v167,v166)
  v168:u64 = int.add.wrap(v2,v29)
  v169:u64 = const() {"value":236}
  v170:u64 = int.add.wrap(v159,v169)
  v171:u64 = const() {"value":3242591753181593600}
  v172:u64 = bit.or(v170,v171)
  v173:usize = int.cast(v168) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v173,v172)
  v174:u64 = const() {"value":280}
  v175:u64 = int.add.wrap(v1,v174)
  v176:u64 = const() {"value":12196061163162835200}
  v177:usize = int.cast(v175) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v177,v176)
  v178:u64 = const() {"value":304}
  v179:u64 = int.add.wrap(v1,v178)
  v180:u64 = const() {"value":15177137392086680067}
  v181:usize = int.cast(v179) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v181,v180)
  v182:u64 = int.add.wrap(v2,v115)
  v183:u64 = const() {"value":372}
  v184:u64 = int.add.wrap(v159,v183)
  v185:u64 = const() {"value":3242591748886626304}
  v186:u64 = bit.or(v184,v185)
  v187:usize = int.cast(v182) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v187,v186)
  v188:u64 = const() {"value":416}
  v189:u64 = int.add.wrap(v1,v188)
  v190:usize = int.cast(v189) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v190,v176)
  v191:u64 = const() {"value":440}
  v192:u64 = int.add.wrap(v1,v191)
  v193:usize = int.cast(v192) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v193,v180)
  v194:u64 = int.add.wrap(v2,v25)
  v195:u64 = const() {"value":508}
  v196:u64 = int.add.wrap(v159,v195)
  v197:u64 = const() {"value":3242591744591659008}
  v198:u64 = bit.or(v196,v197)
  v199:usize = int.cast(v194) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v199,v198)
  v200:u64 = const() {"value":552}
  v201:u64 = int.add.wrap(v1,v200)
  v202:usize = int.cast(v201) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v202,v176)
  v203:u64 = const() {"value":576}
  v204:u64 = int.add.wrap(v1,v203)
  v205:usize = int.cast(v204) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v205,v180)
  v206:u64 = int.add.wrap(v2,v108)
  v207:u64 = const() {"value":644}
  v208:u64 = int.add.wrap(v159,v207)
  v209:u64 = const() {"value":3242591761771528192}
  v210:u64 = bit.or(v208,v209)
  v211:usize = int.cast(v206) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v211,v210)
  v212:u64 = const() {"value":688}
  v213:u64 = int.add.wrap(v1,v212)
  v214:usize = int.cast(v213) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v214,v176)
  v215:u64 = const() {"value":712}
  v216:u64 = int.add.wrap(v1,v215)
  v217:usize = int.cast(v216) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v217,v180)
  v218:u64 = int.add.wrap(v2,v21)
  v219:u64 = const() {"value":780}
  v220:u64 = int.add.wrap(v159,v219)
  v221:u64 = const() {"value":3242591783246364672}
  v222:u64 = bit.or(v220,v221)
  v223:usize = int.cast(v218) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v223,v222)
  v224:u64 = const() {"value":824}
  v225:u64 = int.add.wrap(v1,v224)
  v226:usize = int.cast(v225) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v226,v176)
  v227:u64 = const() {"value":848}
  v228:u64 = int.add.wrap(v1,v227)
  v229:usize = int.cast(v228) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v229,v180)
  v230:u64 = int.add.wrap(v2,v101)
  v231:u64 = const() {"value":916}
  v232:u64 = int.add.wrap(v159,v231)
  v233:u64 = const() {"value":3242591800426233856}
  v234:u64 = bit.or(v232,v233)
  v235:usize = int.cast(v230) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v235,v234)
  v236:u64 = const() {"value":960}
  v237:u64 = int.add.wrap(v1,v236)
  v238:usize = int.cast(v237) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v238,v176)
  v239:u64 = const() {"value":984}
  v240:u64 = int.add.wrap(v1,v239)
  v241:usize = int.cast(v240) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v241,v180)
  v242:u64 = int.add.wrap(v2,v17)
  v243:u64 = const() {"value":1052}
  v244:u64 = int.add.wrap(v159,v243)
  v245:u64 = const() {"value":3242591740296691712}
  v246:u64 = bit.or(v244,v245)
  v247:usize = int.cast(v242) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v247,v246)
  v248:u64 = const() {"value":1096}
  v249:u64 = int.add.wrap(v1,v248)
  v250:usize = int.cast(v249) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v250,v176)
  v251:u64 = const() {"value":1120}
  v252:u64 = int.add.wrap(v1,v251)
  v253:usize = int.cast(v252) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v253,v180)
  v254:u64 = int.add.wrap(v2,v94)
  v255:u64 = const() {"value":1188}
  v256:u64 = int.add.wrap(v159,v255)
  v257:u64 = const() {"value":3242591791836299264}
  v258:u64 = bit.or(v256,v257)
  v259:usize = int.cast(v254) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v259,v258)
  v260:u64 = const() {"value":1232}
  v261:u64 = int.add.wrap(v1,v260)
  v262:usize = int.cast(v261) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v262,v176)
  v263:u64 = const() {"value":1256}
  v264:u64 = int.add.wrap(v1,v263)
  v265:usize = int.cast(v264) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v265,v180)
  v266:u64 = int.add.wrap(v2,v13)
  v267:u64 = const() {"value":1324}
  v268:u64 = int.add.wrap(v159,v267)
  v269:u64 = const() {"value":3242591796131266560}
  v270:u64 = bit.or(v268,v269)
  v271:usize = int.cast(v266) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v271,v270)
  v272:u64 = const() {"value":1368}
  v273:u64 = int.add.wrap(v1,v272)
  v274:usize = int.cast(v273) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v274,v176)
  v275:u64 = const() {"value":1392}
  v276:u64 = int.add.wrap(v1,v275)
  v277:usize = int.cast(v276) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v277,v180)
  v278:u64 = int.add.wrap(v2,v87)
  v279:u64 = const() {"value":1460}
  v280:u64 = int.add.wrap(v159,v279)
  v281:u64 = const() {"value":3242591736001724416}
  v282:u64 = bit.or(v280,v281)
  v283:usize = int.cast(v278) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v283,v282)
  v284:u64 = const() {"value":1504}
  v285:u64 = int.add.wrap(v1,v284)
  v286:usize = int.cast(v285) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v286,v176)
  v287:u64 = const() {"value":1528}
  v288:u64 = int.add.wrap(v1,v287)
  v289:usize = int.cast(v288) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v289,v180)
  v290:u64 = int.add.wrap(v2,v9)
  v291:u64 = const() {"value":1596}
  v292:u64 = int.add.wrap(v159,v291)
  v293:u64 = const() {"value":3242591757476560896}
  v294:u64 = bit.or(v292,v293)
  v295:usize = int.cast(v290) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v295,v294)
  v296:u64 = const() {"value":1640}
  v297:u64 = int.add.wrap(v1,v296)
  v298:usize = int.cast(v297) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v298,v176)
  v299:u64 = const() {"value":1664}
  v300:u64 = int.add.wrap(v1,v299)
  v301:usize = int.cast(v300) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v301,v180)
  v302:u64 = int.add.wrap(v2,v80)
  v303:u64 = const() {"value":1732}
  v304:u64 = int.add.wrap(v159,v303)
  v305:u64 = const() {"value":3242591766066495488}
  v306:u64 = bit.or(v304,v305)
  v307:usize = int.cast(v302) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v307,v306)
  v308:u64 = const() {"value":1776}
  v309:u64 = int.add.wrap(v1,v308)
  v310:usize = int.cast(v309) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v310,v176)
  v311:u64 = const() {"value":1800}
  v312:u64 = int.add.wrap(v1,v311)
  v313:usize = int.cast(v312) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v313,v180)
  v314:u64 = int.add.wrap(v2,v5)
  v315:u64 = const() {"value":1868}
  v316:u64 = int.add.wrap(v159,v315)
  v317:u64 = const() {"value":3242591778951397376}
  v318:u64 = bit.or(v316,v317)
  v319:usize = int.cast(v314) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v319,v318)
  v320:u64 = const() {"value":1912}
  v321:u64 = int.add.wrap(v1,v320)
  v322:usize = int.cast(v321) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v322,v176)
  v323:u64 = const() {"value":1936}
  v324:u64 = int.add.wrap(v1,v323)
  v325:usize = int.cast(v324) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v325,v180)
  v326:u64 = int.add.wrap(v2,v73)
  v327:u64 = const() {"value":2004}
  v328:u64 = int.add.wrap(v159,v327)
  v329:u64 = const() {"value":3242591787541331968}
  v330:u64 = bit.or(v328,v329)
  v331:usize = int.cast(v326) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v331,v330)
  v332:u64 = const() {"value":2048}
  v333:u64 = int.add.wrap(v1,v332)
  v334:usize = int.cast(v333) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v334,v176)
  v335:u64 = const() {"value":2072}
  v336:u64 = int.add.wrap(v1,v335)
  v337:usize = int.cast(v336) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v337,v180)
  v338:u64 = int.add.wrap(v2,v69)
  v339:u64 = const() {"value":2140}
  v340:u64 = int.add.wrap(v159,v339)
  v341:u64 = const() {"value":3242591774656430080}
  v342:u64 = bit.or(v340,v341)
  v343:usize = int.cast(v338) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v343,v342)
  v344:u64 = const() {"value":191}
  ret(v344)
end
fn f7(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45056}
  ret(v6)
end
fn f8(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45057}
  ret(v6)
end
fn f9(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45058}
  ret(v6)
end
fn f10(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45059}
  ret(v6)
end
fn f11(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45060}
  ret(v6)
end
