fn qg0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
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
  v28:u64 = call(v21,v27) {"function":"qmodulec0_f41"}
  v29:u64 = const() {"value":3544424502391818568}
  v30:bool = compare.ne(v28,v29)
  jump b4(v19,v20,v21,v30)
block b4(v23:readbuf,v24:mutbuf,v25:mutbuf,v26:bool)
  branch v26 b6(v23,v24,v25,v26) b5(v23,v24,v25)
block b5(v31:readbuf,v32:mutbuf,v33:mutbuf)
  v39:u64 = const() {"value":4096}
  v40:u64 = const() {"value":96}
  v41:u64 = int.add.wrap(v39,v40)
  v42:u64 = call(v33,v41) {"function":"qmodulec0_f41"}
  v43:u64 = const() {"value":0}
  v44:bool = compare.ne(v42,v43)
  jump b6(v31,v32,v33,v44)
block b6(v35:readbuf,v36:mutbuf,v37:mutbuf,v38:bool)
  branch v38 b7(v35,v36,v37) b8(v35,v36,v37)
block b7(v45:readbuf,v46:mutbuf,v47:mutbuf)
  v51:u64 = call(v47) {"function":"qmodulec0_f38"}
  v52:u32 = int.cast(v51) {"mode":"wrap"}
  ret(v52)
block b8(v48:readbuf,v49:mutbuf,v50:mutbuf)
  v53:usize = buffer.len(v48)
  v54:u64 = int.cast(v53) {"mode":"wrap"}
  v55:u64 = const() {"value":16}
  v56:bool = compare.eq(v54,v55)
  branch v56 b9(v48,v49,v50) b10(v48,v49,v50,v56)
block b9(v57:readbuf,v58:mutbuf,v59:mutbuf)
  v65:u64 = const() {"value":0}
  v66:u64 = call(v57,v65) {"function":"qmodulec0_f39"}
  v67:u64 = const() {"value":3544422299073595720}
  v68:bool = compare.eq(v66,v67)
  jump b10(v57,v58,v59,v68)
block b10(v61:readbuf,v62:mutbuf,v63:mutbuf,v64:bool)
  branch v64 b11(v61,v62,v63) b12(v61,v62,v63)
block b11(v69:readbuf,v70:mutbuf,v71:mutbuf)
  v75:u64 = const() {"value":8}
  v76:u64 = call(v69,v75) {"function":"qmodulec0_f39"}
  v77:u64 = const() {"value":0}
  v78:bool = compare.ne(v76,v77)
  branch v78 b13(v69,v70,v71) b14(v69,v70,v71)
block b12(v72:readbuf,v73:mutbuf,v74:mutbuf)
  v88:u64 = const() {"value":4096}
  v89:u64 = const() {"value":112}
  v90:u64 = int.add.wrap(v88,v89)
  v91:u64 = call(v74,v90) {"function":"qmodulec0_f41"}
  v92:u64 = const() {"value":0}
  v93:bool = compare.ne(v91,v92)
  branch v93 b15(v72,v73,v74) b16(v72,v73,v74)
block b13(v79:readbuf,v80:mutbuf,v81:mutbuf)
  v85:u64 = call(v81) {"function":"qmodulec0_f38"}
  v86:u32 = int.cast(v85) {"mode":"wrap"}
  ret(v86)
block b14(v82:readbuf,v83:mutbuf,v84:mutbuf)
  v87:u32 = call(v83,v84) {"function":"qmoduleg0_f1"}
  ret(v87)
block b15(v94:readbuf,v95:mutbuf,v96:mutbuf)
  v100:u64 = call(v96) {"function":"qmodulec0_f38"}
  v101:u32 = int.cast(v100) {"mode":"wrap"}
  ret(v101)
block b16(v97:readbuf,v98:mutbuf,v99:mutbuf)
  v102:usize = buffer.len(v97)
  v103:u64 = int.cast(v102) {"mode":"wrap"}
  v104:u64 = const() {"value":134217728}
  v105:bool = compare.ne(v103,v104)
  branch v105 b17(v97,v98,v99) b18(v97,v98,v99)
block b17(v106:readbuf,v107:mutbuf,v108:mutbuf)
  v112:u64 = call(v106,v108) {"function":"qmoduleg0_f2"}
  v113:u64 = const() {"value":4294967281}
  v114:bool = compare.eq(v112,v113)
  branch v114 b19(v106,v107,v108) b20(v106,v107,v108,v112)
block b18(v109:readbuf,v110:mutbuf,v111:mutbuf)
  v126:u64 = const() {"value":100663296}
  v127:u64 = call(v109,v126) {"function":"qmodulec0_f39"}
  v128:u64 = const() {"value":3544424549871339848}
  v129:bool = compare.ne(v127,v128)
  branch v129 b22(v109,v110,v111,v129) b21(v109,v110,v111)
block b19(v115:readbuf,v116:mutbuf,v117:mutbuf)
  v123:u64 = const() {"value":4294967281}
  v124:u32 = int.cast(v123) {"mode":"wrap"}
  ret(v124)
block b20(v119:readbuf,v120:mutbuf,v121:mutbuf,v122:u64)
  v125:u32 = call(v120,v121,v122) {"function":"qmodulea0_f1"}
  ret(v125)
block b21(v130:readbuf,v131:mutbuf,v132:mutbuf)
  v138:u64 = const() {"value":100663296}
  v139:u64 = const() {"value":48}
  v140:u64 = int.add.wrap(v138,v139)
  v141:u64 = call(v130,v140) {"function":"qmodulec0_f39"}
  v142:u64 = const() {"value":1}
  v143:bool = compare.ne(v141,v142)
  jump b22(v130,v131,v132,v143)
block b22(v134:readbuf,v135:mutbuf,v136:mutbuf,v137:bool)
  branch v137 b24(v134,v135,v136,v137) b23(v134,v135,v136)
block b23(v144:readbuf,v145:mutbuf,v146:mutbuf)
  v152:u64 = const() {"value":4096}
  v153:u64 = const() {"value":312}
  v154:u64 = int.add.wrap(v152,v153)
  v155:u64 = call(v146,v154) {"function":"qmodulec0_f41"}
  v156:u64 = const() {"value":0}
  v157:bool = compare.ne(v155,v156)
  jump b24(v144,v145,v146,v157)
block b24(v148:readbuf,v149:mutbuf,v150:mutbuf,v151:bool)
  branch v151 b25(v148,v149,v150) b26(v148,v149,v150)
block b25(v158:readbuf,v159:mutbuf,v160:mutbuf)
  v164:u64 = call(v160) {"function":"qmodulec0_f38"}
  v165:u32 = int.cast(v164) {"mode":"wrap"}
  ret(v165)
block b26(v161:readbuf,v162:mutbuf,v163:mutbuf)
  v166:u64 = call(v161,v163) {"function":"qmoduleg0_f4"}
  v167:u32 = call(v162,v163,v166) {"function":"qmodulea0_f1"}
  ret(v167)
end
fn qmoduleg0_f1(v0:mutbuf,v1:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":4096}
  v3:u64 = const() {"value":120}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = call(v1,v4) {"function":"qmodulec0_f41"}
  v6:u64 = const() {"value":2000}
  v7:bool = compare.eq(v5,v6)
  branch v7 b1(v0,v1) b2(v0,v1,v7)
block b1(v8:mutbuf,v9:mutbuf)
  v14:u64 = const() {"value":4096}
  v15:u64 = const() {"value":48}
  v16:u64 = int.add.wrap(v14,v15)
  v17:u64 = call(v9,v16) {"function":"qmodulec0_f41"}
  v18:u64 = const() {"value":1}
  v19:bool = compare.eq(v17,v18)
  jump b2(v8,v9,v19)
block b2(v11:mutbuf,v12:mutbuf,v13:bool)
  v20:u64 = const() {"value":4096}
  v21:u64 = const() {"value":728}
  v22:u64 = int.add.wrap(v20,v21)
  v23:u64 = call(v12,v22) {"function":"qmodulec0_f41"}
  v24:u64 = const() {"value":0}
  v25:bool = compare.ne(v23,v24)
  branch v25 b4(v11,v12,v13,v25) b3(v11,v12,v13)
block b3(v26:mutbuf,v27:mutbuf,v28:bool)
  v34:u64 = const() {"value":4096}
  v35:u64 = const() {"value":312}
  v36:u64 = int.add.wrap(v34,v35)
  v37:u64 = call(v27,v36) {"function":"qmodulec0_f41"}
  v38:u64 = const() {"value":0}
  v39:bool = compare.ne(v37,v38)
  jump b4(v26,v27,v28,v39)
block b4(v30:mutbuf,v31:mutbuf,v32:bool,v33:bool)
  branch v33 b5(v30,v31) b6(v30,v31,v32)
block b5(v40:mutbuf,v41:mutbuf)
  v46:u64 = call(v41) {"function":"qmodulec0_f38"}
  v47:u32 = int.cast(v46) {"mode":"wrap"}
  ret(v47)
block b6(v43:mutbuf,v44:mutbuf,v45:bool)
  v48:u64 = const() {"value":4096}
  v49:u64 = const() {"value":112}
  v50:u64 = int.add.wrap(v48,v49)
  v51:u64 = call(v44,v50) {"function":"qmodulec0_f41"}
  v52:u64 = const() {"value":0}
  v53:bool = compare.eq(v51,v52)
  branch v53 b7(v43,v44,v45) b8(v43,v44,v53)
block b7(v54:mutbuf,v55:mutbuf,v56:bool)
  v62:bool = const() {"value":false}
  v63:bool = compare.eq(v56,v62)
  jump b8(v54,v55,v63)
block b8(v58:mutbuf,v59:mutbuf,v61:bool)
  branch v61 b9(v58,v59) b10(v58,v59)
block b9(v64:mutbuf,v65:mutbuf)
  v70:u64 = call(v65) {"function":"qmodulec0_f38"}
  v71:u32 = int.cast(v70) {"mode":"wrap"}
  ret(v71)
block b10(v67:mutbuf,v68:mutbuf)
  v72:u64 = const() {"value":0}
  v73:u64 = const() {"value":5}
  jump b11(v67,v68,v72,v73)
block b11(v74:mutbuf,v75:mutbuf,v77:u64,v78:u64)
  v79:u64 = const() {"value":725}
  v80:bool = compare.lt(v78,v79)
  branch v80 b12(v74,v75,v77,v78) b13(v74,v75,v77)
block b12(v81:mutbuf,v82:mutbuf,v84:u64,v85:u64)
  v91:u64 = const() {"value":49152}
  v92:u64 = const() {"value":16}
  v93:u64 = int.mul.wrap(v85,v92)
  v94:u64 = int.add.wrap(v91,v93)
  v95:u64 = call(v82,v94) {"function":"qmodulec0_f41"}
  v96:u64 = const() {"value":0}
  v97:bool = compare.ne(v95,v96)
  v98:u64 = const() {"value":1}
  v99:u64 = int.add.wrap(v84,v98)
  v100:u64 = select(v97,v99,v84)
  v101:u64 = int.add.wrap(v85,v98)
  jump b11(v81,v82,v100,v101)
block b13(v86:mutbuf,v87:mutbuf,v89:u64)
  v102:u64 = const() {"value":4096}
  v103:u64 = const() {"value":720}
  v104:u64 = int.add.wrap(v102,v103)
  v105:u64 = call(v87,v104) {"function":"qmodulec0_f41"}
  v106:u64 = const() {"value":0}
  v107:bool = compare.ne(v105,v106)
  branch v107 b14(v86,v87,v89,v105) b16(v86,v87,v89,v105,v106)
block b14(v108:mutbuf,v109:mutbuf,v111:u64,v113:u64)
  v122:u64 = const() {"value":24}
  v123:u64 = int.add.wrap(v113,v122)
  v124:u64 = call(v109,v123) {"function":"qmodulec0_f41"}
  jump b16(v108,v109,v111,v113,v124)
block b16(v125:mutbuf,v126:mutbuf,v128:u64,v130:u64,v131:u64)
  v132:u64 = const() {"value":64}
  v133:u64 = const() {"value":24}
  v134:u64 = int.mul.wrap(v128,v133)
  v135:u64 = int.add.wrap(v132,v134)
  v136:u64 = const() {"value":8}
  v137:u64 = int.mul.wrap(v131,v136)
  v138:u64 = int.add.wrap(v135,v137)
  v139:usize = buffer.len(v125)
  v140:u64 = int.cast(v139) {"mode":"wrap"}
  v141:bool = compare.gt(v138,v140)
  branch v141 b18(v125,v126,v128,v130,v131,v138,v141) b17(v125,v126,v128,v130,v131,v138)
block b17(v142:mutbuf,v143:mutbuf,v145:u64,v147:u64,v148:u64,v149:u64)
  v160:u64 = const() {"value":720}
  v161:bool = compare.gt(v148,v160)
  jump b18(v142,v143,v145,v147,v148,v149,v161)
block b18(v151:mutbuf,v152:mutbuf,v154:u64,v156:u64,v157:u64,v158:u64,v159:bool)
  branch v159 b19(v151,v152) b20(v151,v152,v154,v156,v157,v158)
block b19(v162:mutbuf,v163:mutbuf)
  v178:u64 = call(v163) {"function":"qmodulec0_f38"}
  v179:u32 = int.cast(v178) {"mode":"wrap"}
  ret(v179)
block b20(v170:mutbuf,v171:mutbuf,v173:u64,v175:u64,v176:u64,v177:u64)
  v180:u64 = const() {"value":0}
  v181:u64 = const() {"value":3544408005422434632}
  v182:u64 = call(v170,v180,v181) {"function":"qmodulec0_f40"}
  v183:u64 = const() {"value":8}
  v184:u64 = const() {"value":4096}
  v185:u64 = const() {"value":72}
  v186:u64 = int.add.wrap(v184,v185)
  v187:u64 = call(v171,v186) {"function":"qmodulec0_f41"}
  v188:u64 = call(v170,v183,v187) {"function":"qmodulec0_f40"}
  v189:u64 = const() {"value":16}
  v190:u64 = const() {"value":80}
  v191:u64 = int.add.wrap(v184,v190)
  v192:u64 = call(v171,v191) {"function":"qmodulec0_f41"}
  v193:u64 = call(v170,v189,v192) {"function":"qmodulec0_f40"}
  v194:u64 = const() {"value":24}
  v195:u64 = call(v170,v194,v173) {"function":"qmodulec0_f40"}
  v196:u64 = const() {"value":32}
  v197:u64 = call(v170,v196,v176) {"function":"qmodulec0_f40"}
  v198:u64 = const() {"value":40}
  v199:u64 = const() {"value":112}
  v200:u64 = int.add.wrap(v184,v199)
  v201:u64 = call(v171,v200) {"function":"qmodulec0_f41"}
  v202:u64 = call(v170,v198,v201) {"function":"qmodulec0_f40"}
  v203:u64 = const() {"value":48}
  v204:u64 = const() {"value":88}
  v205:u64 = int.add.wrap(v184,v204)
  v206:u64 = call(v171,v205) {"function":"qmodulec0_f41"}
  v207:u64 = call(v170,v203,v206) {"function":"qmodulec0_f40"}
  v208:u64 = const() {"value":56}
  v209:u64 = call(v170,v208,v180) {"function":"qmodulec0_f40"}
  jump b21(v170,v171,v173,v175,v176,v177,v180,v180)
block b21(v210:mutbuf,v211:mutbuf,v213:u64,v215:u64,v216:u64,v217:u64,v218:u64,v219:u64)
  v220:bool = compare.lt(v219,v213)
  branch v220 b22(v210,v211,v213,v215,v216,v217,v218,v219) b23(v210,v211,v213,v215,v216,v217)
block b22(v221:mutbuf,v222:mutbuf,v224:u64,v226:u64,v227:u64,v228:u64,v229:u64,v230:u64)
  v241:u64 = const() {"value":0}
  v242:u64 = const() {"value":8193}
  v243:u64 = const() {"value":5}
  jump b24(v221,v222,v224,v243,v226,v227,v228,v229,v230,v241,v242)
block b23(v231:mutbuf,v232:mutbuf,v234:u64,v236:u64,v237:u64,v238:u64)
  v421:u64 = const() {"value":0}
  v422:bool = compare.ne(v236,v421)
  branch v422 b35(v231,v232,v234,v236,v237,v238) b50(v231,v232,v238)
block b24(v244:mutbuf,v245:mutbuf,v247:u64,v248:u64,v249:u64,v250:u64,v251:u64,v252:u64,v253:u64,v254:u64,v255:u64)
  v256:u64 = const() {"value":725}
  v257:bool = compare.lt(v248,v256)
  branch v257 b25(v244,v245,v247,v248,v249,v250,v251,v252,v253,v254,v255) b26(v244,v245,v247,v249,v250,v251,v253,v254,v255)
block b25(v258:mutbuf,v259:mutbuf,v261:u64,v262:u64,v263:u64,v264:u64,v265:u64,v266:u64,v267:u64,v268:u64,v269:u64)
  v282:u64 = const() {"value":49152}
  v283:u64 = const() {"value":16}
  v284:u64 = int.mul.wrap(v262,v283)
  v285:u64 = int.add.wrap(v282,v284)
  v286:u64 = call(v259,v285) {"function":"qmodulec0_f41"}
  v287:bool = compare.gt(v286,v266)
  v288:bool = compare.lt(v286,v269)
  v289:bool = bool.and(v287,v288)
  branch v289 b29(v258,v259,v261,v262,v263,v264,v265,v266,v267,v262,v286) b29(v258,v259,v261,v262,v263,v264,v265,v266,v267,v268,v269)
block b26(v270:mutbuf,v271:mutbuf,v273:u64,v275:u64,v276:u64,v277:u64,v279:u64,v280:u64,v281:u64)
  v331:u64 = const() {"value":0}
  v332:bool = compare.eq(v280,v331)
  branch v332 b30(v270,v271) b31(v270,v271,v273,v275,v276,v277,v279,v280,v281)
block b29(v316:mutbuf,v317:mutbuf,v319:u64,v320:u64,v321:u64,v322:u64,v323:u64,v324:u64,v325:u64,v326:u64,v327:u64)
  v329:u64 = const() {"value":1}
  v330:u64 = int.add.wrap(v320,v329)
  jump b24(v316,v317,v319,v330,v321,v322,v323,v324,v325,v326,v327)
block b30(v333:mutbuf,v334:mutbuf)
  v357:u64 = call(v334) {"function":"qmodulec0_f38"}
  v358:u32 = int.cast(v357) {"mode":"wrap"}
  ret(v358)
block b31(v345:mutbuf,v346:mutbuf,v348:u64,v350:u64,v351:u64,v352:u64,v354:u64,v355:u64,v356:u64)
  v359:u64 = const() {"value":0}
  jump b32(v345,v346,v348,v350,v351,v352,v354,v356,v359,v355)
block b32(v360:mutbuf,v361:mutbuf,v363:u64,v365:u64,v366:u64,v367:u64,v369:u64,v371:u64,v372:u64,v373:u64)
  v374:u64 = const() {"value":5}
  v375:bool = compare.ge(v373,v374)
  branch v375 b33(v360,v361,v363,v365,v366,v367,v369,v371,v372,v373) b34(v360,v361,v363,v365,v366,v367,v369,v371,v372,v373)
block b33(v376:mutbuf,v377:mutbuf,v379:u64,v381:u64,v382:u64,v383:u64,v385:u64,v387:u64,v388:u64,v389:u64)
  v404:u64 = const() {"value":5}
  v405:u64 = int.sub.wrap(v389,v404)
  v406:u64 = const() {"value":1}
  v407:u64 = int.add.wrap(v388,v406)
  jump b32(v376,v377,v379,v381,v382,v383,v385,v387,v407,v405)
block b34(v390:mutbuf,v391:mutbuf,v393:u64,v395:u64,v396:u64,v397:u64,v399:u64,v401:u64,v402:u64,v403:u64)
  v408:u64 = const() {"value":64}
  v409:u64 = const() {"value":24}
  v410:u64 = int.mul.wrap(v399,v409)
  v411:u64 = int.add.wrap(v408,v410)
  v412:u64 = call(v390,v411,v402) {"function":"qmodulec0_f40"}
  v413:u64 = const() {"value":8}
  v414:u64 = int.add.wrap(v411,v413)
  v415:u64 = call(v390,v414,v403) {"function":"qmodulec0_f40"}
  v416:u64 = const() {"value":16}
  v417:u64 = int.add.wrap(v411,v416)
  v418:u64 = call(v390,v417,v401) {"function":"qmodulec0_f40"}
  v419:u64 = const() {"value":1}
  v420:u64 = int.add.wrap(v399,v419)
  jump b21(v390,v391,v393,v395,v396,v397,v401,v420)
block b35(v423:mutbuf,v424:mutbuf,v426:u64,v428:u64,v429:u64,v430:u64)
  v443:u64 = const() {"value":8}
  v444:u64 = int.add.wrap(v428,v443)
  v445:u64 = call(v424,v444) {"function":"qmodulec0_f41"}
  v446:u64 = const() {"value":0}
  jump b37(v423,v424,v426,v446,v429,v430,v445)
block b37(v447:mutbuf,v448:mutbuf,v450:u64,v451:u64,v453:u64,v454:u64,v457:u64)
  v458:u64 = const() {"value":0}
  v459:bool = compare.ne(v457,v458)
  branch v459 b38(v447,v448,v450,v451,v453,v454,v457) b39(v447,v448,v451,v453,v454)
block b38(v460:mutbuf,v461:mutbuf,v463:u64,v464:u64,v466:u64,v467:u64,v470:u64)
  v482:u64 = const() {"value":16}
  v483:u64 = int.add.wrap(v470,v482)
  v484:u64 = call(v461,v483) {"function":"qmodulec0_f41"}
  v485:u64 = const() {"value":8}
  v486:u64 = int.add.wrap(v470,v485)
  v487:u64 = call(v461,v486) {"function":"qmodulec0_f41"}
  v488:u64 = const() {"value":0}
  v489:bool = compare.ne(v487,v488)
  branch v489 b41(v460,v461,v463,v464,v466,v467,v470,v484,v489) b40(v460,v461,v463,v464,v466,v467,v470,v484)
block b39(v471:mutbuf,v472:mutbuf,v475:u64,v477:u64,v478:u64)
  v616:bool = compare.ne(v475,v477)
  branch v616 b48(v471,v472) b50(v471,v472,v478)
block b40(v490:mutbuf,v491:mutbuf,v493:u64,v494:u64,v496:u64,v497:u64,v500:u64,v501:u64)
  v516:u64 = const() {"value":24}
  v517:u64 = int.add.wrap(v500,v516)
  v518:u64 = call(v491,v517) {"function":"qmodulec0_f41"}
  v519:u64 = const() {"value":1}
  v520:bool = compare.ne(v518,v519)
  jump b41(v490,v491,v493,v494,v496,v497,v500,v501,v520)
block b41(v503:mutbuf,v504:mutbuf,v506:u64,v507:u64,v509:u64,v510:u64,v513:u64,v514:u64,v515:bool)
  branch v515 b43(v503,v504,v506,v507,v509,v510,v513,v514,v515) b42(v503,v504,v506,v507,v509,v510,v513,v514)
block b42(v521:mutbuf,v522:mutbuf,v524:u64,v525:u64,v527:u64,v528:u64,v531:u64,v532:u64)
  v547:u64 = call(v522,v532) {"function":"qmodulec0_f41"}
  v548:u64 = const() {"value":2}
  v549:bool = compare.ne(v547,v548)
  jump b43(v521,v522,v524,v525,v527,v528,v531,v532,v549)
block b43(v534:mutbuf,v535:mutbuf,v537:u64,v538:u64,v540:u64,v541:u64,v544:u64,v545:u64,v546:bool)
  branch v546 b45(v534,v535,v537,v538,v540,v541,v544,v545,v546) b44(v534,v535,v537,v538,v540,v541,v544,v545)
block b44(v550:mutbuf,v551:mutbuf,v553:u64,v554:u64,v556:u64,v557:u64,v560:u64,v561:u64)
  v576:bool = compare.ge(v554,v556)
  jump b45(v550,v551,v553,v554,v556,v557,v560,v561,v576)
block b45(v563:mutbuf,v564:mutbuf,v566:u64,v567:u64,v569:u64,v570:u64,v573:u64,v574:u64,v575:bool)
  branch v575 b46(v563,v564) b47(v563,v564,v566,v567,v569,v570,v573,v574)
block b46(v577:mutbuf,v578:mutbuf)
  v601:u64 = call(v578) {"function":"qmodulec0_f38"}
  v602:u32 = int.cast(v601) {"mode":"wrap"}
  ret(v602)
block b47(v589:mutbuf,v590:mutbuf,v592:u64,v593:u64,v595:u64,v596:u64,v599:u64,v600:u64)
  v603:u64 = const() {"value":64}
  v604:u64 = const() {"value":24}
  v605:u64 = int.mul.wrap(v592,v604)
  v606:u64 = int.add.wrap(v603,v605)
  v607:u64 = const() {"value":8}
  v608:u64 = int.mul.wrap(v593,v607)
  v609:u64 = int.add.wrap(v606,v608)
  v610:u64 = int.add.wrap(v600,v607)
  v611:u64 = call(v590,v610) {"function":"qmodulec0_f41"}
  v612:u64 = call(v589,v609,v611) {"function":"qmodulec0_f40"}
  v613:u64 = call(v590,v599) {"function":"qmodulec0_f41"}
  v614:u64 = const() {"value":1}
  v615:u64 = int.add.wrap(v593,v614)
  jump b37(v589,v590,v592,v615,v595,v596,v613)
block b48(v617:mutbuf,v618:mutbuf)
  v639:u64 = call(v618) {"function":"qmodulec0_f38"}
  v640:u32 = int.cast(v639) {"mode":"wrap"}
  ret(v640)
block b50(v641:mutbuf,v642:mutbuf,v648:u64)
  v651:u64 = const() {"value":4096}
  v652:u64 = const() {"value":728}
  v653:u64 = int.add.wrap(v651,v652)
  v654:u64 = const() {"value":1}
  v655:u64 = call(v642,v653,v654) {"function":"qmodulec0_f40"}
  v656:u32 = int.cast(v648) {"mode":"wrap"}
  ret(v656)
end
fn qmoduleg0_f2(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:usize = buffer.len(v0)
  v3:u64 = int.cast(v2) {"mode":"wrap"}
  v4:u64 = const() {"value":64}
  v5:bool = compare.lt(v3,v4)
  branch v5 b2(v0,v1,v5) b1(v0,v1)
block b1(v6:readbuf,v7:mutbuf)
  v12:u64 = const() {"value":0}
  v13:u64 = call(v6,v12) {"function":"qmodulec0_f39"}
  v14:u64 = const() {"value":3544423394290256200}
  v15:bool = compare.ne(v13,v14)
  jump b2(v6,v7,v15)
block b2(v9:readbuf,v10:mutbuf,v11:bool)
  branch v11 b4(v9,v10,v11) b3(v9,v10)
block b3(v16:readbuf,v17:mutbuf)
  v22:u64 = const() {"value":8}
  v23:u64 = call(v16,v22) {"function":"qmodulec0_f39"}
  v24:u64 = const() {"value":4096}
  v25:u64 = const() {"value":88}
  v26:u64 = int.add.wrap(v24,v25)
  v27:u64 = call(v17,v26) {"function":"qmodulec0_f41"}
  v28:bool = compare.ne(v23,v27)
  jump b4(v16,v17,v28)
block b4(v19:readbuf,v20:mutbuf,v21:bool)
  branch v21 b5(v19,v20) b6(v19,v20)
block b5(v29:readbuf,v30:mutbuf)
  v33:u64 = call(v30) {"function":"qmodulec0_f38"}
  ret(v33)
block b6(v31:readbuf,v32:mutbuf)
  v34:u64 = const() {"value":4096}
  v35:u64 = const() {"value":312}
  v36:u64 = int.add.wrap(v34,v35)
  v37:u64 = call(v32,v36) {"function":"qmodulec0_f41"}
  v38:u64 = const() {"value":24}
  v39:u64 = call(v31,v38) {"function":"qmodulec0_f39"}
  v40:u64 = const() {"value":32}
  v41:u64 = call(v31,v40) {"function":"qmodulec0_f39"}
  v42:u64 = const() {"value":0}
  v43:bool = compare.eq(v37,v42)
  branch v43 b8(v31,v32,v37,v39,v41,v43) b7(v31,v32,v37,v39,v41)
block b7(v44:readbuf,v45:mutbuf,v46:u64,v47:u64,v48:u64)
  v56:u64 = const() {"value":16}
  v57:u64 = call(v44,v56) {"function":"qmodulec0_f39"}
  v58:bool = compare.ne(v57,v46)
  jump b8(v44,v45,v46,v47,v48,v58)
block b8(v50:readbuf,v51:mutbuf,v52:u64,v53:u64,v54:u64,v55:bool)
  branch v55 b10(v50,v51,v52,v53,v54,v55) b9(v50,v51,v52,v53,v54)
block b9(v59:readbuf,v60:mutbuf,v61:u64,v62:u64,v63:u64)
  v71:u64 = const() {"value":56}
  v72:u64 = call(v59,v71) {"function":"qmodulec0_f39"}
  v73:u64 = const() {"value":0}
  v74:bool = compare.ne(v72,v73)
  jump b10(v59,v60,v61,v62,v63,v74)
block b10(v65:readbuf,v66:mutbuf,v67:u64,v68:u64,v69:u64,v70:bool)
  branch v70 b11(v65,v66) b12(v65,v66,v67,v68,v69)
block b11(v75:readbuf,v76:mutbuf)
  v85:u64 = call(v76) {"function":"qmodulec0_f38"}
  ret(v85)
block b12(v80:readbuf,v81:mutbuf,v82:u64,v83:u64,v84:u64)
  v86:u64 = const() {"value":6}
  v87:bool = compare.eq(v82,v86)
  branch v87 b13(v80,v81) b14(v80,v81,v82,v83,v84)
block b13(v88:readbuf,v89:mutbuf)
  v98:u64 = call(v88,v89) {"function":"qmoduleg0_f3"}
  ret(v98)
block b14(v93:readbuf,v94:mutbuf,v95:u64,v96:u64,v97:u64)
  v99:u64 = const() {"value":5}
  v100:bool = compare.gt(v95,v99)
  branch v100 b16(v93,v94,v95,v96,v97,v100) b15(v93,v94,v95,v96,v97)
block b15(v101:readbuf,v102:mutbuf,v103:u64,v104:u64,v105:u64)
  v113:u64 = const() {"value":2}
  v114:bool = compare.lt(v103,v113)
  jump b16(v101,v102,v103,v104,v105,v114)
block b16(v107:readbuf,v108:mutbuf,v109:u64,v110:u64,v111:u64,v112:bool)
  branch v112 b18(v107,v108,v109,v110,v111,v112) b17(v107,v108,v109,v110,v111)
block b17(v115:readbuf,v116:mutbuf,v117:u64,v118:u64,v119:u64)
  v127:u64 = const() {"value":1}
  v128:bool = compare.gt(v118,v127)
  jump b18(v115,v116,v117,v118,v119,v128)
block b18(v121:readbuf,v122:mutbuf,v123:u64,v124:u64,v125:u64,v126:bool)
  branch v126 b20(v121,v122,v123,v124,v125,v126) b19(v121,v122,v123,v124,v125)
block b19(v129:readbuf,v130:mutbuf,v131:u64,v132:u64,v133:u64)
  v141:u64 = const() {"value":40}
  v142:u64 = call(v129,v141) {"function":"qmodulec0_f39"}
  v143:u64 = const() {"value":0}
  v144:bool = compare.ne(v142,v143)
  jump b20(v129,v130,v131,v132,v133,v144)
block b20(v135:readbuf,v136:mutbuf,v137:u64,v138:u64,v139:u64,v140:bool)
  branch v140 b22(v135,v136,v137,v138,v139,v140) b21(v135,v136,v137,v138,v139)
block b21(v145:readbuf,v146:mutbuf,v147:u64,v148:u64,v149:u64)
  v157:u64 = const() {"value":48}
  v158:u64 = call(v145,v157) {"function":"qmodulec0_f39"}
  v159:u64 = const() {"value":0}
  v160:bool = compare.ne(v158,v159)
  jump b22(v145,v146,v147,v148,v149,v160)
block b22(v151:readbuf,v152:mutbuf,v153:u64,v154:u64,v155:u64,v156:bool)
  branch v156 b23(v151,v152) b24(v151,v152,v153,v154,v155)
block b23(v161:readbuf,v162:mutbuf)
  v171:u64 = call(v162) {"function":"qmodulec0_f38"}
  ret(v171)
block b24(v166:readbuf,v167:mutbuf,v168:u64,v169:u64,v170:u64)
  v172:u64 = const() {"value":262144}
  v173:bool = compare.gt(v170,v172)
  branch v173 b26(v166,v167,v168,v169,v170,v173) b25(v166,v167,v168,v169,v170)
block b25(v174:readbuf,v175:mutbuf,v176:u64,v177:u64,v178:u64)
  v186:usize = buffer.len(v174)
  v187:u64 = int.cast(v186) {"mode":"wrap"}
  v188:u64 = const() {"value":64}
  v189:u64 = const() {"value":8}
  v190:u64 = int.mul.wrap(v178,v189)
  v191:u64 = int.add.wrap(v188,v190)
  v192:bool = compare.ne(v187,v191)
  jump b26(v174,v175,v176,v177,v178,v192)
block b26(v180:readbuf,v181:mutbuf,v182:u64,v183:u64,v184:u64,v185:bool)
  branch v185 b27(v180,v181) b28(v180,v181,v182,v183,v184)
block b27(v193:readbuf,v194:mutbuf)
  v203:u64 = call(v194) {"function":"qmodulec0_f38"}
  ret(v203)
block b28(v198:readbuf,v199:mutbuf,v200:u64,v201:u64,v202:u64)
  v204:u64 = const() {"value":0}
  v205:bool = compare.ne(v201,v204)
  branch v205 b29(v198,v199,v202) b30(v198,v199,v200,v202)
block b29(v206:readbuf,v207:mutbuf,v210:u64)
  v216:u64 = const() {"value":0}
  v217:bool = compare.ne(v210,v216)
  branch v217 b31(v206,v207) b32(v206,v207)
block b30(v211:readbuf,v212:mutbuf,v213:u64,v215:u64)
  v239:u64 = const() {"value":2}
  v240:bool = compare.eq(v213,v239)
  branch v240 b33(v211,v212,v213,v215) b34(v211,v212,v213,v215)
block b31(v218:readbuf,v219:mutbuf)
  v228:u64 = call(v219) {"function":"qmodulec0_f38"}
  ret(v228)
block b32(v223:readbuf,v224:mutbuf)
  v229:u64 = const() {"value":4096}
  v230:u64 = const() {"value":112}
  v231:u64 = int.add.wrap(v229,v230)
  v232:u64 = const() {"value":999}
  v233:u64 = call(v224,v231,v232) {"function":"qmodulec0_f40"}
  v234:u64 = const() {"value":312}
  v235:u64 = int.add.wrap(v229,v234)
  v236:u64 = const() {"value":0}
  v237:u64 = call(v224,v235,v236) {"function":"qmodulec0_f40"}
  v238:u64 = const() {"value":1}
  ret(v238)
block b33(v241:readbuf,v242:mutbuf,v243:u64,v245:u64)
  v251:u64 = const() {"value":4096}
  v252:u64 = const() {"value":192}
  v253:u64 = int.add.wrap(v251,v252)
  v254:u64 = call(v242,v253) {"function":"qmodulec0_f41"}
  v255:u64 = call(v242,v254) {"function":"qmodulec0_f21"}
  v256:bool = compare.ne(v245,v255)
  branch v256 b35(v241,v242) b39(v241,v242,v243,v245)
block b34(v246:readbuf,v247:mutbuf,v248:u64,v250:u64)
  v268:u64 = const() {"value":1}
  v269:bool = compare.ne(v250,v268)
  branch v269 b37(v246,v247) b39(v246,v247,v248,v250)
block b35(v257:readbuf,v258:mutbuf)
  v267:u64 = call(v258) {"function":"qmodulec0_f38"}
  ret(v267)
block b37(v270:readbuf,v271:mutbuf)
  v280:u64 = call(v271) {"function":"qmodulec0_f38"}
  ret(v280)
block b39(v281:readbuf,v282:mutbuf,v283:u64,v285:u64)
  v286:u64 = const() {"value":8}
  v287:u64 = int.mul.wrap(v285,v286)
  v288:u64 = call(v282,v287) {"function":"qmodulec0_f42"}
  v289:u64 = const() {"value":0}
  jump b40(v281,v282,v283,v285,v288,v289)
block b40(v290:readbuf,v291:mutbuf,v292:u64,v294:u64,v295:u64,v296:u64)
  v297:bool = compare.lt(v296,v294)
  branch v297 b41(v290,v291,v292,v294,v295,v296) b42(v290,v291,v292,v294,v295)
block b41(v298:readbuf,v299:mutbuf,v300:u64,v302:u64,v303:u64,v304:u64)
  v312:u64 = const() {"value":64}
  v313:u64 = const() {"value":8}
  v314:u64 = int.mul.wrap(v304,v313)
  v315:u64 = int.add.wrap(v312,v314)
  v316:u64 = call(v298,v315) {"function":"qmodulec0_f39"}
  v317:u64 = const() {"value":0}
  v318:bool = compare.eq(v316,v317)
  v319:u64 = const() {"value":144}
  v320:bool = compare.gt(v316,v319)
  v321:bool = bool.or(v318,v320)
  branch v321 b43(v298,v299) b44(v298,v299,v300,v302,v303,v304,v316)
block b42(v305:readbuf,v306:mutbuf,v307:u64,v309:u64,v310:u64)
  v345:u64 = const() {"value":2}
  v346:bool = compare.eq(v307,v345)
  branch v346 b45(v305,v306,v309,v310) b46(v305,v306,v310)
block b43(v322:readbuf,v323:mutbuf)
  v338:u64 = call(v323) {"function":"qmodulec0_f38"}
  ret(v338)
block b44(v330:readbuf,v331:mutbuf,v332:u64,v334:u64,v335:u64,v336:u64,v337:u64)
  v339:u64 = const() {"value":8}
  v340:u64 = int.mul.wrap(v336,v339)
  v341:u64 = int.add.wrap(v335,v340)
  v342:u64 = call(v331,v341,v337) {"function":"qmodulec0_f40"}
  v343:u64 = const() {"value":1}
  v344:u64 = int.add.wrap(v336,v343)
  jump b40(v330,v331,v332,v334,v335,v344)
block b45(v347:readbuf,v348:mutbuf,v351:u64,v352:u64)
  v361:u64 = const() {"value":4096}
  v362:u64 = const() {"value":200}
  v363:u64 = int.add.wrap(v361,v362)
  v364:u64 = call(v348,v363,v352) {"function":"qmodulec0_f40"}
  v365:u64 = const() {"value":208}
  v366:u64 = int.add.wrap(v361,v365)
  v367:u64 = call(v348,v366,v351) {"function":"qmodulec0_f40"}
  jump b47(v347,v348)
block b46(v354:readbuf,v355:mutbuf,v359:u64)
  v368:u64 = const() {"value":4096}
  v369:u64 = const() {"value":504}
  v370:u64 = int.add.wrap(v368,v369)
  v371:u64 = call(v355,v359) {"function":"qmodulec0_f41"}
  v372:u64 = call(v355,v370,v371) {"function":"qmodulec0_f40"}
  jump b47(v354,v355)
block b47(v373:readbuf,v374:mutbuf)
  v380:u64 = const() {"value":4096}
  v381:u64 = const() {"value":312}
  v382:u64 = int.add.wrap(v380,v381)
  v383:u64 = const() {"value":0}
  v384:u64 = call(v374,v382,v383) {"function":"qmodulec0_f40"}
  ret(v383)
end
fn qmoduleg0_f3(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":24}
  v3:u64 = call(v0,v2) {"function":"qmodulec0_f39"}
  v4:u64 = const() {"value":40}
  v5:u64 = call(v0,v4) {"function":"qmodulec0_f39"}
  v6:u64 = const() {"value":48}
  v7:u64 = call(v0,v6) {"function":"qmodulec0_f39"}
  v8:u64 = const() {"value":4096}
  v9:u64 = const() {"value":640}
  v10:u64 = int.add.wrap(v8,v9)
  v11:u64 = call(v1,v10) {"function":"qmodulec0_f41"}
  v12:u64 = const() {"value":3}
  v13:bool = compare.gt(v3,v12)
  branch v13 b2(v0,v1,v3,v5,v7,v11,v13) b1(v0,v1,v3,v5,v7,v11)
block b1(v14:readbuf,v15:mutbuf,v16:u64,v17:u64,v18:u64,v19:u64)
  v28:u64 = const() {"value":32}
  v29:u64 = call(v14,v28) {"function":"qmodulec0_f39"}
  v30:u64 = const() {"value":0}
  v31:bool = compare.ne(v29,v30)
  jump b2(v14,v15,v16,v17,v18,v19,v31)
block b2(v21:readbuf,v22:mutbuf,v23:u64,v24:u64,v25:u64,v26:u64,v27:bool)
  branch v27 b4(v21,v22,v23,v24,v25,v26,v27) b3(v21,v22,v23,v24,v25,v26)
block b3(v32:readbuf,v33:mutbuf,v34:u64,v35:u64,v36:u64,v37:u64)
  v46:u64 = const() {"value":15}
  v47:bool = compare.gt(v36,v46)
  jump b4(v32,v33,v34,v35,v36,v37,v47)
block b4(v39:readbuf,v40:mutbuf,v41:u64,v42:u64,v43:u64,v44:u64,v45:bool)
  branch v45 b6(v39,v40,v41,v42,v43,v44,v45) b5(v39,v40,v41,v42,v43,v44)
block b5(v48:readbuf,v49:mutbuf,v50:u64,v51:u64,v52:u64,v53:u64)
  v62:usize = buffer.len(v48)
  v63:u64 = int.cast(v62) {"mode":"wrap"}
  v64:u64 = const() {"value":64}
  v65:u64 = int.add.wrap(v64,v52)
  v66:bool = compare.ne(v63,v65)
  jump b6(v48,v49,v50,v51,v52,v53,v66)
block b6(v55:readbuf,v56:mutbuf,v57:u64,v58:u64,v59:u64,v60:u64,v61:bool)
  branch v61 b7(v55,v56) b8(v55,v56,v57,v58,v59,v60)
block b7(v67:readbuf,v68:mutbuf)
  v79:u64 = call(v68) {"function":"qmodulec0_f38"}
  ret(v79)
block b8(v73:readbuf,v74:mutbuf,v75:u64,v76:u64,v77:u64,v78:u64)
  v80:bool = compare.lt(v76,v78)
  v81:u64 = const() {"value":8192}
  v82:bool = compare.gt(v76,v81)
  v83:bool = bool.or(v80,v82)
  branch v83 b9(v73,v74) b10(v73,v74,v75,v76,v77,v78)
block b9(v84:readbuf,v85:mutbuf)
  v96:u64 = call(v85) {"function":"qmodulec0_f38"}
  ret(v96)
block b10(v90:readbuf,v91:mutbuf,v92:u64,v93:u64,v94:u64,v95:u64)
  v97:u64 = const() {"value":0}
  v98:u64 = const() {"value":8192}
  v99:bool = compare.eq(v95,v98)
  branch v99 b11(v90,v91,v92,v93,v94,v97) b12(v90,v91,v92,v93,v94,v95,v97)
block b11(v100:readbuf,v101:mutbuf,v102:u64,v103:u64,v104:u64,v106:u64)
  v114:u64 = const() {"value":0}
  v115:bool = compare.ne(v104,v114)
  v116:u64 = const() {"value":1}
  v117:bool = compare.ne(v102,v116)
  v118:bool = bool.or(v115,v117)
  v119:u64 = const() {"value":8192}
  v120:bool = compare.ne(v103,v119)
  v121:bool = bool.or(v118,v120)
  branch v121 b13(v100,v101) b32(v100,v101,v102,v103,v106)
block b12(v107:readbuf,v108:mutbuf,v109:u64,v110:u64,v111:u64,v112:u64,v113:u64)
  v137:u64 = const() {"value":12}
  v138:bool = compare.lt(v111,v137)
  branch v138 b16(v107,v108,v109,v110,v111,v112,v113,v138) b15(v107,v108,v109,v110,v111,v112,v113)
block b13(v122:readbuf,v123:mutbuf)
  v136:u64 = call(v123) {"function":"qmodulec0_f38"}
  ret(v136)
block b15(v139:readbuf,v140:mutbuf,v141:u64,v142:u64,v143:u64,v144:u64,v145:u64)
  v155:u64 = const() {"value":64}
  v156:u64 = call(v139,v155) {"function":"qmodulec0_f39"}
  v157:u64 = const() {"value":7958535042260087400}
  v158:bool = compare.ne(v156,v157)
  jump b16(v139,v140,v141,v142,v143,v144,v145,v158)
block b16(v147:readbuf,v148:mutbuf,v149:u64,v150:u64,v151:u64,v152:u64,v153:u64,v154:bool)
  branch v154 b18(v147,v148,v149,v150,v151,v152,v153,v154) b17(v147,v148,v149,v150,v151,v152,v153)
block b17(v159:readbuf,v160:mutbuf,v161:u64,v162:u64,v163:u64,v164:u64,v165:u64)
  v175:u64 = const() {"value":72}
  v176:usize = int.cast(v175) {"mode":"wrap"}
  v177:u8 = buffer.load(v159,v176)
  v178:u64 = int.cast(v177) {"mode":"wrap"}
  v179:u64 = const() {"value":97}
  v180:bool = compare.ne(v178,v179)
  jump b18(v159,v160,v161,v162,v163,v164,v165,v180)
block b18(v167:readbuf,v168:mutbuf,v169:u64,v170:u64,v171:u64,v172:u64,v173:u64,v174:bool)
  branch v174 b20(v167,v168,v169,v170,v171,v172,v173,v174) b19(v167,v168,v169,v170,v171,v172,v173)
block b19(v181:readbuf,v182:mutbuf,v183:u64,v184:u64,v185:u64,v186:u64,v187:u64)
  v197:u64 = const() {"value":73}
  v198:usize = int.cast(v197) {"mode":"wrap"}
  v199:u8 = buffer.load(v181,v198)
  v200:u64 = int.cast(v199) {"mode":"wrap"}
  v201:u64 = const() {"value":108}
  v202:bool = compare.ne(v200,v201)
  jump b20(v181,v182,v183,v184,v185,v186,v187,v202)
block b20(v189:readbuf,v190:mutbuf,v191:u64,v192:u64,v193:u64,v194:u64,v195:u64,v196:bool)
  branch v196 b22(v189,v190,v191,v192,v193,v194,v195,v196) b21(v189,v190,v191,v192,v193,v194,v195)
block b21(v203:readbuf,v204:mutbuf,v205:u64,v206:u64,v207:u64,v208:u64,v209:u64)
  v219:u64 = const() {"value":74}
  v220:usize = int.cast(v219) {"mode":"wrap"}
  v221:u8 = buffer.load(v203,v220)
  v222:u64 = int.cast(v221) {"mode":"wrap"}
  v223:u64 = const() {"value":95}
  v224:bool = compare.ne(v222,v223)
  jump b22(v203,v204,v205,v206,v207,v208,v209,v224)
block b22(v211:readbuf,v212:mutbuf,v213:u64,v214:u64,v215:u64,v216:u64,v217:u64,v218:bool)
  branch v218 b23(v211,v212) b24(v211,v212,v213,v214,v215,v216,v217)
block b23(v225:readbuf,v226:mutbuf)
  v239:u64 = call(v226) {"function":"qmodulec0_f38"}
  ret(v239)
block b24(v232:readbuf,v233:mutbuf,v234:u64,v235:u64,v236:u64,v237:u64,v238:u64)
  v240:u64 = const() {"value":11}
  jump b25(v232,v233,v234,v235,v236,v237,v238,v240)
block b25(v241:readbuf,v242:mutbuf,v243:u64,v244:u64,v245:u64,v246:u64,v247:u64,v248:u64)
  v249:bool = compare.lt(v248,v245)
  branch v249 b26(v241,v242,v243,v244,v245,v246,v247,v248) b27(v241,v242,v243,v244,v246,v247)
block b26(v250:readbuf,v251:mutbuf,v252:u64,v253:u64,v254:u64,v255:u64,v256:u64,v257:u64)
  v266:u64 = const() {"value":64}
  v267:u64 = int.add.wrap(v266,v257)
  v268:usize = int.cast(v267) {"mode":"wrap"}
  v269:u8 = buffer.load(v250,v268)
  v270:u64 = int.cast(v269) {"mode":"wrap"}
  v271:u64 = const() {"value":48}
  v272:bool = compare.lt(v270,v271)
  v273:u64 = const() {"value":57}
  v274:bool = compare.gt(v270,v273)
  v275:bool = bool.or(v272,v274)
  branch v275 b28(v250,v251) b29(v250,v251,v252,v253,v254,v255,v256,v257,v270)
block b27(v258:readbuf,v259:mutbuf,v260:u64,v261:u64,v263:u64,v264:u64)
  v302:u64 = const() {"value":1}
  v303:u64 = int.add.wrap(v263,v302)
  v304:bool = compare.ne(v264,v303)
  v305:bool = compare.lt(v261,v264)
  v306:bool = bool.or(v304,v305)
  branch v306 b30(v258,v259) b32(v258,v259,v260,v261,v264)
block b28(v276:readbuf,v277:mutbuf)
  v294:u64 = call(v277) {"function":"qmodulec0_f38"}
  ret(v294)
block b29(v285:readbuf,v286:mutbuf,v287:u64,v288:u64,v289:u64,v290:u64,v291:u64,v292:u64,v293:u64)
  v295:u64 = const() {"value":10}
  v296:u64 = int.mul.wrap(v291,v295)
  v297:u64 = int.add.wrap(v296,v293)
  v298:u64 = const() {"value":48}
  v299:u64 = int.sub.wrap(v297,v298)
  v300:u64 = const() {"value":1}
  v301:u64 = int.add.wrap(v292,v300)
  jump b25(v285,v286,v287,v288,v289,v290,v299,v301)
block b30(v307:readbuf,v308:mutbuf)
  v323:u64 = call(v308) {"function":"qmodulec0_f38"}
  ret(v323)
block b32(v324:readbuf,v325:mutbuf,v326:u64,v327:u64,v330:u64)
  v331:u64 = const() {"value":1}
  v332:bool = compare.eq(v326,v331)
  v333:u64 = const() {"value":8192}
  v334:bool = compare.ne(v327,v333)
  v335:bool = bool.and(v332,v334)
  branch v335 b33(v324,v325) b34(v324,v325,v326,v327,v330)
block b33(v336:readbuf,v337:mutbuf)
  v350:u64 = call(v337) {"function":"qmodulec0_f38"}
  ret(v350)
block b34(v343:readbuf,v344:mutbuf,v345:u64,v346:u64,v349:u64)
  v351:u64 = const() {"value":4096}
  v352:u64 = const() {"value":72}
  v353:u64 = int.add.wrap(v351,v352)
  v354:u64 = call(v344,v353,v346) {"function":"qmodulec0_f40"}
  v355:u64 = const() {"value":648}
  v356:u64 = int.add.wrap(v351,v355)
  v357:u64 = call(v344,v356,v349) {"function":"qmodulec0_f40"}
  v358:u64 = const() {"value":0}
  v359:bool = compare.ne(v349,v358)
  branch v359 b35(v343,v344,v345,v349) b37(v343,v344,v345)
block b35(v360:readbuf,v361:mutbuf,v362:u64,v366:u64)
  v374:u64 = const() {"value":4096}
  v375:u64 = const() {"value":656}
  v376:u64 = int.add.wrap(v374,v375)
  v377:u64 = call(v361,v376) {"function":"qmodulec0_f41"}
  v378:u64 = call(v361,v377,v366) {"function":"qmodulec0_f40"}
  jump b37(v360,v361,v362)
block b37(v379:readbuf,v380:mutbuf,v381:u64)
  v386:u64 = const() {"value":0}
  v387:bool = compare.ne(v381,v386)
  branch v387 b38(v379,v380,v381) b39(v379,v380,v381)
block b38(v388:readbuf,v389:mutbuf,v390:u64)
  v402:u64 = const() {"value":4096}
  v403:u64 = const() {"value":112}
  v404:u64 = int.add.wrap(v402,v403)
  v405:u64 = const() {"value":999}
  v406:u64 = call(v389,v404,v405) {"function":"qmodulec0_f40"}
  jump b40(v388,v389,v390)
block b39(v395:readbuf,v396:mutbuf,v397:u64)
  v407:u64 = const() {"value":4096}
  v408:u64 = const() {"value":720}
  v409:u64 = int.add.wrap(v407,v408)
  v410:u64 = call(v396,v409) {"function":"qmodulec0_f41"}
  v411:u64 = const() {"value":88}
  v412:u64 = int.add.wrap(v407,v411)
  v413:u64 = call(v396,v412) {"function":"qmodulec0_f41"}
  v414:u64 = call(v396,v413) {"function":"qmodulec0_f45"}
  v415:u64 = call(v396,v410,v414) {"function":"qmodulec0_f50"}
  jump b40(v395,v396,v397)
block b40(v416:readbuf,v417:mutbuf,v418:u64)
  v423:u64 = const() {"value":4096}
  v424:u64 = const() {"value":312}
  v425:u64 = int.add.wrap(v423,v424)
  v426:u64 = const() {"value":0}
  v427:u64 = call(v417,v425,v426) {"function":"qmodulec0_f40"}
  v428:bool = compare.eq(v418,v426)
  v429:u64 = const() {"value":1}
  v430:u64 = select(v428,v426,v429)
  ret(v430)
end
fn qmoduleg0_f4(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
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
  v30:u64 = const() {"value":100}
  v31:bool = compare.eq(v29,v30)
  branch v31 b6(v22,v23) b7(v22,v23,v29)
block b5(v24:readbuf,v25:mutbuf)
  v164:u64 = const() {"value":1}
  ret(v164)
block b6(v32:readbuf,v33:mutbuf)
  v38:u64 = call(v33) {"function":"qmoduleg0_f5"}
  jump b1(v32,v33)
block b7(v35:readbuf,v36:mutbuf,v37:u64)
  v39:u64 = const() {"value":101}
  v40:bool = compare.eq(v37,v39)
  branch v40 b8(v35,v36) b9(v35,v36,v37)
block b8(v41:readbuf,v42:mutbuf)
  v47:u64 = const() {"value":4096}
  v48:u64 = const() {"value":424}
  v49:u64 = int.add.wrap(v47,v48)
  v50:u64 = call(v42,v49) {"function":"qmodulec0_f41"}
  v51:u64 = const() {"value":0}
  v52:bool = compare.eq(v50,v51)
  branch v52 b10(v41,v42) b11(v41,v42)
block b9(v44:readbuf,v45:mutbuf,v46:u64)
  v83:u64 = const() {"value":102}
  v84:bool = compare.eq(v46,v83)
  branch v84 b14(v44,v45) b15(v44,v45,v46)
block b10(v53:readbuf,v54:mutbuf)
  v59:u64 = const() {"value":4096}
  v60:u64 = const() {"value":120}
  v61:u64 = int.add.wrap(v59,v60)
  v62:u64 = const() {"value":1000}
  v63:u64 = call(v54,v61,v62) {"function":"qmodulec0_f40"}
  v64:u64 = const() {"value":20}
  ret(v64)
block b11(v56:readbuf,v57:mutbuf)
  v65:u64 = call(v57) {"function":"qmoduleg0_f6"}
  v66:u64 = const() {"value":0}
  v67:bool = compare.eq(v65,v66)
  branch v67 b12(v56,v57) b13(v56,v57)
block b12(v68:readbuf,v69:mutbuf)
  v74:u64 = const() {"value":1}
  ret(v74)
block b13(v71:readbuf,v72:mutbuf)
  v75:u64 = const() {"value":4096}
  v76:u64 = const() {"value":432}
  v77:u64 = int.add.wrap(v75,v76)
  v78:u64 = call(v72,v77) {"function":"qmodulec0_f41"}
  v79:u64 = const() {"value":8192}
  v80:u64 = call(v72,v78,v79) {"function":"qmodulea0_f23"}
  v81:u64 = const() {"value":102}
  v82:u64 = call(v72,v80,v81) {"function":"qmodulea0_f8"}
  ret(v82)
block b14(v85:readbuf,v86:mutbuf)
  v91:u64 = call(v85,v86) {"function":"qmoduleg0_f7"}
  v92:u64 = const() {"value":0}
  v93:bool = compare.eq(v91,v92)
  branch v93 b16(v85,v86) b17(v85,v86)
block b15(v88:readbuf,v89:mutbuf,v90:u64)
  v133:u64 = const() {"value":110}
  v134:bool = compare.ge(v90,v133)
  v135:u64 = const() {"value":171}
  v136:bool = compare.le(v90,v135)
  v137:bool = bool.and(v134,v136)
  branch v137 b22(v88,v89,v90) b23(v88,v89)
block b16(v94:readbuf,v95:mutbuf)
  v100:u64 = const() {"value":1}
  ret(v100)
block b17(v97:readbuf,v98:mutbuf)
  v101:u64 = const() {"value":4096}
  v102:u64 = const() {"value":488}
  v103:u64 = int.add.wrap(v101,v102)
  v104:u64 = call(v98,v103) {"function":"qmodulec0_f41"}
  v105:u64 = const() {"value":0}
  v106:bool = compare.eq(v104,v105)
  v107:u64 = const() {"value":9}
  v108:bool = compare.gt(v104,v107)
  v109:bool = bool.or(v106,v108)
  branch v109 b18(v97,v98) b19(v97,v98,v104)
block b18(v110:readbuf,v111:mutbuf)
  v118:u64 = const() {"value":30}
  ret(v118)
block b19(v114:readbuf,v115:mutbuf,v117:u64)
  v119:u64 = call(v114,v115,v117) {"function":"qmoduleg0_f9"}
  v120:u64 = const() {"value":0}
  v121:bool = compare.ne(v119,v120)
  branch v121 b20(v114,v115,v119) b21(v114,v115)
block b20(v122:readbuf,v123:mutbuf,v126:u64)
  ret(v126)
block b21(v127:readbuf,v128:mutbuf)
  v132:u64 = call(v128) {"function":"qmoduleg0_f8"}
  jump b1(v127,v128)
block b22(v138:readbuf,v139:mutbuf,v140:u64)
  v144:u64 = call(v138,v139,v140) {"function":"qmoduleg0_f10"}
  v145:u64 = const() {"value":0}
  v146:bool = compare.ne(v144,v145)
  branch v146 b24(v138,v139,v144) b25(v138,v139)
block b23(v141:readbuf,v142:mutbuf)
  v156:u64 = call(v142) {"function":"qmodulec0_f38"}
  ret(v156)
block b24(v147:readbuf,v148:mutbuf,v150:u64)
  ret(v150)
block b25(v151:readbuf,v152:mutbuf)
  v155:u64 = call(v152) {"function":"qmoduleg0_f8"}
  jump b1(v151,v152)
end
fn qmoduleg0_f5(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":4096}
  v2:u64 = const() {"value":392}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = call(v0,v3) {"function":"qmodulec0_f41"}
  v5:u64 = const() {"value":0}
  v6:bool = compare.eq(v4,v5)
  branch v6 b1(v0) b3(v0)
block b1(v7:mutbuf)
  v9:u64 = const() {"value":4096}
  v10:u64 = const() {"value":392}
  v11:u64 = int.add.wrap(v9,v10)
  v12:u64 = call(v7) {"function":"qmodulec0_f48"}
  v13:u64 = call(v7,v11,v12) {"function":"qmodulec0_f40"}
  v14:u64 = const() {"value":384}
  v15:u64 = int.add.wrap(v9,v14)
  v16:u64 = const() {"value":216}
  v17:u64 = int.add.wrap(v9,v16)
  v18:u64 = call(v7,v17) {"function":"qmodulec0_f41"}
  v19:u64 = call(v7,v15,v18) {"function":"qmodulec0_f40"}
  v20:u64 = const() {"value":720}
  v21:u64 = int.add.wrap(v9,v20)
  v22:u64 = call(v7) {"function":"qmodulec0_f48"}
  v23:u64 = call(v7,v21,v22) {"function":"qmodulec0_f40"}
  jump b3(v7)
block b3(v24:mutbuf)
  v25:u64 = const() {"value":4096}
  v26:u64 = const() {"value":384}
  v27:u64 = int.add.wrap(v25,v26)
  v28:u64 = call(v24,v27) {"function":"qmodulec0_f41"}
  v29:u64 = call(v24) {"function":"qmodulea0_f50"}
  v30:u64 = call(v24) {"function":"qmodulec0_f48"}
  v31:u64 = const() {"value":9}
  v32:u64 = call(v24,v31) {"function":"qmodulea0_f36"}
  v33:u64 = call(v24,v28) {"function":"qmodulec0_f41"}
  v34:u64 = call(v24,v33) {"function":"qmodulec0_f44"}
  v35:u64 = call(v24,v29,v32,v34) {"function":"qmodulea0_f53"}
  v36:u64 = const() {"value":4}
  v37:u64 = call(v24,v36) {"function":"qmodulea0_f36"}
  v38:u64 = const() {"value":48}
  v39:u64 = int.add.wrap(v28,v38)
  v40:u64 = call(v24,v39) {"function":"qmodulec0_f41"}
  v41:u64 = call(v24,v29,v37,v40) {"function":"qmodulea0_f53"}
  v42:u64 = const() {"value":10}
  v43:u64 = call(v24,v42) {"function":"qmodulea0_f36"}
  v44:u64 = call(v24,v29,v43,v30) {"function":"qmodulea0_f53"}
  v45:u64 = const() {"value":392}
  v46:u64 = int.add.wrap(v25,v45)
  v47:u64 = call(v24,v46) {"function":"qmodulec0_f41"}
  v48:u64 = call(v24,v47,v29) {"function":"qmodulec0_f50"}
  v49:u64 = const() {"value":400}
  v50:u64 = int.add.wrap(v25,v49)
  v51:u64 = call(v24,v50,v29) {"function":"qmodulec0_f40"}
  v52:u64 = const() {"value":408}
  v53:u64 = int.add.wrap(v25,v52)
  v54:u64 = call(v24,v53,v30) {"function":"qmodulec0_f40"}
  v55:u64 = const() {"value":16}
  v56:u64 = int.add.wrap(v28,v55)
  v57:u64 = call(v24,v56) {"function":"qmodulec0_f41"}
  v58:u64 = const() {"value":416}
  v59:u64 = int.add.wrap(v25,v58)
  v60:u64 = const() {"value":24}
  v61:u64 = int.add.wrap(v57,v60)
  v62:u64 = call(v24,v59,v61) {"function":"qmodulec0_f40"}
  v63:u64 = const() {"value":424}
  v64:u64 = int.add.wrap(v25,v63)
  v65:u64 = call(v24,v57) {"function":"qmodulec0_f21"}
  v66:u64 = call(v24,v64,v65) {"function":"qmodulec0_f40"}
  v67:u64 = const() {"value":120}
  v68:u64 = int.add.wrap(v25,v67)
  v69:u64 = const() {"value":101}
  v70:u64 = call(v24,v68,v69) {"function":"qmodulec0_f40"}
  v71:u64 = const() {"value":0}
  ret(v71)
end
fn qmoduleg0_f6(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":4096}
  v2:u64 = const() {"value":416}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = call(v0,v3) {"function":"qmodulec0_f41"}
  v5:u64 = call(v0,v4,v1) {"function":"qmodulea0_f23"}
  v6:u64 = call(v0,v5) {"function":"qmodulec0_f21"}
  v7:u64 = const() {"value":8}
  v8:u64 = int.mul.wrap(v6,v7)
  v9:u64 = call(v0,v8) {"function":"qmodulec0_f42"}
  v10:u64 = const() {"value":24}
  v11:u64 = int.add.wrap(v5,v10)
  v12:u64 = const() {"value":0}
  jump b1(v0,v4,v5,v6,v9,v11,v12)
block b1(v13:mutbuf,v14:u64,v15:u64,v16:u64,v17:u64,v18:u64,v19:u64)
  v20:bool = compare.lt(v19,v16)
  branch v20 b2(v13,v14,v15,v16,v17,v18,v19) b3(v13,v14,v15,v16,v17)
block b2(v21:mutbuf,v22:u64,v23:u64,v24:u64,v25:u64,v26:u64,v27:u64)
  v35:u64 = call(v21,v26) {"function":"qmoduleg0_f38"}
  v36:u64 = const() {"value":0}
  v37:bool = compare.eq(v35,v36)
  branch v37 b4(v21) b5(v21,v22,v23,v24,v25,v26,v27,v35)
block b3(v28:mutbuf,v29:u64,v30:u64,v31:u64,v32:u64)
  v62:u64 = const() {"value":4096}
  v63:u64 = const() {"value":432}
  v64:u64 = int.add.wrap(v62,v63)
  v65:u64 = call(v28,v64,v29) {"function":"qmodulec0_f40"}
  v66:u64 = const() {"value":440}
  v67:u64 = int.add.wrap(v62,v66)
  v68:u64 = call(v28,v67,v30) {"function":"qmodulec0_f40"}
  v69:u64 = const() {"value":448}
  v70:u64 = int.add.wrap(v62,v69)
  v71:u64 = const() {"value":16384}
  v72:u64 = call(v28,v29,v71) {"function":"qmodulea0_f23"}
  v73:u64 = call(v28,v70,v72) {"function":"qmodulec0_f40"}
  v74:u64 = const() {"value":456}
  v75:u64 = int.add.wrap(v62,v74)
  v76:u64 = call(v28,v75,v32) {"function":"qmodulec0_f40"}
  v77:u64 = const() {"value":464}
  v78:u64 = int.add.wrap(v62,v77)
  v79:u64 = call(v28,v78,v31) {"function":"qmodulec0_f40"}
  v80:u64 = const() {"value":488}
  v81:u64 = int.add.wrap(v62,v80)
  v82:u64 = const() {"value":2048}
  v83:u64 = call(v28,v29,v82) {"function":"qmodulea0_f23"}
  v84:u64 = call(v28,v83) {"function":"qmoduleg0_f84"}
  v85:u64 = call(v28,v81,v84) {"function":"qmodulec0_f40"}
  v86:u64 = const() {"value":1}
  ret(v86)
block b4(v38:mutbuf)
  v54:u64 = const() {"value":0}
  ret(v54)
block b5(v46:mutbuf,v47:u64,v48:u64,v49:u64,v50:u64,v51:u64,v52:u64,v53:u64)
  v55:u64 = const() {"value":8}
  v56:u64 = int.mul.wrap(v52,v55)
  v57:u64 = int.add.wrap(v50,v56)
  v58:u64 = call(v46,v57,v53) {"function":"qmodulec0_f40"}
  v59:u64 = call(v46,v51) {"function":"qmodulec0_f22"}
  v60:u64 = const() {"value":1}
  v61:u64 = int.add.wrap(v52,v60)
  jump b1(v46,v47,v48,v49,v50,v59,v61)
end
fn qmoduleg0_f7(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  jump b1(v0,v1,v2)
block b1(v3:readbuf,v4:mutbuf,v5:u64)
  v6:u64 = const() {"value":4096}
  v7:u64 = const() {"value":208}
  v8:u64 = int.add.wrap(v6,v7)
  v9:u64 = call(v4,v8) {"function":"qmodulec0_f41"}
  v10:bool = compare.lt(v5,v9)
  branch v10 b2(v3,v4,v5) b3(v3,v4)
block b2(v11:readbuf,v12:mutbuf,v13:u64)
  v17:u64 = call(v12,v13) {"function":"qmoduleg0_f36"}
  v18:u64 = call(v11,v17) {"function":"qmodulec0_f18"}
  v19:u64 = const() {"value":0}
  v20:bool = compare.eq(v18,v19)
  branch v20 b4(v11,v12) b5(v11,v12,v13,v17)
block b3(v14:readbuf,v15:mutbuf)
  v64:u64 = const() {"value":1}
  ret(v64)
block b4(v21:readbuf,v22:mutbuf)
  v29:u64 = call(v22) {"function":"qmodulec0_f38"}
  v30:u64 = const() {"value":0}
  ret(v30)
block b5(v25:readbuf,v26:mutbuf,v27:u64,v28:u64)
  v31:u64 = call(v26,v27) {"function":"qmoduleg0_f37"}
  v32:u64 = const() {"value":0}
  v33:bool = compare.eq(v31,v32)
  branch v33 b7(v25,v26,v27,v33) b6(v25,v26,v27,v28,v31)
block b6(v34:readbuf,v35:mutbuf,v36:u64,v37:u64,v38:u64)
  v46:u64 = const() {"value":8}
  v47:u64 = int.add.wrap(v38,v46)
  v48:u64 = call(v35,v47) {"function":"qmodulec0_f41"}
  v49:bool = compare.ne(v48,v37)
  jump b7(v34,v35,v36,v49)
block b7(v40:readbuf,v41:mutbuf,v42:u64,v45:bool)
  branch v45 b8(v40,v41) b9(v40,v41,v42)
block b8(v50:readbuf,v51:mutbuf)
  v60:u64 = call(v51) {"function":"qmodulec0_f38"}
  v61:u64 = const() {"value":0}
  ret(v61)
block b9(v55:readbuf,v56:mutbuf,v57:u64)
  v62:u64 = const() {"value":1}
  v63:u64 = int.add.wrap(v57,v62)
  jump b1(v55,v56,v63)
end
fn qmoduleg0_f8(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":4096}
  v2:u64 = const() {"value":416}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = call(v0,v3) {"function":"qmodulec0_f41"}
  v5:u64 = call(v0,v4) {"function":"qmodulec0_f22"}
  v6:u64 = call(v0,v3,v5) {"function":"qmodulec0_f40"}
  v7:u64 = const() {"value":424}
  v8:u64 = int.add.wrap(v1,v7)
  v9:u64 = call(v0,v8) {"function":"qmodulec0_f41"}
  v10:u64 = const() {"value":1}
  v11:u64 = int.sub.wrap(v9,v10)
  v12:u64 = call(v0,v8,v11) {"function":"qmodulec0_f40"}
  v13:u64 = const() {"value":120}
  v14:u64 = int.add.wrap(v1,v13)
  v15:u64 = const() {"value":101}
  v16:u64 = call(v0,v14,v15) {"function":"qmodulec0_f40"}
  v17:u64 = const() {"value":0}
  ret(v17)
end
fn qmoduleg0_f9(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":1}
  v4:bool = compare.eq(v2,v3)
  branch v4 b1(v0,v1) b2(v0,v1,v2)
block b1(v5:readbuf,v6:mutbuf)
  v11:u64 = call(v5,v6) {"function":"qmoduleg0_f11"}
  ret(v11)
block b2(v8:readbuf,v9:mutbuf,v10:u64)
  v12:u64 = const() {"value":2}
  v13:bool = compare.eq(v10,v12)
  branch v13 b3(v8,v9) b4(v8,v9,v10)
block b3(v14:readbuf,v15:mutbuf)
  v20:u64 = call(v14,v15) {"function":"qmoduleg0_f12"}
  ret(v20)
block b4(v17:readbuf,v18:mutbuf,v19:u64)
  v21:u64 = const() {"value":3}
  v22:bool = compare.eq(v19,v21)
  branch v22 b5(v17,v18) b6(v17,v18,v19)
block b5(v23:readbuf,v24:mutbuf)
  v29:u64 = call(v23,v24) {"function":"qmoduleg0_f14"}
  ret(v29)
block b6(v26:readbuf,v27:mutbuf,v28:u64)
  v30:u64 = const() {"value":4}
  v31:bool = compare.eq(v28,v30)
  branch v31 b7(v26,v27) b8(v26,v27,v28)
block b7(v32:readbuf,v33:mutbuf)
  v38:u64 = call(v32,v33) {"function":"qmoduleg0_f16"}
  ret(v38)
block b8(v35:readbuf,v36:mutbuf,v37:u64)
  v39:u64 = const() {"value":5}
  v40:bool = compare.eq(v37,v39)
  branch v40 b9(v35,v36) b10(v35,v36,v37)
block b9(v41:readbuf,v42:mutbuf)
  v47:u64 = call(v41,v42) {"function":"qmoduleg0_f18"}
  ret(v47)
block b10(v44:readbuf,v45:mutbuf,v46:u64)
  v48:u64 = const() {"value":6}
  v49:bool = compare.eq(v46,v48)
  branch v49 b11(v44,v45) b12(v44,v45,v46)
block b11(v50:readbuf,v51:mutbuf)
  v56:u64 = call(v50,v51) {"function":"qmoduleg0_f20"}
  ret(v56)
block b12(v53:readbuf,v54:mutbuf,v55:u64)
  v57:u64 = const() {"value":7}
  v58:bool = compare.eq(v55,v57)
  branch v58 b13(v53,v54) b14(v53,v54,v55)
block b13(v59:readbuf,v60:mutbuf)
  v65:u64 = call(v59,v60) {"function":"qmoduleg0_f21"}
  ret(v65)
block b14(v62:readbuf,v63:mutbuf,v64:u64)
  v66:u64 = const() {"value":8}
  v67:bool = compare.eq(v64,v66)
  branch v67 b15(v62,v63) b16(v62,v63)
block b15(v68:readbuf,v69:mutbuf)
  v74:u64 = call(v68,v69) {"function":"qmoduleg0_f23"}
  ret(v74)
block b16(v71:readbuf,v72:mutbuf)
  v75:u64 = call(v71,v72) {"function":"qmoduleg0_f25"}
  ret(v75)
end
fn qmoduleg0_f10(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":110}
  v4:bool = compare.eq(v2,v3)
  branch v4 b1(v0,v1) b2(v0,v1,v2)
block b1(v5:readbuf,v6:mutbuf)
  v11:u64 = const() {"value":4096}
  v12:u64 = const() {"value":504}
  v13:u64 = int.add.wrap(v11,v12)
  v14:u64 = call(v6,v13) {"function":"qmodulec0_f41"}
  v15:u64 = call(v5,v14) {"function":"qmodulec0_f18"}
  v16:u64 = const() {"value":0}
  v17:bool = compare.eq(v15,v16)
  branch v17 b3(v5,v6) b4(v5,v6)
block b2(v8:readbuf,v9:mutbuf,v10:u64)
  v36:u64 = const() {"value":111}
  v37:bool = compare.eq(v10,v36)
  branch v37 b5(v8,v9) b6(v8,v9,v10)
block b3(v18:readbuf,v19:mutbuf)
  v24:u64 = call(v19) {"function":"qmodulec0_f38"}
  ret(v24)
block b4(v21:readbuf,v22:mutbuf)
  v25:u64 = const() {"value":4096}
  v26:u64 = const() {"value":608}
  v27:u64 = int.add.wrap(v25,v26)
  v28:u64 = call(v22,v27) {"function":"qmodulec0_f41"}
  v29:u64 = const() {"value":504}
  v30:u64 = int.add.wrap(v25,v29)
  v31:u64 = call(v22,v30) {"function":"qmodulec0_f41"}
  v32:u64 = call(v22,v28,v31) {"function":"qmoduleg0_f44"}
  v33:u64 = const() {"value":2}
  v34:u64 = const() {"value":111}
  v35:u64 = call(v22,v32,v33,v34) {"function":"qmoduleg0_f46"}
  ret(v35)
block b5(v38:readbuf,v39:mutbuf)
  v44:u64 = call(v38,v39) {"function":"qmoduleg0_f13"}
  ret(v44)
block b6(v41:readbuf,v42:mutbuf,v43:u64)
  v45:u64 = const() {"value":120}
  v46:bool = compare.eq(v43,v45)
  branch v46 b7(v41,v42) b8(v41,v42,v43)
block b7(v47:readbuf,v48:mutbuf)
  v53:u64 = const() {"value":4096}
  v54:u64 = const() {"value":504}
  v55:u64 = int.add.wrap(v53,v54)
  v56:u64 = call(v48,v55) {"function":"qmodulec0_f41"}
  v57:u64 = call(v47,v56) {"function":"qmodulec0_f18"}
  v58:u64 = const() {"value":0}
  v59:bool = compare.eq(v57,v58)
  branch v59 b9(v47,v48) b10(v47,v48)
block b8(v50:readbuf,v51:mutbuf,v52:u64)
  v75:u64 = const() {"value":121}
  v76:bool = compare.eq(v52,v75)
  branch v76 b11(v50,v51) b12(v50,v51,v52)
block b9(v60:readbuf,v61:mutbuf)
  v66:u64 = call(v61) {"function":"qmodulec0_f38"}
  ret(v66)
block b10(v63:readbuf,v64:mutbuf)
  v67:u64 = const() {"value":4096}
  v68:u64 = const() {"value":504}
  v69:u64 = int.add.wrap(v67,v68)
  v70:u64 = call(v64,v69) {"function":"qmodulec0_f41"}
  v71:u64 = call(v64,v70) {"function":"qmoduleg0_f43"}
  v72:u64 = const() {"value":1}
  v73:u64 = const() {"value":121}
  v74:u64 = call(v64,v71,v72,v73) {"function":"qmoduleg0_f46"}
  ret(v74)
block b11(v77:readbuf,v78:mutbuf)
  v83:u64 = call(v77,v78) {"function":"qmoduleg0_f15"}
  ret(v83)
block b12(v80:readbuf,v81:mutbuf,v82:u64)
  v84:u64 = const() {"value":130}
  v85:bool = compare.eq(v82,v84)
  branch v85 b13(v80,v81) b14(v80,v81,v82)
block b13(v86:readbuf,v87:mutbuf)
  v92:u64 = call(v86,v87) {"function":"qmoduleg0_f17"}
  ret(v92)
block b14(v89:readbuf,v90:mutbuf,v91:u64)
  v93:u64 = const() {"value":140}
  v94:bool = compare.eq(v91,v93)
  branch v94 b15(v89,v90) b16(v89,v90,v91)
block b15(v95:readbuf,v96:mutbuf)
  v101:u64 = call(v95,v96) {"function":"qmoduleg0_f19"}
  ret(v101)
block b16(v98:readbuf,v99:mutbuf,v100:u64)
  v102:u64 = const() {"value":150}
  v103:bool = compare.eq(v100,v102)
  branch v103 b17(v98,v99) b18(v98,v99,v100)
block b17(v104:readbuf,v105:mutbuf)
  v110:u64 = call(v104,v105) {"function":"qmoduleg0_f22"}
  ret(v110)
block b18(v107:readbuf,v108:mutbuf,v109:u64)
  v111:u64 = const() {"value":160}
  v112:bool = compare.eq(v109,v111)
  branch v112 b19(v107,v108) b20(v107,v108,v109)
block b19(v113:readbuf,v114:mutbuf)
  v119:u64 = call(v114) {"function":"qmoduleg0_f24"}
  ret(v119)
block b20(v116:readbuf,v117:mutbuf,v118:u64)
  v120:u64 = const() {"value":170}
  v121:bool = compare.eq(v118,v120)
  branch v121 b21(v116,v117) b22(v116,v117,v118)
block b21(v122:readbuf,v123:mutbuf)
  v128:u64 = const() {"value":4096}
  v129:u64 = const() {"value":504}
  v130:u64 = int.add.wrap(v128,v129)
  v131:u64 = call(v123,v130) {"function":"qmodulec0_f41"}
  v132:u64 = call(v122,v131) {"function":"qmodulec0_f18"}
  v133:u64 = const() {"value":0}
  v134:bool = compare.eq(v132,v133)
  branch v134 b23(v122,v123) b24(v122,v123)
block b22(v125:readbuf,v126:mutbuf,v127:u64)
  v150:u64 = const() {"value":171}
  v151:bool = compare.eq(v127,v150)
  branch v151 b25(v125,v126) b26(v125,v126)
block b23(v135:readbuf,v136:mutbuf)
  v141:u64 = call(v136) {"function":"qmodulec0_f38"}
  ret(v141)
block b24(v138:readbuf,v139:mutbuf)
  v142:u64 = const() {"value":4096}
  v143:u64 = const() {"value":504}
  v144:u64 = int.add.wrap(v142,v143)
  v145:u64 = call(v139,v144) {"function":"qmodulec0_f41"}
  v146:u64 = call(v139,v145) {"function":"qmoduleg0_f43"}
  v147:u64 = const() {"value":1}
  v148:u64 = const() {"value":171}
  v149:u64 = call(v139,v146,v147,v148) {"function":"qmoduleg0_f46"}
  ret(v149)
block b25(v152:readbuf,v153:mutbuf)
  v158:u64 = call(v153) {"function":"qmoduleg0_f26"}
  ret(v158)
block b26(v155:readbuf,v156:mutbuf)
  v159:u64 = call(v156) {"function":"qmodulec0_f38"}
  ret(v159)
end
fn qmoduleg0_f11(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  v3:u64 = call(v1,v2) {"function":"qmoduleg0_f45"}
  v4:bool = compare.eq(v3,v2)
  branch v4 b1(v0,v1) b2(v0,v1)
block b1(v5:readbuf,v6:mutbuf)
  v9:u64 = const() {"value":1}
  ret(v9)
block b2(v7:readbuf,v8:mutbuf)
  v10:u64 = const() {"value":4096}
  v11:u64 = const() {"value":464}
  v12:u64 = int.add.wrap(v10,v11)
  v13:u64 = call(v8,v12) {"function":"qmodulec0_f41"}
  v14:u64 = const() {"value":0}
  v15:bool = compare.ne(v13,v14)
  branch v15 b4(v7,v8,v15) b3(v7,v8)
block b3(v16:readbuf,v17:mutbuf)
  v22:u64 = const() {"value":4096}
  v23:u64 = const() {"value":208}
  v24:u64 = int.add.wrap(v22,v23)
  v25:u64 = call(v17,v24) {"function":"qmodulec0_f41"}
  v26:u64 = const() {"value":1}
  v27:bool = compare.ne(v25,v26)
  jump b4(v16,v17,v27)
block b4(v19:readbuf,v20:mutbuf,v21:bool)
  branch v21 b5(v19,v20) b6(v19,v20)
block b5(v28:readbuf,v29:mutbuf)
  v32:u64 = const() {"value":30}
  v33:u64 = call(v29,v32) {"function":"qmodulea0_f7"}
  ret(v33)
block b6(v30:readbuf,v31:mutbuf)
  v34:u64 = const() {"value":0}
  v35:u64 = call(v31,v34) {"function":"qmoduleg0_f36"}
  v36:u64 = call(v30,v35) {"function":"qmoduleg0_f28"}
  v37:u64 = const() {"value":4}
  v38:bool = compare.ne(v36,v37)
  branch v38 b7(v30,v31) b8(v30,v31,v35)
block b7(v39:readbuf,v40:mutbuf)
  v45:u64 = const() {"value":30}
  v46:u64 = call(v40,v45) {"function":"qmodulea0_f7"}
  ret(v46)
block b8(v42:readbuf,v43:mutbuf,v44:u64)
  v47:u64 = call(v44) {"function":"qmodulec0_f17"}
  v48:u64 = const() {"value":4256}
  v49:u64 = int.add.wrap(v47,v48)
  v50:u64 = call(v42,v49) {"function":"qmodulec0_f39"}
  v51:u64 = const() {"value":0}
  v52:bool = compare.ne(v50,v51)
  branch v52 b9(v42,v43) b10(v42,v43)
block b9(v53:readbuf,v54:mutbuf)
  v59:u64 = const() {"value":31}
  v60:u64 = call(v54,v59) {"function":"qmodulea0_f7"}
  ret(v60)
block b10(v56:readbuf,v57:mutbuf)
  v61:u64 = const() {"value":13}
  v62:u64 = call(v57,v61) {"function":"qmoduleg0_f55"}
  v63:u64 = const() {"value":0}
  v64:bool = compare.eq(v62,v63)
  branch v64 b11(v56,v57) b12(v56,v57,v62)
block b11(v65:readbuf,v66:mutbuf)
  v73:u64 = const() {"value":1}
  ret(v73)
block b12(v69:readbuf,v70:mutbuf,v72:u64)
  v74:u64 = const() {"value":0}
  v75:u64 = call(v70,v74) {"function":"qmoduleg0_f37"}
  v76:u64 = call(v70,v72) {"function":"qmoduleg0_f43"}
  v77:u64 = call(v70,v75,v76,v74) {"function":"qmoduleg0_f41"}
  ret(v74)
end
fn qmoduleg0_f12(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":33554432}
  v3:u64 = call(v1,v2) {"function":"qmoduleg0_f45"}
  v4:u64 = const() {"value":0}
  v5:bool = compare.eq(v3,v4)
  branch v5 b1(v0,v1) b2(v0,v1)
block b1(v6:readbuf,v7:mutbuf)
  v10:u64 = const() {"value":1}
  ret(v10)
block b2(v8:readbuf,v9:mutbuf)
  v11:u64 = const() {"value":4096}
  v12:u64 = const() {"value":464}
  v13:u64 = int.add.wrap(v11,v12)
  v14:u64 = call(v9,v13) {"function":"qmodulec0_f41"}
  v15:u64 = const() {"value":1}
  v16:bool = compare.ne(v14,v15)
  branch v16 b3(v8,v9) b4(v8,v9)
block b3(v17:readbuf,v18:mutbuf)
  v21:u64 = const() {"value":32}
  v22:u64 = call(v18,v21) {"function":"qmodulea0_f7"}
  ret(v22)
block b4(v19:readbuf,v20:mutbuf)
  v23:u64 = const() {"value":0}
  v24:u64 = call(v20,v23) {"function":"qmoduleg0_f35"}
  v25:u64 = const() {"value":8}
  v26:u64 = int.add.wrap(v24,v25)
  v27:u64 = call(v20,v26) {"function":"qmodulec0_f41"}
  v28:u64 = call(v19,v27) {"function":"qmoduleg0_f28"}
  v29:u64 = const() {"value":1}
  v30:bool = compare.ne(v28,v29)
  v31:u64 = const() {"value":4}
  v32:bool = compare.ne(v28,v31)
  v33:bool = bool.and(v30,v32)
  branch v33 b5(v19,v20) b6(v19,v20,v24,v27,v28)
block b5(v34:readbuf,v35:mutbuf)
  v44:u64 = const() {"value":32}
  v45:u64 = call(v35,v44) {"function":"qmodulea0_f7"}
  ret(v45)
block b6(v39:readbuf,v40:mutbuf,v41:u64,v42:u64,v43:u64)
  v46:u64 = const() {"value":4096}
  v47:u64 = const() {"value":448}
  v48:u64 = int.add.wrap(v46,v47)
  v49:u64 = call(v40,v48) {"function":"qmodulec0_f41"}
  v50:u64 = const() {"value":33554432}
  v51:u64 = call(v40,v49,v50) {"function":"qmodulea0_f23"}
  v52:u64 = call(v39,v40,v41,v51) {"function":"qmoduleg0_f58"}
  v53:u64 = const() {"value":0}
  v54:bool = compare.eq(v52,v53)
  branch v54 b7(v39,v40) b8(v39,v40,v42,v43,v51)
block b7(v55:readbuf,v56:mutbuf)
  v67:u64 = const() {"value":1}
  ret(v67)
block b8(v61:readbuf,v62:mutbuf,v64:u64,v65:u64,v66:u64)
  v68:u64 = const() {"value":4}
  v69:bool = compare.eq(v65,v68)
  branch v69 b9(v61,v62,v64,v66) b11(v61,v62,v64,v66,v64)
block b9(v70:readbuf,v71:mutbuf,v73:u64,v75:u64)
  v84:u64 = call(v73) {"function":"qmodulec0_f17"}
  v85:u64 = const() {"value":37864}
  v86:u64 = int.add.wrap(v84,v85)
  v87:u64 = call(v70,v86) {"function":"qmodulec0_f39"}
  jump b11(v70,v71,v73,v75,v87)
block b11(v88:readbuf,v89:mutbuf,v91:u64,v93:u64,v94:u64)
  v95:u64 = call(v89) {"function":"qmodulec0_f48"}
  v96:u64 = const() {"value":0}
  jump b12(v88,v89,v91,v93,v94,v95,v96)
block b12(v97:readbuf,v98:mutbuf,v100:u64,v102:u64,v103:u64,v104:u64,v105:u64)
  v106:u64 = call(v100) {"function":"qmodulec0_f17"}
  v107:u64 = const() {"value":4256}
  v108:u64 = int.add.wrap(v106,v107)
  v109:u64 = call(v97,v108) {"function":"qmodulec0_f39"}
  v110:bool = compare.lt(v105,v109)
  branch v110 b13(v97,v98,v100,v102,v103,v104,v105) b14(v97,v98,v103,v104)
block b13(v111:readbuf,v112:mutbuf,v114:u64,v116:u64,v117:u64,v118:u64,v119:u64)
  v129:u64 = call(v114) {"function":"qmodulec0_f17"}
  v130:u64 = const() {"value":4264}
  v131:u64 = int.add.wrap(v129,v130)
  v132:u64 = const() {"value":16}
  v133:u64 = int.mul.wrap(v119,v132)
  v134:u64 = int.add.wrap(v131,v133)
  v135:u64 = call(v111,v134) {"function":"qmodulec0_f39"}
  v136:u64 = call(v111,v112,v135,v116) {"function":"qmoduleg0_f33"}
  v137:u64 = const() {"value":0}
  v138:bool = compare.eq(v136,v137)
  branch v138 b15(v111,v112,v114,v116,v117,v118,v119,v135) b17(v111,v112,v114,v116,v117,v118,v119)
block b14(v120:readbuf,v121:mutbuf,v126:u64,v127:u64)
  v173:u64 = const() {"value":110}
  v174:u64 = call(v121,v126,v127,v173) {"function":"qmoduleg0_f49"}
  ret(v174)
block b15(v139:readbuf,v140:mutbuf,v142:u64,v144:u64,v145:u64,v146:u64,v147:u64,v148:u64)
  v159:u64 = call(v139,v140,v148) {"function":"qmoduleg0_f34"}
  v160:u64 = call(v140,v146,v159) {"function":"qmodulec0_f50"}
  jump b17(v139,v140,v142,v144,v145,v146,v147)
block b17(v161:readbuf,v162:mutbuf,v164:u64,v166:u64,v167:u64,v168:u64,v169:u64)
  v171:u64 = const() {"value":1}
  v172:u64 = int.add.wrap(v169,v171)
  jump b12(v161,v162,v164,v166,v167,v168,v172)
end
fn qmoduleg0_f13(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = call(v1) {"function":"qmoduleg0_f47"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.eq(v2,v3)
  branch v4 b1(v0,v1) b2(v0,v1)
block b1(v5:readbuf,v6:mutbuf)
  v9:u64 = const() {"value":1}
  ret(v9)
block b2(v7:readbuf,v8:mutbuf)
  v10:u64 = const() {"value":0}
  v11:u64 = call(v7,v8,v10) {"function":"qmoduleg0_f40"}
  v12:bool = compare.eq(v11,v10)
  branch v12 b3(v7,v8) b4(v7,v8)
block b3(v13:readbuf,v14:mutbuf)
  v17:u64 = const() {"value":1}
  ret(v17)
block b4(v15:readbuf,v16:mutbuf)
  v18:u64 = const() {"value":0}
  v19:u64 = call(v16,v18) {"function":"qmoduleg0_f35"}
  v20:u64 = const() {"value":16}
  v21:u64 = int.add.wrap(v19,v20)
  v22:u64 = call(v16,v21) {"function":"qmodulec0_f41"}
  v23:u64 = const() {"value":8}
  v24:u64 = int.add.wrap(v19,v23)
  v25:u64 = call(v16,v24) {"function":"qmodulec0_f41"}
  v26:u64 = call(v15,v25) {"function":"qmoduleg0_f28"}
  v27:u64 = call(v16,v22) {"function":"qmodulec0_f41"}
  v28:u64 = const() {"value":4}
  v29:bool = compare.ne(v26,v28)
  branch v29 b5(v15,v16,v19,v22,v26) b9(v15,v16,v19,v22,v26,v27)
block b5(v30:readbuf,v31:mutbuf,v32:u64,v33:u64,v34:u64)
  v42:u64 = const() {"value":13}
  v43:u64 = call(v31,v42) {"function":"qmoduleg0_f55"}
  v44:u64 = const() {"value":0}
  v45:bool = compare.eq(v43,v44)
  branch v45 b7(v30,v31) b9(v30,v31,v32,v33,v34,v43)
block b7(v46:readbuf,v47:mutbuf)
  v58:u64 = const() {"value":1}
  ret(v58)
block b9(v59:readbuf,v60:mutbuf,v61:u64,v62:u64,v63:u64,v64:u64)
  v65:u64 = const() {"value":4096}
  v66:u64 = const() {"value":600}
  v67:u64 = int.add.wrap(v65,v66)
  v68:u64 = call(v60,v67) {"function":"qmodulec0_f41"}
  v69:u64 = const() {"value":608}
  v70:u64 = int.add.wrap(v65,v69)
  v71:u64 = call(v60,v70) {"function":"qmodulec0_f41"}
  v72:u64 = call(v59,v71) {"function":"qmoduleg0_f29"}
  v73:u64 = const() {"value":8}
  v74:u64 = int.mul.wrap(v68,v73)
  v75:u64 = int.add.wrap(v62,v74)
  v76:u64 = call(v59,v60,v75,v71) {"function":"qmoduleg0_f56"}
  v77:u64 = const() {"value":112}
  v78:u64 = int.add.wrap(v65,v77)
  v79:u64 = call(v60,v78) {"function":"qmodulec0_f41"}
  v80:u64 = const() {"value":0}
  v81:bool = compare.ne(v79,v80)
  branch v81 b10(v59,v60) b11(v59,v60,v61,v62,v63,v64,v68,v72,v76)
block b10(v82:readbuf,v83:mutbuf)
  v102:u64 = const() {"value":1}
  ret(v102)
block b11(v92:readbuf,v93:mutbuf,v94:u64,v95:u64,v96:u64,v97:u64,v98:u64,v100:u64,v101:u64)
  v103:u64 = const() {"value":0}
  v104:u64 = call(v93,v103) {"function":"qmoduleg0_f37"}
  v105:u64 = call(v93,v104,v101,v103) {"function":"qmoduleg0_f41"}
  v106:u64 = const() {"value":1}
  v107:u64 = call(v93,v106) {"function":"qmoduleg0_f37"}
  v108:u64 = const() {"value":24}
  v109:u64 = int.add.wrap(v107,v108)
  v110:u64 = call(v93,v109) {"function":"qmodulec0_f41"}
  v111:u64 = const() {"value":8}
  v112:u64 = int.mul.wrap(v110,v111)
  v113:u64 = call(v93,v112) {"function":"qmodulec0_f42"}
  v114:u64 = call(v93,v113,v97) {"function":"qmodulec0_f40"}
  v115:u64 = const() {"value":4}
  v116:bool = compare.eq(v96,v115)
  v117:u64 = select(v116,v106,v103)
  v118:u64 = int.sub.wrap(v98,v117)
  v119:u64 = int.add.wrap(v113,v111)
  v120:u64 = int.mul.wrap(v117,v111)
  v121:u64 = int.add.wrap(v95,v120)
  v122:u64 = call(v93,v119,v121,v118) {"function":"qmoduleg0_f42"}
  v123:u64 = int.add.wrap(v118,v106)
  v124:u64 = int.mul.wrap(v123,v111)
  v125:u64 = int.add.wrap(v113,v124)
  v126:u64 = int.add.wrap(v98,v100)
  v127:u64 = int.mul.wrap(v126,v111)
  v128:u64 = int.add.wrap(v95,v127)
  v129:u64 = int.add.wrap(v94,v108)
  v130:u64 = call(v93,v129) {"function":"qmodulec0_f41"}
  v131:u64 = int.sub.wrap(v130,v98)
  v132:u64 = int.sub.wrap(v131,v100)
  v133:u64 = call(v93,v125,v128,v132) {"function":"qmoduleg0_f42"}
  v134:u64 = call(v93,v107,v113,v103) {"function":"qmoduleg0_f41"}
  ret(v103)
end
fn qmoduleg0_f14(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":33554432}
  v3:u64 = call(v1,v2) {"function":"qmoduleg0_f45"}
  v4:u64 = const() {"value":0}
  v5:bool = compare.eq(v3,v4)
  branch v5 b1(v0,v1) b2(v0,v1)
block b1(v6:readbuf,v7:mutbuf)
  v10:u64 = const() {"value":1}
  ret(v10)
block b2(v8:readbuf,v9:mutbuf)
  v11:u64 = const() {"value":4096}
  v12:u64 = const() {"value":464}
  v13:u64 = int.add.wrap(v11,v12)
  v14:u64 = call(v9,v13) {"function":"qmodulec0_f41"}
  v15:u64 = const() {"value":2}
  v16:bool = compare.ne(v14,v15)
  branch v16 b3(v8,v9) b4(v8,v9)
block b3(v17:readbuf,v18:mutbuf)
  v21:u64 = const() {"value":33}
  v22:u64 = call(v18,v21) {"function":"qmodulea0_f7"}
  ret(v22)
block b4(v19:readbuf,v20:mutbuf)
  v23:u64 = const() {"value":0}
  v24:u64 = call(v20,v23) {"function":"qmoduleg0_f35"}
  v25:u64 = const() {"value":8}
  v26:u64 = int.add.wrap(v24,v25)
  v27:u64 = call(v20,v26) {"function":"qmodulec0_f41"}
  v28:u64 = call(v19,v27) {"function":"qmoduleg0_f28"}
  v29:u64 = const() {"value":4}
  v30:bool = compare.ne(v28,v29)
  branch v30 b5(v19,v20) b6(v19,v20,v27)
block b5(v31:readbuf,v32:mutbuf)
  v39:u64 = const() {"value":33}
  v40:u64 = call(v32,v39) {"function":"qmodulea0_f7"}
  ret(v40)
block b6(v35:readbuf,v36:mutbuf,v38:u64)
  v41:u64 = const() {"value":4096}
  v42:u64 = const() {"value":448}
  v43:u64 = int.add.wrap(v41,v42)
  v44:u64 = call(v36,v43) {"function":"qmodulec0_f41"}
  v45:u64 = const() {"value":33554432}
  v46:u64 = call(v36,v44,v45) {"function":"qmodulea0_f23"}
  v47:u64 = call(v36,v46) {"function":"qmodulec0_f29"}
  v48:u64 = const() {"value":0}
  v49:bool = compare.ne(v47,v48)
  branch v49 b7(v35,v36,v47) b8(v35,v36,v38,v46)
block b7(v50:readbuf,v51:mutbuf,v55:u64)
  v62:u64 = const() {"value":2}
  v63:bool = compare.eq(v55,v62)
  v64:u64 = const() {"value":35}
  v65:u64 = const() {"value":34}
  v66:u64 = select(v63,v64,v65)
  v67:u64 = call(v51,v66) {"function":"qmodulea0_f7"}
  ret(v67)
block b8(v56:readbuf,v57:mutbuf,v59:u64,v60:u64)
  v68:u64 = call(v59) {"function":"qmodulec0_f17"}
  v69:u64 = const() {"value":37864}
  v70:u64 = int.add.wrap(v68,v69)
  v71:u64 = call(v56,v70) {"function":"qmodulec0_f39"}
  v72:u64 = call(v56,v57,v71,v60) {"function":"qmoduleg0_f57"}
  v73:u64 = const() {"value":0}
  v74:bool = compare.eq(v72,v73)
  branch v74 b9(v56,v57) b10(v56,v57,v59,v60,v71,v72)
block b9(v75:readbuf,v76:mutbuf)
  v91:u64 = const() {"value":29}
  v92:u64 = call(v76,v91) {"function":"qmodulea0_f7"}
  ret(v92)
block b10(v83:readbuf,v84:mutbuf,v86:u64,v87:u64,v89:u64,v90:u64)
  v93:u64 = call(v83,v84,v86,v87) {"function":"qmoduleg0_f57"}
  v94:u64 = const() {"value":0}
  v95:bool = compare.ne(v93,v94)
  branch v95 b11(v83,v84) b12(v83,v84,v86,v89,v90)
block b11(v96:readbuf,v97:mutbuf)
  v112:u64 = const() {"value":36}
  v113:u64 = call(v97,v112) {"function":"qmodulea0_f7"}
  ret(v113)
block b12(v104:readbuf,v105:mutbuf,v107:u64,v110:u64,v111:u64)
  v114:u64 = const() {"value":1}
  v115:u64 = call(v105,v114) {"function":"qmoduleg0_f35"}
  v116:u64 = const() {"value":8}
  v117:u64 = int.add.wrap(v115,v116)
  v118:u64 = call(v105,v117) {"function":"qmodulec0_f41"}
  v119:u64 = call(v110) {"function":"qmodulec0_f17"}
  v120:u64 = const() {"value":4272}
  v121:u64 = int.add.wrap(v119,v120)
  v122:u64 = int.sub.wrap(v111,v114)
  v123:u64 = const() {"value":16}
  v124:u64 = int.mul.wrap(v122,v123)
  v125:u64 = int.add.wrap(v121,v124)
  v126:u64 = call(v104,v125) {"function":"qmodulec0_f39"}
  v127:bool = compare.ne(v118,v126)
  branch v127 b13(v104,v105) b14(v104,v105,v107,v110,v111)
block b13(v128:readbuf,v129:mutbuf)
  v144:u64 = const() {"value":37}
  v145:u64 = call(v129,v144) {"function":"qmodulea0_f7"}
  ret(v145)
block b14(v136:readbuf,v137:mutbuf,v139:u64,v142:u64,v143:u64)
  v146:u64 = call(v137) {"function":"qmodulec0_f48"}
  v147:u64 = const() {"value":0}
  v148:u64 = const() {"value":1}
  jump b15(v136,v137,v139,v142,v143,v146,v147,v148)
block b15(v149:readbuf,v150:mutbuf,v152:u64,v155:u64,v156:u64,v157:u64,v158:u64,v159:u64)
  v160:u64 = call(v155) {"function":"qmodulec0_f17"}
  v161:u64 = const() {"value":4256}
  v162:u64 = int.add.wrap(v160,v161)
  v163:u64 = call(v149,v162) {"function":"qmodulec0_f39"}
  v164:bool = compare.lt(v158,v163)
  branch v164 b16(v149,v150,v152,v155,v156,v157,v158,v159) b17(v149,v150,v155,v157,v159)
block b16(v165:readbuf,v166:mutbuf,v168:u64,v171:u64,v172:u64,v173:u64,v174:u64,v175:u64)
  v187:u64 = call(v171) {"function":"qmodulec0_f17"}
  v188:u64 = const() {"value":4264}
  v189:u64 = int.add.wrap(v187,v188)
  v190:u64 = const() {"value":16}
  v191:u64 = int.mul.wrap(v174,v190)
  v192:u64 = int.add.wrap(v189,v191)
  v193:u64 = call(v165,v192) {"function":"qmodulec0_f39"}
  v194:u64 = const() {"value":1}
  v195:u64 = int.add.wrap(v174,v194)
  v196:bool = compare.eq(v195,v172)
  v197:u64 = const() {"value":0}
  v198:u64 = select(v196,v194,v197)
  jump b18(v165,v166,v168,v171,v172,v173,v174,v175,v192,v193,v198,v197)
block b17(v176:readbuf,v177:mutbuf,v182:u64,v184:u64,v186:u64)
  v408:u64 = const() {"value":4096}
  v409:u64 = const() {"value":600}
  v410:u64 = int.add.wrap(v408,v409)
  v411:u64 = call(v177,v410,v186) {"function":"qmodulec0_f40"}
  v412:u64 = const() {"value":120}
  v413:u64 = call(v177,v182,v184,v412) {"function":"qmoduleg0_f49"}
  ret(v413)
block b18(v199:readbuf,v200:mutbuf,v202:u64,v205:u64,v206:u64,v207:u64,v208:u64,v209:u64,v210:u64,v211:u64,v212:u64,v213:u64)
  v214:u64 = call(v202) {"function":"qmodulec0_f17"}
  v215:u64 = const() {"value":4256}
  v216:u64 = int.add.wrap(v214,v215)
  v217:u64 = call(v199,v216) {"function":"qmodulec0_f39"}
  v218:bool = compare.lt(v213,v217)
  branch v218 b19(v199,v200,v202,v205,v206,v207,v208,v209,v210,v211,v212,v213) b20(v199,v200,v202,v205,v206,v207,v208,v209,v211,v212)
block b19(v219:readbuf,v220:mutbuf,v222:u64,v225:u64,v226:u64,v227:u64,v228:u64,v229:u64,v230:u64,v231:u64,v232:u64,v233:u64)
  v249:u64 = call(v222) {"function":"qmodulec0_f17"}
  v250:u64 = const() {"value":4264}
  v251:u64 = int.add.wrap(v249,v250)
  v252:u64 = const() {"value":16}
  v253:u64 = int.mul.wrap(v233,v252)
  v254:u64 = int.add.wrap(v251,v253)
  v255:u64 = call(v219,v254) {"function":"qmodulec0_f39"}
  v256:bool = compare.eq(v255,v231)
  branch v256 b21(v219,v220,v222,v225,v226,v227,v228,v229,v230,v231,v233) b26(v219,v220,v222,v225,v226,v227,v228,v229,v230,v231,v232,v233)
block b20(v234:readbuf,v235:mutbuf,v237:u64,v240:u64,v241:u64,v242:u64,v243:u64,v244:u64,v246:u64,v247:u64)
  v357:u64 = const() {"value":0}
  v358:bool = compare.ne(v247,v357)
  branch v358 b27(v234,v235,v237,v240,v241,v242,v243,v244,v246) b29(v234,v235,v237,v240,v241,v242,v243,v244)
block b21(v257:readbuf,v258:mutbuf,v260:u64,v263:u64,v264:u64,v265:u64,v266:u64,v267:u64,v268:u64,v269:u64,v271:u64)
  v287:u64 = const() {"value":1}
  v288:u64 = int.add.wrap(v266,v287)
  v289:bool = compare.lt(v288,v264)
  branch v289 b23(v257,v258,v260,v263,v264,v265,v266,v267,v268,v269,v287,v271) b26(v257,v258,v260,v263,v264,v265,v266,v267,v268,v269,v287,v271)
block b23(v290:readbuf,v291:mutbuf,v293:u64,v296:u64,v297:u64,v298:u64,v299:u64,v300:u64,v301:u64,v302:u64,v303:u64,v304:u64)
  v320:u64 = const() {"value":8}
  v321:u64 = int.add.wrap(v301,v320)
  v322:u64 = call(v290,v321) {"function":"qmodulec0_f39"}
  v323:u64 = call(v290,v322) {"function":"qmoduleg0_f29"}
  v324:u64 = int.add.wrap(v300,v323)
  jump b26(v290,v291,v293,v296,v297,v298,v299,v324,v301,v302,v303,v304)
block b26(v340:readbuf,v341:mutbuf,v343:u64,v346:u64,v347:u64,v348:u64,v349:u64,v350:u64,v351:u64,v352:u64,v353:u64,v354:u64)
  v355:u64 = const() {"value":1}
  v356:u64 = int.add.wrap(v354,v355)
  jump b18(v340,v341,v343,v346,v347,v348,v349,v350,v351,v352,v353,v356)
block b27(v359:readbuf,v360:mutbuf,v362:u64,v365:u64,v366:u64,v367:u64,v368:u64,v369:u64,v371:u64)
  v389:u64 = call(v359,v360,v371) {"function":"qmoduleg0_f34"}
  v390:u64 = call(v360,v367,v389) {"function":"qmodulec0_f50"}
  jump b29(v359,v360,v362,v365,v366,v367,v368,v369)
block b29(v391:readbuf,v392:mutbuf,v394:u64,v397:u64,v398:u64,v399:u64,v400:u64,v401:u64)
  v406:u64 = const() {"value":1}
  v407:u64 = int.add.wrap(v400,v406)
  jump b15(v391,v392,v394,v397,v398,v399,v407,v401)
end
fn qmoduleg0_f15(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = call(v1) {"function":"qmoduleg0_f47"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.eq(v2,v3)
  branch v4 b1(v0,v1) b2(v0,v1)
block b1(v5:readbuf,v6:mutbuf)
  v9:u64 = const() {"value":1}
  ret(v9)
block b2(v7:readbuf,v8:mutbuf)
  v10:u64 = const() {"value":0}
  v11:u64 = call(v7,v8,v10) {"function":"qmoduleg0_f40"}
  v12:bool = compare.eq(v11,v10)
  branch v12 b3(v7,v8) b4(v7,v8)
block b3(v13:readbuf,v14:mutbuf)
  v17:u64 = const() {"value":1}
  ret(v17)
block b4(v15:readbuf,v16:mutbuf)
  v18:u64 = const() {"value":1}
  v19:u64 = call(v15,v16,v18) {"function":"qmoduleg0_f40"}
  v20:u64 = const() {"value":0}
  v21:bool = compare.eq(v19,v20)
  branch v21 b5(v15,v16) b6(v15,v16)
block b5(v22:readbuf,v23:mutbuf)
  v26:u64 = const() {"value":1}
  ret(v26)
block b6(v24:readbuf,v25:mutbuf)
  v27:u64 = const() {"value":0}
  v28:u64 = call(v25,v27) {"function":"qmoduleg0_f35"}
  v29:u64 = const() {"value":1}
  v30:u64 = call(v25,v29) {"function":"qmoduleg0_f35"}
  v31:u64 = call(v25,v27) {"function":"qmoduleg0_f37"}
  v32:u64 = const() {"value":24}
  v33:u64 = int.add.wrap(v31,v32)
  v34:u64 = call(v25,v33) {"function":"qmodulec0_f41"}
  v35:u64 = const() {"value":8}
  v36:u64 = int.mul.wrap(v34,v35)
  v37:u64 = call(v25,v36) {"function":"qmodulec0_f42"}
  v38:u64 = const() {"value":4096}
  v39:u64 = const() {"value":600}
  v40:u64 = int.add.wrap(v38,v39)
  v41:u64 = call(v25,v40) {"function":"qmodulec0_f41"}
  v42:u64 = int.add.wrap(v30,v32)
  v43:u64 = call(v25,v42) {"function":"qmodulec0_f41"}
  v44:u64 = const() {"value":16}
  v45:u64 = int.add.wrap(v28,v44)
  v46:u64 = call(v25,v45) {"function":"qmodulec0_f41"}
  v47:u64 = call(v25,v37,v46,v41) {"function":"qmoduleg0_f42"}
  v48:u64 = int.mul.wrap(v41,v35)
  v49:u64 = int.add.wrap(v37,v48)
  v50:u64 = int.add.wrap(v30,v44)
  v51:u64 = call(v25,v50) {"function":"qmodulec0_f41"}
  v52:u64 = call(v25,v49,v51,v43) {"function":"qmoduleg0_f42"}
  v53:u64 = int.add.wrap(v41,v43)
  v54:u64 = int.mul.wrap(v53,v35)
  v55:u64 = int.add.wrap(v37,v54)
  v56:u64 = call(v25,v45) {"function":"qmodulec0_f41"}
  v57:u64 = int.add.wrap(v56,v48)
  v58:u64 = int.add.wrap(v28,v32)
  v59:u64 = call(v25,v58) {"function":"qmodulec0_f41"}
  v60:u64 = int.sub.wrap(v59,v41)
  v61:u64 = call(v25,v55,v57,v60) {"function":"qmoduleg0_f42"}
  v62:u64 = call(v25,v31,v37,v27) {"function":"qmoduleg0_f41"}
  ret(v27)
end
fn qmoduleg0_f16(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  v3:u64 = call(v1,v2) {"function":"qmoduleg0_f45"}
  v4:bool = compare.eq(v3,v2)
  branch v4 b1(v0,v1) b2(v0,v1)
block b1(v5:readbuf,v6:mutbuf)
  v9:u64 = const() {"value":1}
  ret(v9)
block b2(v7:readbuf,v8:mutbuf)
  v10:u64 = const() {"value":4096}
  v11:u64 = const() {"value":464}
  v12:u64 = int.add.wrap(v10,v11)
  v13:u64 = call(v8,v12) {"function":"qmodulec0_f41"}
  v14:u64 = const() {"value":1}
  v15:bool = compare.ne(v13,v14)
  branch v15 b3(v7,v8) b4(v7,v8)
block b3(v16:readbuf,v17:mutbuf)
  v20:u64 = const() {"value":38}
  v21:u64 = call(v17,v20) {"function":"qmodulea0_f7"}
  ret(v21)
block b4(v18:readbuf,v19:mutbuf)
  v22:u64 = const() {"value":0}
  v23:u64 = call(v19,v22) {"function":"qmoduleg0_f35"}
  v24:u64 = const() {"value":8}
  v25:u64 = int.add.wrap(v23,v24)
  v26:u64 = call(v19,v25) {"function":"qmodulec0_f41"}
  v27:u64 = call(v18,v26) {"function":"qmoduleg0_f28"}
  v28:u64 = const() {"value":4}
  v29:bool = compare.ne(v27,v28)
  branch v29 b5(v18,v19) b6(v18,v19,v26)
block b5(v30:readbuf,v31:mutbuf)
  v36:u64 = const() {"value":38}
  v37:u64 = call(v31,v36) {"function":"qmodulea0_f7"}
  ret(v37)
block b6(v33:readbuf,v34:mutbuf,v35:u64)
  v38:u64 = call(v35) {"function":"qmodulec0_f17"}
  v39:u64 = const() {"value":37864}
  v40:u64 = int.add.wrap(v38,v39)
  v41:u64 = call(v33,v40) {"function":"qmodulec0_f39"}
  v42:u64 = call(v33,v35,v41) {"function":"qmoduleg0_f60"}
  v43:u64 = const() {"value":0}
  v44:bool = compare.eq(v42,v43)
  branch v44 b7(v33,v34) b8(v33,v34,v41)
block b7(v45:readbuf,v46:mutbuf)
  v53:u64 = const() {"value":39}
  v54:u64 = call(v46,v53) {"function":"qmodulea0_f7"}
  ret(v54)
block b8(v49:readbuf,v50:mutbuf,v52:u64)
  v55:u64 = call(v50,v52) {"function":"qmoduleg0_f43"}
  v56:u64 = const() {"value":1}
  v57:u64 = const() {"value":130}
  v58:u64 = call(v50,v55,v56,v57) {"function":"qmoduleg0_f46"}
  ret(v58)
end
fn qmoduleg0_f17(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = call(v1) {"function":"qmoduleg0_f47"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.eq(v2,v3)
  branch v4 b2(v0,v1,v4) b1(v0,v1)
block b1(v5:readbuf,v6:mutbuf)
  v11:u64 = const() {"value":0}
  v12:u64 = call(v5,v6,v11) {"function":"qmoduleg0_f40"}
  v13:bool = compare.eq(v12,v11)
  jump b2(v5,v6,v13)
block b2(v8:readbuf,v9:mutbuf,v10:bool)
  branch v10 b3(v8,v9) b4(v8,v9)
block b3(v14:readbuf,v15:mutbuf)
  v18:u64 = const() {"value":1}
  ret(v18)
block b4(v16:readbuf,v17:mutbuf)
  v19:u64 = const() {"value":0}
  v20:u64 = call(v17,v19) {"function":"qmoduleg0_f35"}
  v21:u64 = const() {"value":16}
  v22:u64 = int.add.wrap(v20,v21)
  v23:u64 = call(v17,v22) {"function":"qmodulec0_f41"}
  v24:u64 = const() {"value":67}
  v25:u64 = const() {"value":1}
  v26:u64 = call(v17,v24,v23,v25,v19,v19) {"function":"qmoduleg0_f53"}
  v27:u64 = call(v17,v19) {"function":"qmoduleg0_f37"}
  v28:u64 = const() {"value":8}
  v29:u64 = int.add.wrap(v23,v28)
  v30:u64 = call(v17,v27,v29,v19) {"function":"qmoduleg0_f41"}
  ret(v19)
end
fn qmoduleg0_f18(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  v3:u64 = call(v1,v2) {"function":"qmoduleg0_f45"}
  v4:bool = compare.eq(v3,v2)
  branch v4 b1(v0,v1) b2(v0,v1)
block b1(v5:readbuf,v6:mutbuf)
  v9:u64 = const() {"value":1}
  ret(v9)
block b2(v7:readbuf,v8:mutbuf)
  v10:u64 = const() {"value":4096}
  v11:u64 = const() {"value":464}
  v12:u64 = int.add.wrap(v10,v11)
  v13:u64 = call(v8,v12) {"function":"qmodulec0_f41"}
  v14:u64 = const() {"value":1}
  v15:bool = compare.ne(v13,v14)
  branch v15 b3(v7,v8) b4(v7,v8)
block b3(v16:readbuf,v17:mutbuf)
  v20:u64 = const() {"value":40}
  v21:u64 = call(v17,v20) {"function":"qmodulea0_f7"}
  ret(v21)
block b4(v18:readbuf,v19:mutbuf)
  v22:u64 = const() {"value":0}
  v23:u64 = call(v19,v22) {"function":"qmoduleg0_f35"}
  v24:u64 = const() {"value":8}
  v25:u64 = int.add.wrap(v23,v24)
  v26:u64 = call(v19,v25) {"function":"qmodulec0_f41"}
  v27:u64 = call(v18,v26) {"function":"qmoduleg0_f28"}
  v28:u64 = const() {"value":4}
  v29:bool = compare.ne(v27,v28)
  branch v29 b5(v18,v19) b6(v18,v19,v26)
block b5(v30:readbuf,v31:mutbuf)
  v36:u64 = const() {"value":40}
  v37:u64 = call(v31,v36) {"function":"qmodulea0_f7"}
  ret(v37)
block b6(v33:readbuf,v34:mutbuf,v35:u64)
  v38:u64 = call(v35) {"function":"qmodulec0_f17"}
  v39:u64 = const() {"value":4256}
  v40:u64 = int.add.wrap(v38,v39)
  v41:u64 = call(v33,v40) {"function":"qmodulec0_f39"}
  v42:u64 = const() {"value":0}
  v43:bool = compare.ne(v41,v42)
  branch v43 b7(v33,v34) b8(v33,v34)
block b7(v44:readbuf,v45:mutbuf)
  v50:u64 = const() {"value":41}
  v51:u64 = call(v45,v50) {"function":"qmodulea0_f7"}
  ret(v51)
block b8(v47:readbuf,v48:mutbuf)
  v52:u64 = const() {"value":0}
  v53:u64 = const() {"value":140}
  v54:u64 = call(v48,v52,v52,v53) {"function":"qmoduleg0_f46"}
  ret(v54)
end
fn qmoduleg0_f19(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = call(v1) {"function":"qmoduleg0_f47"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.eq(v2,v3)
  branch v4 b2(v0,v1,v4) b1(v0,v1)
block b1(v5:readbuf,v6:mutbuf)
  v11:u64 = const() {"value":0}
  v12:u64 = call(v5,v6,v11) {"function":"qmoduleg0_f40"}
  v13:bool = compare.eq(v12,v11)
  jump b2(v5,v6,v13)
block b2(v8:readbuf,v9:mutbuf,v10:bool)
  branch v10 b3(v8,v9) b4(v8,v9)
block b3(v14:readbuf,v15:mutbuf)
  v18:u64 = const() {"value":1}
  ret(v18)
block b4(v16:readbuf,v17:mutbuf)
  v19:u64 = const() {"value":67}
  v20:u64 = const() {"value":0}
  v21:u64 = call(v17,v20) {"function":"qmoduleg0_f35"}
  v22:u64 = const() {"value":16}
  v23:u64 = int.add.wrap(v21,v22)
  v24:u64 = call(v17,v23) {"function":"qmodulec0_f41"}
  v25:u64 = const() {"value":1}
  v26:u64 = call(v17,v19,v24,v25,v20,v20) {"function":"qmoduleg0_f53"}
  ret(v20)
end
fn qmoduleg0_f20(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  v3:u64 = call(v1,v2) {"function":"qmoduleg0_f45"}
  v4:bool = compare.eq(v3,v2)
  branch v4 b1(v0,v1) b2(v0,v1)
block b1(v5:readbuf,v6:mutbuf)
  v9:u64 = const() {"value":1}
  ret(v9)
block b2(v7:readbuf,v8:mutbuf)
  v10:u64 = const() {"value":4096}
  v11:u64 = const() {"value":208}
  v12:u64 = int.add.wrap(v10,v11)
  v13:u64 = call(v8,v12) {"function":"qmodulec0_f41"}
  v14:u64 = const() {"value":1}
  v15:bool = compare.ne(v13,v14)
  branch v15 b3(v7,v8) b4(v7,v8)
block b3(v16:readbuf,v17:mutbuf)
  v20:u64 = const() {"value":42}
  v21:u64 = call(v17,v20) {"function":"qmodulea0_f7"}
  ret(v21)
block b4(v18:readbuf,v19:mutbuf)
  v22:u64 = const() {"value":0}
  v23:u64 = call(v19,v22) {"function":"qmoduleg0_f36"}
  v24:u64 = call(v18,v23) {"function":"qmoduleg0_f28"}
  v25:u64 = const() {"value":1}
  v26:bool = compare.ne(v24,v25)
  branch v26 b5(v18,v19) b6(v18,v19,v23)
block b5(v27:readbuf,v28:mutbuf)
  v33:u64 = const() {"value":42}
  v34:u64 = call(v28,v33) {"function":"qmodulea0_f7"}
  ret(v34)
block b6(v30:readbuf,v31:mutbuf,v32:u64)
  v35:u64 = const() {"value":4096}
  v36:u64 = const() {"value":464}
  v37:u64 = int.add.wrap(v35,v36)
  v38:u64 = call(v31,v37) {"function":"qmodulec0_f41"}
  v39:u64 = call(v32) {"function":"qmodulec0_f17"}
  v40:u64 = const() {"value":4256}
  v41:u64 = int.add.wrap(v39,v40)
  v42:u64 = call(v30,v41) {"function":"qmodulec0_f39"}
  v43:bool = compare.ne(v38,v42)
  branch v43 b7(v30,v31) b8(v30,v31,v32)
block b7(v44:readbuf,v45:mutbuf)
  v50:u64 = const() {"value":43}
  v51:u64 = call(v45,v50) {"function":"qmodulea0_f7"}
  ret(v51)
block b8(v47:readbuf,v48:mutbuf,v49:u64)
  v52:u64 = const() {"value":0}
  jump b9(v47,v48,v49,v52)
block b9(v53:readbuf,v54:mutbuf,v55:u64,v56:u64)
  v57:u64 = const() {"value":4096}
  v58:u64 = const() {"value":464}
  v59:u64 = int.add.wrap(v57,v58)
  v60:u64 = call(v54,v59) {"function":"qmodulec0_f41"}
  v61:bool = compare.lt(v56,v60)
  branch v61 b10(v53,v54,v55,v56) b11(v53,v54,v55)
block b10(v62:readbuf,v63:mutbuf,v64:u64,v65:u64)
  v70:u64 = call(v63,v65) {"function":"qmoduleg0_f35"}
  v71:u64 = const() {"value":8}
  v72:u64 = int.add.wrap(v70,v71)
  v73:u64 = call(v63,v72) {"function":"qmodulec0_f41"}
  v74:u64 = call(v64) {"function":"qmodulec0_f17"}
  v75:u64 = const() {"value":4272}
  v76:u64 = int.add.wrap(v74,v75)
  v77:u64 = const() {"value":16}
  v78:u64 = int.mul.wrap(v65,v77)
  v79:u64 = int.add.wrap(v76,v78)
  v80:u64 = call(v62,v79) {"function":"qmodulec0_f39"}
  v81:bool = compare.ne(v73,v80)
  branch v81 b12(v62,v63) b13(v62,v63,v64,v65)
block b11(v66:readbuf,v67:mutbuf,v68:u64)
  v94:u64 = const() {"value":0}
  jump b14(v66,v67,v68,v94)
block b12(v82:readbuf,v83:mutbuf)
  v90:u64 = const() {"value":43}
  v91:u64 = call(v83,v90) {"function":"qmodulea0_f7"}
  ret(v91)
block b13(v86:readbuf,v87:mutbuf,v88:u64,v89:u64)
  v92:u64 = const() {"value":1}
  v93:u64 = int.add.wrap(v89,v92)
  jump b9(v86,v87,v88,v93)
block b14(v95:readbuf,v96:mutbuf,v97:u64,v98:u64)
  v99:u64 = const() {"value":4096}
  v100:u64 = const() {"value":464}
  v101:u64 = int.add.wrap(v99,v100)
  v102:u64 = call(v96,v101) {"function":"qmodulec0_f41"}
  v103:bool = compare.lt(v98,v102)
  branch v103 b15(v95,v96,v97,v98) b16(v95,v96,v97)
block b15(v104:readbuf,v105:mutbuf,v106:u64,v107:u64)
  v112:u64 = call(v104,v105,v107) {"function":"qmoduleg0_f40"}
  v113:u64 = const() {"value":0}
  v114:bool = compare.eq(v112,v113)
  branch v114 b17(v104,v105) b18(v104,v105,v106,v107)
block b16(v108:readbuf,v109:mutbuf,v110:u64)
  v126:u64 = call(v108,v110) {"function":"qmoduleg0_f29"}
  v127:u64 = const() {"value":8}
  v128:u64 = int.mul.wrap(v126,v127)
  v129:u64 = call(v109,v128) {"function":"qmodulec0_f42"}
  v130:u64 = const() {"value":0}
  v131:u64 = call(v108,v110) {"function":"qmoduleg0_f31"}
  v132:bool = compare.eq(v131,v130)
  v133:u64 = const() {"value":1}
  v134:u64 = select(v132,v133,v130)
  jump b19(v108,v109,v130,v129,v130,v134)
block b17(v115:readbuf,v116:mutbuf)
  v123:u64 = const() {"value":1}
  ret(v123)
block b18(v119:readbuf,v120:mutbuf,v121:u64,v122:u64)
  v124:u64 = const() {"value":1}
  v125:u64 = int.add.wrap(v122,v124)
  jump b14(v119,v120,v121,v125)
block b19(v135:readbuf,v136:mutbuf,v138:u64,v139:u64,v140:u64,v141:u64)
  v142:u64 = const() {"value":4096}
  v143:u64 = const() {"value":464}
  v144:u64 = int.add.wrap(v142,v143)
  v145:u64 = call(v136,v144) {"function":"qmodulec0_f41"}
  v146:bool = compare.lt(v138,v145)
  branch v146 b20(v135,v136,v138,v139,v140,v141) b21(v135,v136,v139,v141)
block b20(v147:readbuf,v148:mutbuf,v150:u64,v151:u64,v152:u64,v153:u64)
  v161:u64 = call(v148,v150) {"function":"qmoduleg0_f35"}
  v162:u64 = const() {"value":24}
  v163:u64 = int.add.wrap(v161,v162)
  v164:u64 = call(v148,v163) {"function":"qmodulec0_f41"}
  v165:u64 = const() {"value":8}
  v166:u64 = int.mul.wrap(v152,v165)
  v167:u64 = int.add.wrap(v151,v166)
  v168:u64 = const() {"value":16}
  v169:u64 = int.add.wrap(v161,v168)
  v170:u64 = call(v148,v169) {"function":"qmodulec0_f41"}
  v171:u64 = call(v148,v167,v170,v164) {"function":"qmoduleg0_f42"}
  v172:u64 = int.add.wrap(v152,v164)
  v173:u64 = const() {"value":32}
  v174:u64 = int.add.wrap(v161,v173)
  v175:u64 = call(v148,v174) {"function":"qmodulec0_f41"}
  v176:u64 = const() {"value":0}
  v177:bool = compare.eq(v175,v176)
  branch v177 b22(v147,v148,v150,v151,v172,v153,v161) b23(v147,v148,v150,v151,v172,v153,v177)
block b21(v154:readbuf,v155:mutbuf,v158:u64,v160:u64)
  v208:u64 = const() {"value":0}
  v209:u64 = call(v155,v208) {"function":"qmoduleg0_f37"}
  v210:u64 = call(v155,v209,v158,v160) {"function":"qmoduleg0_f41"}
  ret(v208)
block b22(v178:readbuf,v179:mutbuf,v181:u64,v182:u64,v183:u64,v184:u64,v185:u64)
  v198:u64 = const() {"value":8}
  v199:u64 = int.add.wrap(v185,v198)
  v200:u64 = call(v179,v199) {"function":"qmodulec0_f41"}
  v201:u64 = call(v178,v200) {"function":"qmoduleg0_f30"}
  v202:u64 = const() {"value":0}
  v203:bool = compare.ne(v201,v202)
  jump b23(v178,v179,v181,v182,v183,v184,v203)
block b23(v188:readbuf,v189:mutbuf,v191:u64,v192:u64,v193:u64,v194:u64,v197:bool)
  v204:u64 = const() {"value":0}
  v205:u64 = select(v197,v204,v194)
  v206:u64 = const() {"value":1}
  v207:u64 = int.add.wrap(v191,v206)
  jump b19(v188,v189,v207,v192,v193,v205)
end
fn qmoduleg0_f21(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  v3:u64 = call(v1,v2) {"function":"qmoduleg0_f45"}
  v4:bool = compare.eq(v3,v2)
  branch v4 b1(v0,v1) b2(v0,v1)
block b1(v5:readbuf,v6:mutbuf)
  v9:u64 = const() {"value":1}
  ret(v9)
block b2(v7:readbuf,v8:mutbuf)
  v10:u64 = const() {"value":4096}
  v11:u64 = const() {"value":464}
  v12:u64 = int.add.wrap(v10,v11)
  v13:u64 = call(v8,v12) {"function":"qmodulec0_f41"}
  v14:u64 = const() {"value":1}
  v15:bool = compare.ne(v13,v14)
  branch v15 b3(v7,v8) b4(v7,v8)
block b3(v16:readbuf,v17:mutbuf)
  v20:u64 = const() {"value":44}
  v21:u64 = call(v17,v20) {"function":"qmodulea0_f7"}
  ret(v21)
block b4(v18:readbuf,v19:mutbuf)
  v22:u64 = const() {"value":0}
  v23:u64 = call(v19,v22) {"function":"qmoduleg0_f35"}
  v24:u64 = const() {"value":8}
  v25:u64 = int.add.wrap(v23,v24)
  v26:u64 = call(v19,v25) {"function":"qmodulec0_f41"}
  v27:u64 = call(v18,v26) {"function":"qmoduleg0_f28"}
  v28:u64 = const() {"value":1}
  v29:bool = compare.ne(v27,v28)
  branch v29 b5(v18,v19) b6(v18,v19,v26)
block b5(v30:readbuf,v31:mutbuf)
  v36:u64 = const() {"value":44}
  v37:u64 = call(v31,v36) {"function":"qmodulea0_f7"}
  ret(v37)
block b6(v33:readbuf,v34:mutbuf,v35:u64)
  v38:u64 = call(v33,v34,v35) {"function":"qmoduleg0_f59"}
  v39:u64 = call(v35) {"function":"qmodulec0_f17"}
  v40:u64 = const() {"value":4256}
  v41:u64 = int.add.wrap(v39,v40)
  v42:u64 = call(v33,v41) {"function":"qmodulec0_f39"}
  v43:u64 = const() {"value":150}
  v44:u64 = call(v34,v38,v42,v43) {"function":"qmoduleg0_f46"}
  ret(v44)
end
fn qmoduleg0_f22(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = call(v1) {"function":"qmoduleg0_f47"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.eq(v2,v3)
  branch v4 b2(v0,v1,v4) b1(v0,v1)
block b1(v5:readbuf,v6:mutbuf)
  v11:u64 = const() {"value":0}
  v12:u64 = call(v5,v6,v11) {"function":"qmoduleg0_f40"}
  v13:bool = compare.eq(v12,v11)
  jump b2(v5,v6,v13)
block b2(v8:readbuf,v9:mutbuf,v10:bool)
  branch v10 b3(v8,v9) b4(v8,v9)
block b3(v14:readbuf,v15:mutbuf)
  v18:u64 = const() {"value":1}
  ret(v18)
block b4(v16:readbuf,v17:mutbuf)
  v19:u64 = const() {"value":0}
  v20:u64 = call(v17,v19) {"function":"qmoduleg0_f35"}
  jump b5(v16,v17,v20,v19,v19)
block b5(v21:readbuf,v22:mutbuf,v23:u64,v24:u64,v25:u64)
  v26:u64 = const() {"value":4096}
  v27:u64 = const() {"value":208}
  v28:u64 = int.add.wrap(v26,v27)
  v29:u64 = call(v22,v28) {"function":"qmodulec0_f41"}
  v30:bool = compare.lt(v25,v29)
  branch v30 b6(v21,v22,v23,v24,v25) b7(v21,v22)
block b6(v31:readbuf,v32:mutbuf,v33:u64,v34:u64,v35:u64)
  v41:u64 = call(v32,v35) {"function":"qmoduleg0_f37"}
  v42:u64 = const() {"value":16}
  v43:u64 = int.add.wrap(v33,v42)
  v44:u64 = call(v32,v43) {"function":"qmodulec0_f41"}
  v45:u64 = const() {"value":8}
  v46:u64 = int.mul.wrap(v34,v45)
  v47:u64 = int.add.wrap(v44,v46)
  v48:u64 = const() {"value":32}
  v49:u64 = int.add.wrap(v33,v48)
  v50:u64 = call(v32,v49) {"function":"qmodulec0_f41"}
  v51:u64 = call(v32,v41,v47,v50) {"function":"qmoduleg0_f41"}
  v52:u64 = const() {"value":24}
  v53:u64 = int.add.wrap(v41,v52)
  v54:u64 = call(v32,v53) {"function":"qmodulec0_f41"}
  v55:u64 = int.add.wrap(v34,v54)
  v56:u64 = const() {"value":1}
  v57:u64 = int.add.wrap(v35,v56)
  jump b5(v31,v32,v33,v55,v57)
block b7(v36:readbuf,v37:mutbuf)
  v58:u64 = const() {"value":0}
  ret(v58)
end
fn qmoduleg0_f23(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":33554432}
  v3:u64 = call(v1,v2) {"function":"qmoduleg0_f45"}
  v4:u64 = const() {"value":0}
  v5:bool = compare.eq(v3,v4)
  branch v5 b1(v0,v1) b2(v0,v1)
block b1(v6:readbuf,v7:mutbuf)
  v10:u64 = const() {"value":1}
  ret(v10)
block b2(v8:readbuf,v9:mutbuf)
  v11:u64 = const() {"value":4096}
  v12:u64 = const() {"value":464}
  v13:u64 = int.add.wrap(v11,v12)
  v14:u64 = call(v9,v13) {"function":"qmodulec0_f41"}
  v15:u64 = const() {"value":1}
  v16:bool = compare.ne(v14,v15)
  branch v16 b3(v8,v9) b4(v8,v9)
block b3(v17:readbuf,v18:mutbuf)
  v21:u64 = const() {"value":45}
  v22:u64 = call(v18,v21) {"function":"qmodulea0_f7"}
  ret(v22)
block b4(v19:readbuf,v20:mutbuf)
  v23:u64 = const() {"value":0}
  v24:u64 = call(v20,v23) {"function":"qmoduleg0_f35"}
  v25:u64 = const() {"value":8}
  v26:u64 = int.add.wrap(v24,v25)
  v27:u64 = call(v20,v26) {"function":"qmodulec0_f41"}
  v28:u64 = call(v19,v27) {"function":"qmoduleg0_f28"}
  v29:u64 = const() {"value":1}
  v30:bool = compare.ne(v28,v29)
  v31:u64 = const() {"value":4}
  v32:bool = compare.ne(v28,v31)
  v33:bool = bool.and(v30,v32)
  branch v33 b5(v19,v20) b6(v19,v20,v24)
block b5(v34:readbuf,v35:mutbuf)
  v42:u64 = const() {"value":45}
  v43:u64 = call(v35,v42) {"function":"qmodulea0_f7"}
  ret(v43)
block b6(v38:readbuf,v39:mutbuf,v40:u64)
  v44:u64 = const() {"value":4096}
  v45:u64 = const() {"value":448}
  v46:u64 = int.add.wrap(v44,v45)
  v47:u64 = call(v39,v46) {"function":"qmodulec0_f41"}
  v48:u64 = const() {"value":33554432}
  v49:u64 = call(v39,v47,v48) {"function":"qmodulea0_f23"}
  v50:u64 = call(v38,v39,v40,v49) {"function":"qmoduleg0_f58"}
  v51:u64 = const() {"value":0}
  v52:bool = compare.eq(v50,v51)
  branch v52 b7(v38,v39) b8(v38,v39)
block b7(v53:readbuf,v54:mutbuf)
  v61:u64 = const() {"value":1}
  ret(v61)
block b8(v57:readbuf,v58:mutbuf)
  v62:u64 = const() {"value":4096}
  v63:u64 = const() {"value":608}
  v64:u64 = int.add.wrap(v62,v63)
  v65:u64 = call(v58,v64) {"function":"qmodulec0_f41"}
  v66:u64 = call(v57,v65) {"function":"qmoduleg0_f30"}
  v67:u64 = const() {"value":0}
  v68:bool = compare.ne(v66,v67)
  branch v68 b9(v57,v58) b10(v57,v58,v65)
block b9(v69:readbuf,v70:mutbuf)
  v79:u64 = const() {"value":46}
  v80:u64 = call(v70,v79) {"function":"qmodulea0_f7"}
  ret(v80)
block b10(v74:readbuf,v75:mutbuf,v78:u64)
  v81:u64 = call(v75,v78) {"function":"qmoduleg0_f43"}
  v82:u64 = const() {"value":1}
  v83:u64 = const() {"value":160}
  v84:u64 = call(v75,v81,v82,v83) {"function":"qmoduleg0_f46"}
  ret(v84)
end
fn qmoduleg0_f24(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = call(v0) {"function":"qmoduleg0_f47"}
  v2:u64 = const() {"value":0}
  v3:bool = compare.eq(v1,v2)
  branch v3 b1(v0) b2(v0)
block b1(v4:mutbuf)
  v6:u64 = const() {"value":1}
  ret(v6)
block b2(v5:mutbuf)
  v7:u64 = const() {"value":0}
  v8:u64 = call(v5,v7) {"function":"qmoduleg0_f37"}
  v9:u64 = call(v5,v7) {"function":"qmoduleg0_f35"}
  v10:u64 = const() {"value":16}
  v11:u64 = int.add.wrap(v9,v10)
  v12:u64 = call(v5,v11) {"function":"qmodulec0_f41"}
  v13:u64 = const() {"value":4096}
  v14:u64 = const() {"value":600}
  v15:u64 = int.add.wrap(v13,v14)
  v16:u64 = call(v5,v15) {"function":"qmodulec0_f41"}
  v17:u64 = const() {"value":8}
  v18:u64 = int.mul.wrap(v16,v17)
  v19:u64 = int.add.wrap(v12,v18)
  v20:u64 = call(v5,v8,v19,v7) {"function":"qmoduleg0_f41"}
  ret(v7)
end
fn qmoduleg0_f25(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":33554432}
  v3:u64 = const() {"value":67108864}
  v4:u64 = bit.or(v2,v3)
  v5:u64 = call(v1,v4) {"function":"qmoduleg0_f45"}
  v6:u64 = const() {"value":0}
  v7:bool = compare.eq(v5,v6)
  branch v7 b1(v0,v1) b2(v0,v1)
block b1(v8:readbuf,v9:mutbuf)
  v12:u64 = const() {"value":1}
  ret(v12)
block b2(v10:readbuf,v11:mutbuf)
  v13:u64 = const() {"value":4096}
  v14:u64 = const() {"value":464}
  v15:u64 = int.add.wrap(v13,v14)
  v16:u64 = call(v11,v15) {"function":"qmodulec0_f41"}
  v17:u64 = const() {"value":1}
  v18:bool = compare.ne(v16,v17)
  branch v18 b3(v10,v11) b4(v10,v11)
block b3(v19:readbuf,v20:mutbuf)
  v23:u64 = const() {"value":47}
  v24:u64 = call(v20,v23) {"function":"qmodulea0_f7"}
  ret(v24)
block b4(v21:readbuf,v22:mutbuf)
  v25:u64 = const() {"value":0}
  v26:u64 = call(v22,v25) {"function":"qmoduleg0_f35"}
  v27:u64 = const() {"value":8}
  v28:u64 = int.add.wrap(v26,v27)
  v29:u64 = call(v22,v28) {"function":"qmodulec0_f41"}
  v30:u64 = call(v21,v29) {"function":"qmoduleg0_f28"}
  v31:u64 = const() {"value":1}
  v32:bool = compare.ne(v30,v31)
  v33:u64 = const() {"value":4}
  v34:bool = compare.ne(v30,v33)
  v35:bool = bool.and(v32,v34)
  branch v35 b5(v21,v22) b6(v21,v22,v26)
block b5(v36:readbuf,v37:mutbuf)
  v44:u64 = const() {"value":47}
  v45:u64 = call(v37,v44) {"function":"qmodulea0_f7"}
  ret(v45)
block b6(v40:readbuf,v41:mutbuf,v42:u64)
  v46:u64 = const() {"value":4096}
  v47:u64 = const() {"value":448}
  v48:u64 = int.add.wrap(v46,v47)
  v49:u64 = call(v41,v48) {"function":"qmodulec0_f41"}
  v50:u64 = const() {"value":67108864}
  v51:u64 = call(v41,v49,v50) {"function":"qmodulea0_f23"}
  v52:u64 = const() {"value":3}
  v53:u64 = const() {"value":7632237}
  v54:u64 = const() {"value":0}
  v55:u64 = call(v41,v51,v52,v53,v54,v54) {"function":"qmodulec0_f26"}
  v56:bool = compare.eq(v55,v54)
  branch v56 b7(v40,v41,v42,v51,v55) b8(v40,v41,v42,v55,v56)
block b7(v57:readbuf,v58:mutbuf,v59:u64,v61:u64,v62:u64)
  v71:u64 = const() {"value":4}
  v72:u64 = const() {"value":1684104562}
  v73:u64 = const() {"value":0}
  v74:u64 = call(v58,v61,v71,v72,v73,v73) {"function":"qmodulec0_f26"}
  v75:bool = compare.eq(v74,v73)
  jump b8(v57,v58,v59,v62,v75)
block b8(v64:readbuf,v65:mutbuf,v66:u64,v69:u64,v70:bool)
  branch v70 b9(v64,v65) b10(v64,v65,v66,v69)
block b9(v76:readbuf,v77:mutbuf)
  v88:u64 = const() {"value":48}
  v89:u64 = call(v77,v88) {"function":"qmodulea0_f7"}
  ret(v89)
block b10(v82:readbuf,v83:mutbuf,v84:u64,v87:u64)
  v90:u64 = const() {"value":4096}
  v91:u64 = const() {"value":448}
  v92:u64 = int.add.wrap(v90,v91)
  v93:u64 = call(v83,v92) {"function":"qmodulec0_f41"}
  v94:u64 = const() {"value":33554432}
  v95:u64 = call(v83,v93,v94) {"function":"qmodulea0_f23"}
  v96:u64 = call(v82,v83,v84,v95) {"function":"qmoduleg0_f58"}
  v97:u64 = const() {"value":0}
  v98:bool = compare.eq(v96,v97)
  branch v98 b11(v82,v83) b12(v82,v83,v87)
block b11(v99:readbuf,v100:mutbuf)
  v111:u64 = const() {"value":1}
  ret(v111)
block b12(v105:readbuf,v106:mutbuf,v110:u64)
  v112:u64 = const() {"value":4096}
  v113:u64 = const() {"value":608}
  v114:u64 = int.add.wrap(v112,v113)
  v115:u64 = call(v106,v114) {"function":"qmodulec0_f41"}
  v116:u64 = const() {"value":13}
  v117:bool = compare.ne(v115,v116)
  v118:u64 = const() {"value":14}
  v119:bool = compare.ne(v115,v118)
  v120:bool = bool.and(v117,v119)
  v121:u64 = const() {"value":15}
  v122:bool = compare.ne(v115,v121)
  v123:bool = bool.and(v120,v122)
  branch v123 b13(v105,v106) b14(v105,v106,v110)
block b13(v124:readbuf,v125:mutbuf)
  v138:u64 = const() {"value":49}
  v139:u64 = call(v125,v138) {"function":"qmodulea0_f7"}
  ret(v139)
block b14(v131:readbuf,v132:mutbuf,v136:u64)
  v140:u64 = const() {"value":4096}
  v141:u64 = const() {"value":512}
  v142:u64 = int.add.wrap(v140,v141)
  v143:u64 = call(v132,v142,v136) {"function":"qmodulec0_f40"}
  v144:u64 = const() {"value":43}
  v145:u64 = const() {"value":0}
  v146:bool = compare.ne(v136,v145)
  v147:u64 = const() {"value":44}
  v148:u64 = select(v146,v147,v144)
  v149:u64 = call(v132,v148) {"function":"qmodulea0_f36"}
  v150:u64 = const() {"value":170}
  v151:u64 = call(v132,v149,v150) {"function":"qmoduleg0_f48"}
  ret(v151)
end
fn qmoduleg0_f26(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = call(v0) {"function":"qmoduleg0_f47"}
  v2:u64 = const() {"value":0}
  v3:bool = compare.eq(v1,v2)
  branch v3 b1(v0) b2(v0)
block b1(v4:mutbuf)
  v6:u64 = const() {"value":1}
  ret(v6)
block b2(v5:mutbuf)
  v7:u64 = const() {"value":0}
  v8:u64 = call(v5,v7) {"function":"qmoduleg0_f37"}
  v9:u64 = call(v5,v8) {"function":"qmodulec0_f41"}
  v10:u64 = call(v5,v9) {"function":"qmodulec0_f44"}
  v11:u64 = call(v5,v10) {"function":"qmoduleg0_f43"}
  v12:u64 = call(v5,v8,v11,v7) {"function":"qmoduleg0_f41"}
  v13:u64 = const() {"value":73}
  v14:u64 = const() {"value":4096}
  v15:u64 = const() {"value":512}
  v16:u64 = int.add.wrap(v14,v15)
  v17:u64 = call(v5,v16) {"function":"qmodulec0_f41"}
  v18:bool = compare.ne(v17,v7)
  v19:u64 = const() {"value":74}
  v20:u64 = select(v18,v19,v13)
  v21:u64 = call(v5,v7) {"function":"qmoduleg0_f35"}
  v22:u64 = const() {"value":16}
  v23:u64 = int.add.wrap(v21,v22)
  v24:u64 = call(v5,v23) {"function":"qmodulec0_f41"}
  v25:u64 = const() {"value":600}
  v26:u64 = int.add.wrap(v14,v25)
  v27:u64 = call(v5,v26) {"function":"qmodulec0_f41"}
  v28:u64 = const() {"value":8}
  v29:u64 = int.mul.wrap(v27,v28)
  v30:u64 = int.add.wrap(v24,v29)
  v31:u64 = const() {"value":1}
  v32:u64 = int.add.wrap(v8,v28)
  v33:u64 = call(v5,v32) {"function":"qmodulec0_f41"}
  v34:u64 = call(v5,v20,v30,v31,v10,v33) {"function":"qmoduleg0_f53"}
  ret(v7)
end
fn qmoduleg0_f28(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = call(v1) {"function":"qmodulec0_f17"}
  v3:u64 = call(v0,v2) {"function":"qmodulec0_f39"}
  ret(v3)
end
fn qmoduleg0_f29(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = call(v1) {"function":"qmodulec0_f17"}
  v3:u64 = const() {"value":152}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = call(v0,v4) {"function":"qmodulec0_f39"}
  ret(v5)
end
fn qmoduleg0_f30(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = call(v1) {"function":"qmodulec0_f17"}
  v3:u64 = const() {"value":37840}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = call(v0,v4) {"function":"qmodulec0_f39"}
  ret(v5)
end
fn qmoduleg0_f31(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = call(v1) {"function":"qmodulec0_f17"}
  v3:u64 = const() {"value":37856}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = call(v0,v4) {"function":"qmodulec0_f39"}
  ret(v5)
end
fn qmoduleg0_f32(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = const() {"value":67108864}
  v3:bool = compare.lt(v1,v2)
  v4:u64 = const() {"value":33554432}
  v5:u64 = select(v3,v4,v2)
  v6:u64 = const() {"value":24}
  v7:u64 = int.add.wrap(v1,v6)
  v8:u64 = call(v0,v7) {"function":"qmodulec0_f39"}
  v9:u64 = int.add.wrap(v5,v8)
  ret(v9)
end
fn qmoduleg0_f33(v0:readbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = call(v1,v3) {"function":"qmodulec0_f19"}
  v5:u64 = const() {"value":4}
  v6:bool = compare.ne(v4,v5)
  branch v6 b2(v0,v1,v2,v3,v6) b1(v0,v1,v2,v3)
block b1(v7:readbuf,v8:mutbuf,v9:u64,v10:u64)
  v17:u64 = const() {"value":32}
  v18:u64 = int.add.wrap(v9,v17)
  v19:u64 = call(v7,v18) {"function":"qmodulec0_f39"}
  v20:u64 = call(v8,v10) {"function":"qmodulec0_f20"}
  v21:bool = compare.ne(v19,v20)
  jump b2(v7,v8,v9,v10,v21)
block b2(v12:readbuf,v13:mutbuf,v14:u64,v15:u64,v16:bool)
  branch v16 b3(v12,v13) b4(v12,v13,v14,v15)
block b3(v22:readbuf,v23:mutbuf)
  v30:u64 = const() {"value":0}
  ret(v30)
block b4(v26:readbuf,v27:mutbuf,v28:u64,v29:u64)
  v31:u64 = const() {"value":0}
  v32:u64 = call(v26,v28) {"function":"qmoduleg0_f32"}
  jump b5(v26,v27,v29,v31,v32)
block b5(v33:readbuf,v34:mutbuf,v36:u64,v37:u64,v38:u64)
  v39:u64 = call(v34,v36) {"function":"qmodulec0_f20"}
  v40:bool = compare.lt(v37,v39)
  branch v40 b6(v33,v34,v36,v37,v38) b7(v33,v34)
block b6(v41:readbuf,v42:mutbuf,v44:u64,v45:u64,v46:u64)
  v53:u64 = int.add.wrap(v46,v45)
  v54:usize = int.cast(v53) {"mode":"wrap"}
  v55:u8 = buffer.load(v41,v54)
  v56:u64 = int.cast(v55) {"mode":"wrap"}
  v57:u64 = const() {"value":16}
  v58:u64 = int.add.wrap(v44,v57)
  v59:u64 = int.add.wrap(v58,v45)
  v60:usize = int.cast(v59) {"mode":"wrap"}
  v61:u8 = buffer.load(v42,v60)
  v62:u64 = int.cast(v61) {"mode":"wrap"}
  v63:bool = compare.ne(v56,v62)
  branch v63 b8(v41,v42) b9(v41,v42,v44,v45,v46)
block b7(v47:readbuf,v48:mutbuf)
  v79:u64 = const() {"value":1}
  ret(v79)
block b8(v64:readbuf,v65:mutbuf)
  v76:u64 = const() {"value":0}
  ret(v76)
block b9(v70:readbuf,v71:mutbuf,v73:u64,v74:u64,v75:u64)
  v77:u64 = const() {"value":1}
  v78:u64 = int.add.wrap(v74,v77)
  jump b5(v70,v71,v73,v78,v75)
end
fn qmoduleg0_f34(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":32}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = call(v0,v4) {"function":"qmodulec0_f39"}
  v6:u64 = const() {"value":128}
  v7:bool = compare.gt(v5,v6)
  branch v7 b1(v0,v1) b2(v0,v1,v2,v5)
block b1(v8:readbuf,v9:mutbuf)
  v16:u64 = call(v9) {"function":"qmodulec0_f38"}
  v17:u64 = const() {"value":0}
  ret(v17)
block b2(v12:readbuf,v13:mutbuf,v14:u64,v15:u64)
  v18:u64 = call(v13,v15) {"function":"qmodulec0_f42"}
  v19:u64 = call(v12,v14) {"function":"qmoduleg0_f32"}
  v20:u64 = const() {"value":0}
  jump b3(v12,v13,v15,v18,v19,v20)
block b3(v21:readbuf,v22:mutbuf,v24:u64,v25:u64,v26:u64,v27:u64)
  v28:bool = compare.lt(v27,v24)
  branch v28 b4(v21,v22,v24,v25,v26,v27) b5(v21,v22,v24,v25)
block b4(v29:readbuf,v30:mutbuf,v32:u64,v33:u64,v34:u64,v35:u64)
  v43:u64 = int.add.wrap(v33,v35)
  v44:u64 = int.add.wrap(v34,v35)
  v45:usize = int.cast(v44) {"mode":"wrap"}
  v46:u8 = buffer.load(v29,v45)
  v47:u64 = int.cast(v46) {"mode":"wrap"}
  v48:usize = int.cast(v43) {"mode":"wrap"}
  v49:u8 = int.cast(v47) {"mode":"wrap"}
  _ = buffer.store(v30,v48,v49)
  v50:u64 = const() {"value":1}
  v51:u64 = int.add.wrap(v35,v50)
  jump b3(v29,v30,v32,v33,v34,v51)
block b5(v36:readbuf,v37:mutbuf,v39:u64,v40:u64)
  v52:u64 = const() {"value":1}
  v53:u64 = const() {"value":0}
  v54:u64 = call(v37,v52,v40,v39,v53) {"function":"qmodulec0_f43"}
  ret(v54)
end
fn qmoduleg0_f35(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":4096}
  v3:u64 = const() {"value":464}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = call(v0,v4) {"function":"qmodulec0_f41"}
  v6:bool = compare.ge(v1,v5)
  branch v6 b1(v0) b2(v0,v1)
block b1(v7:mutbuf)
  v11:u64 = const() {"value":0}
  ret(v11)
block b2(v9:mutbuf,v10:u64)
  v12:u64 = const() {"value":4096}
  v13:u64 = const() {"value":456}
  v14:u64 = int.add.wrap(v12,v13)
  v15:u64 = call(v9,v14) {"function":"qmodulec0_f41"}
  v16:u64 = const() {"value":8}
  v17:u64 = int.mul.wrap(v10,v16)
  v18:u64 = int.add.wrap(v15,v17)
  v19:u64 = call(v9,v18) {"function":"qmodulec0_f41"}
  ret(v19)
end
fn qmoduleg0_f36(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":4096}
  v3:u64 = const() {"value":208}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = call(v0,v4) {"function":"qmodulec0_f41"}
  v6:bool = compare.ge(v1,v5)
  branch v6 b1(v0) b2(v0,v1)
block b1(v7:mutbuf)
  v11:u64 = const() {"value":0}
  ret(v11)
block b2(v9:mutbuf,v10:u64)
  v12:u64 = const() {"value":4096}
  v13:u64 = const() {"value":200}
  v14:u64 = int.add.wrap(v12,v13)
  v15:u64 = call(v9,v14) {"function":"qmodulec0_f41"}
  v16:u64 = const() {"value":8}
  v17:u64 = int.mul.wrap(v10,v16)
  v18:u64 = int.add.wrap(v15,v17)
  v19:u64 = call(v9,v18) {"function":"qmodulec0_f41"}
  ret(v19)
end
fn qmoduleg0_f37(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":4096}
  v3:u64 = const() {"value":192}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = call(v0,v4) {"function":"qmodulec0_f41"}
  v6:u64 = call(v0,v5,v1) {"function":"qmodulec0_f23"}
  v7:u64 = const() {"value":18446744073709551615}
  v8:bool = compare.eq(v6,v7)
  branch v8 b1(v0) b2(v0,v6)
block b1(v9:mutbuf)
  v15:u64 = call(v9) {"function":"qmodulec0_f38"}
  v16:u64 = const() {"value":0}
  ret(v16)
block b2(v12:mutbuf,v14:u64)
  v17:u64 = const() {"value":4}
  v18:u64 = call(v12,v14,v17) {"function":"qmodulea0_f23"}
  v19:u64 = const() {"value":4096}
  v20:u64 = const() {"value":240}
  v21:u64 = int.add.wrap(v19,v20)
  v22:u64 = call(v12,v21) {"function":"qmodulec0_f41"}
  v23:u64 = const() {"value":262143}
  v24:u64 = call(v12,v22,v23,v18) {"function":"qmodulec0_f32"}
  v25:u64 = const() {"value":0}
  v26:bool = compare.eq(v24,v25)
  branch v26 b4(v12,v24,v26) b3(v12,v24)
block b3(v27:mutbuf,v31:u64)
  v39:u64 = const() {"value":56}
  v40:u64 = int.add.wrap(v31,v39)
  v41:u64 = call(v27,v40) {"function":"qmodulec0_f41"}
  v42:u64 = const() {"value":4096}
  v43:u64 = const() {"value":384}
  v44:u64 = int.add.wrap(v42,v43)
  v45:u64 = call(v27,v44) {"function":"qmodulec0_f41"}
  v46:bool = compare.ne(v41,v45)
  jump b4(v27,v31,v46)
block b4(v33:mutbuf,v37:u64,v38:bool)
  branch v38 b5(v33) b6(v33,v37)
block b5(v47:mutbuf)
  v57:u64 = call(v47) {"function":"qmodulec0_f38"}
  v58:u64 = const() {"value":0}
  ret(v58)
block b6(v52:mutbuf,v56:u64)
  ret(v56)
end
fn qmoduleg0_f38(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"qmodulec0_f29"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.ne(v2,v3)
  branch v4 b1(v0,v2) b2(v0,v1)
block b1(v5:mutbuf,v7:u64)
  v11:u64 = const() {"value":2}
  v12:bool = compare.eq(v7,v11)
  v13:u64 = const() {"value":21}
  v14:u64 = const() {"value":20}
  v15:u64 = select(v12,v13,v14)
  v16:u64 = call(v5,v15) {"function":"qmodulea0_f7"}
  v17:u64 = const() {"value":0}
  ret(v17)
block b2(v8:mutbuf,v9:u64)
  v18:u64 = const() {"value":4096}
  v19:u64 = const() {"value":240}
  v20:u64 = int.add.wrap(v18,v19)
  v21:u64 = call(v8,v20) {"function":"qmodulec0_f41"}
  v22:u64 = const() {"value":262143}
  v23:u64 = call(v8,v21,v22,v9) {"function":"qmodulec0_f32"}
  v24:u64 = const() {"value":0}
  v25:bool = compare.eq(v23,v24)
  branch v25 b3(v8) b4(v8,v23)
block b3(v26:mutbuf)
  v34:u64 = const() {"value":22}
  v35:u64 = call(v26,v34) {"function":"qmodulea0_f7"}
  v36:u64 = const() {"value":0}
  ret(v36)
block b4(v30:mutbuf,v33:u64)
  v37:u64 = const() {"value":56}
  v38:u64 = int.add.wrap(v33,v37)
  v39:u64 = call(v30,v38) {"function":"qmodulec0_f41"}
  v40:u64 = const() {"value":4096}
  v41:u64 = const() {"value":384}
  v42:u64 = int.add.wrap(v40,v41)
  v43:u64 = call(v30,v42) {"function":"qmodulec0_f41"}
  v44:bool = compare.ne(v39,v43)
  branch v44 b6(v30,v33,v44) b5(v30,v33)
block b5(v45:mutbuf,v48:u64)
  v55:u64 = const() {"value":64}
  v56:u64 = int.add.wrap(v48,v55)
  v57:u64 = call(v45,v56) {"function":"qmodulec0_f41"}
  v58:u64 = const() {"value":0}
  v59:bool = compare.eq(v57,v58)
  jump b6(v45,v48,v59)
block b6(v50:mutbuf,v53:u64,v54:bool)
  branch v54 b7(v50) b8(v50,v53)
block b7(v60:mutbuf)
  v68:u64 = const() {"value":22}
  v69:u64 = call(v60,v68) {"function":"qmodulea0_f7"}
  v70:u64 = const() {"value":0}
  ret(v70)
block b8(v64:mutbuf,v67:u64)
  v71:u64 = const() {"value":40}
  v72:u64 = int.add.wrap(v67,v71)
  v73:u64 = call(v64,v72) {"function":"qmodulec0_f41"}
  v74:u64 = const() {"value":0}
  v75:bool = compare.ne(v73,v74)
  branch v75 b9(v64) b10(v64,v67)
block b9(v76:mutbuf)
  v84:u64 = const() {"value":23}
  v85:u64 = call(v76,v84) {"function":"qmodulea0_f7"}
  v86:u64 = const() {"value":0}
  ret(v86)
block b10(v80:mutbuf,v83:u64)
  ret(v83)
end
fn qmoduleg0_f39(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = call(v1,v2) {"function":"qmoduleg0_f38"}
  v4:u64 = const() {"value":0}
  v5:bool = compare.eq(v3,v4)
  branch v5 b1(v0,v1) b2(v0,v1,v3)
block b1(v6:readbuf,v7:mutbuf)
  v14:u64 = const() {"value":0}
  ret(v14)
block b2(v10:readbuf,v11:mutbuf,v13:u64)
  v15:u64 = const() {"value":8}
  v16:u64 = int.add.wrap(v13,v15)
  v17:u64 = call(v11,v16) {"function":"qmodulec0_f41"}
  v18:u64 = call(v10,v17) {"function":"qmoduleg0_f30"}
  v19:u64 = const() {"value":0}
  v20:bool = compare.ne(v18,v19)
  branch v20 b3(v10,v11,v13) b5(v10,v11)
block b3(v21:readbuf,v22:mutbuf,v24:u64)
  v29:u64 = const() {"value":40}
  v30:u64 = int.add.wrap(v24,v29)
  v31:u64 = const() {"value":1}
  v32:u64 = call(v22,v30,v31) {"function":"qmodulec0_f40"}
  jump b5(v21,v22)
block b5(v33:readbuf,v34:mutbuf)
  v37:u64 = const() {"value":1}
  ret(v37)
end
fn qmoduleg0_f40(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":4096}
  v4:u64 = const() {"value":440}
  v5:u64 = int.add.wrap(v3,v4)
  v6:u64 = call(v1,v5) {"function":"qmodulec0_f41"}
  v7:u64 = call(v1,v6,v2) {"function":"qmodulec0_f23"}
  v8:u64 = call(v0,v1,v7) {"function":"qmoduleg0_f39"}
  ret(v8)
end
fn qmoduleg0_f41(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = const() {"value":16}
  v5:u64 = int.add.wrap(v1,v4)
  v6:u64 = call(v0,v5,v2) {"function":"qmodulec0_f40"}
  v7:u64 = const() {"value":32}
  v8:u64 = int.add.wrap(v1,v7)
  v9:u64 = call(v0,v8,v3) {"function":"qmodulec0_f40"}
  v10:u64 = const() {"value":40}
  v11:u64 = int.add.wrap(v1,v10)
  v12:u64 = const() {"value":0}
  v13:u64 = call(v0,v11,v12) {"function":"qmodulec0_f40"}
  v14:u64 = const() {"value":64}
  v15:u64 = int.add.wrap(v1,v14)
  v16:u64 = const() {"value":1}
  v17:u64 = call(v0,v15,v16) {"function":"qmodulec0_f40"}
  ret(v12)
end
fn qmoduleg0_f42(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4)
block b1(v5:mutbuf,v6:u64,v7:u64,v8:u64,v9:u64)
  v10:bool = compare.lt(v9,v8)
  branch v10 b2(v5,v6,v7,v8,v9) b3(v5)
block b2(v11:mutbuf,v12:u64,v13:u64,v14:u64,v15:u64)
  v21:u64 = const() {"value":8}
  v22:u64 = int.mul.wrap(v15,v21)
  v23:u64 = int.add.wrap(v12,v22)
  v24:u64 = int.add.wrap(v13,v22)
  v25:u64 = call(v11,v24) {"function":"qmodulec0_f41"}
  v26:u64 = call(v11,v23,v25) {"function":"qmodulec0_f40"}
  v27:u64 = const() {"value":1}
  v28:u64 = int.add.wrap(v15,v27)
  jump b1(v11,v12,v13,v14,v28)
block b3(v16:mutbuf)
  v29:u64 = const() {"value":0}
  ret(v29)
end
fn qmoduleg0_f43(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":8}
  v3:u64 = call(v0,v2) {"function":"qmodulec0_f42"}
  v4:u64 = call(v0,v3,v1) {"function":"qmodulec0_f40"}
  ret(v3)
end
fn qmoduleg0_f44(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":16}
  v4:u64 = call(v0,v3) {"function":"qmodulec0_f42"}
  v5:u64 = call(v0,v4,v1) {"function":"qmodulec0_f40"}
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v4,v6)
  v8:u64 = call(v0,v7,v2) {"function":"qmodulec0_f40"}
  ret(v4)
end
fn qmoduleg0_f45(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":4096}
  v3:u64 = const() {"value":448}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = call(v0,v4) {"function":"qmodulec0_f41"}
  v6:u64 = call(v0,v5,v1) {"function":"qmodulea0_f24"}
  v7:u64 = const() {"value":0}
  v8:bool = compare.eq(v6,v7)
  branch v8 b1(v0) b2(v0)
block b1(v9:mutbuf)
  v13:u64 = const() {"value":1000}
  v14:u64 = const() {"value":4096}
  v15:u64 = const() {"value":488}
  v16:u64 = int.add.wrap(v14,v15)
  v17:u64 = call(v9,v16) {"function":"qmodulec0_f41"}
  v18:u64 = int.add.wrap(v13,v17)
  v19:u64 = call(v9,v18) {"function":"qmodulea0_f7"}
  v20:u64 = const() {"value":0}
  ret(v20)
block b2(v11:mutbuf)
  v21:u64 = const() {"value":1}
  ret(v21)
end
fn qmoduleg0_f46(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = const() {"value":4096}
  v5:u64 = const() {"value":472}
  v6:u64 = int.add.wrap(v4,v5)
  v7:u64 = call(v0,v6,v1) {"function":"qmodulec0_f40"}
  v8:u64 = const() {"value":480}
  v9:u64 = int.add.wrap(v4,v8)
  v10:u64 = call(v0,v9,v2) {"function":"qmodulec0_f40"}
  v11:u64 = const() {"value":432}
  v12:u64 = int.add.wrap(v4,v11)
  v13:u64 = call(v0,v12) {"function":"qmodulec0_f41"}
  v14:u64 = const() {"value":8192}
  v15:u64 = call(v0,v13,v14) {"function":"qmodulea0_f23"}
  v16:u64 = call(v0,v15,v3) {"function":"qmodulea0_f8"}
  ret(v16)
end
fn qmoduleg0_f47(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":4096}
  v2:u64 = const() {"value":208}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = call(v0,v3) {"function":"qmodulec0_f41"}
  v5:u64 = const() {"value":480}
  v6:u64 = int.add.wrap(v1,v5)
  v7:u64 = call(v0,v6) {"function":"qmodulec0_f41"}
  v8:bool = compare.ne(v4,v7)
  branch v8 b1(v0) b2(v0)
block b1(v9:mutbuf)
  v11:u64 = const() {"value":24}
  v12:u64 = call(v9,v11) {"function":"qmodulea0_f7"}
  v13:u64 = const() {"value":0}
  ret(v13)
block b2(v10:mutbuf)
  v14:u64 = const() {"value":0}
  jump b3(v10,v14)
block b3(v15:mutbuf,v16:u64)
  v17:u64 = const() {"value":4096}
  v18:u64 = const() {"value":208}
  v19:u64 = int.add.wrap(v17,v18)
  v20:u64 = call(v15,v19) {"function":"qmodulec0_f41"}
  v21:bool = compare.lt(v16,v20)
  branch v21 b4(v15,v16) b5(v15)
block b4(v22:mutbuf,v23:u64)
  v26:u64 = const() {"value":4096}
  v27:u64 = const() {"value":200}
  v28:u64 = int.add.wrap(v26,v27)
  v29:u64 = call(v22,v28) {"function":"qmodulec0_f41"}
  v30:u64 = const() {"value":8}
  v31:u64 = int.mul.wrap(v23,v30)
  v32:u64 = int.add.wrap(v29,v31)
  v33:u64 = call(v22,v32) {"function":"qmodulec0_f41"}
  v34:u64 = const() {"value":472}
  v35:u64 = int.add.wrap(v26,v34)
  v36:u64 = call(v22,v35) {"function":"qmodulec0_f41"}
  v37:u64 = int.add.wrap(v36,v31)
  v38:u64 = call(v22,v37) {"function":"qmodulec0_f41"}
  v39:bool = compare.ne(v33,v38)
  branch v39 b6(v22) b7(v22,v23)
block b5(v24:mutbuf)
  v49:u64 = const() {"value":1}
  ret(v49)
block b6(v40:mutbuf)
  v44:u64 = const() {"value":24}
  v45:u64 = call(v40,v44) {"function":"qmodulea0_f7"}
  v46:u64 = const() {"value":0}
  ret(v46)
block b7(v42:mutbuf,v43:u64)
  v47:u64 = const() {"value":1}
  v48:u64 = int.add.wrap(v43,v47)
  jump b3(v42,v48)
end
fn qmoduleg0_f48(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0) {"function":"qmodulec0_f48"}
  v4:u64 = const() {"value":3}
  v5:u64 = call(v0,v4) {"function":"qmodulec0_f45"}
  v6:u64 = call(v0,v3,v5) {"function":"qmodulec0_f50"}
  v7:u64 = call(v0,v3,v1) {"function":"qmodulec0_f50"}
  v8:u64 = call(v0,v3,v4,v2) {"function":"qmoduleg0_f50"}
  ret(v8)
end
fn qmoduleg0_f49(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = call(v0) {"function":"qmodulec0_f48"}
  v5:u64 = const() {"value":4}
  v6:u64 = call(v0,v5) {"function":"qmodulec0_f45"}
  v7:u64 = call(v0,v4,v6) {"function":"qmodulec0_f50"}
  v8:u64 = call(v0,v1) {"function":"qmodulec0_f45"}
  v9:u64 = call(v0,v4,v8) {"function":"qmodulec0_f50"}
  v10:u64 = call(v0,v4,v2) {"function":"qmodulec0_f50"}
  v11:u64 = call(v0,v4,v5,v3) {"function":"qmoduleg0_f50"}
  ret(v11)
end
fn qmoduleg0_f50(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = const() {"value":4096}
  v5:u64 = const() {"value":312}
  v6:u64 = int.add.wrap(v4,v5)
  v7:u64 = call(v0,v6,v2) {"function":"qmodulec0_f40"}
  v8:u64 = const() {"value":88}
  v9:u64 = int.add.wrap(v4,v8)
  v10:u64 = call(v0,v9) {"function":"qmodulec0_f41"}
  v11:u64 = const() {"value":1}
  v12:u64 = int.add.wrap(v10,v11)
  v13:u64 = call(v0,v9,v12) {"function":"qmodulec0_f40"}
  v14:u64 = const() {"value":120}
  v15:u64 = int.add.wrap(v4,v14)
  v16:u64 = call(v0,v15,v3) {"function":"qmodulec0_f40"}
  v17:u64 = call(v0,v1,v2) {"function":"qmodulec0_f51"}
  v18:u64 = const() {"value":2}
  ret(v18)
end
fn qmoduleg0_f51(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0) {"function":"qmodulea0_f50"}
  v4:u64 = const() {"value":3}
  v5:u64 = call(v0,v4) {"function":"qmodulea0_f36"}
  v6:u64 = call(v0,v3,v5,v1) {"function":"qmodulea0_f53"}
  v7:u64 = const() {"value":16}
  v8:u64 = call(v0,v7) {"function":"qmodulea0_f36"}
  v9:u64 = call(v0,v2) {"function":"qmodulea0_f37"}
  v10:u64 = call(v0,v3,v8,v9) {"function":"qmodulea0_f53"}
  ret(v3)
end
fn qmoduleg0_f52(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64)
  v5:u64 = call(v0) {"function":"qmodulea0_f50"}
  v6:u64 = const() {"value":12}
  v7:u64 = call(v0,v6) {"function":"qmodulea0_f36"}
  v8:u64 = call(v0,v5,v7,v1) {"function":"qmodulea0_f53"}
  v9:u64 = const() {"value":13}
  v10:u64 = call(v0,v9) {"function":"qmodulea0_f36"}
  v11:u64 = call(v0,v5,v10,v2) {"function":"qmodulea0_f53"}
  v12:u64 = const() {"value":14}
  v13:u64 = call(v0,v12) {"function":"qmodulea0_f36"}
  v14:u64 = call(v0,v5,v13,v3) {"function":"qmodulea0_f53"}
  v15:u64 = const() {"value":15}
  v16:u64 = call(v0,v15) {"function":"qmodulea0_f36"}
  v17:u64 = call(v0,v5,v16,v4) {"function":"qmodulea0_f53"}
  v18:u64 = const() {"value":4096}
  v19:u64 = const() {"value":408}
  v20:u64 = int.add.wrap(v18,v19)
  v21:u64 = call(v0,v20) {"function":"qmodulec0_f41"}
  v22:u64 = call(v0,v21,v5) {"function":"qmodulec0_f50"}
  ret(v5)
end
fn qmoduleg0_f53(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64)
  v6:u64 = call(v0) {"function":"qmodulec0_f48"}
  v7:u64 = call(v0,v6,v2,v3) {"function":"qmoduleg0_f98"}
  v8:u64 = call(v0) {"function":"qmodulec0_f48"}
  v9:u64 = const() {"value":0}
  v10:bool = compare.ne(v4,v9)
  branch v10 b1(v0,v1,v4,v5,v6,v8) b3(v0,v1,v6,v8)
block b1(v11:mutbuf,v12:u64,v15:u64,v16:u64,v17:u64,v18:u64)
  v27:u64 = call(v11,v15,v16) {"function":"qmoduleg0_f51"}
  v28:u64 = call(v11,v18,v27) {"function":"qmodulec0_f50"}
  jump b3(v11,v12,v17,v18)
block b3(v29:mutbuf,v30:u64,v35:u64,v36:u64)
  v37:u64 = call(v29,v30) {"function":"qmodulea0_f36"}
  v38:u64 = call(v29) {"function":"qmodulea0_f50"}
  v39:u64 = call(v29,v37,v35,v36,v38) {"function":"qmoduleg0_f52"}
  ret(v39)
end
fn qmoduleg0_f54(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0) {"function":"qmodulea0_f12"}
  v4:u64 = const() {"value":0}
  v5:bool = compare.eq(v3,v4)
  branch v5 b1(v0) b2(v0,v1,v2,v3)
block b1(v6:mutbuf)
  v14:u64 = const() {"value":0}
  ret(v14)
block b2(v10:mutbuf,v11:u64,v12:u64,v13:u64)
  v15:u64 = call(v10) {"function":"qmodulec0_f48"}
  v16:u64 = call(v10,v13,v11) {"function":"qmoduleg0_f51"}
  v17:u64 = call(v10,v15,v16) {"function":"qmodulec0_f50"}
  v18:u64 = call(v10) {"function":"qmodulea0_f50"}
  v19:u64 = const() {"value":23}
  v20:u64 = call(v10,v19) {"function":"qmodulea0_f36"}
  v21:u64 = call(v10,v18,v20,v12) {"function":"qmodulea0_f53"}
  v22:u64 = const() {"value":65}
  v23:u64 = call(v10,v22) {"function":"qmodulea0_f36"}
  v24:u64 = call(v10) {"function":"qmodulec0_f48"}
  v25:u64 = call(v10,v23,v24,v15,v18) {"function":"qmoduleg0_f52"}
  ret(v13)
end
fn qmoduleg0_f55(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":13}
  v3:bool = compare.eq(v1,v2)
  branch v3 b1(v0) b2(v0,v1)
block b1(v4:mutbuf)
  v8:u64 = const() {"value":12}
  v9:u64 = const() {"value":0}
  v10:u64 = call(v4,v9) {"function":"qmodulec0_f45"}
  v11:u64 = call(v4,v8,v10) {"function":"qmoduleg0_f54"}
  v12:bool = compare.eq(v11,v9)
  branch v12 b3(v4) b4(v4,v11)
block b2(v6:mutbuf,v7:u64)
  v59:u64 = const() {"value":16}
  v60:bool = compare.eq(v7,v59)
  branch v60 b9(v6) b10(v6,v7)
block b3(v13:mutbuf)
  v19:u64 = const() {"value":0}
  ret(v19)
block b4(v16:mutbuf,v18:u64)
  v20:u64 = call(v16) {"function":"qmodulea0_f12"}
  v21:u64 = const() {"value":0}
  v22:bool = compare.eq(v20,v21)
  branch v22 b5(v16) b6(v16,v18,v20)
block b5(v23:mutbuf)
  v31:u64 = const() {"value":0}
  ret(v31)
block b6(v27:mutbuf,v29:u64,v30:u64)
  v32:u64 = call(v27) {"function":"qmodulea0_f12"}
  v33:u64 = const() {"value":0}
  v34:bool = compare.eq(v32,v33)
  branch v34 b7(v27) b8(v27,v29,v30,v32)
block b7(v35:mutbuf)
  v45:u64 = const() {"value":0}
  ret(v45)
block b8(v40:mutbuf,v42:u64,v43:u64,v44:u64)
  v46:u64 = call(v40) {"function":"qmodulec0_f48"}
  v47:u64 = call(v40,v46,v42) {"function":"qmodulec0_f50"}
  v48:u64 = call(v40) {"function":"qmodulec0_f48"}
  v49:u64 = const() {"value":13}
  v50:u64 = call(v40,v43,v49) {"function":"qmoduleg0_f51"}
  v51:u64 = call(v40,v48,v50) {"function":"qmodulec0_f50"}
  v52:u64 = const() {"value":1}
  v53:u64 = call(v40,v44,v52) {"function":"qmoduleg0_f51"}
  v54:u64 = call(v40,v48,v53) {"function":"qmodulec0_f50"}
  v55:u64 = const() {"value":71}
  v56:u64 = call(v40,v55) {"function":"qmodulea0_f36"}
  v57:u64 = call(v40) {"function":"qmodulea0_f50"}
  v58:u64 = call(v40,v56,v46,v48,v57) {"function":"qmoduleg0_f52"}
  ret(v43)
block b9(v61:mutbuf)
  v65:u64 = call(v61) {"function":"qmodulea0_f12"}
  v66:u64 = const() {"value":0}
  v67:bool = compare.eq(v65,v66)
  branch v67 b11(v61) b12(v61,v65)
block b10(v63:mutbuf,v64:u64)
  v79:u64 = const() {"value":14}
  v80:bool = compare.eq(v64,v79)
  v81:u64 = const() {"value":15}
  v82:bool = compare.eq(v64,v81)
  v83:bool = bool.or(v80,v82)
  branch v83 b13(v63) b14(v63,v64)
block b11(v68:mutbuf)
  v74:u64 = const() {"value":0}
  ret(v74)
block b12(v71:mutbuf,v73:u64)
  v75:u64 = const() {"value":72}
  v76:u64 = const() {"value":0}
  v77:u64 = const() {"value":16}
  v78:u64 = call(v71,v75,v76,v76,v73,v77) {"function":"qmoduleg0_f53"}
  ret(v73)
block b13(v84:mutbuf)
  v88:u64 = const() {"value":64}
  v89:u64 = call(v84,v88) {"function":"qmodulea0_f7"}
  v90:u64 = const() {"value":0}
  ret(v90)
block b14(v86:mutbuf,v87:u64)
  v91:u64 = const() {"value":0}
  v92:u64 = call(v86,v91) {"function":"qmodulec0_f45"}
  v93:u64 = const() {"value":1}
  v94:bool = compare.eq(v87,v93)
  branch v94 b15(v86,v87) b16(v86,v87,v92)
block b15(v95:mutbuf,v96:u64)
  v101:u64 = const() {"value":0}
  v102:u64 = call(v95,v101) {"function":"qmodulec0_f46"}
  jump b20(v95,v96,v102)
block b16(v98:mutbuf,v99:u64,v100:u64)
  v103:u64 = const() {"value":2}
  v104:bool = compare.eq(v99,v103)
  branch v104 b17(v98,v99) b20(v98,v99,v100)
block b17(v105:mutbuf,v106:u64)
  v111:u64 = call(v105) {"function":"qmodulec0_f47"}
  jump b20(v105,v106,v111)
block b20(v115:mutbuf,v116:u64,v117:u64)
  v118:u64 = call(v115,v116,v117) {"function":"qmoduleg0_f54"}
  ret(v118)
end
fn qmoduleg0_f56(v0:readbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = call(v0,v3) {"function":"qmoduleg0_f29"}
  v5:u64 = const() {"value":8}
  v6:u64 = int.mul.wrap(v4,v5)
  v7:u64 = call(v1,v6) {"function":"qmodulec0_f42"}
  v8:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4,v7,v8)
block b1(v9:readbuf,v10:mutbuf,v11:u64,v12:u64,v13:u64,v14:u64,v15:u64)
  v16:bool = compare.lt(v15,v13)
  branch v16 b2(v9,v10,v11,v12,v13,v14,v15) b3(v9,v10,v14)
block b2(v17:readbuf,v18:mutbuf,v19:u64,v20:u64,v21:u64,v22:u64,v23:u64)
  v31:u64 = call(v20) {"function":"qmodulec0_f17"}
  v32:u64 = const() {"value":160}
  v33:u64 = int.add.wrap(v31,v32)
  v34:u64 = const() {"value":8}
  v35:u64 = int.mul.wrap(v23,v34)
  v36:u64 = int.add.wrap(v33,v35)
  v37:u64 = call(v17,v36) {"function":"qmodulec0_f39"}
  v38:u64 = int.add.wrap(v19,v35)
  v39:u64 = call(v18,v38) {"function":"qmodulec0_f41"}
  v40:u64 = const() {"value":13}
  v41:bool = compare.eq(v37,v40)
  v42:u64 = const() {"value":16}
  v43:bool = compare.eq(v37,v42)
  v44:bool = bool.or(v41,v43)
  branch v44 b4(v17,v18,v19,v20,v21,v22,v23,v37) b8(v17,v18,v19,v20,v21,v22,v23,v39)
block b3(v24:readbuf,v25:mutbuf,v29:u64)
  ret(v29)
block b4(v45:readbuf,v46:mutbuf,v47:u64,v48:u64,v49:u64,v50:u64,v51:u64,v52:u64)
  v63:u64 = call(v46) {"function":"qmodulea0_f12"}
  v64:u64 = const() {"value":0}
  v65:bool = compare.eq(v63,v64)
  branch v65 b6(v45,v46) b7(v45,v46,v47,v48,v49,v50,v51,v52,v63)
block b6(v66:readbuf,v67:mutbuf)
  v84:u64 = const() {"value":0}
  ret(v84)
block b7(v75:readbuf,v76:mutbuf,v77:u64,v78:u64,v79:u64,v80:u64,v81:u64,v82:u64,v83:u64)
  v85:u64 = const() {"value":66}
  v86:u64 = const() {"value":8}
  v87:u64 = int.mul.wrap(v81,v86)
  v88:u64 = int.add.wrap(v77,v87)
  v89:u64 = const() {"value":1}
  v90:u64 = call(v76,v85,v88,v89,v83,v82) {"function":"qmoduleg0_f53"}
  jump b8(v75,v76,v77,v78,v79,v80,v81,v83)
block b8(v91:readbuf,v92:mutbuf,v93:u64,v94:u64,v95:u64,v96:u64,v97:u64,v99:u64)
  v100:u64 = const() {"value":8}
  v101:u64 = int.mul.wrap(v97,v100)
  v102:u64 = int.add.wrap(v96,v101)
  v103:u64 = call(v92,v102,v99) {"function":"qmodulec0_f40"}
  v104:u64 = const() {"value":1}
  v105:u64 = int.add.wrap(v97,v104)
  jump b1(v91,v92,v93,v94,v95,v96,v105)
end
fn qmoduleg0_f57(v0:readbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = call(v2) {"function":"qmodulec0_f17"}
  v5:u64 = const() {"value":0}
  jump b1(v0,v1,v3,v4,v5)
block b1(v6:readbuf,v7:mutbuf,v9:u64,v10:u64,v11:u64)
  v12:u64 = const() {"value":4256}
  v13:u64 = int.add.wrap(v10,v12)
  v14:u64 = call(v6,v13) {"function":"qmodulec0_f39"}
  v15:bool = compare.lt(v11,v14)
  branch v15 b2(v6,v7,v9,v10,v11) b3(v6,v7)
block b2(v16:readbuf,v17:mutbuf,v19:u64,v20:u64,v21:u64)
  v28:u64 = const() {"value":4264}
  v29:u64 = int.add.wrap(v20,v28)
  v30:u64 = const() {"value":16}
  v31:u64 = int.mul.wrap(v21,v30)
  v32:u64 = int.add.wrap(v29,v31)
  v33:u64 = call(v16,v32) {"function":"qmodulec0_f39"}
  v34:u64 = call(v16,v17,v33,v19) {"function":"qmoduleg0_f33"}
  v35:u64 = const() {"value":0}
  v36:bool = compare.ne(v34,v35)
  branch v36 b4(v16,v17,v21) b5(v16,v17,v19,v20,v21)
block b3(v22:readbuf,v23:mutbuf)
  v55:u64 = const() {"value":0}
  ret(v55)
block b4(v37:readbuf,v38:mutbuf,v42:u64)
  v51:u64 = const() {"value":1}
  v52:u64 = int.add.wrap(v42,v51)
  ret(v52)
block b5(v44:readbuf,v45:mutbuf,v47:u64,v48:u64,v49:u64)
  v53:u64 = const() {"value":1}
  v54:u64 = int.add.wrap(v49,v53)
  jump b1(v44,v45,v47,v48,v54)
end
fn qmoduleg0_f58(v0:readbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = call(v1,v3) {"function":"qmodulec0_f29"}
  v5:u64 = const() {"value":0}
  v6:bool = compare.ne(v4,v5)
  branch v6 b1(v0,v1,v4) b2(v0,v1,v2,v3)
block b1(v7:readbuf,v8:mutbuf,v11:u64)
  v17:u64 = const() {"value":2}
  v18:bool = compare.eq(v11,v17)
  v19:u64 = const() {"value":26}
  v20:u64 = const() {"value":25}
  v21:u64 = select(v18,v19,v20)
  v22:u64 = call(v8,v21) {"function":"qmodulea0_f7"}
  v23:u64 = const() {"value":0}
  ret(v23)
block b2(v12:readbuf,v13:mutbuf,v14:u64,v15:u64)
  v24:u64 = const() {"value":8}
  v25:u64 = int.add.wrap(v14,v24)
  v26:u64 = call(v13,v25) {"function":"qmodulec0_f41"}
  v27:u64 = call(v12,v26) {"function":"qmoduleg0_f28"}
  v28:u64 = const() {"value":1}
  v29:bool = compare.ne(v27,v28)
  v30:u64 = const() {"value":4}
  v31:bool = compare.ne(v27,v30)
  v32:bool = bool.and(v29,v31)
  branch v32 b3(v12,v13) b4(v12,v13,v15,v26,v27)
block b3(v33:readbuf,v34:mutbuf)
  v47:u64 = const() {"value":27}
  v48:u64 = call(v34,v47) {"function":"qmodulea0_f7"}
  v49:u64 = const() {"value":0}
  ret(v49)
block b4(v40:readbuf,v41:mutbuf,v43:u64,v45:u64,v46:u64)
  v50:u64 = const() {"value":4}
  v51:bool = compare.eq(v46,v50)
  v52:u64 = const() {"value":1}
  v53:u64 = const() {"value":0}
  v54:u64 = select(v51,v52,v53)
  v55:u64 = call(v45) {"function":"qmodulec0_f17"}
  jump b5(v40,v41,v43,v46,v54,v55,v53)
block b5(v56:readbuf,v57:mutbuf,v59:u64,v62:u64,v63:u64,v64:u64,v65:u64)
  v66:u64 = const() {"value":4256}
  v67:u64 = int.add.wrap(v64,v66)
  v68:u64 = call(v56,v67) {"function":"qmodulec0_f39"}
  v69:bool = compare.lt(v65,v68)
  branch v69 b6(v56,v57,v59,v62,v63,v64,v65) b7(v56,v57,v59,v62,v64)
block b6(v70:readbuf,v71:mutbuf,v73:u64,v76:u64,v77:u64,v78:u64,v79:u64)
  v90:u64 = const() {"value":4264}
  v91:u64 = int.add.wrap(v78,v90)
  v92:u64 = const() {"value":16}
  v93:u64 = int.mul.wrap(v79,v92)
  v94:u64 = int.add.wrap(v91,v93)
  v95:u64 = const() {"value":8}
  v96:u64 = int.add.wrap(v94,v95)
  v97:u64 = call(v70,v96) {"function":"qmodulec0_f39"}
  v98:u64 = call(v70,v94) {"function":"qmodulec0_f39"}
  v99:u64 = call(v70,v71,v98,v73) {"function":"qmoduleg0_f33"}
  v100:u64 = const() {"value":0}
  v101:bool = compare.ne(v99,v100)
  branch v101 b8(v70,v71,v77,v97) b9(v70,v71,v73,v76,v77,v78,v79,v97)
block b7(v80:readbuf,v81:mutbuf,v83:u64,v86:u64,v88:u64)
  v138:u64 = const() {"value":4}
  v139:bool = compare.eq(v86,v138)
  branch v139 b10(v80,v81,v83,v88) b14(v80,v81)
block b8(v102:readbuf,v103:mutbuf,v109:u64,v113:u64)
  v126:u64 = const() {"value":4096}
  v127:u64 = const() {"value":600}
  v128:u64 = int.add.wrap(v126,v127)
  v129:u64 = call(v103,v128,v109) {"function":"qmodulec0_f40"}
  v130:u64 = const() {"value":608}
  v131:u64 = int.add.wrap(v126,v130)
  v132:u64 = call(v103,v131,v113) {"function":"qmodulec0_f40"}
  v133:u64 = const() {"value":1}
  ret(v133)
block b9(v114:readbuf,v115:mutbuf,v117:u64,v120:u64,v121:u64,v122:u64,v123:u64,v125:u64)
  v134:u64 = call(v114,v125) {"function":"qmoduleg0_f29"}
  v135:u64 = int.add.wrap(v121,v134)
  v136:u64 = const() {"value":1}
  v137:u64 = int.add.wrap(v123,v136)
  jump b5(v114,v115,v117,v120,v135,v122,v137)
block b10(v140:readbuf,v141:mutbuf,v143:u64,v148:u64)
  v160:u64 = const() {"value":37864}
  v161:u64 = int.add.wrap(v148,v160)
  v162:u64 = call(v140,v161) {"function":"qmodulec0_f39"}
  v163:u64 = call(v140,v141,v162,v143) {"function":"qmoduleg0_f57"}
  v164:u64 = const() {"value":0}
  v165:bool = compare.ne(v163,v164)
  branch v165 b12(v140,v141) b14(v140,v141)
block b12(v166:readbuf,v167:mutbuf)
  v186:u64 = const() {"value":28}
  v187:u64 = call(v167,v186) {"function":"qmodulea0_f7"}
  v188:u64 = const() {"value":0}
  ret(v188)
block b14(v189:readbuf,v190:mutbuf)
  v199:u64 = const() {"value":29}
  v200:u64 = call(v190,v199) {"function":"qmodulea0_f7"}
  v201:u64 = const() {"value":0}
  ret(v201)
end
fn qmoduleg0_f59(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = call(v2) {"function":"qmodulec0_f17"}
  v4:u64 = const() {"value":4256}
  v5:u64 = int.add.wrap(v3,v4)
  v6:u64 = call(v0,v5) {"function":"qmodulec0_f39"}
  v7:u64 = const() {"value":8}
  v8:u64 = int.mul.wrap(v6,v7)
  v9:u64 = call(v1,v8) {"function":"qmodulec0_f42"}
  v10:u64 = const() {"value":0}
  jump b1(v0,v1,v3,v6,v9,v10)
block b1(v11:readbuf,v12:mutbuf,v14:u64,v15:u64,v16:u64,v17:u64)
  v18:bool = compare.lt(v17,v15)
  branch v18 b2(v11,v12,v14,v15,v16,v17) b3(v11,v12,v16)
block b2(v19:readbuf,v20:mutbuf,v22:u64,v23:u64,v24:u64,v25:u64)
  v33:u64 = const() {"value":8}
  v34:u64 = int.mul.wrap(v25,v33)
  v35:u64 = int.add.wrap(v24,v34)
  v36:u64 = const() {"value":4272}
  v37:u64 = int.add.wrap(v22,v36)
  v38:u64 = const() {"value":16}
  v39:u64 = int.mul.wrap(v25,v38)
  v40:u64 = int.add.wrap(v37,v39)
  v41:u64 = call(v19,v40) {"function":"qmodulec0_f39"}
  v42:u64 = call(v20,v35,v41) {"function":"qmodulec0_f40"}
  v43:u64 = const() {"value":1}
  v44:u64 = int.add.wrap(v25,v43)
  jump b1(v19,v20,v22,v23,v24,v44)
block b3(v26:readbuf,v27:mutbuf,v31:u64)
  ret(v31)
end
fn qmoduleg0_f60(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:u64 = call(v1) {"function":"qmodulec0_f17"}
  v4:u64 = call(v2) {"function":"qmodulec0_f17"}
  v5:u64 = const() {"value":4256}
  v6:u64 = int.add.wrap(v3,v5)
  v7:u64 = call(v0,v6) {"function":"qmodulec0_f39"}
  v8:u64 = int.add.wrap(v4,v5)
  v9:u64 = call(v0,v8) {"function":"qmodulec0_f39"}
  v10:bool = compare.ne(v7,v9)
  branch v10 b1(v0) b2(v0,v3,v4)
block b1(v11:readbuf)
  v21:u64 = const() {"value":0}
  ret(v21)
block b2(v16:readbuf,v19:u64,v20:u64)
  v22:u64 = const() {"value":0}
  jump b3(v16,v19,v20,v22)
block b3(v23:readbuf,v26:u64,v27:u64,v28:u64)
  v29:u64 = const() {"value":4256}
  v30:u64 = int.add.wrap(v26,v29)
  v31:u64 = call(v23,v30) {"function":"qmodulec0_f39"}
  v32:bool = compare.lt(v28,v31)
  branch v32 b4(v23,v26,v27,v28) b5(v23)
block b4(v33:readbuf,v36:u64,v37:u64,v38:u64)
  v45:u64 = const() {"value":4264}
  v46:u64 = int.add.wrap(v36,v45)
  v47:u64 = const() {"value":16}
  v48:u64 = int.mul.wrap(v38,v47)
  v49:u64 = int.add.wrap(v46,v48)
  v50:u64 = call(v33,v49) {"function":"qmodulec0_f39"}
  v51:u64 = int.add.wrap(v37,v45)
  v52:u64 = int.add.wrap(v51,v48)
  v53:u64 = call(v33,v52) {"function":"qmodulec0_f39"}
  v54:bool = compare.ne(v50,v53)
  branch v54 b7(v33,v36,v37,v38,v54) b6(v33,v36,v37,v38)
block b5(v39:readbuf)
  v94:u64 = const() {"value":1}
  ret(v94)
block b6(v55:readbuf,v58:u64,v59:u64,v60:u64)
  v69:u64 = const() {"value":4272}
  v70:u64 = int.add.wrap(v58,v69)
  v71:u64 = const() {"value":16}
  v72:u64 = int.mul.wrap(v60,v71)
  v73:u64 = int.add.wrap(v70,v72)
  v74:u64 = call(v55,v73) {"function":"qmodulec0_f39"}
  v75:u64 = int.add.wrap(v59,v69)
  v76:u64 = int.add.wrap(v75,v72)
  v77:u64 = call(v55,v76) {"function":"qmodulec0_f39"}
  v78:bool = compare.ne(v74,v77)
  jump b7(v55,v58,v59,v60,v78)
block b7(v62:readbuf,v65:u64,v66:u64,v67:u64,v68:bool)
  branch v68 b8(v62) b9(v62,v65,v66,v67)
block b8(v79:readbuf)
  v91:u64 = const() {"value":0}
  ret(v91)
block b9(v85:readbuf,v88:u64,v89:u64,v90:u64)
  v92:u64 = const() {"value":1}
  v93:u64 = int.add.wrap(v90,v92)
  jump b3(v85,v88,v89,v93)
end
fn qmoduleg0_f84(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":12}
  v3:u64 = const() {"value":7074702507303462258}
  v4:u64 = const() {"value":1852401509}
  v5:u64 = const() {"value":0}
  v6:u64 = call(v0,v1,v2,v3,v4,v5) {"function":"qmodulec0_f26"}
  v7:bool = compare.ne(v6,v5)
  branch v7 b1(v0) b2(v0,v1)
block b1(v8:mutbuf)
  v12:u64 = const() {"value":1}
  ret(v12)
block b2(v10:mutbuf,v11:u64)
  v13:u64 = const() {"value":11}
  v14:u64 = const() {"value":8371739199986165106}
  v15:u64 = const() {"value":6646625}
  v16:u64 = const() {"value":0}
  v17:u64 = call(v10,v11,v13,v14,v15,v16) {"function":"qmodulec0_f26"}
  v18:bool = compare.ne(v17,v16)
  branch v18 b3(v10) b4(v10,v11)
block b3(v19:mutbuf)
  v23:u64 = const() {"value":2}
  ret(v23)
block b4(v21:mutbuf,v22:u64)
  v24:u64 = const() {"value":13}
  v25:u64 = const() {"value":7579105665568957810}
  v26:u64 = const() {"value":500135457646}
  v27:u64 = const() {"value":0}
  v28:u64 = call(v21,v22,v24,v25,v26,v27) {"function":"qmodulec0_f26"}
  v29:bool = compare.ne(v28,v27)
  branch v29 b5(v21) b6(v21,v22)
block b5(v30:mutbuf)
  v34:u64 = const() {"value":3}
  ret(v34)
block b6(v32:mutbuf,v33:u64)
  v35:u64 = const() {"value":13}
  v36:u64 = const() {"value":7362932883455174002}
  v37:u64 = const() {"value":448612888169}
  v38:u64 = const() {"value":0}
  v39:u64 = call(v32,v33,v35,v36,v37,v38) {"function":"qmodulec0_f26"}
  v40:bool = compare.ne(v39,v38)
  branch v40 b7(v32) b8(v32,v33)
block b7(v41:mutbuf)
  v45:u64 = const() {"value":4}
  ret(v45)
block b8(v43:mutbuf,v44:u64)
  v46:u64 = const() {"value":14}
  v47:u64 = const() {"value":7002644913265534322}
  v48:u64 = const() {"value":121424705380706}
  v49:u64 = const() {"value":0}
  v50:u64 = call(v43,v44,v46,v47,v48,v49) {"function":"qmodulec0_f26"}
  v51:bool = compare.ne(v50,v49)
  branch v51 b9(v43) b10(v43,v44)
block b9(v52:mutbuf)
  v56:u64 = const() {"value":5}
  ret(v56)
block b10(v54:mutbuf,v55:u64)
  v57:u64 = const() {"value":11}
  v58:u64 = const() {"value":7867336041720669554}
  v59:u64 = const() {"value":6646625}
  v60:u64 = const() {"value":0}
  v61:u64 = call(v54,v55,v57,v58,v59,v60) {"function":"qmodulec0_f26"}
  v62:bool = compare.ne(v61,v60)
  branch v62 b11(v54) b12(v54,v55)
block b11(v63:mutbuf)
  v67:u64 = const() {"value":6}
  ret(v67)
block b12(v65:mutbuf,v66:u64)
  v68:u64 = const() {"value":13}
  v69:u64 = const() {"value":8443796794024093042}
  v70:u64 = const() {"value":461228830830}
  v71:u64 = const() {"value":0}
  v72:u64 = call(v65,v66,v68,v69,v70,v71) {"function":"qmodulec0_f26"}
  v73:bool = compare.ne(v72,v71)
  branch v73 b13(v65) b14(v65,v66)
block b13(v74:mutbuf)
  v78:u64 = const() {"value":7}
  ret(v78)
block b14(v76:mutbuf,v77:u64)
  v79:u64 = const() {"value":10}
  v80:u64 = const() {"value":7434990477493101938}
  v81:u64 = const() {"value":29797}
  v82:u64 = const() {"value":0}
  v83:u64 = call(v76,v77,v79,v80,v81,v82) {"function":"qmodulec0_f26"}
  v84:bool = compare.ne(v83,v82)
  branch v84 b15(v76) b16(v76,v77)
block b15(v85:mutbuf)
  v89:u64 = const() {"value":8}
  ret(v89)
block b16(v87:mutbuf,v88:u64)
  v90:u64 = const() {"value":13}
  v91:u64 = const() {"value":7074702507303462258}
  v92:u64 = const() {"value":512970879599}
  v93:u64 = const() {"value":0}
  v94:u64 = call(v87,v88,v90,v91,v92,v93) {"function":"qmodulec0_f26"}
  v95:bool = compare.ne(v94,v93)
  branch v95 b17(v87) b18(v87,v88)
block b17(v96:mutbuf)
  v100:u64 = const() {"value":9}
  ret(v100)
block b18(v98:mutbuf,v99:u64)
  v101:u64 = const() {"value":9}
  v102:u64 = const() {"value":7737585680971558501}
  v103:u64 = const() {"value":101}
  v104:u64 = const() {"value":0}
  v105:u64 = call(v98,v99,v101,v102,v103,v104) {"function":"qmodulec0_f26"}
  v106:bool = compare.ne(v105,v104)
  branch v106 b19(v98) b20(v98,v99)
block b19(v107:mutbuf)
  v111:u64 = const() {"value":10}
  ret(v111)
block b20(v109:mutbuf,v110:u64)
  v112:u64 = const() {"value":8}
  v113:u64 = const() {"value":7449363001401241189}
  v114:u64 = const() {"value":0}
  v115:u64 = call(v109,v110,v112,v113,v114,v114) {"function":"qmodulec0_f26"}
  v116:bool = compare.ne(v115,v114)
  branch v116 b21(v109) b22(v109,v110)
block b21(v117:mutbuf)
  v121:u64 = const() {"value":11}
  ret(v121)
block b22(v119:mutbuf,v120:u64)
  v122:u64 = const() {"value":11}
  v123:u64 = const() {"value":7310014196198105460}
  v124:u64 = const() {"value":6648929}
  v125:u64 = const() {"value":0}
  v126:u64 = call(v119,v120,v122,v123,v124,v125) {"function":"qmodulec0_f26"}
  v127:bool = compare.ne(v126,v125)
  branch v127 b23(v119) b24(v119,v120)
block b23(v128:mutbuf)
  v132:u64 = const() {"value":12}
  ret(v132)
block b24(v130:mutbuf,v131:u64)
  v133:u64 = const() {"value":10}
  v134:u64 = const() {"value":7022364362185859444}
  v135:u64 = const() {"value":25972}
  v136:u64 = const() {"value":0}
  v137:u64 = call(v130,v131,v133,v134,v135,v136) {"function":"qmodulec0_f26"}
  v138:bool = compare.ne(v137,v136)
  branch v138 b25(v130) b26(v130,v131)
block b25(v139:mutbuf)
  v143:u64 = const() {"value":13}
  ret(v143)
block b26(v141:mutbuf,v142:u64)
  v144:u64 = const() {"value":10}
  v145:u64 = const() {"value":7022364362185859444}
  v146:u64 = const() {"value":29810}
  v147:u64 = const() {"value":0}
  v148:u64 = call(v141,v142,v144,v145,v146,v147) {"function":"qmodulec0_f26"}
  v149:bool = compare.ne(v148,v147)
  branch v149 b27(v141) b28(v141,v142)
block b27(v150:mutbuf)
  v154:u64 = const() {"value":14}
  ret(v154)
block b28(v152:mutbuf,v153:u64)
  v155:u64 = const() {"value":9}
  v156:u64 = const() {"value":7813587223184630132}
  v157:u64 = const() {"value":108}
  v158:u64 = const() {"value":0}
  v159:u64 = call(v152,v153,v155,v156,v157,v158) {"function":"qmodulec0_f26"}
  v160:bool = compare.ne(v159,v158)
  branch v160 b29(v152) b30(v152,v153)
block b29(v161:mutbuf)
  v165:u64 = const() {"value":15}
  ret(v165)
block b30(v163:mutbuf,v164:u64)
  v166:u64 = const() {"value":11}
  v167:u64 = const() {"value":7953747467935375732}
  v168:u64 = const() {"value":7103843}
  v169:u64 = const() {"value":0}
  v170:u64 = call(v163,v164,v166,v167,v168,v169) {"function":"qmodulec0_f26"}
  v171:bool = compare.ne(v170,v169)
  branch v171 b31(v163) b32(v163,v164)
block b31(v172:mutbuf)
  v176:u64 = const() {"value":16}
  ret(v176)
block b32(v174:mutbuf,v175:u64)
  v177:u64 = const() {"value":9}
  v178:u64 = const() {"value":7597407844001079668}
  v179:u64 = const() {"value":110}
  v180:u64 = const() {"value":0}
  v181:u64 = call(v174,v175,v177,v178,v179,v180) {"function":"qmodulec0_f26"}
  v182:bool = compare.ne(v181,v180)
  branch v182 b33(v174) b34(v174,v175)
block b33(v183:mutbuf)
  v187:u64 = const() {"value":17}
  ret(v187)
block b34(v185:mutbuf,v186:u64)
  v188:u64 = const() {"value":10}
  v189:u64 = const() {"value":8028901286717120884}
  v190:u64 = const() {"value":25971}
  v191:u64 = const() {"value":0}
  v192:u64 = call(v185,v186,v188,v189,v190,v191) {"function":"qmodulec0_f26"}
  v193:bool = compare.ne(v192,v191)
  branch v193 b35(v185) b36(v185,v186)
block b35(v194:mutbuf)
  v198:u64 = const() {"value":18}
  ret(v198)
block b36(v196:mutbuf,v197:u64)
  v199:u64 = const() {"value":4}
  v200:u64 = const() {"value":1819042147}
  v201:u64 = const() {"value":0}
  v202:u64 = call(v196,v197,v199,v200,v201,v201) {"function":"qmodulec0_f26"}
  v203:bool = compare.ne(v202,v201)
  v204:u64 = const() {"value":19}
  v205:u64 = select(v203,v204,v201)
  ret(v205)
end
fn qmoduleg0_f98(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = const() {"value":1}
  v5:u64 = call(v0,v1,v4,v2,v3) {"function":"qmodulec0_f49"}
  ret(v5)
end
fn qj0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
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
  v28:u64 = call(v21,v27) {"function":"qmodulec0_f41"}
  v29:u64 = const() {"value":3544424502391818568}
  v30:bool = compare.ne(v28,v29)
  jump b4(v19,v20,v21,v30)
block b4(v23:readbuf,v24:mutbuf,v25:mutbuf,v26:bool)
  branch v26 b6(v23,v24,v25,v26) b5(v23,v24,v25)
block b5(v31:readbuf,v32:mutbuf,v33:mutbuf)
  v39:u64 = const() {"value":4096}
  v40:u64 = const() {"value":96}
  v41:u64 = int.add.wrap(v39,v40)
  v42:u64 = call(v33,v41) {"function":"qmodulec0_f41"}
  v43:u64 = const() {"value":0}
  v44:bool = compare.ne(v42,v43)
  jump b6(v31,v32,v33,v44)
block b6(v35:readbuf,v36:mutbuf,v37:mutbuf,v38:bool)
  branch v38 b8(v35,v36,v37,v38) b7(v35,v36,v37)
block b7(v45:readbuf,v46:mutbuf,v47:mutbuf)
  v53:u64 = const() {"value":4096}
  v54:u64 = const() {"value":112}
  v55:u64 = int.add.wrap(v53,v54)
  v56:u64 = call(v47,v55) {"function":"qmodulec0_f41"}
  v57:u64 = const() {"value":0}
  v58:bool = compare.ne(v56,v57)
  jump b8(v45,v46,v47,v58)
block b8(v49:readbuf,v50:mutbuf,v51:mutbuf,v52:bool)
  branch v52 b9(v49,v50,v51) b10(v49,v50,v51)
block b9(v59:readbuf,v60:mutbuf,v61:mutbuf)
  v65:u64 = call(v61) {"function":"qmodulec0_f38"}
  v66:u32 = int.cast(v65) {"mode":"wrap"}
  ret(v66)
block b10(v62:readbuf,v63:mutbuf,v64:mutbuf)
  v67:usize = buffer.len(v62)
  v68:u64 = int.cast(v67) {"mode":"wrap"}
  v69:u64 = const() {"value":134217728}
  v70:bool = compare.ne(v68,v69)
  branch v70 b11(v62,v63,v64) b12(v62,v63,v64)
block b11(v71:readbuf,v72:mutbuf,v73:mutbuf)
  v77:u64 = call(v71,v73) {"function":"qmoduleg0_f2"}
  v78:u64 = const() {"value":4294967281}
  v79:bool = compare.eq(v77,v78)
  branch v79 b13(v71,v72,v73) b14(v71,v72,v73,v77)
block b12(v74:readbuf,v75:mutbuf,v76:mutbuf)
  v91:u64 = const() {"value":100663296}
  v92:u64 = call(v74,v91) {"function":"qmodulec0_f39"}
  v93:u64 = const() {"value":3544424549871339848}
  v94:bool = compare.ne(v92,v93)
  branch v94 b16(v74,v75,v76,v94) b15(v74,v75,v76)
block b13(v80:readbuf,v81:mutbuf,v82:mutbuf)
  v88:u64 = const() {"value":4294967281}
  v89:u32 = int.cast(v88) {"mode":"wrap"}
  ret(v89)
block b14(v84:readbuf,v85:mutbuf,v86:mutbuf,v87:u64)
  v90:u32 = call(v85,v86,v87) {"function":"qmodulea0_f1"}
  ret(v90)
block b15(v95:readbuf,v96:mutbuf,v97:mutbuf)
  v103:u64 = const() {"value":100663296}
  v104:u64 = const() {"value":48}
  v105:u64 = int.add.wrap(v103,v104)
  v106:u64 = call(v95,v105) {"function":"qmodulec0_f39"}
  v107:u64 = const() {"value":1}
  v108:bool = compare.ne(v106,v107)
  jump b16(v95,v96,v97,v108)
block b16(v99:readbuf,v100:mutbuf,v101:mutbuf,v102:bool)
  branch v102 b18(v99,v100,v101,v102) b17(v99,v100,v101)
block b17(v109:readbuf,v110:mutbuf,v111:mutbuf)
  v117:u64 = const() {"value":4096}
  v118:u64 = const() {"value":312}
  v119:u64 = int.add.wrap(v117,v118)
  v120:u64 = call(v111,v119) {"function":"qmodulec0_f41"}
  v121:u64 = const() {"value":0}
  v122:bool = compare.ne(v120,v121)
  jump b18(v109,v110,v111,v122)
block b18(v113:readbuf,v114:mutbuf,v115:mutbuf,v116:bool)
  branch v116 b19(v113,v114,v115) b20(v113,v114,v115)
block b19(v123:readbuf,v124:mutbuf,v125:mutbuf)
  v129:u64 = call(v125) {"function":"qmodulec0_f38"}
  v130:u32 = int.cast(v129) {"mode":"wrap"}
  ret(v130)
block b20(v126:readbuf,v127:mutbuf,v128:mutbuf)
  v131:u64 = const() {"value":4096}
  v132:u64 = const() {"value":120}
  v133:u64 = int.add.wrap(v131,v132)
  v134:u64 = call(v128,v133) {"function":"qmodulec0_f41"}
  v135:u64 = const() {"value":0}
  v136:u64 = const() {"value":102}
  v137:bool = compare.eq(v134,v136)
  branch v137 b21(v126,v127,v128) b22(v126,v127,v128,v134)
block b21(v138:readbuf,v139:mutbuf,v140:mutbuf)
  v148:u64 = call(v138,v140) {"function":"qmodulej0_f1"}
  jump b23(v138,v139,v140,v148)
block b22(v143:readbuf,v144:mutbuf,v145:mutbuf,v146:u64)
  v149:u64 = call(v143,v145,v146) {"function":"qmodulej0_f2"}
  jump b23(v143,v144,v145,v149)
block b23(v150:readbuf,v151:mutbuf,v152:mutbuf,v154:u64)
  v155:u64 = const() {"value":0}
  v156:bool = compare.eq(v154,v155)
  branch v156 b24(v150,v151,v152) b25(v150,v151,v152,v154)
block b24(v157:readbuf,v158:mutbuf,v159:mutbuf)
  v167:u64 = call(v159) {"function":"qmoduleg0_f8"}
  v168:u64 = const() {"value":21}
  v169:u32 = call(v158,v159,v168) {"function":"qmodulea0_f1"}
  ret(v169)
block b25(v162:readbuf,v163:mutbuf,v164:mutbuf,v166:u64)
  v170:u32 = call(v163,v164,v166) {"function":"qmodulea0_f1"}
  ret(v170)
end
fn qmodulej0_f1(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":4096}
  v3:u64 = const() {"value":488}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = call(v1,v4) {"function":"qmodulec0_f41"}
  v6:u64 = const() {"value":10}
  v7:bool = compare.eq(v5,v6)
  branch v7 b1(v0,v1) b2(v0,v1,v5)
block b1(v8:readbuf,v9:mutbuf)
  v14:u64 = call(v8,v9) {"function":"qmodulej0_f3"}
  ret(v14)
block b2(v11:readbuf,v12:mutbuf,v13:u64)
  v15:u64 = const() {"value":11}
  v16:bool = compare.eq(v13,v15)
  branch v16 b3(v11,v12) b4(v11,v12,v13)
block b3(v17:readbuf,v18:mutbuf)
  v23:u64 = call(v17,v18) {"function":"qmodulej0_f4"}
  ret(v23)
block b4(v20:readbuf,v21:mutbuf,v22:u64)
  v24:u64 = const() {"value":12}
  v25:bool = compare.eq(v22,v24)
  branch v25 b5(v20,v21) b6(v20,v21,v22)
block b5(v26:readbuf,v27:mutbuf)
  v32:u64 = call(v26,v27) {"function":"qmodulej0_f5"}
  ret(v32)
block b6(v29:readbuf,v30:mutbuf,v31:u64)
  v33:u64 = const() {"value":13}
  v34:bool = compare.ge(v31,v33)
  v35:u64 = const() {"value":18}
  v36:bool = compare.le(v31,v35)
  v37:bool = bool.and(v34,v36)
  branch v37 b7(v29,v30) b8(v29,v30,v31)
block b7(v38:readbuf,v39:mutbuf)
  v44:u64 = call(v38,v39) {"function":"qmodulej0_f7"}
  ret(v44)
block b8(v41:readbuf,v42:mutbuf,v43:u64)
  v45:u64 = const() {"value":19}
  v46:bool = compare.eq(v43,v45)
  branch v46 b9(v41,v42) b10(v41,v42,v43)
block b9(v47:readbuf,v48:mutbuf)
  v53:u64 = call(v47,v48) {"function":"qmodulej0_f14"}
  ret(v53)
block b10(v50:readbuf,v51:mutbuf,v52:u64)
  v54:u64 = const() {"value":0}
  v55:bool = compare.eq(v52,v54)
  branch v55 b11(v50,v51) b12(v50,v51)
block b11(v56:readbuf,v57:mutbuf)
  v62:u64 = call(v56,v57) {"function":"qmodulej0_f16"}
  ret(v62)
block b12(v59:readbuf,v60:mutbuf)
  v63:u64 = call(v60) {"function":"qmodulec0_f38"}
  ret(v63)
end
fn qmodulej0_f2(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":180}
  v4:bool = compare.eq(v2,v3)
  branch v4 b1(v0,v1) b2(v0,v1,v2)
block b1(v5:readbuf,v6:mutbuf)
  v11:u64 = const() {"value":4096}
  v12:u64 = const() {"value":504}
  v13:u64 = int.add.wrap(v11,v12)
  v14:u64 = call(v6,v13) {"function":"qmodulec0_f41"}
  v15:u64 = const() {"value":9}
  v16:bool = compare.ne(v14,v15)
  branch v16 b3(v5,v6) b4(v5,v6)
block b2(v8:readbuf,v9:mutbuf,v10:u64)
  v29:u64 = const() {"value":181}
  v30:bool = compare.eq(v10,v29)
  branch v30 b5(v8,v9) b6(v8,v9,v10)
block b3(v17:readbuf,v18:mutbuf)
  v23:u64 = call(v18) {"function":"qmodulec0_f38"}
  ret(v23)
block b4(v20:readbuf,v21:mutbuf)
  v24:u64 = const() {"value":9}
  v25:u64 = call(v21,v24) {"function":"qmoduleg0_f43"}
  v26:u64 = const() {"value":1}
  v27:u64 = const() {"value":181}
  v28:u64 = call(v21,v25,v26,v27) {"function":"qmoduleg0_f46"}
  ret(v28)
block b5(v31:readbuf,v32:mutbuf)
  v37:u64 = call(v32) {"function":"qmoduleg0_f47"}
  v38:u64 = const() {"value":0}
  v39:bool = compare.eq(v37,v38)
  branch v39 b7(v31,v32) b8(v31,v32)
block b6(v34:readbuf,v35:mutbuf,v36:u64)
  v51:u64 = const() {"value":182}
  v52:bool = compare.eq(v36,v51)
  branch v52 b9(v34,v35) b10(v34,v35,v36)
block b7(v40:readbuf,v41:mutbuf)
  v46:u64 = const() {"value":1}
  ret(v46)
block b8(v43:readbuf,v44:mutbuf)
  v47:u64 = const() {"value":38}
  v48:u64 = call(v44,v47) {"function":"qmodulea0_f36"}
  v49:u64 = const() {"value":182}
  v50:u64 = call(v44,v48,v49) {"function":"qmoduleg0_f48"}
  ret(v50)
block b9(v53:readbuf,v54:mutbuf)
  v59:u64 = const() {"value":4096}
  v60:u64 = const() {"value":504}
  v61:u64 = int.add.wrap(v59,v60)
  v62:u64 = call(v54,v61) {"function":"qmodulec0_f41"}
  v63:u64 = const() {"value":9}
  v64:bool = compare.ne(v62,v63)
  branch v64 b11(v53,v54) b12(v53,v54)
block b10(v56:readbuf,v57:mutbuf,v58:u64)
  v79:u64 = const() {"value":190}
  v80:bool = compare.eq(v58,v79)
  branch v80 b13(v56,v57) b14(v56,v57,v58)
block b11(v65:readbuf,v66:mutbuf)
  v71:u64 = call(v66) {"function":"qmodulec0_f38"}
  ret(v71)
block b12(v68:readbuf,v69:mutbuf)
  v72:u64 = const() {"value":0}
  v73:u64 = call(v69,v72) {"function":"qmoduleg0_f37"}
  v74:u64 = call(v69,v72) {"function":"qmoduleg0_f35"}
  v75:u64 = const() {"value":16}
  v76:u64 = int.add.wrap(v74,v75)
  v77:u64 = call(v69,v76) {"function":"qmodulec0_f41"}
  v78:u64 = call(v69,v73,v77,v72) {"function":"qmoduleg0_f41"}
  ret(v72)
block b13(v81:readbuf,v82:mutbuf)
  v87:u64 = const() {"value":4096}
  v88:u64 = const() {"value":504}
  v89:u64 = int.add.wrap(v87,v88)
  v90:u64 = call(v82,v89) {"function":"qmodulec0_f41"}
  v91:u64 = call(v81,v90) {"function":"qmodulec0_f18"}
  v92:u64 = const() {"value":0}
  v93:bool = compare.eq(v91,v92)
  branch v93 b15(v81,v82) b16(v81,v82)
block b14(v84:readbuf,v85:mutbuf,v86:u64)
  v102:u64 = const() {"value":200}
  v103:bool = compare.eq(v86,v102)
  branch v103 b17(v84,v85) b18(v84,v85,v86)
block b15(v94:readbuf,v95:mutbuf)
  v100:u64 = call(v95) {"function":"qmodulec0_f38"}
  ret(v100)
block b16(v97:readbuf,v98:mutbuf)
  v101:u64 = call(v97,v98) {"function":"qmodulej0_f6"}
  ret(v101)
block b17(v104:readbuf,v105:mutbuf)
  v110:u64 = const() {"value":4096}
  v111:u64 = const() {"value":504}
  v112:u64 = int.add.wrap(v110,v111)
  v113:u64 = call(v105,v112) {"function":"qmodulec0_f41"}
  v114:u64 = const() {"value":7}
  v115:bool = compare.ne(v113,v114)
  branch v115 b19(v104,v105) b20(v104,v105)
block b18(v107:readbuf,v108:mutbuf,v109:u64)
  v128:u64 = const() {"value":201}
  v129:bool = compare.eq(v109,v128)
  branch v129 b21(v107,v108) b22(v107,v108,v109)
block b19(v116:readbuf,v117:mutbuf)
  v122:u64 = call(v117) {"function":"qmodulec0_f38"}
  ret(v122)
block b20(v119:readbuf,v120:mutbuf)
  v123:u64 = const() {"value":7}
  v124:u64 = call(v120,v123) {"function":"qmoduleg0_f43"}
  v125:u64 = const() {"value":1}
  v126:u64 = const() {"value":201}
  v127:u64 = call(v120,v124,v125,v126) {"function":"qmoduleg0_f46"}
  ret(v127)
block b21(v130:readbuf,v131:mutbuf)
  v136:u64 = call(v131) {"function":"qmoduleg0_f47"}
  v137:u64 = const() {"value":0}
  v138:bool = compare.eq(v136,v137)
  branch v138 b23(v130,v131) b24(v130,v131)
block b22(v133:readbuf,v134:mutbuf,v135:u64)
  v150:u64 = const() {"value":202}
  v151:bool = compare.eq(v135,v150)
  branch v151 b25(v133,v134) b26(v133,v134,v135)
block b23(v139:readbuf,v140:mutbuf)
  v145:u64 = const() {"value":1}
  ret(v145)
block b24(v142:readbuf,v143:mutbuf)
  v146:u64 = const() {"value":36}
  v147:u64 = call(v143,v146) {"function":"qmodulea0_f36"}
  v148:u64 = const() {"value":202}
  v149:u64 = call(v143,v147,v148) {"function":"qmoduleg0_f48"}
  ret(v149)
block b25(v152:readbuf,v153:mutbuf)
  v158:u64 = const() {"value":4096}
  v159:u64 = const() {"value":504}
  v160:u64 = int.add.wrap(v158,v159)
  v161:u64 = call(v153,v160) {"function":"qmodulec0_f41"}
  v162:u64 = const() {"value":7}
  v163:bool = compare.ne(v161,v162)
  branch v163 b27(v152,v153) b28(v152,v153)
block b26(v155:readbuf,v156:mutbuf,v157:u64)
  v178:u64 = const() {"value":210}
  v179:bool = compare.eq(v157,v178)
  branch v179 b29(v155,v156) b30(v155,v156,v157)
block b27(v164:readbuf,v165:mutbuf)
  v170:u64 = call(v165) {"function":"qmodulec0_f38"}
  ret(v170)
block b28(v167:readbuf,v168:mutbuf)
  v171:u64 = const() {"value":0}
  v172:u64 = call(v168,v171) {"function":"qmoduleg0_f37"}
  v173:u64 = call(v168,v171) {"function":"qmoduleg0_f35"}
  v174:u64 = const() {"value":16}
  v175:u64 = int.add.wrap(v173,v174)
  v176:u64 = call(v168,v175) {"function":"qmodulec0_f41"}
  v177:u64 = call(v168,v172,v176,v171) {"function":"qmoduleg0_f41"}
  ret(v171)
block b29(v180:readbuf,v181:mutbuf)
  v186:u64 = call(v180,v181) {"function":"qmodulej0_f8"}
  ret(v186)
block b30(v183:readbuf,v184:mutbuf,v185:u64)
  v187:u64 = const() {"value":211}
  v188:bool = compare.eq(v185,v187)
  branch v188 b31(v183,v184) b32(v183,v184,v185)
block b31(v189:readbuf,v190:mutbuf)
  v195:u64 = const() {"value":4096}
  v196:u64 = const() {"value":504}
  v197:u64 = int.add.wrap(v195,v196)
  v198:u64 = call(v190,v197) {"function":"qmodulec0_f41"}
  v199:u64 = call(v189,v198) {"function":"qmodulec0_f18"}
  v200:u64 = const() {"value":0}
  v201:bool = compare.eq(v199,v200)
  branch v201 b33(v189,v190) b34(v189,v190)
block b32(v192:readbuf,v193:mutbuf,v194:u64)
  v217:u64 = const() {"value":212}
  v218:bool = compare.eq(v194,v217)
  branch v218 b35(v192,v193) b36(v192,v193,v194)
block b33(v202:readbuf,v203:mutbuf)
  v208:u64 = call(v203) {"function":"qmodulec0_f38"}
  ret(v208)
block b34(v205:readbuf,v206:mutbuf)
  v209:u64 = const() {"value":4096}
  v210:u64 = const() {"value":520}
  v211:u64 = int.add.wrap(v209,v210)
  v212:u64 = call(v206,v211) {"function":"qmodulec0_f41"}
  v213:u64 = const() {"value":504}
  v214:u64 = int.add.wrap(v209,v213)
  v215:u64 = call(v206,v214) {"function":"qmodulec0_f41"}
  v216:u64 = call(v205,v206,v212,v215) {"function":"qmodulej0_f10"}
  ret(v216)
block b35(v219:readbuf,v220:mutbuf)
  v225:u64 = const() {"value":4096}
  v226:u64 = const() {"value":648}
  v227:u64 = int.add.wrap(v225,v226)
  v228:u64 = call(v220,v227) {"function":"qmodulec0_f41"}
  v229:u64 = call(v220,v228) {"function":"qmodulej0_f11"}
  ret(v229)
block b36(v222:readbuf,v223:mutbuf,v224:u64)
  v230:u64 = const() {"value":220}
  v231:bool = compare.eq(v224,v230)
  branch v231 b37(v222,v223) b38(v222,v223)
block b37(v232:readbuf,v233:mutbuf)
  v238:u64 = call(v232,v233) {"function":"qmodulej0_f15"}
  ret(v238)
block b38(v235:readbuf,v236:mutbuf)
  v239:u64 = call(v236) {"function":"qmodulec0_f38"}
  ret(v239)
end
fn qmodulej0_f3(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":16777216}
  v3:u64 = call(v1,v2) {"function":"qmoduleg0_f45"}
  v4:u64 = const() {"value":0}
  v5:bool = compare.eq(v3,v4)
  branch v5 b1(v0,v1) b2(v0,v1)
block b1(v6:readbuf,v7:mutbuf)
  v10:u64 = const() {"value":1}
  ret(v10)
block b2(v8:readbuf,v9:mutbuf)
  v11:u64 = const() {"value":4096}
  v12:u64 = const() {"value":208}
  v13:u64 = int.add.wrap(v11,v12)
  v14:u64 = call(v9,v13) {"function":"qmodulec0_f41"}
  v15:u64 = const() {"value":1}
  v16:bool = compare.ne(v14,v15)
  branch v16 b3(v8,v9) b4(v8,v9)
block b3(v17:readbuf,v18:mutbuf)
  v21:u64 = const() {"value":50}
  v22:u64 = call(v18,v21) {"function":"qmodulea0_f7"}
  ret(v22)
block b4(v19:readbuf,v20:mutbuf)
  v23:u64 = const() {"value":0}
  v24:u64 = call(v20,v23) {"function":"qmoduleg0_f36"}
  v25:u64 = call(v19,v24) {"function":"qmoduleg0_f28"}
  v26:u64 = const() {"value":2}
  v27:bool = compare.ne(v25,v26)
  branch v27 b5(v19,v20) b6(v19,v20,v24)
block b5(v28:readbuf,v29:mutbuf)
  v34:u64 = const() {"value":50}
  v35:u64 = call(v29,v34) {"function":"qmodulea0_f7"}
  ret(v35)
block b6(v31:readbuf,v32:mutbuf,v33:u64)
  v36:u64 = const() {"value":4096}
  v37:u64 = const() {"value":448}
  v38:u64 = int.add.wrap(v36,v37)
  v39:u64 = call(v32,v38) {"function":"qmodulec0_f41"}
  v40:u64 = const() {"value":16777216}
  v41:u64 = call(v32,v39,v40) {"function":"qmodulea0_f23"}
  v42:u64 = call(v32,v41) {"function":"qmodulec0_f29"}
  v43:u64 = const() {"value":0}
  v44:bool = compare.ne(v42,v43)
  branch v44 b7(v31,v32,v42) b8(v31,v32,v33,v41)
block b7(v45:readbuf,v46:mutbuf,v49:u64)
  v55:u64 = const() {"value":2}
  v56:bool = compare.eq(v49,v55)
  v57:u64 = const() {"value":52}
  v58:u64 = const() {"value":51}
  v59:u64 = select(v56,v57,v58)
  v60:u64 = call(v46,v59) {"function":"qmodulea0_f7"}
  ret(v60)
block b8(v50:readbuf,v51:mutbuf,v52:u64,v53:u64)
  v61:u64 = call(v52) {"function":"qmodulec0_f17"}
  v62:u64 = const() {"value":18446744073709551615}
  v63:u64 = const() {"value":0}
  jump b9(v50,v51,v52,v53,v61,v62,v63)
block b9(v64:readbuf,v65:mutbuf,v66:u64,v67:u64,v69:u64,v70:u64,v71:u64)
  v72:u64 = const() {"value":37032}
  v73:u64 = int.add.wrap(v69,v72)
  v74:u64 = call(v64,v73) {"function":"qmodulec0_f39"}
  v75:bool = compare.lt(v71,v74)
  branch v75 b10(v64,v65,v66,v67,v69,v70,v71) b11(v64,v65,v66,v69,v70)
block b10(v76:readbuf,v77:mutbuf,v78:u64,v79:u64,v81:u64,v82:u64,v83:u64)
  v92:u64 = const() {"value":37040}
  v93:u64 = int.add.wrap(v81,v92)
  v94:u64 = const() {"value":24}
  v95:u64 = int.mul.wrap(v83,v94)
  v96:u64 = int.add.wrap(v93,v95)
  v97:u64 = call(v76,v96) {"function":"qmodulec0_f39"}
  v98:u64 = call(v76,v77,v97,v79) {"function":"qmoduleg0_f33"}
  v99:u64 = const() {"value":0}
  v100:bool = compare.ne(v98,v99)
  v101:u64 = select(v100,v83,v82)
  v102:u64 = const() {"value":1}
  v103:u64 = int.add.wrap(v83,v102)
  jump b9(v76,v77,v78,v79,v81,v101,v103)
block b11(v84:readbuf,v85:mutbuf,v86:u64,v89:u64,v90:u64)
  v104:u64 = const() {"value":18446744073709551615}
  v105:bool = compare.eq(v90,v104)
  branch v105 b12(v84,v85) b13(v84,v85,v86,v89,v90)
block b12(v106:readbuf,v107:mutbuf)
  v122:u64 = const() {"value":53}
  v123:u64 = call(v107,v122) {"function":"qmodulea0_f7"}
  ret(v123)
block b13(v114:readbuf,v115:mutbuf,v116:u64,v119:u64,v120:u64)
  v124:u64 = const() {"value":37040}
  v125:u64 = int.add.wrap(v119,v124)
  v126:u64 = const() {"value":24}
  v127:u64 = int.mul.wrap(v120,v126)
  v128:u64 = int.add.wrap(v125,v127)
  v129:u64 = const() {"value":4096}
  v130:u64 = const() {"value":464}
  v131:u64 = int.add.wrap(v129,v130)
  v132:u64 = call(v115,v131) {"function":"qmodulec0_f41"}
  v133:u64 = const() {"value":16}
  v134:u64 = int.add.wrap(v128,v133)
  v135:u64 = call(v114,v134) {"function":"qmodulec0_f39"}
  v136:bool = compare.ne(v132,v135)
  branch v136 b14(v114,v115) b15(v114,v115,v116,v119,v120,v128)
block b14(v137:readbuf,v138:mutbuf)
  v155:u64 = const() {"value":53}
  v156:u64 = call(v138,v155) {"function":"qmodulea0_f7"}
  ret(v156)
block b15(v146:readbuf,v147:mutbuf,v148:u64,v151:u64,v152:u64,v154:u64)
  v157:u64 = const() {"value":8}
  v158:u64 = int.add.wrap(v154,v157)
  v159:u64 = call(v146,v158) {"function":"qmodulec0_f39"}
  v160:u64 = const() {"value":0}
  jump b16(v146,v147,v148,v151,v152,v160,v159)
block b16(v161:readbuf,v162:mutbuf,v163:u64,v166:u64,v167:u64,v168:u64,v170:u64)
  v171:u64 = const() {"value":4096}
  v172:u64 = const() {"value":464}
  v173:u64 = int.add.wrap(v171,v172)
  v174:u64 = call(v162,v173) {"function":"qmodulec0_f41"}
  v175:bool = compare.lt(v168,v174)
  branch v175 b17(v161,v162,v163,v166,v167,v168,v170) b18(v161,v162,v163,v166,v167)
block b17(v176:readbuf,v177:mutbuf,v178:u64,v181:u64,v182:u64,v183:u64,v185:u64)
  v196:u64 = call(v177,v183) {"function":"qmoduleg0_f35"}
  v197:u64 = const() {"value":8}
  v198:u64 = int.add.wrap(v196,v197)
  v199:u64 = call(v177,v198) {"function":"qmodulec0_f41"}
  v200:u64 = const() {"value":4272}
  v201:u64 = int.add.wrap(v181,v200)
  v202:u64 = int.add.wrap(v185,v183)
  v203:u64 = const() {"value":16}
  v204:u64 = int.mul.wrap(v202,v203)
  v205:u64 = int.add.wrap(v201,v204)
  v206:u64 = call(v176,v205) {"function":"qmodulec0_f39"}
  v207:bool = compare.ne(v199,v206)
  branch v207 b19(v176,v177) b20(v176,v177,v178,v181,v182,v183,v185)
block b18(v186:readbuf,v187:mutbuf,v188:u64,v191:u64,v192:u64)
  v232:u64 = const() {"value":0}
  jump b21(v186,v187,v188,v191,v192,v232)
block b19(v208:readbuf,v209:mutbuf)
  v228:u64 = const() {"value":53}
  v229:u64 = call(v209,v228) {"function":"qmodulea0_f7"}
  ret(v229)
block b20(v218:readbuf,v219:mutbuf,v220:u64,v223:u64,v224:u64,v225:u64,v227:u64)
  v230:u64 = const() {"value":1}
  v231:u64 = int.add.wrap(v225,v230)
  jump b16(v218,v219,v220,v223,v224,v231,v227)
block b21(v233:readbuf,v234:mutbuf,v235:u64,v238:u64,v239:u64,v240:u64)
  v243:u64 = const() {"value":4096}
  v244:u64 = const() {"value":464}
  v245:u64 = int.add.wrap(v243,v244)
  v246:u64 = call(v234,v245) {"function":"qmodulec0_f41"}
  v247:bool = compare.lt(v240,v246)
  branch v247 b22(v233,v234,v235,v238,v239,v240) b23(v233,v234,v235,v238,v239)
block b22(v248:readbuf,v249:mutbuf,v250:u64,v253:u64,v254:u64,v255:u64)
  v268:u64 = call(v248,v249,v255) {"function":"qmoduleg0_f40"}
  v269:u64 = const() {"value":0}
  v270:bool = compare.eq(v268,v269)
  branch v270 b24(v248,v249) b25(v248,v249,v250,v253,v254,v255)
block b23(v258:readbuf,v259:mutbuf,v260:u64,v263:u64,v264:u64)
  v294:u64 = const() {"value":9}
  v295:u64 = call(v259,v264) {"function":"qmodulec0_f45"}
  v296:u64 = call(v259,v294,v295) {"function":"qmoduleg0_f54"}
  v297:u64 = const() {"value":0}
  v298:bool = compare.eq(v296,v297)
  branch v298 b26(v258,v259) b27(v258,v259,v260,v263,v264,v296)
block b24(v271:readbuf,v272:mutbuf)
  v291:u64 = const() {"value":1}
  ret(v291)
block b25(v281:readbuf,v282:mutbuf,v283:u64,v286:u64,v287:u64,v288:u64)
  v292:u64 = const() {"value":1}
  v293:u64 = int.add.wrap(v288,v292)
  jump b21(v281,v282,v283,v286,v287,v293)
block b26(v299:readbuf,v300:mutbuf)
  v321:u64 = const() {"value":1}
  ret(v321)
block b27(v310:readbuf,v311:mutbuf,v312:u64,v315:u64,v316:u64,v320:u64)
  v322:u64 = call(v310,v312) {"function":"qmoduleg0_f29"}
  v323:u64 = const() {"value":8}
  v324:u64 = int.mul.wrap(v322,v323)
  v325:u64 = call(v311,v324) {"function":"qmodulec0_f42"}
  v326:u64 = call(v311,v325,v320) {"function":"qmodulec0_f40"}
  v327:u64 = const() {"value":1}
  v328:u64 = const() {"value":0}
  jump b28(v310,v311,v315,v316,v328,v325,v327)
block b28(v329:readbuf,v330:mutbuf,v334:u64,v335:u64,v336:u64,v340:u64,v341:u64)
  v342:u64 = const() {"value":37032}
  v343:u64 = int.add.wrap(v334,v342)
  v344:u64 = call(v329,v343) {"function":"qmodulec0_f39"}
  v345:bool = compare.lt(v336,v344)
  branch v345 b29(v329,v330,v334,v335,v336,v340,v341) b30(v329,v330,v340)
block b29(v346:readbuf,v347:mutbuf,v351:u64,v352:u64,v353:u64,v357:u64,v358:u64)
  v372:u64 = const() {"value":37040}
  v373:u64 = int.add.wrap(v351,v372)
  v374:u64 = const() {"value":24}
  v375:u64 = int.mul.wrap(v353,v374)
  v376:u64 = int.add.wrap(v373,v375)
  v377:u64 = const() {"value":0}
  jump b31(v346,v347,v351,v352,v353,v376,v357,v358,v377,v377)
block b30(v359:readbuf,v360:mutbuf,v370:u64)
  v605:u64 = const() {"value":0}
  v606:u64 = call(v360,v605) {"function":"qmoduleg0_f37"}
  v607:u64 = call(v360,v606,v370,v605) {"function":"qmoduleg0_f41"}
  ret(v605)
block b31(v378:readbuf,v379:mutbuf,v383:u64,v384:u64,v385:u64,v386:u64,v389:u64,v390:u64,v391:u64,v392:u64)
  v393:u64 = const() {"value":16}
  v394:u64 = int.add.wrap(v386,v393)
  v395:u64 = call(v378,v394) {"function":"qmodulec0_f39"}
  v396:bool = compare.lt(v392,v395)
  branch v396 b32(v378,v379,v383,v384,v385,v386,v389,v390,v391,v392) b33(v378,v379,v383,v384,v385,v389,v390,v391)
block b32(v397:readbuf,v398:mutbuf,v402:u64,v403:u64,v404:u64,v405:u64,v408:u64,v409:u64,v410:u64,v411:u64)
  v427:u64 = const() {"value":4272}
  v428:u64 = int.add.wrap(v402,v427)
  v429:u64 = const() {"value":8}
  v430:u64 = int.add.wrap(v405,v429)
  v431:u64 = call(v397,v430) {"function":"qmodulec0_f39"}
  v432:u64 = int.add.wrap(v431,v411)
  v433:u64 = const() {"value":16}
  v434:u64 = int.mul.wrap(v432,v433)
  v435:u64 = int.add.wrap(v428,v434)
  v436:u64 = call(v397,v435) {"function":"qmodulec0_f39"}
  v437:u64 = call(v397,v436) {"function":"qmoduleg0_f29"}
  v438:u64 = int.add.wrap(v410,v437)
  v439:u64 = const() {"value":1}
  v440:u64 = int.add.wrap(v411,v439)
  jump b31(v397,v398,v402,v403,v404,v405,v408,v409,v438,v440)
block b33(v412:readbuf,v413:mutbuf,v417:u64,v418:u64,v419:u64,v423:u64,v424:u64,v425:u64)
  v441:bool = compare.eq(v419,v418)
  branch v441 b34(v412,v413,v417,v418,v419,v423,v424) b35(v412,v413,v417,v418,v419,v423,v424,v425)
block b34(v442:readbuf,v443:mutbuf,v447:u64,v448:u64,v449:u64,v453:u64,v454:u64)
  v472:u64 = const() {"value":0}
  jump b36(v442,v443,v447,v448,v449,v453,v454,v472)
block b35(v457:readbuf,v458:mutbuf,v462:u64,v463:u64,v464:u64,v468:u64,v469:u64,v470:u64)
  v538:u64 = const() {"value":160}
  v539:u64 = int.add.wrap(v462,v538)
  v540:u64 = const() {"value":8}
  v541:u64 = int.mul.wrap(v469,v540)
  v542:u64 = int.add.wrap(v539,v541)
  v543:u64 = call(v457,v458,v542,v470) {"function":"qmodulej0_f47"}
  v544:u64 = const() {"value":4096}
  v545:u64 = const() {"value":112}
  v546:u64 = int.add.wrap(v544,v545)
  v547:u64 = call(v458,v546) {"function":"qmodulec0_f41"}
  v548:u64 = const() {"value":0}
  v549:bool = compare.ne(v547,v548)
  branch v549 b39(v457,v458) b40(v457,v458,v462,v463,v464,v468,v469,v470,v543)
block b36(v473:readbuf,v474:mutbuf,v478:u64,v479:u64,v480:u64,v484:u64,v485:u64,v487:u64)
  v488:u64 = const() {"value":4096}
  v489:u64 = const() {"value":464}
  v490:u64 = int.add.wrap(v488,v489)
  v491:u64 = call(v474,v490) {"function":"qmodulec0_f41"}
  v492:bool = compare.lt(v487,v491)
  branch v492 b37(v473,v474,v478,v479,v480,v484,v485,v487) b41(v473,v474,v478,v479,v480,v484,v485)
block b37(v493:readbuf,v494:mutbuf,v498:u64,v499:u64,v500:u64,v504:u64,v505:u64,v507:u64)
  v523:u64 = call(v494,v507) {"function":"qmoduleg0_f35"}
  v524:u64 = const() {"value":8}
  v525:u64 = int.mul.wrap(v505,v524)
  v526:u64 = int.add.wrap(v504,v525)
  v527:u64 = const() {"value":16}
  v528:u64 = int.add.wrap(v523,v527)
  v529:u64 = call(v494,v528) {"function":"qmodulec0_f41"}
  v530:u64 = const() {"value":24}
  v531:u64 = int.add.wrap(v523,v530)
  v532:u64 = call(v494,v531) {"function":"qmodulec0_f41"}
  v533:u64 = call(v494,v526,v529,v532) {"function":"qmoduleg0_f42"}
  v534:u64 = call(v494,v531) {"function":"qmodulec0_f41"}
  v535:u64 = int.add.wrap(v505,v534)
  v536:u64 = const() {"value":1}
  v537:u64 = int.add.wrap(v507,v536)
  jump b36(v493,v494,v498,v499,v500,v504,v535,v537)
block b39(v550:readbuf,v551:mutbuf)
  v582:u64 = const() {"value":1}
  ret(v582)
block b40(v566:readbuf,v567:mutbuf,v571:u64,v572:u64,v573:u64,v577:u64,v578:u64,v579:u64,v581:u64)
  v583:u64 = const() {"value":8}
  v584:u64 = int.mul.wrap(v578,v583)
  v585:u64 = int.add.wrap(v577,v584)
  v586:u64 = call(v567,v585,v581,v579) {"function":"qmoduleg0_f42"}
  v587:u64 = int.add.wrap(v578,v579)
  jump b41(v566,v567,v571,v572,v573,v577,v587)
block b41(v588:readbuf,v589:mutbuf,v593:u64,v594:u64,v595:u64,v599:u64,v600:u64)
  v603:u64 = const() {"value":1}
  v604:u64 = int.add.wrap(v595,v603)
  jump b28(v588,v589,v593,v594,v604,v599,v600)
end
fn qmodulej0_f4(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  v3:u64 = call(v1,v2) {"function":"qmoduleg0_f45"}
  v4:bool = compare.eq(v3,v2)
  branch v4 b1(v0,v1) b2(v0,v1)
block b1(v5:readbuf,v6:mutbuf)
  v9:u64 = const() {"value":1}
  ret(v9)
block b2(v7:readbuf,v8:mutbuf)
  v10:u64 = const() {"value":4096}
  v11:u64 = const() {"value":464}
  v12:u64 = int.add.wrap(v10,v11)
  v13:u64 = call(v8,v12) {"function":"qmodulec0_f41"}
  v14:u64 = const() {"value":1}
  v15:bool = compare.ne(v13,v14)
  branch v15 b3(v7,v8) b4(v7,v8)
block b3(v16:readbuf,v17:mutbuf)
  v20:u64 = const() {"value":54}
  v21:u64 = call(v17,v20) {"function":"qmodulea0_f7"}
  ret(v21)
block b4(v18:readbuf,v19:mutbuf)
  v22:u64 = const() {"value":0}
  v23:u64 = call(v19,v22) {"function":"qmoduleg0_f35"}
  v24:u64 = const() {"value":8}
  v25:u64 = int.add.wrap(v23,v24)
  v26:u64 = call(v19,v25) {"function":"qmodulec0_f41"}
  v27:u64 = call(v18,v26) {"function":"qmoduleg0_f28"}
  v28:u64 = const() {"value":2}
  v29:bool = compare.ne(v27,v28)
  branch v29 b5(v18,v19) b6(v18,v19)
block b5(v30:readbuf,v31:mutbuf)
  v34:u64 = const() {"value":54}
  v35:u64 = call(v31,v34) {"function":"qmodulea0_f7"}
  ret(v35)
block b6(v32:readbuf,v33:mutbuf)
  v36:u64 = const() {"value":38}
  v37:u64 = call(v33,v36) {"function":"qmodulea0_f36"}
  v38:u64 = const() {"value":180}
  v39:u64 = call(v33,v37,v38) {"function":"qmoduleg0_f48"}
  ret(v39)
end
fn qmodulej0_f5(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  v3:u64 = call(v1,v2) {"function":"qmoduleg0_f45"}
  v4:bool = compare.eq(v3,v2)
  branch v4 b1(v0,v1) b2(v0,v1)
block b1(v5:readbuf,v6:mutbuf)
  v9:u64 = const() {"value":1}
  ret(v9)
block b2(v7:readbuf,v8:mutbuf)
  v10:u64 = const() {"value":4096}
  v11:u64 = const() {"value":208}
  v12:u64 = int.add.wrap(v10,v11)
  v13:u64 = call(v8,v12) {"function":"qmodulec0_f41"}
  v14:u64 = const() {"value":1}
  v15:bool = compare.ne(v13,v14)
  branch v15 b3(v7,v8) b4(v7,v8)
block b3(v16:readbuf,v17:mutbuf)
  v20:u64 = const() {"value":55}
  v21:u64 = call(v17,v20) {"function":"qmodulea0_f7"}
  ret(v21)
block b4(v18:readbuf,v19:mutbuf)
  v22:u64 = const() {"value":0}
  v23:u64 = call(v19,v22) {"function":"qmoduleg0_f36"}
  v24:u64 = call(v18,v23) {"function":"qmoduleg0_f28"}
  v25:u64 = const() {"value":3}
  v26:bool = compare.ne(v24,v25)
  branch v26 b6(v18,v19,v23,v26) b5(v18,v19,v23)
block b5(v27:readbuf,v28:mutbuf,v29:u64)
  v35:u64 = const() {"value":4096}
  v36:u64 = const() {"value":464}
  v37:u64 = int.add.wrap(v35,v36)
  v38:u64 = call(v28,v37) {"function":"qmodulec0_f41"}
  v39:u64 = const() {"value":1}
  v40:bool = compare.ne(v38,v39)
  jump b6(v27,v28,v29,v40)
block b6(v31:readbuf,v32:mutbuf,v33:u64,v34:bool)
  branch v34 b7(v31,v32) b8(v31,v32,v33)
block b7(v41:readbuf,v42:mutbuf)
  v47:u64 = const() {"value":55}
  v48:u64 = call(v42,v47) {"function":"qmodulea0_f7"}
  ret(v48)
block b8(v44:readbuf,v45:mutbuf,v46:u64)
  v49:u64 = const() {"value":4096}
  v50:u64 = const() {"value":520}
  v51:u64 = int.add.wrap(v49,v50)
  v52:u64 = call(v45,v51,v46) {"function":"qmodulec0_f40"}
  v53:u64 = const() {"value":190}
  v54:u64 = call(v45,v46,v53) {"function":"qmodulej0_f40"}
  ret(v54)
end
fn qmodulej0_f6(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":4096}
  v3:u64 = const() {"value":520}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = call(v1,v4) {"function":"qmodulec0_f41"}
  v6:u64 = call(v5) {"function":"qmodulec0_f17"}
  v7:u64 = const() {"value":37808}
  v8:u64 = int.add.wrap(v6,v7)
  v9:u64 = call(v0,v8) {"function":"qmodulec0_f39"}
  v10:u64 = call(v5) {"function":"qmodulec0_f17"}
  v11:u64 = const() {"value":37816}
  v12:u64 = int.add.wrap(v10,v11)
  v13:u64 = call(v0,v12) {"function":"qmodulec0_f39"}
  v14:u64 = const() {"value":0}
  v15:u64 = call(v1,v14) {"function":"qmoduleg0_f35"}
  v16:u64 = const() {"value":8}
  v17:u64 = int.add.wrap(v15,v16)
  v18:u64 = call(v1,v17) {"function":"qmodulec0_f41"}
  v19:bool = compare.ne(v18,v9)
  branch v19 b1(v0,v1) b2(v0,v1,v5,v9,v13)
block b1(v20:readbuf,v21:mutbuf)
  v30:u64 = const() {"value":56}
  v31:u64 = call(v21,v30) {"function":"qmodulea0_f7"}
  ret(v31)
block b2(v25:readbuf,v26:mutbuf,v27:u64,v28:u64,v29:u64)
  v32:u64 = const() {"value":0}
  v33:u64 = call(v25,v26,v32) {"function":"qmoduleg0_f40"}
  v34:bool = compare.eq(v33,v32)
  branch v34 b3(v25,v26) b4(v25,v26,v27,v28,v29)
block b3(v35:readbuf,v36:mutbuf)
  v45:u64 = const() {"value":1}
  ret(v45)
block b4(v40:readbuf,v41:mutbuf,v42:u64,v43:u64,v44:u64)
  v46:u64 = const() {"value":7}
  v47:u64 = const() {"value":0}
  v48:u64 = call(v41,v47) {"function":"qmodulec0_f45"}
  v49:u64 = call(v41,v46,v48) {"function":"qmoduleg0_f54"}
  v50:bool = compare.eq(v49,v47)
  branch v50 b5(v40,v41) b6(v40,v41,v42,v43,v44,v49)
block b5(v51:readbuf,v52:mutbuf)
  v63:u64 = const() {"value":1}
  ret(v63)
block b6(v57:readbuf,v58:mutbuf,v59:u64,v60:u64,v61:u64,v62:u64)
  v64:u64 = const() {"value":13}
  v65:u64 = call(v58,v64) {"function":"qmoduleg0_f55"}
  v66:u64 = const() {"value":0}
  v67:bool = compare.eq(v65,v66)
  branch v67 b7(v57,v58) b8(v57,v58,v59,v60,v61,v62,v65)
block b7(v68:readbuf,v69:mutbuf)
  v82:u64 = const() {"value":1}
  ret(v82)
block b8(v75:readbuf,v76:mutbuf,v77:u64,v78:u64,v79:u64,v80:u64,v81:u64)
  v83:u64 = call(v79) {"function":"qmodulec0_f17"}
  v84:u64 = const() {"value":160}
  v85:u64 = int.add.wrap(v83,v84)
  v86:u64 = call(v75,v79) {"function":"qmoduleg0_f29"}
  v87:u64 = call(v75,v76,v85,v86) {"function":"qmodulej0_f47"}
  v88:u64 = const() {"value":4096}
  v89:u64 = const() {"value":112}
  v90:u64 = int.add.wrap(v88,v89)
  v91:u64 = call(v76,v90) {"function":"qmodulec0_f41"}
  v92:u64 = const() {"value":0}
  v93:bool = compare.ne(v91,v92)
  branch v93 b9(v75,v76) b10(v75,v76,v77,v78,v79,v80,v81,v87)
block b9(v94:readbuf,v95:mutbuf)
  v110:u64 = const() {"value":1}
  ret(v110)
block b10(v102:readbuf,v103:mutbuf,v104:u64,v105:u64,v106:u64,v107:u64,v108:u64,v109:u64)
  v111:u64 = call(v102,v104) {"function":"qmoduleg0_f29"}
  v112:u64 = const() {"value":8}
  v113:u64 = int.mul.wrap(v111,v112)
  v114:u64 = call(v103,v113) {"function":"qmodulec0_f42"}
  v115:u64 = call(v103,v114,v107) {"function":"qmodulec0_f40"}
  v116:u64 = int.add.wrap(v114,v112)
  v117:u64 = call(v103,v116,v108) {"function":"qmodulec0_f40"}
  v118:u64 = const() {"value":16}
  v119:u64 = int.add.wrap(v114,v118)
  v120:u64 = const() {"value":0}
  v121:u64 = call(v103,v120) {"function":"qmoduleg0_f35"}
  v122:u64 = int.add.wrap(v121,v118)
  v123:u64 = call(v103,v122) {"function":"qmodulec0_f41"}
  v124:u64 = call(v102,v105) {"function":"qmoduleg0_f29"}
  v125:u64 = call(v103,v119,v123,v124) {"function":"qmoduleg0_f42"}
  v126:u64 = const() {"value":2}
  v127:u64 = call(v102,v105) {"function":"qmoduleg0_f29"}
  v128:u64 = int.add.wrap(v126,v127)
  v129:u64 = int.mul.wrap(v128,v112)
  v130:u64 = int.add.wrap(v114,v129)
  v131:u64 = call(v102,v106) {"function":"qmoduleg0_f29"}
  v132:u64 = call(v103,v130,v109,v131) {"function":"qmoduleg0_f42"}
  v133:u64 = call(v103,v120) {"function":"qmoduleg0_f37"}
  v134:u64 = call(v103,v133,v114,v120) {"function":"qmoduleg0_f41"}
  ret(v120)
end
fn qmodulej0_f7(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  v3:u64 = call(v1,v2) {"function":"qmoduleg0_f45"}
  v4:bool = compare.eq(v3,v2)
  branch v4 b1(v0,v1) b2(v0,v1)
block b1(v5:readbuf,v6:mutbuf)
  v9:u64 = const() {"value":1}
  ret(v9)
block b2(v7:readbuf,v8:mutbuf)
  v10:u64 = const() {"value":4096}
  v11:u64 = const() {"value":464}
  v12:u64 = int.add.wrap(v10,v11)
  v13:u64 = call(v8,v12) {"function":"qmodulec0_f41"}
  v14:u64 = const() {"value":1}
  v15:bool = compare.ne(v13,v14)
  branch v15 b3(v7,v8) b4(v7,v8)
block b3(v16:readbuf,v17:mutbuf)
  v20:u64 = const() {"value":57}
  v21:u64 = call(v17,v20) {"function":"qmodulea0_f7"}
  ret(v21)
block b4(v18:readbuf,v19:mutbuf)
  v22:u64 = const() {"value":0}
  v23:u64 = call(v19,v22) {"function":"qmoduleg0_f35"}
  v24:u64 = const() {"value":8}
  v25:u64 = int.add.wrap(v23,v24)
  v26:u64 = call(v19,v25) {"function":"qmodulec0_f41"}
  v27:u64 = call(v18,v26) {"function":"qmoduleg0_f28"}
  v28:u64 = const() {"value":3}
  v29:bool = compare.ne(v27,v28)
  branch v29 b5(v18,v19) b6(v18,v19,v26)
block b5(v30:readbuf,v31:mutbuf)
  v36:u64 = const() {"value":57}
  v37:u64 = call(v31,v36) {"function":"qmodulea0_f7"}
  ret(v37)
block b6(v33:readbuf,v34:mutbuf,v35:u64)
  v38:u64 = const() {"value":4096}
  v39:u64 = const() {"value":488}
  v40:u64 = int.add.wrap(v38,v39)
  v41:u64 = call(v34,v40) {"function":"qmodulec0_f41"}
  v42:u64 = const() {"value":13}
  v43:bool = compare.eq(v41,v42)
  branch v43 b7(v33,v34) b8(v33,v34,v35,v41)
block b7(v44:readbuf,v45:mutbuf)
  v52:u64 = const() {"value":36}
  v53:u64 = call(v45,v52) {"function":"qmodulea0_f36"}
  v54:u64 = const() {"value":200}
  v55:u64 = call(v45,v53,v54) {"function":"qmoduleg0_f48"}
  ret(v55)
block b8(v48:readbuf,v49:mutbuf,v50:u64,v51:u64)
  v56:u64 = const() {"value":4096}
  v57:u64 = const() {"value":520}
  v58:u64 = int.add.wrap(v56,v57)
  v59:u64 = call(v49,v58,v50) {"function":"qmodulec0_f40"}
  v60:u64 = const() {"value":17}
  v61:bool = compare.eq(v51,v60)
  branch v61 b9(v48,v49,v50) b10(v48,v49,v50,v51)
block b9(v62:readbuf,v63:mutbuf,v64:u64)
  v70:u64 = call(v64) {"function":"qmodulec0_f17"}
  v71:u64 = const() {"value":37816}
  v72:u64 = int.add.wrap(v70,v71)
  v73:u64 = call(v62,v72) {"function":"qmodulec0_f39"}
  v74:u64 = call(v63,v73) {"function":"qmoduleg0_f43"}
  v75:u64 = const() {"value":1}
  v76:u64 = const() {"value":210}
  v77:u64 = call(v63,v74,v75,v76) {"function":"qmoduleg0_f46"}
  ret(v77)
block b10(v66:readbuf,v67:mutbuf,v68:u64,v69:u64)
  v78:u64 = const() {"value":18}
  v79:bool = compare.eq(v69,v78)
  branch v79 b11(v66,v67) b12(v66,v67,v68)
block b11(v80:readbuf,v81:mutbuf)
  v88:u64 = const() {"value":0}
  v89:u64 = const() {"value":210}
  v90:u64 = call(v81,v88,v88,v89) {"function":"qmoduleg0_f46"}
  ret(v90)
block b12(v84:readbuf,v85:mutbuf,v86:u64)
  v91:u64 = call(v85,v86) {"function":"qmoduleg0_f43"}
  v92:u64 = const() {"value":1}
  v93:u64 = const() {"value":210}
  v94:u64 = call(v85,v91,v92,v93) {"function":"qmoduleg0_f46"}
  ret(v94)
end
fn qmodulej0_f8(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = call(v1) {"function":"qmoduleg0_f47"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.eq(v2,v3)
  branch v4 b2(v0,v1,v4) b1(v0,v1)
block b1(v5:readbuf,v6:mutbuf)
  v11:u64 = const() {"value":0}
  v12:u64 = call(v5,v6,v11) {"function":"qmoduleg0_f40"}
  v13:bool = compare.eq(v12,v11)
  jump b2(v5,v6,v13)
block b2(v8:readbuf,v9:mutbuf,v10:bool)
  branch v10 b3(v8,v9) b4(v8,v9)
block b3(v14:readbuf,v15:mutbuf)
  v18:u64 = const() {"value":1}
  ret(v18)
block b4(v16:readbuf,v17:mutbuf)
  v19:u64 = call(v17) {"function":"qmodulec0_f48"}
  v20:u64 = const() {"value":0}
  jump b5(v16,v17,v19,v20)
block b5(v21:readbuf,v22:mutbuf,v23:u64,v24:u64)
  v25:u64 = const() {"value":4096}
  v26:u64 = const() {"value":208}
  v27:u64 = int.add.wrap(v25,v26)
  v28:u64 = call(v22,v27) {"function":"qmodulec0_f41"}
  v29:bool = compare.lt(v24,v28)
  branch v29 b6(v21,v22,v23,v24) b7(v21,v22,v23)
block b6(v30:readbuf,v31:mutbuf,v32:u64,v33:u64)
  v38:u64 = call(v31,v33) {"function":"qmoduleg0_f37"}
  v39:u64 = const() {"value":8}
  v40:u64 = int.add.wrap(v38,v39)
  v41:u64 = call(v31,v40) {"function":"qmodulec0_f41"}
  v42:u64 = call(v30,v41) {"function":"qmoduleg0_f29"}
  v43:u64 = int.mul.wrap(v42,v39)
  v44:u64 = call(v31,v43) {"function":"qmodulec0_f42"}
  v45:u64 = const() {"value":0}
  jump b8(v30,v31,v32,v33,v38,v41,v42,v44,v45)
block b7(v34:readbuf,v35:mutbuf,v36:u64)
  v115:u64 = const() {"value":4096}
  v116:u64 = const() {"value":512}
  v117:u64 = int.add.wrap(v115,v116)
  v118:u64 = call(v35,v117,v36) {"function":"qmodulec0_f40"}
  v119:u64 = const() {"value":520}
  v120:u64 = int.add.wrap(v115,v119)
  v121:u64 = call(v35,v120) {"function":"qmodulec0_f41"}
  v122:u64 = const() {"value":49152}
  v123:u64 = const() {"value":5}
  v124:u64 = int.mul.wrap(v121,v123)
  v125:u64 = const() {"value":488}
  v126:u64 = int.add.wrap(v115,v125)
  v127:u64 = call(v35,v126) {"function":"qmodulec0_f41"}
  v128:u64 = int.add.wrap(v124,v127)
  v129:u64 = const() {"value":14}
  v130:u64 = int.sub.wrap(v128,v129)
  v131:u64 = const() {"value":16}
  v132:u64 = int.mul.wrap(v130,v131)
  v133:u64 = int.add.wrap(v122,v132)
  v134:u64 = const() {"value":656}
  v135:u64 = int.add.wrap(v115,v134)
  v136:u64 = call(v35,v135,v133) {"function":"qmodulec0_f40"}
  v137:u64 = call(v35,v133) {"function":"qmodulec0_f41"}
  v138:u64 = const() {"value":0}
  v139:bool = compare.ne(v137,v138)
  branch v139 b13(v34,v35,v137) b14(v34,v35,v121)
block b8(v46:readbuf,v47:mutbuf,v48:u64,v49:u64,v50:u64,v51:u64,v52:u64,v53:u64,v54:u64)
  v55:bool = compare.lt(v54,v52)
  branch v55 b9(v46,v47,v48,v49,v50,v51,v52,v53,v54) b10(v46,v47,v48,v49,v50,v53)
block b9(v56:readbuf,v57:mutbuf,v58:u64,v59:u64,v60:u64,v61:u64,v62:u64,v63:u64,v64:u64)
  v74:u64 = call(v57) {"function":"qmodulea0_f12"}
  v75:u64 = const() {"value":0}
  v76:bool = compare.eq(v74,v75)
  branch v76 b11(v56,v57) b12(v56,v57,v58,v59,v60,v61,v62,v63,v64,v74)
block b10(v65:readbuf,v66:mutbuf,v67:u64,v68:u64,v69:u64,v72:u64)
  v111:u64 = const() {"value":0}
  v112:u64 = call(v66,v69,v72,v111) {"function":"qmoduleg0_f41"}
  v113:u64 = const() {"value":1}
  v114:u64 = int.add.wrap(v68,v113)
  jump b5(v65,v66,v67,v114)
block b11(v77:readbuf,v78:mutbuf)
  v97:u64 = const() {"value":1}
  ret(v97)
block b12(v87:readbuf,v88:mutbuf,v89:u64,v90:u64,v91:u64,v92:u64,v93:u64,v94:u64,v95:u64,v96:u64)
  v98:u64 = const() {"value":8}
  v99:u64 = int.mul.wrap(v95,v98)
  v100:u64 = int.add.wrap(v94,v99)
  v101:u64 = call(v88,v100,v96) {"function":"qmodulec0_f40"}
  v102:u64 = call(v92) {"function":"qmodulec0_f17"}
  v103:u64 = const() {"value":160}
  v104:u64 = int.add.wrap(v102,v103)
  v105:u64 = int.add.wrap(v104,v99)
  v106:u64 = call(v87,v105) {"function":"qmodulec0_f39"}
  v107:u64 = call(v88,v96,v106) {"function":"qmoduleg0_f51"}
  v108:u64 = call(v88,v89,v107) {"function":"qmodulec0_f50"}
  v109:u64 = const() {"value":1}
  v110:u64 = int.add.wrap(v95,v109)
  jump b8(v87,v88,v89,v90,v91,v92,v93,v94,v110)
block b13(v140:readbuf,v141:mutbuf,v146:u64)
  v154:u64 = call(v141,v146) {"function":"qmodulej0_f11"}
  ret(v154)
block b14(v147:readbuf,v148:mutbuf,v151:u64)
  v155:u64 = const() {"value":211}
  v156:u64 = call(v148,v151,v155) {"function":"qmodulej0_f40"}
  ret(v156)
end
fn qmodulej0_f9(v0:readbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = call(v2) {"function":"qmodulec0_f17"}
  v5:u64 = const() {"value":37824}
  v6:u64 = int.add.wrap(v4,v5)
  v7:u64 = const() {"value":8}
  v8:u64 = int.mul.wrap(v3,v7)
  v9:u64 = int.add.wrap(v6,v8)
  v10:u64 = call(v0,v9) {"function":"qmodulec0_f39"}
  v11:u64 = const() {"value":4096}
  v12:u64 = const() {"value":352}
  v13:u64 = int.add.wrap(v11,v12)
  v14:u64 = call(v1,v13) {"function":"qmodulec0_f41"}
  v15:u64 = const() {"value":2}
  v16:u64 = call(v1,v14,v15) {"function":"qmodulea0_f23"}
  v17:u64 = const() {"value":24}
  v18:u64 = int.add.wrap(v16,v17)
  v19:u64 = const() {"value":0}
  jump b1(v0,v1,v10,v16,v18,v19)
block b1(v20:readbuf,v21:mutbuf,v24:u64,v25:u64,v26:u64,v27:u64)
  v28:u64 = call(v21,v25) {"function":"qmodulec0_f21"}
  v29:bool = compare.lt(v27,v28)
  branch v29 b2(v20,v21,v24,v25,v26,v27) b3(v20,v21)
block b2(v30:readbuf,v31:mutbuf,v34:u64,v35:u64,v36:u64,v37:u64)
  v46:u64 = const() {"value":4}
  v47:u64 = call(v31,v36,v46) {"function":"qmodulea0_f23"}
  v48:u64 = call(v30,v31,v34,v47) {"function":"qmoduleg0_f33"}
  v49:u64 = const() {"value":0}
  v50:bool = compare.ne(v48,v49)
  branch v50 b4(v30,v31,v36) b5(v30,v31,v34,v35,v36,v37)
block b3(v38:readbuf,v39:mutbuf)
  v70:u64 = call(v39) {"function":"qmodulec0_f38"}
  v71:u64 = const() {"value":0}
  ret(v71)
block b4(v51:readbuf,v52:mutbuf,v57:u64)
  ret(v57)
block b5(v59:readbuf,v60:mutbuf,v63:u64,v64:u64,v65:u64,v66:u64)
  v67:u64 = call(v60,v65) {"function":"qmodulec0_f22"}
  v68:u64 = const() {"value":1}
  v69:u64 = int.add.wrap(v66,v68)
  jump b1(v59,v60,v63,v64,v67,v69)
end
fn qmodulej0_f10(v0:readbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":0}
  v5:u64 = call(v0,v1,v2,v4) {"function":"qmodulej0_f9"}
  v6:u64 = const() {"value":1}
  v7:u64 = call(v0,v1,v2,v6) {"function":"qmodulej0_f9"}
  v8:bool = compare.eq(v5,v4)
  v9:bool = compare.eq(v7,v4)
  v10:bool = bool.or(v8,v9)
  branch v10 b1(v0,v1) b2(v0,v1,v2,v3,v5,v7)
block b1(v11:readbuf,v12:mutbuf)
  v23:u64 = call(v12) {"function":"qmodulec0_f38"}
  ret(v23)
block b2(v17:readbuf,v18:mutbuf,v19:u64,v20:u64,v21:u64,v22:u64)
  v24:u64 = call(v18) {"function":"qmodulec0_f48"}
  v25:u64 = const() {"value":6}
  v26:u64 = call(v18,v25) {"function":"qmodulec0_f45"}
  v27:u64 = call(v18,v24,v26) {"function":"qmodulec0_f50"}
  v28:u64 = call(v18,v19) {"function":"qmodulec0_f45"}
  v29:u64 = call(v18,v24,v28) {"function":"qmodulec0_f50"}
  v30:u64 = call(v18,v20) {"function":"qmodulec0_f45"}
  v31:u64 = call(v18,v24,v30) {"function":"qmodulec0_f50"}
  v32:u64 = const() {"value":84}
  v33:u64 = const() {"value":4096}
  v34:u64 = const() {"value":488}
  v35:u64 = int.add.wrap(v33,v34)
  v36:u64 = call(v18,v35) {"function":"qmodulec0_f41"}
  v37:u64 = const() {"value":15}
  v38:bool = compare.eq(v36,v37)
  branch v38 b3(v17,v18,v21,v22,v24) b4(v17,v18,v21,v22,v24,v32,v36)
block b3(v39:readbuf,v40:mutbuf,v43:u64,v44:u64,v45:u64)
  v57:u64 = const() {"value":85}
  jump b11(v39,v40,v43,v44,v45,v57)
block b4(v48:readbuf,v49:mutbuf,v52:u64,v53:u64,v54:u64,v55:u64,v56:u64)
  v58:u64 = const() {"value":16}
  v59:bool = compare.eq(v56,v58)
  branch v59 b5(v48,v49,v52,v53,v54) b6(v48,v49,v52,v53,v54,v55,v56)
block b5(v60:readbuf,v61:mutbuf,v64:u64,v65:u64,v66:u64)
  v78:u64 = const() {"value":86}
  jump b11(v60,v61,v64,v65,v66,v78)
block b6(v69:readbuf,v70:mutbuf,v73:u64,v74:u64,v75:u64,v76:u64,v77:u64)
  v79:u64 = const() {"value":17}
  v80:bool = compare.eq(v77,v79)
  branch v80 b7(v69,v70,v73,v74,v75) b8(v69,v70,v73,v74,v75,v76,v77)
block b7(v81:readbuf,v82:mutbuf,v85:u64,v86:u64,v87:u64)
  v99:u64 = const() {"value":87}
  jump b11(v81,v82,v85,v86,v87,v99)
block b8(v90:readbuf,v91:mutbuf,v94:u64,v95:u64,v96:u64,v97:u64,v98:u64)
  v100:u64 = const() {"value":18}
  v101:bool = compare.eq(v98,v100)
  v102:u64 = const() {"value":88}
  v103:u64 = select(v101,v102,v97)
  jump b11(v90,v91,v94,v95,v96,v103)
block b11(v122:readbuf,v123:mutbuf,v126:u64,v127:u64,v128:u64,v129:u64)
  v131:u64 = call(v123,v129) {"function":"qmodulea0_f36"}
  v132:u64 = call(v123,v128,v131) {"function":"qmodulec0_f50"}
  v133:u64 = const() {"value":4096}
  v134:u64 = const() {"value":72}
  v135:u64 = int.add.wrap(v133,v134)
  v136:u64 = call(v123,v135) {"function":"qmodulec0_f41"}
  v137:u64 = call(v123,v136) {"function":"qmodulec0_f45"}
  v138:u64 = call(v123,v128,v137) {"function":"qmodulec0_f50"}
  v139:u64 = const() {"value":32}
  v140:u64 = call(v123,v126,v139) {"function":"qmodulea0_f23"}
  v141:u64 = call(v123,v140) {"function":"qmodulec0_f44"}
  v142:u64 = call(v123,v128,v141) {"function":"qmodulec0_f50"}
  v143:u64 = call(v123,v127,v139) {"function":"qmodulea0_f23"}
  v144:u64 = call(v123,v143) {"function":"qmodulec0_f44"}
  v145:u64 = call(v123,v128,v144) {"function":"qmodulec0_f50"}
  v146:u64 = const() {"value":640}
  v147:u64 = int.add.wrap(v133,v146)
  v148:u64 = call(v123,v135) {"function":"qmodulec0_f41"}
  v149:u64 = call(v123,v147,v148) {"function":"qmodulec0_f40"}
  v150:u64 = const() {"value":6}
  v151:u64 = const() {"value":212}
  v152:u64 = call(v123,v128,v150,v151) {"function":"qmoduleg0_f50"}
  ret(v152)
end
fn qmodulej0_f11(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:bool = compare.eq(v1,v2)
  v4:u64 = const() {"value":8192}
  v5:bool = compare.gt(v1,v4)
  v6:bool = bool.or(v3,v5)
  branch v6 b1(v0) b2(v0,v1)
block b1(v7:mutbuf)
  v11:u64 = call(v7) {"function":"qmodulec0_f38"}
  ret(v11)
block b2(v9:mutbuf,v10:u64)
  v12:u64 = call(v9) {"function":"qmodulec0_f48"}
  v13:u64 = const() {"value":0}
  v14:u64 = call(v9,v13) {"function":"qmoduleg0_f35"}
  v15:u64 = const() {"value":16}
  v16:u64 = int.add.wrap(v14,v15)
  v17:u64 = call(v9,v16) {"function":"qmodulec0_f41"}
  v18:u64 = const() {"value":24}
  v19:u64 = int.add.wrap(v14,v18)
  v20:u64 = call(v9,v19) {"function":"qmodulec0_f41"}
  v21:u64 = call(v9,v12,v17,v20) {"function":"qmoduleg0_f98"}
  v22:u64 = call(v9) {"function":"qmodulea0_f50"}
  v23:u64 = const() {"value":28}
  v24:u64 = call(v9,v23) {"function":"qmodulea0_f36"}
  v25:u64 = call(v9,v10) {"function":"qmodulea0_f55"}
  v26:u64 = call(v9,v22,v24,v25) {"function":"qmodulea0_f53"}
  v27:u64 = const() {"value":64}
  v28:u64 = call(v9,v27) {"function":"qmodulea0_f36"}
  v29:u64 = const() {"value":4096}
  v30:u64 = const() {"value":512}
  v31:u64 = int.add.wrap(v29,v30)
  v32:u64 = call(v9,v31) {"function":"qmodulec0_f41"}
  v33:u64 = call(v9,v28,v12,v32,v22) {"function":"qmoduleg0_f52"}
  ret(v13)
end
fn qmodulej0_f12(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":4096}
  v3:u64 = const() {"value":288}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = call(v0,v4) {"function":"qmodulec0_f41"}
  v6:u64 = const() {"value":24}
  v7:u64 = int.add.wrap(v5,v6)
  v8:u64 = const() {"value":0}
  jump b1(v0,v1,v5,v7,v8)
block b1(v9:mutbuf,v10:u64,v11:u64,v12:u64,v13:u64)
  v14:u64 = call(v9,v11) {"function":"qmodulec0_f21"}
  v15:bool = compare.lt(v13,v14)
  branch v15 b2(v9,v10,v11,v12,v13) b3(v9)
block b2(v16:mutbuf,v17:u64,v18:u64,v19:u64,v20:u64)
  v26:u64 = const() {"value":0}
  v27:u64 = call(v16,v19,v26) {"function":"qmodulec0_f23"}
  v28:u64 = call(v16,v27,v17) {"function":"qmodulec0_f28"}
  v29:bool = compare.ne(v28,v26)
  branch v29 b4(v16,v19) b5(v16,v17,v18,v19,v20)
block b3(v21:mutbuf)
  v43:u64 = const() {"value":0}
  ret(v43)
block b4(v30:mutbuf,v33:u64)
  ret(v33)
block b5(v35:mutbuf,v36:u64,v37:u64,v38:u64,v39:u64)
  v40:u64 = call(v35,v38) {"function":"qmodulec0_f22"}
  v41:u64 = const() {"value":1}
  v42:u64 = int.add.wrap(v39,v41)
  jump b1(v35,v36,v37,v40,v42)
end
fn qmodulej0_f13(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0,v1,v2) {"function":"qmodulec0_f23"}
  v4:u64 = call(v0,v3) {"function":"qmodulec0_f21"}
  v5:u64 = const() {"value":8}
  v6:u64 = int.mul.wrap(v4,v5)
  v7:u64 = call(v0,v6) {"function":"qmodulec0_f42"}
  v8:u64 = const() {"value":24}
  v9:u64 = int.add.wrap(v3,v8)
  v10:u64 = const() {"value":0}
  jump b1(v0,v2,v3,v7,v9,v10)
block b1(v11:mutbuf,v13:u64,v14:u64,v15:u64,v16:u64,v17:u64)
  v18:u64 = call(v11,v14) {"function":"qmodulec0_f21"}
  v19:bool = compare.lt(v17,v18)
  branch v19 b2(v11,v13,v14,v15,v16,v17) b3(v11,v15)
block b2(v20:mutbuf,v22:u64,v23:u64,v24:u64,v25:u64,v26:u64)
  v34:u64 = const() {"value":1}
  v35:bool = compare.eq(v22,v34)
  branch v35 b4(v20,v22,v23,v24,v25,v26) b6(v20,v22,v23,v24,v25,v26,v25)
block b3(v27:mutbuf,v31:u64)
  ret(v31)
block b4(v36:mutbuf,v38:u64,v39:u64,v40:u64,v41:u64,v42:u64)
  v52:u64 = const() {"value":1}
  v53:u64 = call(v36,v41,v52) {"function":"qmodulec0_f23"}
  jump b6(v36,v38,v39,v40,v41,v42,v53)
block b6(v54:mutbuf,v56:u64,v57:u64,v58:u64,v59:u64,v60:u64,v61:u64)
  v62:u64 = const() {"value":8}
  v63:u64 = int.mul.wrap(v60,v62)
  v64:u64 = int.add.wrap(v58,v63)
  v65:u64 = call(v54,v61) {"function":"qmodulea0_f25"}
  v66:u64 = call(v54,v64,v65) {"function":"qmodulec0_f40"}
  v67:u64 = call(v54,v59) {"function":"qmodulec0_f22"}
  v68:u64 = const() {"value":1}
  v69:u64 = int.add.wrap(v60,v68)
  jump b1(v54,v56,v57,v58,v67,v69)
end
fn qmodulej0_f14(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":134217728}
  v3:u64 = call(v1,v2) {"function":"qmoduleg0_f45"}
  v4:u64 = const() {"value":0}
  v5:bool = compare.eq(v3,v4)
  branch v5 b1(v0,v1) b2(v0,v1)
block b1(v6:readbuf,v7:mutbuf)
  v10:u64 = const() {"value":1}
  ret(v10)
block b2(v8:readbuf,v9:mutbuf)
  v11:u64 = const() {"value":4096}
  v12:u64 = const() {"value":448}
  v13:u64 = int.add.wrap(v11,v12)
  v14:u64 = call(v9,v13) {"function":"qmodulec0_f41"}
  v15:u64 = const() {"value":134217728}
  v16:u64 = call(v9,v14,v15) {"function":"qmodulea0_f23"}
  v17:u64 = call(v9,v16) {"function":"qmodulec0_f29"}
  v18:u64 = const() {"value":0}
  v19:bool = compare.ne(v17,v18)
  branch v19 b3(v8,v9,v17) b4(v8,v9,v16)
block b3(v20:readbuf,v21:mutbuf,v23:u64)
  v28:u64 = const() {"value":2}
  v29:bool = compare.eq(v23,v28)
  v30:u64 = const() {"value":60}
  v31:u64 = const() {"value":59}
  v32:u64 = select(v29,v30,v31)
  v33:u64 = call(v21,v32) {"function":"qmodulea0_f7"}
  ret(v33)
block b4(v24:readbuf,v25:mutbuf,v26:u64)
  v34:u64 = call(v25,v26) {"function":"qmodulej0_f12"}
  v35:u64 = const() {"value":0}
  v36:bool = compare.eq(v34,v35)
  branch v36 b5(v24,v25) b6(v24,v25,v34)
block b5(v37:readbuf,v38:mutbuf)
  v47:u64 = const() {"value":61}
  v48:u64 = call(v38,v47) {"function":"qmodulea0_f7"}
  ret(v48)
block b6(v42:readbuf,v43:mutbuf,v46:u64)
  v49:u64 = const() {"value":1}
  v50:u64 = call(v43,v46,v49) {"function":"qmodulec0_f23"}
  v51:u64 = const() {"value":4096}
  v52:u64 = const() {"value":464}
  v53:u64 = int.add.wrap(v51,v52)
  v54:u64 = call(v43,v53) {"function":"qmodulec0_f41"}
  v55:u64 = call(v43,v50) {"function":"qmodulec0_f21"}
  v56:bool = compare.ne(v54,v55)
  branch v56 b7(v42,v43) b8(v42,v43,v46,v50)
block b7(v57:readbuf,v58:mutbuf)
  v69:u64 = const() {"value":62}
  v70:u64 = call(v58,v69) {"function":"qmodulea0_f7"}
  ret(v70)
block b8(v63:readbuf,v64:mutbuf,v67:u64,v68:u64)
  v71:u64 = const() {"value":24}
  v72:u64 = int.add.wrap(v68,v71)
  v73:u64 = const() {"value":0}
  jump b9(v63,v64,v67,v72,v73)
block b9(v74:readbuf,v75:mutbuf,v78:u64,v80:u64,v81:u64)
  v82:u64 = const() {"value":4096}
  v83:u64 = const() {"value":464}
  v84:u64 = int.add.wrap(v82,v83)
  v85:u64 = call(v75,v84) {"function":"qmodulec0_f41"}
  v86:bool = compare.lt(v81,v85)
  branch v86 b10(v74,v75,v78,v80,v81) b11(v74,v75,v78)
block b10(v87:readbuf,v88:mutbuf,v91:u64,v93:u64,v94:u64)
  v103:u64 = call(v88,v94) {"function":"qmoduleg0_f35"}
  v104:u64 = const() {"value":8}
  v105:u64 = int.add.wrap(v103,v104)
  v106:u64 = call(v88,v105) {"function":"qmodulec0_f41"}
  v107:u64 = const() {"value":1}
  v108:u64 = call(v88,v93,v107) {"function":"qmodulec0_f23"}
  v109:u64 = call(v88,v108) {"function":"qmodulea0_f25"}
  v110:bool = compare.ne(v106,v109)
  branch v110 b12(v87,v88) b13(v87,v88,v91,v93,v94)
block b11(v95:readbuf,v96:mutbuf,v99:u64)
  v132:u64 = const() {"value":4096}
  v133:u64 = const() {"value":520}
  v134:u64 = int.add.wrap(v132,v133)
  v135:u64 = call(v96,v134,v99) {"function":"qmodulec0_f40"}
  v136:u64 = const() {"value":2}
  v137:u64 = call(v96,v99,v136) {"function":"qmodulej0_f13"}
  v138:u64 = call(v96,v99,v136) {"function":"qmodulec0_f23"}
  v139:u64 = call(v96,v138) {"function":"qmodulec0_f21"}
  v140:u64 = const() {"value":220}
  v141:u64 = call(v96,v137,v139,v140) {"function":"qmoduleg0_f46"}
  ret(v141)
block b12(v111:readbuf,v112:mutbuf)
  v127:u64 = const() {"value":62}
  v128:u64 = call(v112,v127) {"function":"qmodulea0_f7"}
  ret(v128)
block b13(v119:readbuf,v120:mutbuf,v123:u64,v125:u64,v126:u64)
  v129:u64 = call(v120,v125) {"function":"qmodulec0_f22"}
  v130:u64 = const() {"value":1}
  v131:u64 = int.add.wrap(v126,v130)
  jump b9(v119,v120,v123,v129,v131)
end
fn qmodulej0_f15(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = call(v1) {"function":"qmoduleg0_f47"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.eq(v2,v3)
  branch v4 b1(v0,v1) b2(v0,v1)
block b1(v5:readbuf,v6:mutbuf)
  v9:u64 = const() {"value":1}
  ret(v9)
block b2(v7:readbuf,v8:mutbuf)
  v10:u64 = const() {"value":0}
  jump b3(v7,v8,v10)
block b3(v11:readbuf,v12:mutbuf,v13:u64)
  v14:u64 = const() {"value":4096}
  v15:u64 = const() {"value":464}
  v16:u64 = int.add.wrap(v14,v15)
  v17:u64 = call(v12,v16) {"function":"qmodulec0_f41"}
  v18:bool = compare.lt(v13,v17)
  branch v18 b4(v11,v12,v13) b5(v11,v12)
block b4(v19:readbuf,v20:mutbuf,v21:u64)
  v25:u64 = call(v20,v21) {"function":"qmoduleg0_f35"}
  v26:u64 = const() {"value":8}
  v27:u64 = int.add.wrap(v25,v26)
  v28:u64 = call(v20,v27) {"function":"qmodulec0_f41"}
  v29:u64 = call(v19,v28) {"function":"qmoduleg0_f31"}
  v30:u64 = const() {"value":0}
  v31:bool = compare.ne(v29,v30)
  branch v31 b6(v19,v20,v21) b10(v19,v20,v21)
block b5(v22:readbuf,v23:mutbuf)
  v53:u64 = call(v23) {"function":"qmodulec0_f48"}
  v54:u64 = const() {"value":0}
  jump b11(v22,v23,v54,v53)
block b6(v32:readbuf,v33:mutbuf,v34:u64)
  v38:u64 = call(v32,v33,v34) {"function":"qmoduleg0_f40"}
  v39:u64 = const() {"value":0}
  v40:bool = compare.eq(v38,v39)
  branch v40 b8(v32,v33) b10(v32,v33,v34)
block b8(v41:readbuf,v42:mutbuf)
  v47:u64 = const() {"value":1}
  ret(v47)
block b10(v48:readbuf,v49:mutbuf,v50:u64)
  v51:u64 = const() {"value":1}
  v52:u64 = int.add.wrap(v50,v51)
  jump b3(v48,v49,v52)
block b11(v55:readbuf,v56:mutbuf,v57:u64,v58:u64)
  v59:u64 = const() {"value":4096}
  v60:u64 = const() {"value":208}
  v61:u64 = int.add.wrap(v59,v60)
  v62:u64 = call(v56,v61) {"function":"qmodulec0_f41"}
  v63:bool = compare.lt(v57,v62)
  branch v63 b12(v55,v56,v57,v58) b13(v55,v56,v58)
block b12(v64:readbuf,v65:mutbuf,v66:u64,v67:u64)
  v72:u64 = call(v65,v66) {"function":"qmoduleg0_f37"}
  v73:u64 = const() {"value":8}
  v74:u64 = int.add.wrap(v72,v73)
  v75:u64 = call(v65,v74) {"function":"qmodulec0_f41"}
  v76:u64 = call(v64,v75) {"function":"qmoduleg0_f29"}
  v77:u64 = int.mul.wrap(v76,v73)
  v78:u64 = call(v65,v77) {"function":"qmodulec0_f42"}
  v79:u64 = const() {"value":0}
  jump b14(v64,v65,v66,v67,v72,v75,v76,v78,v79)
block b13(v68:readbuf,v69:mutbuf,v71:u64)
  v184:u64 = call(v69) {"function":"qmodulec0_f48"}
  v185:u64 = const() {"value":0}
  jump b22(v68,v69,v185,v71,v184)
block b14(v80:readbuf,v81:mutbuf,v82:u64,v83:u64,v84:u64,v85:u64,v86:u64,v87:u64,v88:u64)
  v89:bool = compare.lt(v88,v86)
  branch v89 b15(v80,v81,v82,v83,v84,v85,v86,v87,v88) b16(v80,v81,v82,v83,v84,v87)
block b15(v90:readbuf,v91:mutbuf,v92:u64,v93:u64,v94:u64,v95:u64,v96:u64,v97:u64,v98:u64)
  v108:u64 = const() {"value":0}
  v109:u64 = const() {"value":16}
  v110:bool = compare.le(v95,v109)
  branch v110 b17(v90,v91,v92,v93,v94,v95,v96,v97,v98) b18(v90,v91,v92,v93,v94,v95,v96,v97,v98)
block b16(v99:readbuf,v100:mutbuf,v101:u64,v102:u64,v103:u64,v106:u64)
  v180:u64 = const() {"value":0}
  v181:u64 = call(v100,v103,v106,v180) {"function":"qmoduleg0_f41"}
  v182:u64 = const() {"value":1}
  v183:u64 = int.add.wrap(v101,v182)
  jump b11(v99,v100,v183,v102)
block b17(v111:readbuf,v112:mutbuf,v113:u64,v114:u64,v115:u64,v116:u64,v117:u64,v118:u64,v119:u64)
  v131:u64 = call(v112,v115) {"function":"qmodulec0_f41"}
  v132:u64 = call(v112,v131) {"function":"qmodulec0_f44"}
  jump b21(v111,v112,v113,v114,v115,v116,v117,v118,v119,v132)
block b18(v121:readbuf,v122:mutbuf,v123:u64,v124:u64,v125:u64,v126:u64,v127:u64,v128:u64,v129:u64)
  v133:u64 = call(v122) {"function":"qmodulea0_f12"}
  v134:u64 = const() {"value":0}
  v135:bool = compare.eq(v133,v134)
  branch v135 b19(v121,v122) b21(v121,v122,v123,v124,v125,v126,v127,v128,v129,v133)
block b19(v136:readbuf,v137:mutbuf)
  v156:u64 = const() {"value":1}
  ret(v156)
block b21(v157:readbuf,v158:mutbuf,v159:u64,v160:u64,v161:u64,v162:u64,v163:u64,v164:u64,v165:u64,v166:u64)
  v167:u64 = const() {"value":8}
  v168:u64 = int.mul.wrap(v165,v167)
  v169:u64 = int.add.wrap(v164,v168)
  v170:u64 = call(v158,v169,v166) {"function":"qmodulec0_f40"}
  v171:u64 = call(v162) {"function":"qmodulec0_f17"}
  v172:u64 = const() {"value":160}
  v173:u64 = int.add.wrap(v171,v172)
  v174:u64 = int.add.wrap(v173,v168)
  v175:u64 = call(v157,v174) {"function":"qmodulec0_f39"}
  v176:u64 = call(v158,v166,v175) {"function":"qmoduleg0_f51"}
  v177:u64 = call(v158,v160,v176) {"function":"qmodulec0_f50"}
  v178:u64 = const() {"value":1}
  v179:u64 = int.add.wrap(v165,v178)
  jump b14(v157,v158,v159,v160,v161,v162,v163,v164,v179)
block b22(v186:readbuf,v187:mutbuf,v188:u64,v189:u64,v190:u64)
  v191:u64 = const() {"value":4096}
  v192:u64 = const() {"value":464}
  v193:u64 = int.add.wrap(v191,v192)
  v194:u64 = call(v187,v193) {"function":"qmodulec0_f41"}
  v195:bool = compare.lt(v188,v194)
  branch v195 b23(v186,v187,v188,v189,v190) b24(v186,v187,v189,v190)
block b23(v196:readbuf,v197:mutbuf,v198:u64,v199:u64,v200:u64)
  v206:u64 = call(v197,v198) {"function":"qmoduleg0_f35"}
  v207:u64 = const() {"value":16}
  v208:u64 = int.add.wrap(v206,v207)
  v209:u64 = call(v197,v208) {"function":"qmodulec0_f41"}
  v210:u64 = const() {"value":24}
  v211:u64 = int.add.wrap(v206,v210)
  v212:u64 = call(v197,v211) {"function":"qmodulec0_f41"}
  v213:u64 = call(v197,v200,v209,v212) {"function":"qmoduleg0_f98"}
  v214:u64 = const() {"value":1}
  v215:u64 = int.add.wrap(v198,v214)
  jump b22(v196,v197,v215,v199,v200)
block b24(v201:readbuf,v202:mutbuf,v204:u64,v205:u64)
  v216:u64 = call(v202) {"function":"qmodulea0_f50"}
  v217:u64 = const() {"value":28}
  v218:u64 = call(v202,v217) {"function":"qmodulea0_f36"}
  v219:u64 = const() {"value":4096}
  v220:u64 = const() {"value":448}
  v221:u64 = int.add.wrap(v219,v220)
  v222:u64 = call(v202,v221) {"function":"qmodulec0_f41"}
  v223:u64 = const() {"value":134217728}
  v224:u64 = call(v202,v222,v223) {"function":"qmodulea0_f23"}
  v225:u64 = call(v202,v224) {"function":"qmodulec0_f44"}
  v226:u64 = call(v202,v216,v218,v225) {"function":"qmodulea0_f53"}
  v227:u64 = const() {"value":64}
  v228:u64 = call(v202,v227) {"function":"qmodulea0_f36"}
  v229:u64 = call(v202,v228,v205,v204,v216) {"function":"qmoduleg0_f52"}
  v230:u64 = const() {"value":0}
  ret(v230)
end
fn qmodulej0_f16(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  jump b1(v0,v1,v2)
block b1(v3:readbuf,v4:mutbuf,v5:u64)
  v6:u64 = const() {"value":4096}
  v7:u64 = const() {"value":464}
  v8:u64 = int.add.wrap(v6,v7)
  v9:u64 = call(v4,v8) {"function":"qmodulec0_f41"}
  v10:bool = compare.lt(v5,v9)
  branch v10 b2(v3,v4,v5) b3(v3,v4)
block b2(v11:readbuf,v12:mutbuf,v13:u64)
  v17:u64 = call(v12,v13) {"function":"qmoduleg0_f35"}
  v18:u64 = const() {"value":8}
  v19:u64 = int.add.wrap(v17,v18)
  v20:u64 = call(v12,v19) {"function":"qmodulec0_f41"}
  v21:u64 = const() {"value":16}
  v22:bool = compare.gt(v20,v21)
  branch v22 b4(v11,v12) b5(v11,v12,v13)
block b3(v14:readbuf,v15:mutbuf)
  v33:u64 = const() {"value":0}
  jump b6(v14,v15,v33)
block b4(v23:readbuf,v24:mutbuf)
  v29:u64 = const() {"value":63}
  v30:u64 = call(v24,v29) {"function":"qmodulea0_f7"}
  ret(v30)
block b5(v26:readbuf,v27:mutbuf,v28:u64)
  v31:u64 = const() {"value":1}
  v32:u64 = int.add.wrap(v28,v31)
  jump b1(v26,v27,v32)
block b6(v34:readbuf,v35:mutbuf,v36:u64)
  v37:u64 = const() {"value":4096}
  v38:u64 = const() {"value":208}
  v39:u64 = int.add.wrap(v37,v38)
  v40:u64 = call(v35,v39) {"function":"qmodulec0_f41"}
  v41:bool = compare.lt(v36,v40)
  branch v41 b7(v34,v35,v36) b8(v34,v35)
block b7(v42:readbuf,v43:mutbuf,v44:u64)
  v48:u64 = call(v43,v44) {"function":"qmoduleg0_f36"}
  v49:u64 = const() {"value":16}
  v50:bool = compare.gt(v48,v49)
  branch v50 b9(v42,v43) b10(v42,v43,v44)
block b8(v45:readbuf,v46:mutbuf)
  v61:u64 = const() {"value":4096}
  v62:u64 = const() {"value":432}
  v63:u64 = int.add.wrap(v61,v62)
  v64:u64 = call(v46,v63) {"function":"qmodulec0_f41"}
  v65:u64 = const() {"value":2048}
  v66:u64 = call(v46,v64,v65) {"function":"qmodulea0_f23"}
  v67:u64 = call(v46,v66) {"function":"qmodulej0_f72"}
  v68:u64 = const() {"value":0}
  v69:bool = compare.ne(v67,v68)
  branch v69 b11(v45,v46,v66) b18(v45,v46,v66)
block b9(v51:readbuf,v52:mutbuf)
  v57:u64 = const() {"value":63}
  v58:u64 = call(v52,v57) {"function":"qmodulea0_f7"}
  ret(v58)
block b10(v54:readbuf,v55:mutbuf,v56:u64)
  v59:u64 = const() {"value":1}
  v60:u64 = int.add.wrap(v56,v59)
  jump b6(v54,v55,v60)
block b11(v70:readbuf,v71:mutbuf,v73:u64)
  v80:u64 = const() {"value":0}
  jump b13(v70,v71,v80,v73)
block b13(v81:readbuf,v82:mutbuf,v83:u64,v84:u64)
  v86:u64 = const() {"value":4096}
  v87:u64 = const() {"value":464}
  v88:u64 = int.add.wrap(v86,v87)
  v89:u64 = call(v82,v88) {"function":"qmodulec0_f41"}
  v90:bool = compare.lt(v83,v89)
  branch v90 b14(v81,v82,v83,v84) b18(v81,v82,v84)
block b14(v91:readbuf,v92:mutbuf,v93:u64,v94:u64)
  v101:u64 = call(v91,v92,v93) {"function":"qmoduleg0_f40"}
  v102:u64 = const() {"value":0}
  v103:bool = compare.eq(v101,v102)
  branch v103 b16(v91,v92) b17(v91,v92,v93,v94)
block b16(v104:readbuf,v105:mutbuf)
  v114:u64 = const() {"value":1}
  ret(v114)
block b17(v109:readbuf,v110:mutbuf,v111:u64,v112:u64)
  v115:u64 = const() {"value":1}
  v116:u64 = int.add.wrap(v111,v115)
  jump b13(v109,v110,v116,v112)
block b18(v117:readbuf,v118:mutbuf,v120:u64)
  v122:u64 = call(v118) {"function":"qmodulec0_f48"}
  v123:u64 = const() {"value":0}
  jump b19(v117,v118,v123,v120,v122)
block b19(v124:readbuf,v125:mutbuf,v126:u64,v127:u64,v129:u64)
  v130:u64 = const() {"value":4096}
  v131:u64 = const() {"value":208}
  v132:u64 = int.add.wrap(v130,v131)
  v133:u64 = call(v125,v132) {"function":"qmodulec0_f41"}
  v134:bool = compare.lt(v126,v133)
  branch v134 b20(v124,v125,v126,v127,v129) b21(v124,v125,v127,v129)
block b20(v135:readbuf,v136:mutbuf,v137:u64,v138:u64,v140:u64)
  v147:u64 = call(v136,v137) {"function":"qmoduleg0_f37"}
  v148:u64 = call(v136,v147) {"function":"qmodulec0_f41"}
  v149:u64 = call(v136,v148) {"function":"qmodulec0_f44"}
  v150:u64 = call(v136,v149) {"function":"qmoduleg0_f43"}
  v151:u64 = const() {"value":0}
  v152:u64 = call(v136,v147,v150,v151) {"function":"qmoduleg0_f41"}
  v153:u64 = const() {"value":8}
  v154:u64 = int.add.wrap(v147,v153)
  v155:u64 = call(v136,v154) {"function":"qmodulec0_f41"}
  v156:u64 = call(v136,v149,v155) {"function":"qmoduleg0_f51"}
  v157:u64 = call(v136,v140,v156) {"function":"qmodulec0_f50"}
  v158:u64 = const() {"value":1}
  v159:u64 = int.add.wrap(v137,v158)
  jump b19(v135,v136,v159,v138,v140)
block b21(v141:readbuf,v142:mutbuf,v144:u64,v146:u64)
  v160:u64 = call(v142) {"function":"qmodulec0_f48"}
  v161:u64 = const() {"value":0}
  jump b22(v141,v142,v161,v144,v146,v160)
block b22(v162:readbuf,v163:mutbuf,v164:u64,v165:u64,v167:u64,v168:u64)
  v169:u64 = const() {"value":4096}
  v170:u64 = const() {"value":464}
  v171:u64 = int.add.wrap(v169,v170)
  v172:u64 = call(v163,v171) {"function":"qmodulec0_f41"}
  v173:bool = compare.lt(v164,v172)
  branch v173 b23(v162,v163,v164,v165,v167,v168) b24(v162,v163,v165,v167,v168)
block b23(v174:readbuf,v175:mutbuf,v176:u64,v177:u64,v179:u64,v180:u64)
  v188:u64 = call(v175,v176) {"function":"qmoduleg0_f35"}
  v189:u64 = const() {"value":16}
  v190:u64 = int.add.wrap(v188,v189)
  v191:u64 = call(v175,v190) {"function":"qmodulec0_f41"}
  v192:u64 = const() {"value":24}
  v193:u64 = int.add.wrap(v188,v192)
  v194:u64 = call(v175,v193) {"function":"qmodulec0_f41"}
  v195:u64 = call(v175,v180,v191,v194) {"function":"qmoduleg0_f98"}
  v196:u64 = const() {"value":1}
  v197:u64 = int.add.wrap(v176,v196)
  jump b22(v174,v175,v197,v177,v179,v180)
block b24(v181:readbuf,v182:mutbuf,v184:u64,v186:u64,v187:u64)
  v198:u64 = call(v182,v184) {"function":"qmodulec0_f44"}
  v199:u64 = const() {"value":4096}
  v200:u64 = const() {"value":448}
  v201:u64 = int.add.wrap(v199,v200)
  v202:u64 = call(v182,v201) {"function":"qmodulec0_f41"}
  v203:u64 = call(v182,v202) {"function":"qmodulec0_f44"}
  v204:u64 = call(v182,v198,v187,v186,v203) {"function":"qmoduleg0_f52"}
  v205:u64 = const() {"value":0}
  ret(v205)
end
fn qmodulej0_f40(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0) {"function":"qmodulec0_f48"}
  v4:u64 = const() {"value":5}
  v5:u64 = call(v0,v4) {"function":"qmodulec0_f45"}
  v6:u64 = call(v0,v3,v5) {"function":"qmodulec0_f50"}
  v7:u64 = call(v0,v1) {"function":"qmodulec0_f45"}
  v8:u64 = call(v0,v3,v7) {"function":"qmodulec0_f50"}
  v9:u64 = call(v0,v3,v4,v2) {"function":"qmoduleg0_f50"}
  ret(v9)
end
fn qmodulej0_f47(v0:readbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":8}
  v5:u64 = int.mul.wrap(v3,v4)
  v6:u64 = call(v1,v5) {"function":"qmodulec0_f42"}
  v7:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v6,v7)
block b1(v8:readbuf,v9:mutbuf,v10:u64,v11:u64,v12:u64,v13:u64)
  v14:bool = compare.lt(v13,v11)
  branch v14 b2(v8,v9,v10,v11,v12,v13) b3(v8,v9,v12)
block b2(v15:readbuf,v16:mutbuf,v17:u64,v18:u64,v19:u64,v20:u64)
  v27:u64 = const() {"value":8}
  v28:u64 = int.mul.wrap(v20,v27)
  v29:u64 = int.add.wrap(v17,v28)
  v30:u64 = call(v15,v29) {"function":"qmodulec0_f39"}
  v31:u64 = call(v16,v30) {"function":"qmoduleg0_f55"}
  v32:u64 = const() {"value":0}
  v33:bool = compare.eq(v31,v32)
  branch v33 b4(v15,v16) b5(v15,v16,v17,v18,v19,v20,v31)
block b3(v21:readbuf,v22:mutbuf,v25:u64)
  ret(v25)
block b4(v34:readbuf,v35:mutbuf)
  v48:u64 = const() {"value":0}
  ret(v48)
block b5(v41:readbuf,v42:mutbuf,v43:u64,v44:u64,v45:u64,v46:u64,v47:u64)
  v49:u64 = const() {"value":8}
  v50:u64 = int.mul.wrap(v46,v49)
  v51:u64 = int.add.wrap(v45,v50)
  v52:u64 = call(v42,v51,v47) {"function":"qmodulec0_f40"}
  v53:u64 = const() {"value":1}
  v54:u64 = int.add.wrap(v46,v53)
  jump b1(v41,v42,v43,v44,v45,v54)
end
fn qmodulej0_f72(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":10}
  v3:u64 = const() {"value":8029124779534350191}
  v4:u64 = const() {"value":25974}
  v5:u64 = const() {"value":0}
  v6:u64 = call(v0,v1,v2,v3,v4,v5) {"function":"qmodulec0_f26"}
  v7:bool = compare.ne(v6,v5)
  branch v7 b1(v0) b2(v0,v1)
block b1(v8:mutbuf)
  v12:u64 = const() {"value":1}
  ret(v12)
block b2(v10:mutbuf,v11:u64)
  v13:u64 = const() {"value":10}
  v14:u64 = const() {"value":8242764286857738095}
  v15:u64 = const() {"value":28783}
  v16:u64 = const() {"value":0}
  v17:u64 = call(v10,v11,v13,v14,v15,v16) {"function":"qmodulec0_f26"}
  v18:bool = compare.ne(v17,v16)
  branch v18 b3(v10) b4(v10,v11)
block b3(v19:mutbuf)
  v23:u64 = const() {"value":1}
  ret(v23)
block b4(v21:mutbuf,v22:u64)
  v24:u64 = const() {"value":8}
  v25:u64 = const() {"value":7236832901325746028}
  v26:u64 = const() {"value":0}
  v27:u64 = call(v21,v22,v24,v25,v26,v26) {"function":"qmodulec0_f26"}
  v28:bool = compare.ne(v27,v26)
  branch v28 b5(v21) b6(v21,v22)
block b5(v29:mutbuf)
  v33:u64 = const() {"value":1}
  ret(v33)
block b6(v31:mutbuf,v32:u64)
  v34:u64 = const() {"value":14}
  v35:u64 = const() {"value":8247267869371492451}
  v36:u64 = const() {"value":114845100826489}
  v37:u64 = const() {"value":0}
  v38:u64 = call(v31,v32,v34,v35,v36,v37) {"function":"qmodulec0_f26"}
  v39:bool = compare.ne(v38,v37)
  branch v39 b7(v31) b8(v31,v32)
block b7(v40:mutbuf)
  v44:u64 = const() {"value":1}
  ret(v44)
block b8(v42:mutbuf,v43:u64)
  v45:u64 = const() {"value":9}
  v46:u64 = const() {"value":8029969187350866019}
  v47:u64 = const() {"value":112}
  v48:u64 = const() {"value":0}
  v49:u64 = call(v42,v43,v45,v46,v47,v48) {"function":"qmodulec0_f26"}
  v50:bool = compare.ne(v49,v48)
  v51:u64 = const() {"value":1}
  v52:u64 = select(v50,v51,v48)
  ret(v52)
end
fn qk0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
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
  v27:usize = buffer.len(v19)
  v28:u64 = int.cast(v27) {"mode":"wrap"}
  v29:u64 = const() {"value":134217728}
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
  v40:u64 = call(v36,v39) {"function":"qmodulec0_f41"}
  v41:u64 = const() {"value":3544424502391818568}
  v42:bool = compare.ne(v40,v41)
  branch v42 b8(v34,v35,v36,v42) b7(v34,v35,v36)
block b7(v43:readbuf,v44:mutbuf,v45:mutbuf)
  v51:u64 = const() {"value":100663296}
  v52:u64 = call(v43,v51) {"function":"qmodulec0_f39"}
  v53:u64 = const() {"value":3544424549871339848}
  v54:bool = compare.ne(v52,v53)
  jump b8(v43,v44,v45,v54)
block b8(v47:readbuf,v48:mutbuf,v49:mutbuf,v50:bool)
  branch v50 b10(v47,v48,v49,v50) b9(v47,v48,v49)
block b9(v55:readbuf,v56:mutbuf,v57:mutbuf)
  v63:u64 = const() {"value":100663296}
  v64:u64 = const() {"value":48}
  v65:u64 = int.add.wrap(v63,v64)
  v66:u64 = call(v55,v65) {"function":"qmodulec0_f39"}
  v67:u64 = const() {"value":1}
  v68:bool = compare.ne(v66,v67)
  jump b10(v55,v56,v57,v68)
block b10(v59:readbuf,v60:mutbuf,v61:mutbuf,v62:bool)
  branch v62 b11(v59,v60,v61) b12(v59,v60,v61)
block b11(v69:readbuf,v70:mutbuf,v71:mutbuf)
  v75:u64 = call(v71) {"function":"qmodulec0_f38"}
  v76:u32 = int.cast(v75) {"mode":"wrap"}
  ret(v76)
block b12(v72:readbuf,v73:mutbuf,v74:mutbuf)
  v77:u64 = const() {"value":4096}
  v78:u64 = const() {"value":96}
  v79:u64 = int.add.wrap(v77,v78)
  v80:u64 = call(v74,v79) {"function":"qmodulec0_f41"}
  v81:u64 = const() {"value":0}
  v82:bool = compare.ne(v80,v81)
  branch v82 b14(v72,v73,v74,v82) b13(v72,v73,v74)
block b13(v83:readbuf,v84:mutbuf,v85:mutbuf)
  v91:u64 = const() {"value":4096}
  v92:u64 = const() {"value":112}
  v93:u64 = int.add.wrap(v91,v92)
  v94:u64 = call(v85,v93) {"function":"qmodulec0_f41"}
  v95:u64 = const() {"value":0}
  v96:bool = compare.ne(v94,v95)
  jump b14(v83,v84,v85,v96)
block b14(v87:readbuf,v88:mutbuf,v89:mutbuf,v90:bool)
  branch v90 b16(v87,v88,v89,v90) b15(v87,v88,v89)
block b15(v97:readbuf,v98:mutbuf,v99:mutbuf)
  v105:u64 = const() {"value":4096}
  v106:u64 = const() {"value":312}
  v107:u64 = int.add.wrap(v105,v106)
  v108:u64 = call(v99,v107) {"function":"qmodulec0_f41"}
  v109:u64 = const() {"value":0}
  v110:bool = compare.ne(v108,v109)
  jump b16(v97,v98,v99,v110)
block b16(v101:readbuf,v102:mutbuf,v103:mutbuf,v104:bool)
  branch v104 b18(v101,v102,v103,v104) b17(v101,v102,v103)
block b17(v111:readbuf,v112:mutbuf,v113:mutbuf)
  v119:u64 = const() {"value":4096}
  v120:u64 = const() {"value":120}
  v121:u64 = int.add.wrap(v119,v120)
  v122:u64 = call(v113,v121) {"function":"qmodulec0_f41"}
  v123:u64 = const() {"value":1000}
  v124:bool = compare.ne(v122,v123)
  jump b18(v111,v112,v113,v124)
block b18(v115:readbuf,v116:mutbuf,v117:mutbuf,v118:bool)
  branch v118 b19(v115,v116,v117) b20(v115,v116,v117)
block b19(v125:readbuf,v126:mutbuf,v127:mutbuf)
  v131:u64 = call(v127) {"function":"qmodulec0_f38"}
  v132:u32 = int.cast(v131) {"mode":"wrap"}
  ret(v132)
block b20(v128:readbuf,v129:mutbuf,v130:mutbuf)
  v133:u64 = call(v128,v130) {"function":"qmodulek0_f4"}
  v134:u64 = const() {"value":0}
  v135:bool = compare.eq(v133,v134)
  branch v135 b21(v128,v129,v130) b22(v128,v129,v130)
block b21(v136:readbuf,v137:mutbuf,v138:mutbuf)
  v142:u64 = const() {"value":1}
  v143:u32 = call(v137,v138,v142) {"function":"qmodulea0_f1"}
  ret(v143)
block b22(v139:readbuf,v140:mutbuf,v141:mutbuf)
  v144:u64 = const() {"value":4096}
  v145:u64 = const() {"value":384}
  v146:u64 = int.add.wrap(v144,v145)
  v147:u64 = call(v141,v146) {"function":"qmodulec0_f41"}
  v148:u64 = const() {"value":80}
  v149:u64 = int.add.wrap(v147,v148)
  v150:u64 = call(v141,v149) {"function":"qmodulec0_f41"}
  v151:u64 = call(v141,v146,v150) {"function":"qmodulec0_f40"}
  v152:u64 = call(v141,v146) {"function":"qmodulec0_f41"}
  v153:u64 = const() {"value":0}
  v154:bool = compare.ne(v152,v153)
  branch v154 b23(v139,v140,v141) b24(v139,v140,v141)
block b23(v155:readbuf,v156:mutbuf,v157:mutbuf)
  v163:u64 = const() {"value":4096}
  v164:u64 = const() {"value":120}
  v165:u64 = int.add.wrap(v163,v164)
  v166:u64 = const() {"value":100}
  v167:u64 = call(v157,v165,v166) {"function":"qmodulec0_f40"}
  v168:u64 = const() {"value":21}
  v169:u32 = call(v156,v157,v168) {"function":"qmodulea0_f1"}
  ret(v169)
block b24(v159:readbuf,v160:mutbuf,v161:mutbuf)
  v170:u64 = call(v159,v161) {"function":"qmodulek0_f24"}
  v171:u64 = const() {"value":0}
  v172:bool = compare.eq(v170,v171)
  branch v172 b25(v159,v160,v161) b26(v159,v160,v161,v170)
block b25(v173:readbuf,v174:mutbuf,v175:mutbuf)
  v183:u64 = const() {"value":1}
  v184:u32 = call(v174,v175,v183) {"function":"qmodulea0_f1"}
  ret(v184)
block b26(v178:readbuf,v179:mutbuf,v180:mutbuf,v182:u64)
  v185:u64 = const() {"value":4096}
  v186:u64 = const() {"value":120}
  v187:u64 = int.add.wrap(v185,v186)
  v188:u64 = const() {"value":2000}
  v189:u64 = call(v180,v187,v188) {"function":"qmodulec0_f40"}
  v190:u64 = const() {"value":0}
  v191:u64 = call(v180,v182,v190) {"function":"qmodulec0_f51"}
  v192:u64 = const() {"value":2}
  v193:u32 = call(v179,v180,v192) {"function":"qmodulea0_f1"}
  ret(v193)
end
fn qmodulek0_f1(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = call(v0,v1,v2) {"function":"qmodulea0_f24"}
  v5:u64 = const() {"value":0}
  v6:bool = compare.eq(v4,v5)
  branch v6 b1(v0,v3) b2(v0)
block b1(v7:mutbuf,v10:u64)
  v15:u64 = call(v7,v10) {"function":"qmodulea0_f7"}
  v16:u64 = const() {"value":0}
  ret(v16)
block b2(v11:mutbuf)
  v17:u64 = const() {"value":1}
  ret(v17)
end
fn qmodulek0_f2(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = call(v0,v1) {"function":"qmodulec0_f19"}
  v5:u64 = const() {"value":5}
  v6:bool = compare.ne(v4,v5)
  branch v6 b1(v0,v2) b2(v0,v1,v3)
block b1(v7:mutbuf,v9:u64)
  v15:u64 = call(v7,v9) {"function":"qmodulea0_f7"}
  v16:u64 = const() {"value":0}
  ret(v16)
block b2(v11:mutbuf,v12:u64,v14:u64)
  v17:u64 = const() {"value":24}
  v18:u64 = int.add.wrap(v12,v17)
  v19:u64 = const() {"value":0}
  jump b3(v11,v12,v14,v18,v19)
block b3(v20:mutbuf,v21:u64,v23:u64,v24:u64,v25:u64)
  v26:u64 = call(v20,v21) {"function":"qmodulec0_f21"}
  v27:bool = compare.lt(v25,v26)
  branch v27 b4(v20,v21,v23,v24,v25) b5(v20)
block b4(v28:mutbuf,v29:u64,v31:u64,v32:u64,v33:u64)
  v40:u64 = call(v28,v32) {"function":"qmodulec0_f29"}
  v41:u64 = const() {"value":1}
  v42:bool = compare.eq(v40,v41)
  branch v42 b6(v28,v31) b7(v28,v29,v31,v32,v33)
block b5(v34:mutbuf)
  v60:u64 = const() {"value":1}
  ret(v60)
block b6(v43:mutbuf,v46:u64)
  v55:u64 = call(v43,v46) {"function":"qmodulea0_f7"}
  v56:u64 = const() {"value":0}
  ret(v56)
block b7(v49:mutbuf,v50:u64,v52:u64,v53:u64,v54:u64)
  v57:u64 = call(v49,v53) {"function":"qmodulec0_f22"}
  v58:u64 = const() {"value":1}
  v59:u64 = int.add.wrap(v54,v58)
  jump b3(v49,v50,v52,v57,v59)
end
fn qmodulek0_f3(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0,v2) {"function":"qmodulea0_f36"}
  v4:u64 = call(v0,v1) {"function":"qmodulec0_f19"}
  v5:u64 = const() {"value":4}
  v6:bool = compare.ne(v4,v5)
  branch v6 b2(v0,v1,v3,v6) b1(v0,v1,v3)
block b1(v7:mutbuf,v8:u64,v10:u64)
  v17:u64 = call(v7,v8) {"function":"qmodulec0_f20"}
  v18:u64 = const() {"value":16}
  v19:u64 = int.add.wrap(v10,v18)
  v20:u64 = call(v7,v19) {"function":"qmodulec0_f41"}
  v21:bool = compare.ne(v17,v20)
  jump b2(v7,v8,v10,v21)
block b2(v12:mutbuf,v13:u64,v15:u64,v16:bool)
  branch v16 b3(v12) b4(v12,v13,v15)
block b3(v22:mutbuf)
  v30:u64 = const() {"value":0}
  ret(v30)
block b4(v26:mutbuf,v27:u64,v29:u64)
  v31:u64 = const() {"value":0}
  jump b5(v26,v27,v29,v31)
block b5(v32:mutbuf,v33:u64,v35:u64,v36:u64)
  v37:u64 = call(v32,v33) {"function":"qmodulec0_f20"}
  v38:bool = compare.lt(v36,v37)
  branch v38 b6(v32,v33,v35,v36) b7(v32)
block b6(v39:mutbuf,v40:u64,v42:u64,v43:u64)
  v49:u64 = const() {"value":16}
  v50:u64 = int.add.wrap(v40,v49)
  v51:u64 = int.add.wrap(v50,v43)
  v52:usize = int.cast(v51) {"mode":"wrap"}
  v53:u8 = buffer.load(v39,v52)
  v54:u64 = int.cast(v53) {"mode":"wrap"}
  v55:u64 = const() {"value":8}
  v56:u64 = int.add.wrap(v42,v55)
  v57:u64 = call(v39,v56) {"function":"qmodulec0_f41"}
  v58:u64 = int.add.wrap(v57,v43)
  v59:usize = int.cast(v58) {"mode":"wrap"}
  v60:u8 = buffer.load(v39,v59)
  v61:u64 = int.cast(v60) {"mode":"wrap"}
  v62:bool = compare.ne(v54,v61)
  branch v62 b8(v39) b9(v39,v40,v42,v43)
block b7(v44:mutbuf)
  v76:u64 = const() {"value":1}
  ret(v76)
block b8(v63:mutbuf)
  v73:u64 = const() {"value":0}
  ret(v73)
block b9(v68:mutbuf,v69:u64,v71:u64,v72:u64)
  v74:u64 = const() {"value":1}
  v75:u64 = int.add.wrap(v72,v74)
  jump b5(v68,v69,v71,v75)
end
fn qmodulek0_f4(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":4096}
  v3:u64 = const() {"value":384}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = call(v1,v4) {"function":"qmodulec0_f41"}
  v6:u64 = const() {"value":24}
  v7:u64 = int.add.wrap(v5,v6)
  v8:u64 = call(v1,v7) {"function":"qmodulec0_f41"}
  v9:u64 = call(v1,v8) {"function":"qmodulec0_f19"}
  v10:u64 = const() {"value":6}
  v11:bool = compare.ne(v9,v10)
  branch v11 b2(v0,v1,v8,v11) b1(v0,v1,v8)
block b1(v12:readbuf,v13:mutbuf,v14:u64)
  v20:u64 = const() {"value":2048}
  v21:u64 = call(v13,v14,v20) {"function":"qmodulea0_f23"}
  v22:u64 = call(v13,v21) {"function":"qmodulec0_f19"}
  v23:u64 = const() {"value":4}
  v24:bool = compare.ne(v22,v23)
  jump b2(v12,v13,v14,v24)
block b2(v16:readbuf,v17:mutbuf,v18:u64,v19:bool)
  branch v19 b3(v16,v17) b4(v16,v17,v18)
block b3(v25:readbuf,v26:mutbuf)
  v31:u64 = const() {"value":200}
  v32:u64 = call(v26,v31) {"function":"qmodulea0_f7"}
  v33:u64 = const() {"value":0}
  ret(v33)
block b4(v28:readbuf,v29:mutbuf,v30:u64)
  v34:u64 = const() {"value":2048}
  v35:u64 = call(v29,v30,v34) {"function":"qmodulea0_f23"}
  v36:u64 = const() {"value":76}
  v37:u64 = call(v29,v35,v36) {"function":"qmodulek0_f3"}
  v38:u64 = const() {"value":0}
  v39:bool = compare.ne(v37,v38)
  branch v39 b5(v28,v29,v30) b6(v28,v29,v30,v35)
block b5(v40:readbuf,v41:mutbuf,v42:u64)
  v48:u64 = call(v40,v41,v42) {"function":"qmodulek0_f15"}
  ret(v48)
block b6(v44:readbuf,v45:mutbuf,v46:u64,v47:u64)
  v49:u64 = const() {"value":77}
  v50:u64 = call(v45,v47,v49) {"function":"qmodulek0_f3"}
  v51:u64 = const() {"value":0}
  v52:bool = compare.ne(v50,v51)
  branch v52 b7(v44,v45,v46) b8(v44,v45,v46,v47)
block b7(v53:readbuf,v54:mutbuf,v55:u64)
  v61:u64 = call(v53,v54,v55) {"function":"qmodulek0_f17"}
  ret(v61)
block b8(v57:readbuf,v58:mutbuf,v59:u64,v60:u64)
  v62:u64 = const() {"value":78}
  v63:u64 = call(v58,v60,v62) {"function":"qmodulek0_f3"}
  v64:u64 = const() {"value":0}
  v65:bool = compare.ne(v63,v64)
  branch v65 b9(v57,v58,v59) b10(v57,v58,v59,v60)
block b9(v66:readbuf,v67:mutbuf,v68:u64)
  v74:u64 = call(v66,v67,v68) {"function":"qmodulek0_f20"}
  ret(v74)
block b10(v70:readbuf,v71:mutbuf,v72:u64,v73:u64)
  v75:u64 = const() {"value":79}
  v76:u64 = call(v71,v73,v75) {"function":"qmodulek0_f3"}
  v77:u64 = const() {"value":0}
  v78:bool = compare.ne(v76,v77)
  branch v78 b11(v70,v71,v72,v73) b12(v70,v71,v72,v73)
block b11(v79:readbuf,v80:mutbuf,v81:u64,v82:u64)
  v87:u64 = const() {"value":2048}
  v88:u64 = const() {"value":2097152}
  v89:u64 = bit.or(v87,v88)
  v90:u64 = const() {"value":1203}
  v91:u64 = call(v80,v81,v89,v90) {"function":"qmodulek0_f1"}
  v92:u64 = const() {"value":0}
  v93:bool = compare.eq(v91,v92)
  branch v93 b13(v79,v80) b14(v79,v80,v81,v82)
block b12(v83:readbuf,v84:mutbuf,v85:u64,v86:u64)
  v122:u64 = const() {"value":80}
  v123:u64 = call(v84,v86,v122) {"function":"qmodulek0_f3"}
  v124:u64 = const() {"value":0}
  v125:bool = compare.ne(v123,v124)
  branch v125 b15(v83,v84,v85) b16(v83,v84)
block b13(v94:readbuf,v95:mutbuf)
  v102:u64 = const() {"value":0}
  ret(v102)
block b14(v98:readbuf,v99:mutbuf,v100:u64,v101:u64)
  v103:u64 = call(v99) {"function":"qmodulea0_f50"}
  v104:u64 = const() {"value":12}
  v105:u64 = call(v99,v104) {"function":"qmodulea0_f36"}
  v106:u64 = call(v99,v101) {"function":"qmodulec0_f44"}
  v107:u64 = call(v99,v103,v105,v106) {"function":"qmodulea0_f53"}
  v108:u64 = const() {"value":22}
  v109:u64 = call(v99,v108) {"function":"qmodulea0_f36"}
  v110:u64 = const() {"value":2097152}
  v111:u64 = call(v99,v100,v110) {"function":"qmodulea0_f23"}
  v112:u64 = call(v99,v111) {"function":"qmodulec0_f44"}
  v113:u64 = call(v99,v103,v109,v112) {"function":"qmodulea0_f53"}
  v114:u64 = const() {"value":4096}
  v115:u64 = const() {"value":400}
  v116:u64 = int.add.wrap(v114,v115)
  v117:u64 = call(v99,v116) {"function":"qmodulec0_f41"}
  v118:u64 = const() {"value":11}
  v119:u64 = call(v99,v118) {"function":"qmodulea0_f36"}
  v120:u64 = call(v99,v117,v119,v103) {"function":"qmodulea0_f53"}
  v121:u64 = const() {"value":1}
  ret(v121)
block b15(v126:readbuf,v127:mutbuf,v128:u64)
  v134:u64 = call(v126,v127,v128) {"function":"qmodulek0_f51"}
  ret(v134)
block b16(v130:readbuf,v131:mutbuf)
  v135:u64 = const() {"value":201}
  v136:u64 = call(v131,v135) {"function":"qmodulea0_f7"}
  v137:u64 = const() {"value":0}
  ret(v137)
end
fn qmodulek0_f5(v0:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  v1:u64 = const() {"value":1}
  jump b1(v0,v1)
block b1(v2:u64,v3:u64)
  v4:u64 = const() {"value":2}
  v5:u64 = int.mul.wrap(v2,v4)
  v6:bool = compare.lt(v3,v5)
  branch v6 b2(v2,v3) b3(v3)
block b2(v7:u64,v8:u64)
  v11:u64 = const() {"value":2}
  v12:u64 = int.mul.wrap(v8,v11)
  jump b1(v7,v12)
block b3(v10:u64)
  ret(v10)
end
fn qmodulek0_f6(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = const() {"value":3}
  v5:u64 = int.shr.checked(v3,v4)
  v6:u64 = bit.and(v5,v2)
  jump b1(v0,v1,v2,v3,v6)
block b1(v7:mutbuf,v8:u64,v9:u64,v10:u64,v11:u64)
  v12:u64 = const() {"value":16}
  v13:u64 = int.mul.wrap(v11,v12)
  v14:u64 = int.add.wrap(v8,v13)
  v15:u64 = call(v7,v14) {"function":"qmodulec0_f41"}
  v16:u64 = const() {"value":0}
  v17:bool = compare.ne(v15,v16)
  branch v17 b2(v7,v8,v9,v10,v11) b3(v7,v8,v11)
block b2(v18:mutbuf,v19:u64,v20:u64,v21:u64,v22:u64)
  v28:u64 = const() {"value":16}
  v29:u64 = int.mul.wrap(v22,v28)
  v30:u64 = int.add.wrap(v19,v29)
  v31:u64 = call(v18,v30) {"function":"qmodulec0_f41"}
  v32:bool = compare.eq(v31,v21)
  branch v32 b4(v18,v19,v22) b5(v18,v19,v20,v21,v22)
block b3(v23:mutbuf,v24:u64,v27:u64)
  v49:u64 = const() {"value":16}
  v50:u64 = int.mul.wrap(v27,v49)
  v51:u64 = int.add.wrap(v24,v50)
  ret(v51)
block b4(v33:mutbuf,v34:u64,v37:u64)
  v43:u64 = const() {"value":16}
  v44:u64 = int.mul.wrap(v37,v43)
  v45:u64 = int.add.wrap(v34,v44)
  ret(v45)
block b5(v38:mutbuf,v39:u64,v40:u64,v41:u64,v42:u64)
  v46:u64 = const() {"value":1}
  v47:u64 = int.add.wrap(v42,v46)
  v48:u64 = bit.and(v47,v40)
  jump b1(v38,v39,v40,v41,v48)
end
fn qmodulek0_f7(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":64}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = call(v1,v4) {"function":"qmodulec0_f41"}
  v6:u64 = const() {"value":0}
  v7:bool = compare.eq(v5,v6)
  branch v7 b2(v0,v1,v2,v7) b1(v0,v1,v2)
block b1(v8:readbuf,v9:mutbuf,v10:u64)
  v16:u64 = const() {"value":40}
  v17:u64 = int.add.wrap(v10,v16)
  v18:u64 = call(v9,v17) {"function":"qmodulec0_f41"}
  v19:u64 = const() {"value":0}
  v20:bool = compare.ne(v18,v19)
  jump b2(v8,v9,v10,v20)
block b2(v12:readbuf,v13:mutbuf,v14:u64,v15:bool)
  branch v15 b4(v12,v13,v14,v15) b3(v12,v13,v14)
block b3(v21:readbuf,v22:mutbuf,v23:u64)
  v29:u64 = const() {"value":32}
  v30:u64 = int.add.wrap(v23,v29)
  v31:u64 = call(v22,v30) {"function":"qmodulec0_f41"}
  v32:u64 = const() {"value":0}
  v33:bool = compare.ne(v31,v32)
  jump b4(v21,v22,v23,v33)
block b4(v25:readbuf,v26:mutbuf,v27:u64,v28:bool)
  branch v28 b5(v25,v26) b6(v25,v26,v27)
block b5(v34:readbuf,v35:mutbuf)
  v40:u64 = const() {"value":0}
  ret(v40)
block b6(v37:readbuf,v38:mutbuf,v39:u64)
  v41:u64 = const() {"value":8}
  v42:u64 = int.add.wrap(v39,v41)
  v43:u64 = call(v38,v42) {"function":"qmodulec0_f41"}
  v44:u64 = call(v37,v43) {"function":"qmoduleg0_f30"}
  ret(v44)
end
fn qmodulek0_f8(v0:readbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":4096}
  v5:u64 = const() {"value":8}
  v6:u64 = int.add.wrap(v4,v5)
  v7:u64 = call(v1,v6) {"function":"qmodulec0_f41"}
  v8:u64 = call(v1,v2) {"function":"qmodulec0_f21"}
  v9:u64 = call(v8) {"function":"qmodulek0_f5"}
  v10:u64 = const() {"value":16}
  v11:u64 = int.mul.wrap(v9,v10)
  v12:u64 = call(v1,v11) {"function":"qmodulec0_f42"}
  v13:u64 = const() {"value":24}
  v14:u64 = int.add.wrap(v2,v13)
  v15:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v7,v9,v12,v14,v15)
block b1(v16:readbuf,v17:mutbuf,v18:u64,v19:u64,v20:u64,v21:u64,v22:u64,v23:u64,v24:u64)
  v25:u64 = call(v17,v18) {"function":"qmodulec0_f21"}
  v26:bool = compare.lt(v24,v25)
  branch v26 b2(v16,v17,v18,v19,v20,v21,v22,v23,v24) b3(v16,v17,v19,v20,v21,v22)
block b2(v27:readbuf,v28:mutbuf,v29:u64,v30:u64,v31:u64,v32:u64,v33:u64,v34:u64,v35:u64)
  v45:u64 = call(v28,v34) {"function":"qmoduleg0_f38"}
  v46:u64 = const() {"value":0}
  v47:bool = compare.eq(v45,v46)
  branch v47 b4(v27,v28,v31) b5(v27,v28,v29,v30,v31,v32,v33,v34,v35,v45)
block b3(v36:readbuf,v37:mutbuf,v39:u64,v40:u64,v41:u64,v42:u64)
  v148:u64 = const() {"value":4096}
  v149:u64 = const() {"value":384}
  v150:u64 = int.add.wrap(v148,v149)
  v151:u64 = call(v37,v150) {"function":"qmodulec0_f41"}
  v152:u64 = const() {"value":56}
  v153:u64 = int.add.wrap(v151,v152)
  v154:u64 = call(v37,v153) {"function":"qmodulec0_f41"}
  jump b11(v36,v37,v39,v40,v41,v42,v154)
block b4(v48:readbuf,v49:mutbuf,v52:u64)
  v68:u64 = const() {"value":4096}
  v69:u64 = const() {"value":8}
  v70:u64 = int.add.wrap(v68,v69)
  v71:u64 = call(v49,v70,v52) {"function":"qmodulec0_f40"}
  v72:u64 = const() {"value":0}
  ret(v72)
block b5(v58:readbuf,v59:mutbuf,v60:u64,v61:u64,v62:u64,v63:u64,v64:u64,v65:u64,v66:u64,v67:u64)
  v73:u64 = const() {"value":8}
  v74:u64 = int.add.wrap(v67,v73)
  v75:u64 = call(v59,v74) {"function":"qmodulec0_f41"}
  v76:u64 = call(v58,v75) {"function":"qmoduleg0_f30"}
  v77:u64 = const() {"value":0}
  v78:bool = compare.ne(v76,v77)
  branch v78 b6(v58,v59,v60,v61,v62,v63,v64,v65,v66,v67) b10(v58,v59,v60,v61,v62,v63,v64,v65,v66)
block b6(v79:readbuf,v80:mutbuf,v81:u64,v82:u64,v83:u64,v84:u64,v85:u64,v86:u64,v87:u64,v88:u64)
  v99:u64 = const() {"value":1}
  v100:u64 = int.sub.wrap(v84,v99)
  v101:u64 = call(v80,v85,v100,v88) {"function":"qmodulek0_f6"}
  v102:u64 = call(v80,v101) {"function":"qmodulec0_f41"}
  v103:u64 = const() {"value":0}
  v104:bool = compare.ne(v102,v103)
  branch v104 b8(v79,v80,v83) b9(v79,v80,v81,v82,v83,v84,v85,v86,v87,v88,v101)
block b8(v105:readbuf,v106:mutbuf,v109:u64)
  v127:u64 = const() {"value":217}
  v128:u64 = call(v106,v127) {"function":"qmodulea0_f7"}
  v129:u64 = const() {"value":4096}
  v130:u64 = const() {"value":8}
  v131:u64 = int.add.wrap(v129,v130)
  v132:u64 = call(v106,v131,v109) {"function":"qmodulec0_f40"}
  v133:u64 = const() {"value":0}
  ret(v133)
block b9(v116:readbuf,v117:mutbuf,v118:u64,v119:u64,v120:u64,v121:u64,v122:u64,v123:u64,v124:u64,v125:u64,v126:u64)
  v134:u64 = call(v117,v126,v125) {"function":"qmodulec0_f40"}
  jump b10(v116,v117,v118,v119,v120,v121,v122,v123,v124)
block b10(v135:readbuf,v136:mutbuf,v137:u64,v138:u64,v139:u64,v140:u64,v141:u64,v142:u64,v143:u64)
  v145:u64 = call(v136,v142) {"function":"qmodulec0_f22"}
  v146:u64 = const() {"value":1}
  v147:u64 = int.add.wrap(v143,v146)
  jump b1(v135,v136,v137,v138,v139,v140,v141,v145,v147)
block b11(v155:readbuf,v156:mutbuf,v158:u64,v159:u64,v160:u64,v161:u64,v164:u64)
  v165:u64 = const() {"value":0}
  v166:bool = compare.ne(v164,v165)
  branch v166 b12(v155,v156,v158,v159,v160,v161,v164) b13(v155,v156,v159)
block b12(v167:readbuf,v168:mutbuf,v170:u64,v171:u64,v172:u64,v173:u64,v176:u64)
  v187:bool = compare.ne(v176,v170)
  branch v187 b14(v167,v168,v170,v171,v172,v173,v176) b15(v167,v168,v170,v171,v172,v173,v176,v187)
block b13(v177:readbuf,v178:mutbuf,v181:u64)
  v279:u64 = const() {"value":4096}
  v280:u64 = const() {"value":8}
  v281:u64 = int.add.wrap(v279,v280)
  v282:u64 = call(v178,v281,v181) {"function":"qmodulec0_f40"}
  v283:u64 = const() {"value":1}
  ret(v283)
block b14(v188:readbuf,v189:mutbuf,v191:u64,v192:u64,v193:u64,v194:u64,v197:u64)
  v210:u64 = call(v188,v189,v197) {"function":"qmodulek0_f7"}
  v211:u64 = const() {"value":0}
  v212:bool = compare.ne(v210,v211)
  jump b15(v188,v189,v191,v192,v193,v194,v197,v212)
block b15(v199:readbuf,v200:mutbuf,v202:u64,v203:u64,v204:u64,v205:u64,v208:u64,v209:bool)
  branch v209 b16(v199,v200,v202,v203,v204,v205,v208) b20(v199,v200,v202,v203,v204,v205,v208)
block b16(v213:readbuf,v214:mutbuf,v216:u64,v217:u64,v218:u64,v219:u64,v222:u64)
  v233:u64 = const() {"value":1}
  v234:u64 = int.sub.wrap(v218,v233)
  v235:u64 = call(v214,v219,v234,v222) {"function":"qmodulek0_f6"}
  v236:u64 = call(v214,v235) {"function":"qmodulec0_f41"}
  v237:u64 = const() {"value":0}
  v238:bool = compare.eq(v236,v237)
  branch v238 b18(v213,v214,v217) b20(v213,v214,v216,v217,v218,v219,v222)
block b18(v239:readbuf,v240:mutbuf,v243:u64)
  v259:u64 = const() {"value":218}
  v260:u64 = call(v240,v259) {"function":"qmodulea0_f7"}
  v261:u64 = const() {"value":4096}
  v262:u64 = const() {"value":8}
  v263:u64 = int.add.wrap(v261,v262)
  v264:u64 = call(v240,v263,v243) {"function":"qmodulec0_f40"}
  v265:u64 = const() {"value":0}
  ret(v265)
block b20(v266:readbuf,v267:mutbuf,v269:u64,v270:u64,v271:u64,v272:u64,v275:u64)
  v276:u64 = const() {"value":48}
  v277:u64 = int.add.wrap(v275,v276)
  v278:u64 = call(v267,v277) {"function":"qmodulec0_f41"}
  jump b11(v266,v267,v269,v270,v271,v272,v278)
end
fn qmodulek0_f9(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64)
  v6:u64 = call(v1,v3) {"function":"qmodulec0_f21"}
  v7:u64 = int.add.wrap(v5,v6)
  v8:u64 = const() {"value":88}
  v9:u64 = int.add.wrap(v2,v8)
  v10:u64 = call(v1,v9) {"function":"qmodulec0_f41"}
  v11:bool = compare.ne(v7,v10)
  branch v11 b1(v0,v1) b2(v0,v1,v2,v3,v4,v5)
block b1(v12:readbuf,v13:mutbuf)
  v24:u64 = const() {"value":219}
  v25:u64 = call(v13,v24) {"function":"qmodulea0_f7"}
  v26:u64 = const() {"value":0}
  ret(v26)
block b2(v18:readbuf,v19:mutbuf,v20:u64,v21:u64,v22:u64,v23:u64)
  v27:u64 = const() {"value":56}
  v28:u64 = int.add.wrap(v20,v27)
  v29:u64 = call(v19,v28) {"function":"qmodulec0_f41"}
  v30:u64 = const() {"value":0}
  jump b3(v18,v19,v21,v22,v23,v29,v30)
block b3(v31:readbuf,v32:mutbuf,v34:u64,v35:u64,v36:u64,v37:u64,v38:u64)
  v39:bool = compare.lt(v38,v36)
  branch v39 b4(v31,v32,v34,v35,v36,v37,v38) b5(v31,v32,v34,v37)
block b4(v40:readbuf,v41:mutbuf,v43:u64,v44:u64,v45:u64,v46:u64,v47:u64)
  v56:u64 = const() {"value":16}
  v57:u64 = int.mul.wrap(v47,v56)
  v58:u64 = int.add.wrap(v44,v57)
  v59:u64 = const() {"value":8}
  v60:u64 = int.add.wrap(v58,v59)
  v61:u64 = call(v40,v60) {"function":"qmodulec0_f39"}
  v62:u64 = int.add.wrap(v46,v59)
  v63:u64 = call(v41,v62) {"function":"qmodulec0_f41"}
  v64:bool = compare.ne(v61,v63)
  branch v64 b6(v40,v41) b7(v40,v41,v43,v44,v45,v46,v47)
block b5(v48:readbuf,v49:mutbuf,v51:u64,v54:u64)
  v89:u64 = const() {"value":24}
  v90:u64 = int.add.wrap(v51,v89)
  v91:u64 = const() {"value":0}
  jump b8(v48,v49,v51,v54,v91,v90)
block b6(v65:readbuf,v66:mutbuf)
  v81:u64 = const() {"value":219}
  v82:u64 = call(v66,v81) {"function":"qmodulea0_f7"}
  v83:u64 = const() {"value":0}
  ret(v83)
block b7(v73:readbuf,v74:mutbuf,v76:u64,v77:u64,v78:u64,v79:u64,v80:u64)
  v84:u64 = const() {"value":48}
  v85:u64 = int.add.wrap(v79,v84)
  v86:u64 = call(v74,v85) {"function":"qmodulec0_f41"}
  v87:u64 = const() {"value":1}
  v88:u64 = int.add.wrap(v80,v87)
  jump b3(v73,v74,v76,v77,v78,v86,v88)
block b8(v92:readbuf,v93:mutbuf,v95:u64,v98:u64,v99:u64,v100:u64)
  v101:u64 = call(v93,v95) {"function":"qmodulec0_f21"}
  v102:bool = compare.lt(v99,v101)
  branch v102 b9(v92,v93,v95,v98,v99,v100) b10(v92,v93)
block b9(v103:readbuf,v104:mutbuf,v106:u64,v109:u64,v110:u64,v111:u64)
  v121:u64 = call(v104,v111) {"function":"qmoduleg0_f38"}
  v122:u64 = const() {"value":0}
  v123:bool = compare.eq(v121,v122)
  branch v123 b11(v103,v104) b12(v103,v104,v106,v109,v110,v111,v121)
block b10(v112:readbuf,v113:mutbuf)
  v180:u64 = const() {"value":1}
  ret(v180)
block b11(v124:readbuf,v125:mutbuf)
  v144:u64 = const() {"value":0}
  ret(v144)
block b12(v134:readbuf,v135:mutbuf,v137:u64,v140:u64,v141:u64,v142:u64,v143:u64)
  v145:u64 = const() {"value":8}
  v146:u64 = int.add.wrap(v143,v145)
  v147:u64 = call(v135,v146) {"function":"qmodulec0_f41"}
  v148:u64 = int.add.wrap(v140,v145)
  v149:u64 = call(v135,v148) {"function":"qmodulec0_f41"}
  v150:bool = compare.ne(v147,v149)
  branch v150 b13(v134,v135) b14(v134,v135,v137,v140,v141,v142)
block b13(v151:readbuf,v152:mutbuf)
  v171:u64 = const() {"value":219}
  v172:u64 = call(v152,v171) {"function":"qmodulea0_f7"}
  v173:u64 = const() {"value":0}
  ret(v173)
block b14(v161:readbuf,v162:mutbuf,v164:u64,v167:u64,v168:u64,v169:u64)
  v174:u64 = const() {"value":48}
  v175:u64 = int.add.wrap(v167,v174)
  v176:u64 = call(v162,v175) {"function":"qmodulec0_f41"}
  v177:u64 = call(v162,v169) {"function":"qmodulec0_f22"}
  v178:u64 = const() {"value":1}
  v179:u64 = int.add.wrap(v168,v178)
  jump b8(v161,v162,v164,v176,v179,v177)
end
fn qmodulek0_f10(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64)
  v7:u64 = call(v1,v2) {"function":"qmodulec0_f29"}
  v8:u64 = const() {"value":0}
  v9:bool = compare.ne(v7,v8)
  branch v9 b1(v0,v1,v7) b2(v0,v1,v2,v3,v4,v5,v6)
block b1(v10:readbuf,v11:mutbuf,v17:u64)
  v26:u64 = const() {"value":2}
  v27:bool = compare.eq(v17,v26)
  v28:u64 = const() {"value":213}
  v29:u64 = const() {"value":212}
  v30:u64 = select(v27,v28,v29)
  v31:u64 = call(v11,v30) {"function":"qmodulea0_f7"}
  v32:u64 = const() {"value":0}
  ret(v32)
block b2(v18:readbuf,v19:mutbuf,v20:u64,v21:u64,v22:u64,v23:u64,v24:u64)
  v33:u64 = const() {"value":214}
  v34:u64 = const() {"value":215}
  v35:u64 = call(v19,v21,v33,v34) {"function":"qmodulek0_f2"}
  v36:u64 = const() {"value":0}
  v37:bool = compare.eq(v35,v36)
  branch v37 b3(v18,v19) b4(v18,v19,v20,v21,v22,v23,v24)
block b3(v38:readbuf,v39:mutbuf)
  v54:u64 = const() {"value":0}
  ret(v54)
block b4(v46:readbuf,v47:mutbuf,v48:u64,v49:u64,v50:u64,v51:u64,v52:u64)
  v55:u64 = const() {"value":4096}
  v56:u64 = const() {"value":232}
  v57:u64 = int.add.wrap(v55,v56)
  v58:u64 = call(v47,v57) {"function":"qmodulec0_f41"}
  v59:u64 = const() {"value":8191}
  v60:u64 = call(v47,v58,v59,v48) {"function":"qmodulec0_f32"}
  v61:u64 = const() {"value":0}
  v62:bool = compare.eq(v60,v61)
  branch v62 b5(v46,v47) b6(v46,v47,v49,v50,v51,v52,v60)
block b5(v63:readbuf,v64:mutbuf)
  v81:u64 = const() {"value":216}
  v82:u64 = call(v64,v81) {"function":"qmodulea0_f7"}
  v83:u64 = const() {"value":0}
  ret(v83)
block b6(v72:readbuf,v73:mutbuf,v75:u64,v76:u64,v77:u64,v78:u64,v80:u64)
  v84:u64 = call(v72,v73,v75,v78) {"function":"qmodulek0_f8"}
  v85:u64 = const() {"value":0}
  v86:bool = compare.eq(v84,v85)
  branch v86 b7(v72,v73) b8(v72,v73,v75,v76,v77,v80)
block b7(v87:readbuf,v88:mutbuf)
  v105:u64 = const() {"value":0}
  ret(v105)
block b8(v96:readbuf,v97:mutbuf,v99:u64,v100:u64,v101:u64,v104:u64)
  v106:u64 = call(v96,v97,v104,v99,v100,v101) {"function":"qmodulek0_f9"}
  ret(v106)
end
fn qmodulek0_f11(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0) {"function":"qmodulec0_f48"}
  v3:u64 = const() {"value":24}
  v4:u64 = int.add.wrap(v1,v3)
  v5:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v4,v5)
block b1(v6:mutbuf,v7:u64,v8:u64,v9:u64,v10:u64)
  v11:u64 = call(v6,v7) {"function":"qmodulec0_f21"}
  v12:bool = compare.lt(v10,v11)
  branch v12 b2(v6,v7,v8,v9,v10) b3(v6,v8)
block b2(v13:mutbuf,v14:u64,v15:u64,v16:u64,v17:u64)
  v23:u64 = call(v13,v16) {"function":"qmoduleg0_f38"}
  v24:u64 = const() {"value":0}
  v25:bool = compare.eq(v23,v24)
  branch v25 b4(v13) b5(v13,v14,v15,v16,v17,v23)
block b3(v18:mutbuf,v20:u64)
  ret(v20)
block b4(v26:mutbuf)
  v38:u64 = const() {"value":0}
  ret(v38)
block b5(v32:mutbuf,v33:u64,v34:u64,v35:u64,v36:u64,v37:u64)
  v39:u64 = const() {"value":16}
  v40:u64 = int.add.wrap(v37,v39)
  v41:u64 = call(v32,v40) {"function":"qmodulec0_f41"}
  v42:u64 = const() {"value":24}
  v43:u64 = int.add.wrap(v37,v42)
  v44:u64 = call(v32,v43) {"function":"qmodulec0_f41"}
  v45:u64 = call(v32,v34,v41,v44) {"function":"qmoduleg0_f98"}
  v46:u64 = call(v32,v35) {"function":"qmodulec0_f22"}
  v47:u64 = const() {"value":1}
  v48:u64 = int.add.wrap(v36,v47)
  jump b1(v32,v33,v34,v46,v48)
end
fn qmodulek0_f12(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0) {"function":"qmodulea0_f50"}
  v4:u64 = const() {"value":17}
  v5:u64 = call(v0,v4) {"function":"qmodulea0_f36"}
  v6:u64 = call(v0,v3,v5,v1) {"function":"qmodulea0_f53"}
  v7:u64 = const() {"value":13}
  v8:u64 = call(v0,v7) {"function":"qmodulea0_f36"}
  v9:u64 = call(v0,v3,v8,v2) {"function":"qmodulea0_f53"}
  ret(v3)
end
fn qmodulek0_f13(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0) {"function":"qmodulea0_f50"}
  v4:u64 = const() {"value":12}
  v5:u64 = call(v0,v4) {"function":"qmodulea0_f36"}
  v6:u64 = const() {"value":76}
  v7:u64 = call(v0,v6) {"function":"qmodulea0_f36"}
  v8:u64 = call(v0,v3,v5,v7) {"function":"qmodulea0_f53"}
  v9:u64 = const() {"value":17}
  v10:u64 = call(v0,v9) {"function":"qmodulea0_f36"}
  v11:u64 = call(v0,v3,v10,v1) {"function":"qmodulea0_f53"}
  v12:u64 = const() {"value":13}
  v13:u64 = call(v0,v12) {"function":"qmodulea0_f36"}
  v14:u64 = call(v0,v3,v13,v2) {"function":"qmodulea0_f53"}
  ret(v3)
end
fn qmodulek0_f14(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = call(v0) {"function":"qmodulea0_f50"}
  v5:u64 = const() {"value":12}
  v6:u64 = call(v0,v5) {"function":"qmodulea0_f36"}
  v7:u64 = const() {"value":77}
  v8:u64 = call(v0,v7) {"function":"qmodulea0_f36"}
  v9:u64 = call(v0,v4,v6,v8) {"function":"qmodulea0_f53"}
  v10:u64 = const() {"value":18}
  v11:u64 = call(v0,v10) {"function":"qmodulea0_f36"}
  v12:u64 = call(v0,v4,v11,v1) {"function":"qmodulea0_f53"}
  v13:u64 = const() {"value":19}
  v14:u64 = call(v0,v13) {"function":"qmodulea0_f36"}
  v15:u64 = call(v0,v4,v14,v2) {"function":"qmodulea0_f53"}
  v16:u64 = const() {"value":20}
  v17:u64 = call(v0,v16) {"function":"qmodulea0_f36"}
  v18:u64 = call(v0,v4,v17,v3) {"function":"qmodulea0_f53"}
  ret(v4)
end
fn qmodulek0_f15(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":2048}
  v4:u64 = const() {"value":65536}
  v5:u64 = bit.or(v3,v4)
  v6:u64 = const() {"value":4096}
  v7:u64 = bit.or(v5,v6)
  v8:u64 = const() {"value":1200}
  v9:u64 = call(v1,v2,v7,v8) {"function":"qmodulek0_f1"}
  v10:u64 = const() {"value":0}
  v11:bool = compare.eq(v9,v10)
  branch v11 b1(v0,v1) b2(v0,v1,v2)
block b1(v12:readbuf,v13:mutbuf)
  v18:u64 = const() {"value":0}
  ret(v18)
block b2(v15:readbuf,v16:mutbuf,v17:u64)
  v19:u64 = const() {"value":65536}
  v20:u64 = call(v16,v17,v19) {"function":"qmodulea0_f23"}
  v21:u64 = const() {"value":4096}
  v22:u64 = call(v16,v17,v21) {"function":"qmodulea0_f23"}
  v23:u64 = const() {"value":0}
  v24:u64 = call(v15,v16,v20,v22,v23,v23,v23) {"function":"qmodulek0_f10"}
  v25:bool = compare.eq(v24,v23)
  branch v25 b3(v15,v16) b4(v15,v16,v20,v22)
block b3(v26:readbuf,v27:mutbuf)
  v36:u64 = const() {"value":0}
  ret(v36)
block b4(v31:readbuf,v32:mutbuf,v34:u64,v35:u64)
  v37:u64 = call(v32,v34) {"function":"qmodulec0_f44"}
  v38:u64 = call(v32,v35) {"function":"qmodulek0_f11"}
  v39:u64 = call(v32,v37,v38) {"function":"qmodulek0_f13"}
  v40:u64 = const() {"value":4096}
  v41:u64 = const() {"value":400}
  v42:u64 = int.add.wrap(v40,v41)
  v43:u64 = call(v32,v42) {"function":"qmodulec0_f41"}
  v44:u64 = const() {"value":11}
  v45:u64 = call(v32,v44) {"function":"qmodulea0_f36"}
  v46:u64 = call(v32,v43,v45,v39) {"function":"qmodulea0_f53"}
  v47:u64 = const() {"value":1}
  ret(v47)
end
fn qmodulek0_f16(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":65536}
  v4:u64 = const() {"value":4096}
  v5:u64 = bit.or(v3,v4)
  v6:u64 = const() {"value":1206}
  v7:u64 = call(v1,v2,v5,v6) {"function":"qmodulek0_f1"}
  v8:u64 = const() {"value":0}
  v9:bool = compare.eq(v7,v8)
  branch v9 b1(v0,v1) b2(v0,v1,v2)
block b1(v10:readbuf,v11:mutbuf)
  v16:u64 = const() {"value":0}
  ret(v16)
block b2(v13:readbuf,v14:mutbuf,v15:u64)
  v17:u64 = const() {"value":65536}
  v18:u64 = call(v14,v15,v17) {"function":"qmodulea0_f23"}
  v19:u64 = const() {"value":4096}
  v20:u64 = call(v14,v15,v19) {"function":"qmodulea0_f23"}
  v21:u64 = const() {"value":0}
  v22:u64 = call(v13,v14,v18,v20,v21,v21,v21) {"function":"qmodulek0_f10"}
  v23:bool = compare.eq(v22,v21)
  branch v23 b3(v13,v14) b4(v13,v14,v18,v20)
block b3(v24:readbuf,v25:mutbuf)
  v34:u64 = const() {"value":0}
  ret(v34)
block b4(v29:readbuf,v30:mutbuf,v32:u64,v33:u64)
  v35:u64 = call(v30,v32) {"function":"qmodulec0_f44"}
  v36:u64 = call(v30,v33) {"function":"qmodulek0_f11"}
  v37:u64 = call(v30,v35,v36) {"function":"qmodulek0_f12"}
  ret(v37)
end
fn qmodulek0_f17(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":2048}
  v4:u64 = const() {"value":131072}
  v5:u64 = bit.or(v3,v4)
  v6:u64 = const() {"value":262144}
  v7:u64 = bit.or(v5,v6)
  v8:u64 = const() {"value":524288}
  v9:u64 = bit.or(v7,v8)
  v10:u64 = const() {"value":1201}
  v11:u64 = call(v1,v2,v9,v10) {"function":"qmodulek0_f1"}
  v12:u64 = const() {"value":0}
  v13:bool = compare.eq(v11,v12)
  branch v13 b1(v0,v1) b2(v0,v1,v2)
block b1(v14:readbuf,v15:mutbuf)
  v20:u64 = const() {"value":0}
  ret(v20)
block b2(v17:readbuf,v18:mutbuf,v19:u64)
  v21:u64 = const() {"value":131072}
  v22:u64 = call(v18,v19,v21) {"function":"qmodulea0_f23"}
  v23:u64 = call(v18,v22) {"function":"qmoduleg0_f38"}
  v24:u64 = const() {"value":0}
  v25:bool = compare.eq(v23,v24)
  branch v25 b3(v17,v18) b4(v17,v18,v19,v23)
block b3(v26:readbuf,v27:mutbuf)
  v34:u64 = const() {"value":0}
  ret(v34)
block b4(v30:readbuf,v31:mutbuf,v32:u64,v33:u64)
  v35:u64 = const() {"value":8}
  v36:u64 = int.add.wrap(v33,v35)
  v37:u64 = call(v31,v36) {"function":"qmodulec0_f41"}
  v38:u64 = const() {"value":1}
  v39:bool = compare.ne(v37,v38)
  branch v39 b5(v30,v31) b6(v30,v31,v32,v33)
block b5(v40:readbuf,v41:mutbuf)
  v48:u64 = const() {"value":202}
  v49:u64 = call(v41,v48) {"function":"qmodulea0_f7"}
  v50:u64 = const() {"value":0}
  ret(v50)
block b6(v44:readbuf,v45:mutbuf,v46:u64,v47:u64)
  v51:u64 = const() {"value":262144}
  v52:u64 = call(v45,v46,v51) {"function":"qmodulea0_f23"}
  v53:u64 = call(v44,v45,v52) {"function":"qmodulek0_f16"}
  v54:u64 = const() {"value":0}
  v55:bool = compare.eq(v53,v54)
  branch v55 b7(v44,v45) b8(v44,v45,v46,v47,v53)
block b7(v56:readbuf,v57:mutbuf)
  v66:u64 = const() {"value":0}
  ret(v66)
block b8(v61:readbuf,v62:mutbuf,v63:u64,v64:u64,v65:u64)
  v67:u64 = const() {"value":524288}
  v68:u64 = call(v62,v63,v67) {"function":"qmodulea0_f23"}
  v69:u64 = call(v61,v62,v68) {"function":"qmodulek0_f16"}
  v70:u64 = const() {"value":0}
  v71:bool = compare.eq(v69,v70)
  branch v71 b9(v61,v62) b10(v61,v62,v64,v65,v69)
block b9(v72:readbuf,v73:mutbuf)
  v84:u64 = const() {"value":0}
  ret(v84)
block b10(v78:readbuf,v79:mutbuf,v81:u64,v82:u64,v83:u64)
  v85:u64 = const() {"value":16}
  v86:u64 = int.add.wrap(v81,v85)
  v87:u64 = call(v79,v86) {"function":"qmodulec0_f41"}
  v88:u64 = call(v79,v87) {"function":"qmodulec0_f41"}
  v89:u64 = call(v79,v88,v82,v83) {"function":"qmodulek0_f14"}
  v90:u64 = const() {"value":4096}
  v91:u64 = const() {"value":400}
  v92:u64 = int.add.wrap(v90,v91)
  v93:u64 = call(v79,v92) {"function":"qmodulec0_f41"}
  v94:u64 = const() {"value":11}
  v95:u64 = call(v79,v94) {"function":"qmodulea0_f36"}
  v96:u64 = call(v79,v93,v95,v89) {"function":"qmodulea0_f53"}
  v97:u64 = const() {"value":1}
  ret(v97)
end
fn qmodulek0_f18(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"qmodulec0_f21"}
  v3:u64 = const() {"value":8}
  v4:u64 = int.mul.wrap(v2,v3)
  v5:u64 = call(v0,v4) {"function":"qmodulec0_f42"}
  v6:u64 = const() {"value":24}
  v7:u64 = int.add.wrap(v1,v6)
  v8:u64 = const() {"value":0}
  jump b1(v0,v1,v5,v7,v8)
block b1(v9:mutbuf,v10:u64,v11:u64,v12:u64,v13:u64)
  v14:u64 = call(v9,v10) {"function":"qmodulec0_f21"}
  v15:bool = compare.lt(v13,v14)
  branch v15 b2(v9,v10,v11,v12,v13) b3(v9,v11)
block b2(v16:mutbuf,v17:u64,v18:u64,v19:u64,v20:u64)
  v26:u64 = call(v16,v19) {"function":"qmoduleg0_f38"}
  v27:u64 = const() {"value":0}
  v28:bool = compare.eq(v26,v27)
  branch v28 b4(v16) b5(v16,v17,v18,v19,v20,v26)
block b3(v21:mutbuf,v23:u64)
  ret(v23)
block b4(v29:mutbuf)
  v41:u64 = const() {"value":0}
  ret(v41)
block b5(v35:mutbuf,v36:u64,v37:u64,v38:u64,v39:u64,v40:u64)
  v42:u64 = const() {"value":8}
  v43:u64 = int.mul.wrap(v39,v42)
  v44:u64 = int.add.wrap(v37,v43)
  v45:u64 = call(v35,v44,v40) {"function":"qmodulec0_f40"}
  v46:u64 = call(v35,v38) {"function":"qmodulec0_f22"}
  v47:u64 = const() {"value":1}
  v48:u64 = int.add.wrap(v39,v47)
  jump b1(v35,v36,v37,v46,v48)
end
fn qmodulek0_f19(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":4096}
  v4:u64 = const() {"value":136}
  v5:u64 = int.add.wrap(v3,v4)
  v6:u64 = call(v0,v5) {"function":"qmodulec0_f41"}
  v7:u64 = const() {"value":2}
  v8:u64 = call(v0,v6,v7) {"function":"qmodulec0_f23"}
  v9:u64 = call(v0,v8) {"function":"qmodulec0_f21"}
  v10:bool = compare.ne(v2,v9)
  branch v10 b1(v0) b2(v0,v1,v2,v8)
block b1(v11:mutbuf)
  v19:u64 = const() {"value":203}
  v20:u64 = call(v11,v19) {"function":"qmodulea0_f7"}
  v21:u64 = const() {"value":0}
  ret(v21)
block b2(v15:mutbuf,v16:u64,v17:u64,v18:u64)
  v22:u64 = const() {"value":24}
  v23:u64 = int.add.wrap(v18,v22)
  v24:u64 = const() {"value":0}
  jump b3(v15,v16,v17,v23,v24)
block b3(v25:mutbuf,v26:u64,v27:u64,v29:u64,v30:u64)
  v31:bool = compare.lt(v30,v27)
  branch v31 b4(v25,v26,v27,v29,v30) b5(v25)
block b4(v32:mutbuf,v33:u64,v34:u64,v36:u64,v37:u64)
  v44:u64 = const() {"value":8}
  v45:u64 = int.mul.wrap(v37,v44)
  v46:u64 = int.add.wrap(v33,v45)
  v47:u64 = call(v32,v46) {"function":"qmodulec0_f41"}
  v48:u64 = int.add.wrap(v47,v44)
  v49:u64 = call(v32,v48) {"function":"qmodulec0_f41"}
  v50:u64 = call(v32,v36) {"function":"qmodulea0_f25"}
  v51:bool = compare.ne(v49,v50)
  branch v51 b6(v32) b7(v32,v33,v34,v36,v37)
block b5(v38:mutbuf)
  v70:u64 = const() {"value":1}
  ret(v70)
block b6(v52:mutbuf)
  v64:u64 = const() {"value":203}
  v65:u64 = call(v52,v64) {"function":"qmodulea0_f7"}
  v66:u64 = const() {"value":0}
  ret(v66)
block b7(v58:mutbuf,v59:u64,v60:u64,v62:u64,v63:u64)
  v67:u64 = call(v58,v62) {"function":"qmodulec0_f22"}
  v68:u64 = const() {"value":1}
  v69:u64 = int.add.wrap(v63,v68)
  jump b3(v58,v59,v60,v67,v69)
end
fn qmodulek0_f20(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":2048}
  v4:u64 = const() {"value":1048576}
  v5:u64 = bit.or(v3,v4)
  v6:u64 = const() {"value":1202}
  v7:u64 = call(v1,v2,v5,v6) {"function":"qmodulek0_f1"}
  v8:u64 = const() {"value":0}
  v9:bool = compare.eq(v7,v8)
  branch v9 b1(v0,v1) b2(v0,v1,v2)
block b1(v10:readbuf,v11:mutbuf)
  v16:u64 = const() {"value":0}
  ret(v16)
block b2(v13:readbuf,v14:mutbuf,v15:u64)
  v17:u64 = const() {"value":1048576}
  v18:u64 = call(v14,v15,v17) {"function":"qmodulea0_f23"}
  v19:u64 = const() {"value":220}
  v20:u64 = const() {"value":221}
  v21:u64 = call(v14,v18,v19,v20) {"function":"qmodulek0_f2"}
  v22:u64 = const() {"value":0}
  v23:bool = compare.eq(v21,v22)
  branch v23 b3(v13,v14) b4(v13,v14,v18)
block b3(v24:readbuf,v25:mutbuf)
  v32:u64 = const() {"value":0}
  ret(v32)
block b4(v28:readbuf,v29:mutbuf,v31:u64)
  v33:u64 = call(v29,v31) {"function":"qmodulek0_f18"}
  v34:u64 = const() {"value":0}
  v35:bool = compare.eq(v33,v34)
  branch v35 b6(v28,v29,v31,v33,v35) b5(v28,v29,v31,v33)
block b5(v36:readbuf,v37:mutbuf,v39:u64,v40:u64)
  v48:u64 = call(v37,v39) {"function":"qmodulec0_f21"}
  v49:u64 = call(v37,v40,v48) {"function":"qmodulek0_f19"}
  v50:u64 = const() {"value":0}
  v51:bool = compare.eq(v49,v50)
  jump b6(v36,v37,v39,v40,v51)
block b6(v42:readbuf,v43:mutbuf,v45:u64,v46:u64,v47:bool)
  branch v47 b7(v42,v43) b8(v42,v43,v45,v46)
block b7(v52:readbuf,v53:mutbuf)
  v62:u64 = const() {"value":0}
  ret(v62)
block b8(v57:readbuf,v58:mutbuf,v60:u64,v61:u64)
  v63:u64 = const() {"value":24}
  v64:u64 = int.add.wrap(v60,v63)
  v65:u64 = const() {"value":0}
  jump b9(v57,v58,v60,v61,v64,v65)
block b9(v66:readbuf,v67:mutbuf,v69:u64,v70:u64,v71:u64,v72:u64)
  v73:u64 = call(v67,v69) {"function":"qmodulec0_f21"}
  v74:bool = compare.lt(v72,v73)
  branch v74 b10(v66,v67,v69,v70,v71,v72) b11(v66,v67,v69,v70)
block b10(v75:readbuf,v76:mutbuf,v78:u64,v79:u64,v80:u64,v81:u64)
  v89:u64 = call(v75,v76,v80) {"function":"qmoduleg0_f39"}
  v90:u64 = const() {"value":0}
  v91:bool = compare.eq(v89,v90)
  branch v91 b12(v75,v76) b13(v75,v76,v78,v79,v80,v81)
block b11(v82:readbuf,v83:mutbuf,v85:u64,v86:u64)
  v110:u64 = const() {"value":4096}
  v111:u64 = const() {"value":384}
  v112:u64 = int.add.wrap(v110,v111)
  v113:u64 = call(v83,v112) {"function":"qmodulec0_f41"}
  v114:u64 = const() {"value":56}
  v115:u64 = int.add.wrap(v113,v114)
  v116:u64 = call(v83,v115) {"function":"qmodulec0_f41"}
  jump b14(v82,v83,v85,v86,v116)
block b12(v92:readbuf,v93:mutbuf)
  v106:u64 = const() {"value":0}
  ret(v106)
block b13(v99:readbuf,v100:mutbuf,v102:u64,v103:u64,v104:u64,v105:u64)
  v107:u64 = call(v100,v104) {"function":"qmodulec0_f22"}
  v108:u64 = const() {"value":1}
  v109:u64 = int.add.wrap(v105,v108)
  jump b9(v99,v100,v102,v103,v107,v109)
block b14(v117:readbuf,v118:mutbuf,v120:u64,v121:u64,v124:u64)
  v125:u64 = const() {"value":0}
  v126:bool = compare.ne(v124,v125)
  branch v126 b15(v117,v118,v120,v121,v124) b16(v117,v118,v120,v121)
block b15(v127:readbuf,v128:mutbuf,v130:u64,v131:u64,v134:u64)
  v143:u64 = call(v127,v128,v134) {"function":"qmodulek0_f7"}
  v144:u64 = const() {"value":0}
  v145:bool = compare.ne(v143,v144)
  branch v145 b17(v127,v128) b18(v127,v128,v130,v131,v134)
block b16(v135:readbuf,v136:mutbuf,v138:u64,v139:u64)
  v168:u64 = call(v136) {"function":"qmodulec0_f48"}
  v169:u64 = const() {"value":0}
  jump b19(v135,v136,v138,v139,v169,v168)
block b17(v146:readbuf,v147:mutbuf)
  v162:u64 = const() {"value":204}
  v163:u64 = call(v147,v162) {"function":"qmodulea0_f7"}
  v164:u64 = const() {"value":0}
  ret(v164)
block b18(v154:readbuf,v155:mutbuf,v157:u64,v158:u64,v161:u64)
  v165:u64 = const() {"value":48}
  v166:u64 = int.add.wrap(v161,v165)
  v167:u64 = call(v155,v166) {"function":"qmodulec0_f41"}
  jump b14(v154,v155,v157,v158,v167)
block b19(v170:readbuf,v171:mutbuf,v173:u64,v174:u64,v176:u64,v178:u64)
  v179:u64 = call(v171,v173) {"function":"qmodulec0_f21"}
  v180:bool = compare.lt(v176,v179)
  branch v180 b20(v170,v171,v173,v174,v176,v178) b21(v170,v171,v178)
block b20(v181:readbuf,v182:mutbuf,v184:u64,v185:u64,v187:u64,v189:u64)
  v199:u64 = const() {"value":8}
  v200:u64 = int.mul.wrap(v187,v199)
  v201:u64 = int.add.wrap(v185,v200)
  v202:u64 = call(v182,v201) {"function":"qmodulec0_f41"}
  v203:u64 = const() {"value":16}
  v204:u64 = int.add.wrap(v202,v203)
  v205:u64 = call(v182,v204) {"function":"qmodulec0_f41"}
  v206:u64 = const() {"value":24}
  v207:u64 = int.add.wrap(v202,v206)
  v208:u64 = call(v182,v207) {"function":"qmodulec0_f41"}
  v209:u64 = call(v182,v189,v205,v208) {"function":"qmoduleg0_f98"}
  v210:u64 = const() {"value":1}
  v211:u64 = int.add.wrap(v187,v210)
  jump b19(v181,v182,v184,v185,v211,v189)
block b21(v190:readbuf,v191:mutbuf,v198:u64)
  v212:u64 = call(v191) {"function":"qmodulea0_f50"}
  v213:u64 = const() {"value":12}
  v214:u64 = call(v191,v213) {"function":"qmodulea0_f36"}
  v215:u64 = const() {"value":78}
  v216:u64 = call(v191,v215) {"function":"qmodulea0_f36"}
  v217:u64 = call(v191,v212,v214,v216) {"function":"qmodulea0_f53"}
  v218:u64 = const() {"value":21}
  v219:u64 = call(v191,v218) {"function":"qmodulea0_f36"}
  v220:u64 = call(v191,v212,v219,v198) {"function":"qmodulea0_f53"}
  v221:u64 = const() {"value":4096}
  v222:u64 = const() {"value":400}
  v223:u64 = int.add.wrap(v221,v222)
  v224:u64 = call(v191,v223) {"function":"qmodulec0_f41"}
  v225:u64 = const() {"value":11}
  v226:u64 = call(v191,v225) {"function":"qmodulea0_f36"}
  v227:u64 = call(v191,v224,v226,v212) {"function":"qmodulea0_f53"}
  v228:u64 = const() {"value":1}
  ret(v228)
end
fn qmodulek0_f21(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = call(v1) {"function":"qmodulec0_f48"}
  v4:u64 = const() {"value":24}
  v5:u64 = int.add.wrap(v2,v4)
  v6:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v5,v6)
block b1(v7:readbuf,v8:mutbuf,v9:u64,v10:u64,v11:u64,v12:u64)
  v13:u64 = call(v8,v9) {"function":"qmodulec0_f21"}
  v14:bool = compare.lt(v12,v13)
  branch v14 b2(v7,v8,v9,v10,v11,v12) b3(v7,v8,v10)
block b2(v15:readbuf,v16:mutbuf,v17:u64,v18:u64,v19:u64,v20:u64)
  v27:u64 = call(v16,v19) {"function":"qmodulea0_f25"}
  v28:u64 = call(v15,v16,v27) {"function":"qmodulek0_f58"}
  v29:u64 = const() {"value":0}
  v30:bool = compare.eq(v28,v29)
  branch v30 b4(v15,v16) b5(v15,v16,v17,v18,v19,v20,v27,v28)
block b3(v21:readbuf,v22:mutbuf,v24:u64)
  ret(v24)
block b4(v31:readbuf,v32:mutbuf)
  v47:u64 = const() {"value":0}
  ret(v47)
block b5(v39:readbuf,v40:mutbuf,v41:u64,v42:u64,v43:u64,v44:u64,v45:u64,v46:u64)
  v48:u64 = call(v39,v45) {"function":"qmoduleg0_f29"}
  v49:u64 = call(v40,v42,v46,v48) {"function":"qmoduleg0_f98"}
  v50:u64 = call(v40,v43) {"function":"qmodulec0_f22"}
  v51:u64 = const() {"value":1}
  v52:u64 = int.add.wrap(v44,v51)
  jump b1(v39,v40,v41,v42,v50,v52)
end
fn qmodulek0_f22(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0,v1) {"function":"qmodulec0_f19"}
  v4:u64 = const() {"value":5}
  v5:bool = compare.ne(v3,v4)
  branch v5 b2(v0,v1,v2,v5) b1(v0,v1,v2)
block b1(v6:mutbuf,v7:u64,v8:u64)
  v14:u64 = call(v6,v7) {"function":"qmodulec0_f21"}
  v15:u64 = const() {"value":2}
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
  v26:u64 = call(v20,v21,v25) {"function":"qmodulec0_f23"}
  v27:u64 = const() {"value":1}
  v28:u64 = call(v20,v21,v27) {"function":"qmodulec0_f23"}
  v29:u64 = call(v20,v28) {"function":"qmodulea0_f25"}
  v30:u64 = call(v20,v26) {"function":"qmodulec0_f19"}
  v31:u64 = const() {"value":4}
  v32:bool = compare.ne(v30,v31)
  branch v32 b5(v20) b6(v20,v22,v26,v29)
block b5(v33:mutbuf)
  v43:u64 = call(v33) {"function":"qmodulec0_f38"}
  v44:u64 = const() {"value":0}
  ret(v44)
block b6(v38:mutbuf,v40:u64,v41:u64,v42:u64)
  v45:u64 = const() {"value":4096}
  v46:u64 = const() {"value":240}
  v47:u64 = int.add.wrap(v45,v46)
  v48:u64 = call(v38,v47) {"function":"qmodulec0_f41"}
  v49:u64 = const() {"value":262143}
  v50:u64 = call(v38,v48,v49,v41) {"function":"qmodulec0_f32"}
  v51:u64 = const() {"value":0}
  v52:bool = compare.eq(v50,v51)
  branch v52 b7(v38) b8(v38,v40,v42,v50)
block b7(v53:mutbuf)
  v65:u64 = call(v53) {"function":"qmodulec0_f38"}
  v66:u64 = const() {"value":0}
  ret(v66)
block b8(v59:mutbuf,v61:u64,v63:u64,v64:u64)
  v67:u64 = const() {"value":56}
  v68:u64 = int.add.wrap(v64,v67)
  v69:u64 = call(v59,v68) {"function":"qmodulec0_f41"}
  v70:bool = compare.ne(v69,v61)
  branch v70 b10(v59,v63,v64,v70) b9(v59,v63,v64)
block b9(v71:mutbuf,v75:u64,v76:u64)
  v85:u64 = const() {"value":24}
  v86:u64 = int.add.wrap(v76,v85)
  v87:u64 = call(v71,v86) {"function":"qmodulec0_f41"}
  v88:bool = compare.ge(v75,v87)
  jump b10(v71,v75,v76,v88)
block b10(v78:mutbuf,v82:u64,v83:u64,v84:bool)
  branch v84 b11(v78) b12(v78,v82,v83)
block b11(v89:mutbuf)
  v101:u64 = call(v89) {"function":"qmodulec0_f38"}
  v102:u64 = const() {"value":0}
  ret(v102)
block b12(v95:mutbuf,v99:u64,v100:u64)
  v103:u64 = const() {"value":16}
  v104:u64 = int.add.wrap(v100,v103)
  v105:u64 = call(v95,v104) {"function":"qmodulec0_f41"}
  v106:u64 = const() {"value":8}
  v107:u64 = int.mul.wrap(v99,v106)
  v108:u64 = int.add.wrap(v105,v107)
  v109:u64 = call(v95,v108) {"function":"qmodulec0_f41"}
  ret(v109)
end
fn qmodulek0_f23(v0:readbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":4096}
  v5:u64 = const() {"value":296}
  v6:u64 = int.add.wrap(v4,v5)
  v7:u64 = call(v1,v6) {"function":"qmodulec0_f41"}
  v8:u64 = const() {"value":280}
  v9:u64 = int.add.wrap(v4,v8)
  v10:u64 = call(v1,v9) {"function":"qmodulec0_f41"}
  v11:u64 = call(v1,v7,v10) {"function":"qmodulec0_f23"}
  v12:u64 = call(v1,v11) {"function":"qmodulec0_f19"}
  v13:u64 = const() {"value":5}
  v14:bool = compare.ne(v12,v13)
  branch v14 b2(v0,v1,v2,v3,v11,v14) b1(v0,v1,v2,v3,v11)
block b1(v15:readbuf,v16:mutbuf,v17:u64,v18:u64,v19:u64)
  v27:u64 = call(v16,v19) {"function":"qmodulec0_f21"}
  v28:u64 = const() {"value":2}
  v29:bool = compare.ne(v27,v28)
  jump b2(v15,v16,v17,v18,v19,v29)
block b2(v21:readbuf,v22:mutbuf,v23:u64,v24:u64,v25:u64,v26:bool)
  branch v26 b3(v21,v22) b4(v21,v22,v23,v24,v25)
block b3(v30:readbuf,v31:mutbuf)
  v40:u64 = call(v31) {"function":"qmodulec0_f38"}
  v41:u64 = const() {"value":0}
  ret(v41)
block b4(v35:readbuf,v36:mutbuf,v37:u64,v38:u64,v39:u64)
  v42:u64 = const() {"value":0}
  v43:u64 = call(v36,v39,v42) {"function":"qmodulec0_f23"}
  v44:u64 = const() {"value":4096}
  v45:u64 = const() {"value":128}
  v46:u64 = int.add.wrap(v44,v45)
  v47:u64 = call(v36,v46) {"function":"qmodulec0_f41"}
  v48:u64 = const() {"value":4}
  v49:u64 = call(v36,v47,v48) {"function":"qmodulea0_f23"}
  v50:u64 = call(v36,v43,v49) {"function":"qmodulec0_f28"}
  v51:bool = compare.eq(v50,v42)
  branch v51 b5(v35,v36) b6(v35,v36,v37,v38,v39)
block b5(v52:readbuf,v53:mutbuf)
  v62:u64 = call(v53) {"function":"qmodulec0_f38"}
  v63:u64 = const() {"value":0}
  ret(v63)
block b6(v57:readbuf,v58:mutbuf,v59:u64,v60:u64,v61:u64)
  v64:u64 = const() {"value":1}
  v65:u64 = call(v58,v61,v64) {"function":"qmodulec0_f23"}
  v66:u64 = call(v58,v65) {"function":"qmodulec0_f19"}
  v67:u64 = const() {"value":5}
  v68:bool = compare.ne(v66,v67)
  branch v68 b8(v57,v58,v59,v60,v65,v68) b7(v57,v58,v59,v60,v65)
block b7(v69:readbuf,v70:mutbuf,v71:u64,v72:u64,v74:u64)
  v83:u64 = call(v70,v74) {"function":"qmodulec0_f21"}
  v84:u64 = call(v70,v71) {"function":"qmodulec0_f21"}
  v85:bool = compare.ne(v83,v84)
  jump b8(v69,v70,v71,v72,v74,v85)
block b8(v76:readbuf,v77:mutbuf,v78:u64,v79:u64,v81:u64,v82:bool)
  branch v82 b9(v76,v77) b10(v76,v77,v78,v79,v81)
block b9(v86:readbuf,v87:mutbuf)
  v98:u64 = call(v87) {"function":"qmodulec0_f38"}
  v99:u64 = const() {"value":0}
  ret(v99)
block b10(v92:readbuf,v93:mutbuf,v94:u64,v95:u64,v97:u64)
  v100:u64 = call(v93) {"function":"qmodulec0_f48"}
  v101:u64 = const() {"value":512}
  v102:u64 = const() {"value":8}
  v103:u64 = int.mul.wrap(v101,v102)
  v104:u64 = call(v93,v103) {"function":"qmodulec0_f42"}
  v105:u64 = call(v93) {"function":"qmodulec0_f47"}
  v106:u64 = const() {"value":0}
  jump b11(v92,v93,v94,v95,v97,v100,v104,v105,v106)
block b11(v107:readbuf,v108:mutbuf,v109:u64,v110:u64,v112:u64,v113:u64,v114:u64,v115:u64,v116:u64)
  v117:u64 = const() {"value":512}
  v118:bool = compare.lt(v116,v117)
  branch v118 b12(v107,v108,v109,v110,v112,v113,v114,v115,v116) b13(v107,v108,v109,v110,v112,v113,v114)
block b12(v119:readbuf,v120:mutbuf,v121:u64,v122:u64,v124:u64,v125:u64,v126:u64,v127:u64,v128:u64)
  v139:u64 = const() {"value":8}
  v140:u64 = int.mul.wrap(v128,v139)
  v141:u64 = int.add.wrap(v126,v140)
  v142:u64 = call(v120,v141,v127) {"function":"qmodulec0_f40"}
  v143:u64 = const() {"value":1}
  v144:u64 = int.add.wrap(v128,v143)
  jump b11(v119,v120,v121,v122,v124,v125,v126,v127,v144)
block b13(v129:readbuf,v130:mutbuf,v131:u64,v132:u64,v134:u64,v135:u64,v136:u64)
  v145:u64 = const() {"value":24}
  v146:u64 = int.add.wrap(v131,v145)
  v147:u64 = int.add.wrap(v134,v145)
  v148:u64 = const() {"value":0}
  jump b14(v129,v130,v131,v132,v135,v136,v148,v146,v147)
block b14(v149:readbuf,v150:mutbuf,v151:u64,v152:u64,v155:u64,v156:u64,v158:u64,v159:u64,v160:u64)
  v161:u64 = call(v150,v151) {"function":"qmodulec0_f21"}
  v162:bool = compare.lt(v158,v161)
  branch v162 b15(v149,v150,v151,v152,v155,v156,v158,v159,v160) b16(v149,v150,v155)
block b15(v163:readbuf,v164:mutbuf,v165:u64,v166:u64,v169:u64,v170:u64,v172:u64,v173:u64,v174:u64)
  v187:u64 = call(v164,v173) {"function":"qmodulea0_f25"}
  v188:u64 = call(v163,v187) {"function":"qmodulec0_f18"}
  v189:u64 = const() {"value":0}
  v190:bool = compare.eq(v188,v189)
  branch v190 b17(v163,v164) b18(v163,v164,v165,v166,v169,v170,v172,v173,v174,v187)
block b16(v175:readbuf,v176:mutbuf,v181:u64)
  ret(v181)
block b17(v191:readbuf,v192:mutbuf)
  v217:u64 = call(v192) {"function":"qmodulec0_f38"}
  v218:u64 = const() {"value":0}
  ret(v218)
block b18(v204:readbuf,v205:mutbuf,v206:u64,v207:u64,v210:u64,v211:u64,v213:u64,v214:u64,v215:u64,v216:u64)
  v219:u64 = call(v204,v216) {"function":"qmoduleg0_f29"}
  v220:u64 = call(v205,v215) {"function":"qmodulec0_f19"}
  v221:u64 = const() {"value":0}
  v222:bool = compare.eq(v220,v221)
  branch v222 b19(v204,v205,v206,v207,v210,v211,v213,v214,v215,v219) b20(v204,v205,v206,v207,v210,v211,v213,v214,v215,v219)
block b19(v223:readbuf,v224:mutbuf,v225:u64,v226:u64,v229:u64,v230:u64,v232:u64,v233:u64,v234:u64,v236:u64)
  v251:u64 = call(v224,v229,v230,v236) {"function":"qmoduleg0_f98"}
  jump b23(v223,v224,v225,v226,v229,v230,v232,v233,v234)
block b20(v237:readbuf,v238:mutbuf,v239:u64,v240:u64,v243:u64,v244:u64,v246:u64,v247:u64,v248:u64,v250:u64)
  v252:u64 = call(v238,v248,v240) {"function":"qmodulek0_f22"}
  v253:u64 = const() {"value":0}
  v254:bool = compare.eq(v252,v253)
  v255:u64 = const() {"value":1}
  v256:bool = compare.ne(v250,v255)
  v257:bool = bool.or(v254,v256)
  branch v257 b21(v237,v238) b22(v237,v238,v239,v240,v243,v244,v246,v247,v248,v252)
block b21(v258:readbuf,v259:mutbuf)
  v288:u64 = call(v259) {"function":"qmodulec0_f38"}
  v289:u64 = const() {"value":0}
  ret(v289)
block b22(v273:readbuf,v274:mutbuf,v275:u64,v276:u64,v279:u64,v280:u64,v282:u64,v283:u64,v284:u64,v287:u64)
  v290:u64 = call(v274,v279,v287) {"function":"qmodulec0_f50"}
  jump b23(v273,v274,v275,v276,v279,v280,v282,v283,v284)
block b23(v291:readbuf,v292:mutbuf,v293:u64,v294:u64,v297:u64,v298:u64,v300:u64,v301:u64,v302:u64)
  v305:u64 = call(v292,v301) {"function":"qmodulec0_f22"}
  v306:u64 = call(v292,v302) {"function":"qmodulec0_f22"}
  v307:u64 = const() {"value":1}
  v308:u64 = int.add.wrap(v300,v307)
  jump b14(v291,v292,v293,v294,v297,v298,v308,v305,v306)
end
fn qmodulek0_f24(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":4096}
  v3:u64 = const() {"value":128}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = call(v1,v4) {"function":"qmodulec0_f41"}
  v6:u64 = const() {"value":232}
  v7:u64 = int.add.wrap(v2,v6)
  v8:u64 = call(v1,v7) {"function":"qmodulec0_f41"}
  v9:u64 = const() {"value":8191}
  v10:u64 = const() {"value":64}
  v11:u64 = call(v1,v5,v10) {"function":"qmodulea0_f23"}
  v12:u64 = call(v1,v8,v9,v11) {"function":"qmodulec0_f32"}
  v13:u64 = const() {"value":0}
  v14:bool = compare.eq(v12,v13)
  branch v14 b1(v0,v1) b2(v0,v1,v5,v12)
block b1(v15:readbuf,v16:mutbuf)
  v23:u64 = call(v16) {"function":"qmodulec0_f38"}
  v24:u64 = const() {"value":0}
  ret(v24)
block b2(v19:readbuf,v20:mutbuf,v21:u64,v22:u64)
  v25:u64 = const() {"value":4096}
  v26:u64 = const() {"value":136}
  v27:u64 = int.add.wrap(v25,v26)
  v28:u64 = call(v20,v27) {"function":"qmodulec0_f41"}
  v29:u64 = const() {"value":2}
  v30:u64 = call(v20,v28,v29) {"function":"qmodulec0_f23"}
  v31:u64 = call(v19,v20,v30) {"function":"qmodulek0_f21"}
  v32:u64 = const() {"value":0}
  v33:bool = compare.eq(v31,v32)
  branch v33 b3(v19,v20) b4(v19,v20,v21,v22,v30,v31)
block b3(v34:readbuf,v35:mutbuf)
  v46:u64 = const() {"value":0}
  ret(v46)
block b4(v40:readbuf,v41:mutbuf,v42:u64,v43:u64,v44:u64,v45:u64)
  v47:u64 = call(v41) {"function":"qmodulea0_f50"}
  v48:u64 = const() {"value":3}
  v49:u64 = call(v41,v48) {"function":"qmodulea0_f36"}
  v50:u64 = const() {"value":4}
  v51:u64 = call(v41,v42,v50) {"function":"qmodulea0_f23"}
  v52:u64 = call(v41,v51) {"function":"qmodulec0_f44"}
  v53:u64 = call(v41,v47,v49,v52) {"function":"qmodulea0_f53"}
  v54:u64 = call(v41,v50) {"function":"qmodulea0_f36"}
  v55:u64 = const() {"value":48}
  v56:u64 = int.add.wrap(v43,v55)
  v57:u64 = call(v41,v56) {"function":"qmodulec0_f41"}
  v58:u64 = call(v41,v47,v54,v57) {"function":"qmodulea0_f53"}
  v59:u64 = const() {"value":5}
  v60:u64 = call(v41,v59) {"function":"qmodulea0_f36"}
  v61:u64 = call(v41,v47,v60,v45) {"function":"qmodulea0_f53"}
  v62:u64 = const() {"value":6}
  v63:u64 = call(v41,v62) {"function":"qmodulea0_f36"}
  v64:u64 = const() {"value":32}
  v65:u64 = call(v41,v42,v64) {"function":"qmodulea0_f23"}
  v66:u64 = call(v41,v65) {"function":"qmodulec0_f44"}
  v67:u64 = call(v41,v47,v63,v66) {"function":"qmodulea0_f53"}
  v68:u64 = const() {"value":7}
  v69:u64 = call(v41,v68) {"function":"qmodulea0_f36"}
  v70:u64 = const() {"value":64}
  v71:u64 = call(v41,v42,v70) {"function":"qmodulea0_f23"}
  v72:u64 = call(v41,v71) {"function":"qmodulec0_f44"}
  v73:u64 = call(v41,v47,v69,v72) {"function":"qmodulea0_f53"}
  v74:u64 = const() {"value":8}
  v75:u64 = call(v41,v74) {"function":"qmodulea0_f36"}
  v76:u64 = const() {"value":4096}
  v77:u64 = const() {"value":392}
  v78:u64 = int.add.wrap(v76,v77)
  v79:u64 = call(v41,v78) {"function":"qmodulec0_f41"}
  v80:u64 = call(v41,v47,v75,v79) {"function":"qmodulea0_f53"}
  v81:u64 = const() {"value":264}
  v82:u64 = int.add.wrap(v76,v81)
  v83:u64 = call(v41,v82) {"function":"qmodulec0_f41"}
  v84:bool = compare.eq(v83,v50)
  branch v84 b5(v40,v41,v42,v43,v44,v47) b6(v40,v41,v43,v44,v47,v84)
block b5(v85:readbuf,v86:mutbuf,v87:u64,v88:u64,v89:u64,v91:u64)
  v101:u64 = const() {"value":268435456}
  v102:u64 = call(v86,v87,v101) {"function":"qmodulea0_f23"}
  v103:u64 = const() {"value":18446744073709551615}
  v104:bool = compare.ne(v102,v103)
  jump b6(v85,v86,v88,v89,v91,v104)
block b6(v93:readbuf,v94:mutbuf,v96:u64,v97:u64,v99:u64,v100:bool)
  branch v100 b7(v93,v94,v96,v97,v99) b11(v93,v94,v99)
block b7(v105:readbuf,v106:mutbuf,v108:u64,v109:u64,v111:u64)
  v119:u64 = call(v105,v106,v109,v108) {"function":"qmodulek0_f23"}
  v120:u64 = const() {"value":0}
  v121:bool = compare.eq(v119,v120)
  branch v121 b9(v105,v106) b10(v105,v106,v111,v119)
block b9(v122:readbuf,v123:mutbuf)
  v138:u64 = const() {"value":0}
  ret(v138)
block b10(v130:readbuf,v131:mutbuf,v136:u64,v137:u64)
  v139:u64 = const() {"value":29}
  v140:u64 = call(v131,v139) {"function":"qmodulea0_f36"}
  v141:u64 = call(v131,v136,v140,v137) {"function":"qmodulea0_f53"}
  jump b11(v130,v131,v136)
block b11(v142:readbuf,v143:mutbuf,v148:u64)
  ret(v148)
end
fn qmodulek0_f25(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"qmodulec0_f41"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.eq(v2,v3)
  branch v4 b1(v0,v1) b2(v0,v1,v2)
block b1(v5:mutbuf,v6:u64)
  v11:u64 = const() {"value":65536}
  v12:u64 = const() {"value":8}
  v13:u64 = int.add.wrap(v6,v12)
  v14:u64 = call(v5,v13) {"function":"qmodulec0_f41"}
  v15:u64 = int.add.wrap(v11,v14)
  v16:u64 = call(v5,v15) {"function":"qmodulec0_f19"}
  v17:u64 = const() {"value":4}
  v18:bool = compare.eq(v16,v17)
  branch v18 b3(v5,v15) b4(v5,v15,v18)
block b2(v8:mutbuf,v9:u64,v10:u64)
  v41:u64 = const() {"value":1}
  v42:bool = compare.eq(v10,v41)
  branch v42 b7(v8,v9) b12(v8)
block b3(v19:mutbuf,v22:u64)
  v29:u64 = call(v19,v22) {"function":"qmodulec0_f20"}
  v30:u64 = const() {"value":128}
  v31:bool = compare.le(v29,v30)
  jump b4(v19,v22,v31)
block b4(v24:mutbuf,v27:u64,v28:bool)
  branch v28 b5(v24,v27) b12(v24)
block b5(v32:mutbuf,v35:u64)
  v40:u64 = call(v32,v35) {"function":"qmodulec0_f20"}
  ret(v40)
block b7(v43:mutbuf,v44:u64)
  v49:u64 = const() {"value":16}
  v50:u64 = int.add.wrap(v44,v49)
  v51:u64 = call(v43,v50) {"function":"qmodulec0_f41"}
  v52:u64 = const() {"value":128}
  v53:bool = compare.le(v51,v52)
  branch v53 b9(v43,v44) b12(v43)
block b9(v54:mutbuf,v55:u64)
  v60:u64 = const() {"value":16}
  v61:u64 = int.add.wrap(v55,v60)
  v62:u64 = call(v54,v61) {"function":"qmodulec0_f41"}
  ret(v62)
block b12(v66:mutbuf)
  v69:u64 = call(v66) {"function":"qmodulec0_f38"}
  v70:u64 = const() {"value":0}
  ret(v70)
end
fn qmodulek0_f26(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0,v1) {"function":"qmodulec0_f41"}
  v4:u64 = const() {"value":0}
  v5:bool = compare.eq(v3,v4)
  branch v5 b1(v0,v1,v2) b2(v0,v1,v2)
block b1(v6:mutbuf,v7:u64,v8:u64)
  v12:u64 = const() {"value":65536}
  v13:u64 = const() {"value":8}
  v14:u64 = int.add.wrap(v7,v13)
  v15:u64 = call(v6,v14) {"function":"qmodulec0_f41"}
  v16:u64 = int.add.wrap(v12,v15)
  v17:u64 = const() {"value":16}
  v18:u64 = int.add.wrap(v16,v17)
  v19:u64 = int.add.wrap(v18,v8)
  v20:usize = int.cast(v19) {"mode":"wrap"}
  v21:u8 = buffer.load(v6,v20)
  v22:u64 = int.cast(v21) {"mode":"wrap"}
  ret(v22)
block b2(v9:mutbuf,v10:u64,v11:u64)
  v23:u64 = const() {"value":8}
  v24:u64 = int.add.wrap(v10,v23)
  v25:u64 = call(v9,v24) {"function":"qmodulec0_f41"}
  v26:u64 = int.add.wrap(v25,v11)
  v27:usize = int.cast(v26) {"mode":"wrap"}
  v28:u8 = buffer.load(v9,v27)
  v29:u64 = int.cast(v28) {"mode":"wrap"}
  ret(v29)
end
fn qmodulek0_f27(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"qmodulek0_f25"}
  v3:u64 = const() {"value":14695981039346656037}
  v4:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4)
block b1(v5:mutbuf,v6:u64,v7:u64,v8:u64,v9:u64)
  v10:bool = compare.lt(v9,v7)
  branch v10 b2(v5,v6,v7,v8,v9) b3(v5,v8)
block b2(v11:mutbuf,v12:u64,v13:u64,v14:u64,v15:u64)
  v21:u64 = call(v11,v12,v15) {"function":"qmodulek0_f26"}
  v22:u64 = bit.xor(v14,v21)
  v23:u64 = const() {"value":1099511628211}
  v24:u64 = int.mul.wrap(v22,v23)
  v25:u64 = const() {"value":1}
  v26:u64 = int.add.wrap(v15,v25)
  jump b1(v11,v12,v13,v24,v26)
block b3(v16:mutbuf,v19:u64)
  ret(v19)
end
fn qmodulek0_f28(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0,v1) {"function":"qmodulek0_f25"}
  v4:u64 = call(v0,v2) {"function":"qmodulek0_f25"}
  v5:bool = compare.ne(v3,v4)
  branch v5 b1(v0) b2(v0,v1,v2,v3)
block b1(v6:mutbuf)
  v14:u64 = const() {"value":0}
  ret(v14)
block b2(v10:mutbuf,v11:u64,v12:u64,v13:u64)
  v15:u64 = const() {"value":0}
  jump b3(v10,v11,v12,v13,v15)
block b3(v16:mutbuf,v17:u64,v18:u64,v19:u64,v20:u64)
  v21:bool = compare.lt(v20,v19)
  branch v21 b4(v16,v17,v18,v19,v20) b5(v16)
block b4(v22:mutbuf,v23:u64,v24:u64,v25:u64,v26:u64)
  v32:u64 = call(v22,v23,v26) {"function":"qmodulek0_f26"}
  v33:u64 = call(v22,v24,v26) {"function":"qmodulek0_f26"}
  v34:bool = compare.ne(v32,v33)
  branch v34 b6(v22) b7(v22,v23,v24,v25,v26)
block b5(v27:mutbuf)
  v48:u64 = const() {"value":1}
  ret(v48)
block b6(v35:mutbuf)
  v45:u64 = const() {"value":0}
  ret(v45)
block b7(v40:mutbuf,v41:u64,v42:u64,v43:u64,v44:u64)
  v46:u64 = const() {"value":1}
  v47:u64 = int.add.wrap(v44,v46)
  jump b3(v40,v41,v42,v43,v47)
end
fn qmodulek0_f29(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":24}
  v4:u64 = int.add.wrap(v1,v3)
  v5:u64 = call(v0,v4) {"function":"qmodulec0_f41"}
  v6:u64 = const() {"value":32}
  v7:u64 = int.add.wrap(v1,v6)
  v8:u64 = call(v0,v7) {"function":"qmodulec0_f41"}
  v9:u64 = call(v0,v2) {"function":"qmodulek0_f27"}
  v10:u64 = bit.and(v9,v8)
  jump b1(v0,v2,v5,v8,v10)
block b1(v11:mutbuf,v13:u64,v14:u64,v15:u64,v16:u64)
  v17:u64 = const() {"value":16}
  v18:u64 = int.mul.wrap(v16,v17)
  v19:u64 = int.add.wrap(v14,v18)
  v20:u64 = call(v11,v19) {"function":"qmodulec0_f41"}
  v21:u64 = const() {"value":0}
  v22:bool = compare.ne(v20,v21)
  branch v22 b2(v11,v13,v14,v15,v16) b3(v11,v14,v16)
block b2(v23:mutbuf,v25:u64,v26:u64,v27:u64,v28:u64)
  v35:u64 = const() {"value":16}
  v36:u64 = int.mul.wrap(v28,v35)
  v37:u64 = int.add.wrap(v26,v36)
  v38:u64 = call(v23,v37) {"function":"qmodulec0_f41"}
  v39:u64 = call(v23,v38,v25) {"function":"qmodulek0_f28"}
  v40:u64 = const() {"value":0}
  v41:bool = compare.ne(v39,v40)
  branch v41 b4(v23,v26,v28) b5(v23,v25,v26,v27,v28)
block b3(v29:mutbuf,v32:u64,v34:u64)
  v60:u64 = const() {"value":16}
  v61:u64 = int.mul.wrap(v34,v60)
  v62:u64 = int.add.wrap(v32,v61)
  ret(v62)
block b4(v42:mutbuf,v45:u64,v47:u64)
  v54:u64 = const() {"value":16}
  v55:u64 = int.mul.wrap(v47,v54)
  v56:u64 = int.add.wrap(v45,v55)
  ret(v56)
block b5(v48:mutbuf,v50:u64,v51:u64,v52:u64,v53:u64)
  v57:u64 = const() {"value":1}
  v58:u64 = int.add.wrap(v53,v57)
  v59:u64 = bit.and(v58,v52)
  jump b1(v48,v50,v51,v52,v59)
end
fn qmodulek0_f30(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0,v1,v2) {"function":"qmodulek0_f29"}
  v4:u64 = call(v0,v3) {"function":"qmodulec0_f41"}
  v5:u64 = const() {"value":0}
  v6:bool = compare.eq(v4,v5)
  branch v6 b1(v0) b2(v0,v3)
block b1(v7:mutbuf)
  v15:u64 = call(v7) {"function":"qmodulec0_f38"}
  v16:u64 = const() {"value":18446744073709551615}
  ret(v16)
block b2(v11:mutbuf,v14:u64)
  v17:u64 = const() {"value":8}
  v18:u64 = int.add.wrap(v14,v17)
  v19:u64 = call(v11,v18) {"function":"qmodulec0_f41"}
  v20:u64 = const() {"value":1}
  v21:u64 = int.sub.wrap(v19,v20)
  ret(v21)
end
fn qmodulek0_f31(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = call(v0,v1,v3) {"function":"qmodulek0_f30"}
  v5:u64 = const() {"value":18446744073709551615}
  v6:bool = compare.eq(v4,v5)
  branch v6 b1(v0) b2(v0,v2,v4)
block b1(v7:mutbuf)
  v17:u64 = const() {"value":0}
  ret(v17)
block b2(v12:mutbuf,v14:u64,v16:u64)
  v18:u64 = const() {"value":8}
  v19:u64 = int.mul.wrap(v16,v18)
  v20:u64 = int.add.wrap(v14,v19)
  v21:u64 = call(v12,v20) {"function":"qmodulec0_f41"}
  ret(v21)
end
fn qmodulek0_f32(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = call(v0,v1,v2) {"function":"qmodulek0_f29"}
  v5:u64 = call(v0,v4) {"function":"qmodulec0_f41"}
  v6:u64 = const() {"value":0}
  v7:bool = compare.eq(v5,v6)
  branch v7 b1(v0,v1,v2,v3,v4) b3(v0)
block b1(v8:mutbuf,v9:u64,v10:u64,v11:u64,v12:u64)
  v18:u64 = call(v8,v9) {"function":"qmodulec0_f41"}
  v19:u64 = const() {"value":8}
  v20:u64 = int.add.wrap(v9,v19)
  v21:u64 = call(v8,v20) {"function":"qmodulec0_f41"}
  v22:u64 = int.mul.wrap(v18,v19)
  v23:u64 = int.add.wrap(v21,v22)
  v24:u64 = call(v8,v23,v10) {"function":"qmodulec0_f40"}
  v25:u64 = const() {"value":16}
  v26:u64 = int.add.wrap(v9,v25)
  v27:u64 = call(v8,v26) {"function":"qmodulec0_f41"}
  v28:u64 = int.add.wrap(v27,v22)
  v29:u64 = call(v8,v28,v11) {"function":"qmodulec0_f40"}
  v30:u64 = call(v8,v12,v10) {"function":"qmodulec0_f40"}
  v31:u64 = int.add.wrap(v12,v19)
  v32:u64 = const() {"value":1}
  v33:u64 = int.add.wrap(v18,v32)
  v34:u64 = call(v8,v31,v33) {"function":"qmodulec0_f40"}
  v35:u64 = call(v8,v9,v33) {"function":"qmodulec0_f40"}
  jump b3(v8)
block b3(v36:mutbuf)
  v41:u64 = const() {"value":0}
  ret(v41)
end
fn qmodulek0_f33(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":4096}
  v2:u64 = const() {"value":384}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = call(v0,v3) {"function":"qmodulec0_f41"}
  v5:u64 = const() {"value":56}
  v6:u64 = int.add.wrap(v4,v5)
  v7:u64 = call(v0,v6) {"function":"qmodulec0_f41"}
  v8:u64 = const() {"value":0}
  jump b1(v0,v7,v8)
block b1(v9:mutbuf,v10:u64,v11:u64)
  v12:u64 = const() {"value":0}
  v13:bool = compare.ne(v10,v12)
  branch v13 b2(v9,v10,v11) b3(v9,v11)
block b2(v14:mutbuf,v15:u64,v16:u64)
  v20:u64 = const() {"value":64}
  v21:u64 = int.add.wrap(v15,v20)
  v22:u64 = call(v14,v21) {"function":"qmodulec0_f41"}
  v23:u64 = const() {"value":0}
  v24:bool = compare.ne(v22,v23)
  branch v24 b4(v14,v15,v16) b5(v14,v15,v16,v24)
block b3(v17:mutbuf,v19:u64)
  v54:u64 = const() {"value":32768}
  v55:bool = compare.gt(v19,v54)
  branch v55 b9(v17) b10(v17,v19)
block b4(v25:mutbuf,v26:u64,v27:u64)
  v33:u64 = const() {"value":40}
  v34:u64 = int.add.wrap(v26,v33)
  v35:u64 = call(v25,v34) {"function":"qmodulec0_f41"}
  v36:u64 = const() {"value":0}
  v37:bool = compare.eq(v35,v36)
  jump b5(v25,v26,v27,v37)
block b5(v29:mutbuf,v30:u64,v31:u64,v32:bool)
  branch v32 b6(v29,v30,v31) b8(v29,v30,v31)
block b6(v38:mutbuf,v39:u64,v40:u64)
  v44:u64 = const() {"value":24}
  v45:u64 = int.add.wrap(v39,v44)
  v46:u64 = call(v38,v45) {"function":"qmodulec0_f41"}
  v47:u64 = int.add.wrap(v40,v46)
  jump b8(v38,v39,v47)
block b8(v48:mutbuf,v49:u64,v50:u64)
  v51:u64 = const() {"value":48}
  v52:u64 = int.add.wrap(v49,v51)
  v53:u64 = call(v48,v52) {"function":"qmodulec0_f41"}
  jump b1(v48,v53,v50)
block b9(v56:mutbuf)
  v62:u64 = call(v56) {"function":"qmodulec0_f38"}
  v63:u64 = const() {"value":0}
  ret(v63)
block b10(v59:mutbuf,v61:u64)
  ret(v61)
end
fn qmodulek0_f34(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = call(v1) {"function":"qmodulek0_f33"}
  v3:u64 = const() {"value":48}
  v4:u64 = call(v1,v3) {"function":"qmodulec0_f42"}
  v5:u64 = const() {"value":8}
  v6:u64 = int.add.wrap(v4,v5)
  v7:u64 = int.mul.wrap(v2,v5)
  v8:u64 = call(v1,v7) {"function":"qmodulec0_f42"}
  v9:u64 = call(v1,v6,v8) {"function":"qmodulec0_f40"}
  v10:u64 = const() {"value":16}
  v11:u64 = int.add.wrap(v4,v10)
  v12:u64 = call(v1,v7) {"function":"qmodulec0_f42"}
  v13:u64 = call(v1,v11,v12) {"function":"qmodulec0_f40"}
  v14:u64 = call(v2) {"function":"qmodulek0_f5"}
  v15:u64 = const() {"value":24}
  v16:u64 = int.add.wrap(v4,v15)
  v17:u64 = int.mul.wrap(v14,v10)
  v18:u64 = call(v1,v17) {"function":"qmodulec0_f42"}
  v19:u64 = call(v1,v16,v18) {"function":"qmodulec0_f40"}
  v20:u64 = const() {"value":32}
  v21:u64 = int.add.wrap(v4,v20)
  v22:u64 = const() {"value":1}
  v23:u64 = int.sub.wrap(v14,v22)
  v24:u64 = call(v1,v21,v23) {"function":"qmodulec0_f40"}
  v25:u64 = const() {"value":40}
  v26:u64 = int.add.wrap(v4,v25)
  v27:u64 = call(v1,v7) {"function":"qmodulec0_f42"}
  v28:u64 = call(v1,v26,v27) {"function":"qmodulec0_f40"}
  v29:u64 = const() {"value":4096}
  v30:u64 = const() {"value":384}
  v31:u64 = int.add.wrap(v29,v30)
  v32:u64 = call(v1,v31) {"function":"qmodulec0_f41"}
  v33:u64 = const() {"value":56}
  v34:u64 = int.add.wrap(v32,v33)
  v35:u64 = call(v1,v34) {"function":"qmodulec0_f41"}
  jump b1(v0,v1,v4,v35)
block b1(v36:readbuf,v37:mutbuf,v39:u64,v41:u64)
  v42:u64 = const() {"value":0}
  v43:bool = compare.ne(v41,v42)
  branch v43 b2(v36,v37,v39,v41) b3(v36,v37,v39)
block b2(v44:readbuf,v45:mutbuf,v47:u64,v49:u64)
  v56:u64 = const() {"value":64}
  v57:u64 = int.add.wrap(v49,v56)
  v58:u64 = call(v45,v57) {"function":"qmodulec0_f41"}
  v59:u64 = const() {"value":0}
  v60:bool = compare.ne(v58,v59)
  branch v60 b4(v44,v45,v47,v49) b5(v44,v45,v47,v49,v60)
block b3(v50:readbuf,v51:mutbuf,v53:u64)
  ret(v53)
block b4(v61:readbuf,v62:mutbuf,v64:u64,v66:u64)
  v75:u64 = const() {"value":40}
  v76:u64 = int.add.wrap(v66,v75)
  v77:u64 = call(v62,v76) {"function":"qmodulec0_f41"}
  v78:u64 = const() {"value":0}
  v79:bool = compare.eq(v77,v78)
  jump b5(v61,v62,v64,v66,v79)
block b5(v68:readbuf,v69:mutbuf,v71:u64,v73:u64,v74:bool)
  branch v74 b6(v68,v69,v71,v73) b11(v68,v69,v71,v73)
block b6(v80:readbuf,v81:mutbuf,v83:u64,v85:u64)
  v92:u64 = const() {"value":0}
  jump b8(v80,v81,v83,v85,v92)
block b8(v93:readbuf,v94:mutbuf,v96:u64,v98:u64,v99:u64)
  v100:u64 = const() {"value":24}
  v101:u64 = int.add.wrap(v98,v100)
  v102:u64 = call(v94,v101) {"function":"qmodulec0_f41"}
  v103:bool = compare.lt(v99,v102)
  branch v103 b9(v93,v94,v96,v98,v99) b11(v93,v94,v96,v98)
block b9(v104:readbuf,v105:mutbuf,v107:u64,v109:u64,v110:u64)
  v118:u64 = const() {"value":16}
  v119:u64 = int.add.wrap(v109,v118)
  v120:u64 = call(v105,v119) {"function":"qmodulec0_f41"}
  v121:u64 = const() {"value":8}
  v122:u64 = int.mul.wrap(v110,v121)
  v123:u64 = int.add.wrap(v120,v122)
  v124:u64 = call(v105,v123) {"function":"qmodulec0_f41"}
  v125:u64 = int.add.wrap(v109,v121)
  v126:u64 = call(v105,v125) {"function":"qmodulec0_f41"}
  v127:u64 = call(v126) {"function":"qmodulec0_f17"}
  v128:u64 = const() {"value":160}
  v129:u64 = int.add.wrap(v127,v128)
  v130:u64 = int.add.wrap(v129,v122)
  v131:u64 = call(v104,v130) {"function":"qmodulec0_f39"}
  v132:u64 = call(v105,v107,v124,v131) {"function":"qmodulek0_f32"}
  v133:u64 = const() {"value":1}
  v134:u64 = int.add.wrap(v110,v133)
  jump b8(v104,v105,v107,v109,v134)
block b11(v135:readbuf,v136:mutbuf,v138:u64,v140:u64)
  v141:u64 = const() {"value":48}
  v142:u64 = int.add.wrap(v140,v141)
  v143:u64 = call(v136,v142) {"function":"qmodulec0_f41"}
  jump b1(v135,v136,v138,v143)
end
fn qmodulek0_f35(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":4096}
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v5,v6)
  v8:u64 = call(v1,v7) {"function":"qmodulec0_f41"}
  v9:u64 = call(v1,v2) {"function":"qmodulec0_f21"}
  v10:u64 = call(v9) {"function":"qmodulek0_f5"}
  v11:u64 = const() {"value":16}
  v12:u64 = int.mul.wrap(v10,v11)
  v13:u64 = call(v1,v12) {"function":"qmodulec0_f42"}
  v14:u64 = const() {"value":24}
  v15:u64 = int.add.wrap(v2,v14)
  v16:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4,v8,v10,v13,v15,v16)
block b1(v17:readbuf,v18:mutbuf,v19:u64,v20:u64,v21:u64,v22:u64,v23:u64,v24:u64,v25:u64,v26:u64)
  v27:u64 = call(v18,v19) {"function":"qmodulec0_f21"}
  v28:bool = compare.lt(v26,v27)
  branch v28 b2(v17,v18,v19,v20,v21,v22,v23,v24,v25,v26) b3(v17,v18,v22)
block b2(v29:readbuf,v30:mutbuf,v31:u64,v32:u64,v33:u64,v34:u64,v35:u64,v36:u64,v37:u64,v38:u64)
  v49:u64 = const() {"value":16777216}
  v50:u64 = const() {"value":65536}
  v51:u64 = bit.or(v49,v50)
  v52:u64 = const() {"value":4096}
  v53:u64 = bit.or(v51,v52)
  v54:u64 = const() {"value":1205}
  v55:u64 = call(v30,v37,v53,v54) {"function":"qmodulek0_f1"}
  v56:u64 = const() {"value":0}
  v57:bool = compare.eq(v55,v56)
  branch v57 b4(v29,v30,v34) b5(v29,v30,v31,v32,v33,v34,v35,v36,v37,v38)
block b3(v39:readbuf,v40:mutbuf,v44:u64)
  v288:u64 = const() {"value":4096}
  v289:u64 = const() {"value":8}
  v290:u64 = int.add.wrap(v288,v289)
  v291:u64 = call(v40,v290,v44) {"function":"qmodulec0_f40"}
  v292:u64 = const() {"value":1}
  ret(v292)
block b4(v58:readbuf,v59:mutbuf,v63:u64)
  v78:u64 = const() {"value":4096}
  v79:u64 = const() {"value":8}
  v80:u64 = int.add.wrap(v78,v79)
  v81:u64 = call(v59,v80,v63) {"function":"qmodulec0_f40"}
  v82:u64 = const() {"value":0}
  ret(v82)
block b5(v68:readbuf,v69:mutbuf,v70:u64,v71:u64,v72:u64,v73:u64,v74:u64,v75:u64,v76:u64,v77:u64)
  v83:u64 = const() {"value":16777216}
  v84:u64 = call(v69,v76,v83) {"function":"qmodulea0_f23"}
  v85:u64 = call(v69,v84) {"function":"qmodulec0_f29"}
  v86:u64 = const() {"value":0}
  v87:bool = compare.ne(v85,v86)
  branch v87 b6(v68,v69,v73,v85) b7(v68,v69,v70,v71,v72,v73,v74,v75,v76,v77,v84)
block b6(v88:readbuf,v89:mutbuf,v93:u64,v99:u64)
  v112:u64 = const() {"value":2}
  v113:bool = compare.eq(v99,v112)
  v114:u64 = const() {"value":208}
  v115:u64 = const() {"value":207}
  v116:u64 = select(v113,v114,v115)
  v117:u64 = call(v89,v116) {"function":"qmodulea0_f7"}
  v118:u64 = const() {"value":4096}
  v119:u64 = const() {"value":8}
  v120:u64 = int.add.wrap(v118,v119)
  v121:u64 = call(v89,v120,v93) {"function":"qmodulec0_f40"}
  v122:u64 = const() {"value":0}
  ret(v122)
block b7(v100:readbuf,v101:mutbuf,v102:u64,v103:u64,v104:u64,v105:u64,v106:u64,v107:u64,v108:u64,v109:u64,v110:u64)
  v123:u64 = const() {"value":4096}
  v124:u64 = call(v101,v108,v123) {"function":"qmodulea0_f23"}
  v125:u64 = const() {"value":222}
  v126:u64 = const() {"value":223}
  v127:u64 = call(v101,v124,v125,v126) {"function":"qmodulek0_f2"}
  v128:u64 = const() {"value":0}
  v129:bool = compare.eq(v127,v128)
  branch v129 b8(v100,v101,v105) b9(v100,v101,v102,v103,v104,v105,v106,v107,v108,v109,v110,v124)
block b8(v130:readbuf,v131:mutbuf,v135:u64)
  v156:u64 = const() {"value":4096}
  v157:u64 = const() {"value":8}
  v158:u64 = int.add.wrap(v156,v157)
  v159:u64 = call(v131,v158,v135) {"function":"qmodulec0_f40"}
  v160:u64 = const() {"value":0}
  ret(v160)
block b9(v143:readbuf,v144:mutbuf,v145:u64,v146:u64,v147:u64,v148:u64,v149:u64,v150:u64,v151:u64,v152:u64,v153:u64,v155:u64)
  v161:u64 = const() {"value":1}
  v162:u64 = int.sub.wrap(v149,v161)
  v163:u64 = call(v144,v150,v162,v153) {"function":"qmodulec0_f32"}
  v164:u64 = const() {"value":0}
  v165:bool = compare.ne(v163,v164)
  branch v165 b10(v143,v144,v148) b11(v143,v144,v145,v146,v147,v148,v149,v150,v151,v152,v153,v155)
block b10(v166:readbuf,v167:mutbuf,v171:u64)
  v192:u64 = const() {"value":209}
  v193:u64 = call(v167,v192) {"function":"qmodulea0_f7"}
  v194:u64 = const() {"value":4096}
  v195:u64 = const() {"value":8}
  v196:u64 = int.add.wrap(v194,v195)
  v197:u64 = call(v167,v196,v171) {"function":"qmodulec0_f40"}
  v198:u64 = const() {"value":0}
  ret(v198)
block b11(v179:readbuf,v180:mutbuf,v181:u64,v182:u64,v183:u64,v184:u64,v185:u64,v186:u64,v187:u64,v188:u64,v189:u64,v191:u64)
  v199:u64 = const() {"value":1}
  v200:u64 = int.sub.wrap(v185,v199)
  v201:u64 = call(v180,v186,v200,v189,v187) {"function":"qmodulec0_f33"}
  v202:u64 = const() {"value":8}
  v203:u64 = int.add.wrap(v182,v202)
  v204:u64 = call(v180,v203) {"function":"qmodulec0_f41"}
  v205:u64 = call(v179,v204) {"function":"qmoduleg0_f30"}
  v206:u64 = const() {"value":0}
  v207:bool = compare.ne(v205,v206)
  branch v207 b12(v179,v180,v181,v182,v183,v184,v185,v186,v187,v188,v191) b16(v179,v180,v181,v182,v183,v184,v185,v186,v187,v188)
block b12(v208:readbuf,v209:mutbuf,v210:u64,v211:u64,v212:u64,v213:u64,v214:u64,v215:u64,v216:u64,v217:u64,v220:u64)
  v234:u64 = const() {"value":4194304}
  v235:u64 = call(v209,v212,v234) {"function":"qmodulea0_f23"}
  v236:u64 = call(v209,v220,v235) {"function":"qmodulek0_f36"}
  v237:u64 = const() {"value":0}
  v238:bool = compare.ne(v236,v237)
  branch v238 b14(v208,v209,v213) b16(v208,v209,v210,v211,v212,v213,v214,v215,v216,v217)
block b14(v239:readbuf,v240:mutbuf,v244:u64)
  v265:u64 = const() {"value":210}
  v266:u64 = call(v240,v265) {"function":"qmodulea0_f7"}
  v267:u64 = const() {"value":4096}
  v268:u64 = const() {"value":8}
  v269:u64 = int.add.wrap(v267,v268)
  v270:u64 = call(v240,v269,v244) {"function":"qmodulec0_f40"}
  v271:u64 = const() {"value":0}
  ret(v271)
block b16(v272:readbuf,v273:mutbuf,v274:u64,v275:u64,v276:u64,v277:u64,v278:u64,v279:u64,v280:u64,v281:u64)
  v285:u64 = call(v273,v280) {"function":"qmodulec0_f22"}
  v286:u64 = const() {"value":1}
  v287:u64 = int.add.wrap(v281,v286)
  jump b1(v272,v273,v274,v275,v276,v277,v278,v279,v285,v287)
end
fn qmodulek0_f36(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":24}
  v4:u64 = int.add.wrap(v1,v3)
  v5:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v4,v5)
block b1(v6:mutbuf,v7:u64,v8:u64,v9:u64,v10:u64)
  v11:u64 = call(v6,v7) {"function":"qmodulec0_f21"}
  v12:bool = compare.lt(v10,v11)
  branch v12 b2(v6,v7,v8,v9,v10) b3(v6)
block b2(v13:mutbuf,v14:u64,v15:u64,v16:u64,v17:u64)
  v23:u64 = call(v13,v16,v15) {"function":"qmodulec0_f28"}
  v24:u64 = const() {"value":0}
  v25:bool = compare.ne(v23,v24)
  branch v25 b4(v13) b5(v13,v14,v15,v16,v17)
block b3(v18:mutbuf)
  v40:u64 = const() {"value":0}
  ret(v40)
block b4(v26:mutbuf)
  v36:u64 = const() {"value":1}
  ret(v36)
block b5(v31:mutbuf,v32:u64,v33:u64,v34:u64,v35:u64)
  v37:u64 = call(v31,v34) {"function":"qmodulec0_f22"}
  v38:u64 = const() {"value":1}
  v39:u64 = int.add.wrap(v35,v38)
  jump b1(v31,v32,v33,v37,v39)
end
fn qmodulek0_f37(v0:readbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":37032}
  v5:u64 = int.add.wrap(v3,v4)
  v6:u64 = call(v0,v5) {"function":"qmodulec0_f39"}
  v7:u64 = call(v1,v2) {"function":"qmodulec0_f21"}
  v8:bool = compare.ne(v7,v6)
  branch v8 b1(v0,v1) b2(v0,v1,v2,v3,v6)
block b1(v9:readbuf,v10:mutbuf)
  v19:u64 = const() {"value":211}
  v20:u64 = call(v10,v19) {"function":"qmodulea0_f7"}
  v21:u64 = const() {"value":0}
  ret(v21)
block b2(v14:readbuf,v15:mutbuf,v16:u64,v17:u64,v18:u64)
  v22:u64 = const() {"value":8}
  v23:u64 = int.mul.wrap(v18,v22)
  v24:u64 = call(v15,v23) {"function":"qmodulec0_f42"}
  v25:u64 = const() {"value":0}
  jump b3(v14,v15,v16,v17,v18,v24,v25)
block b3(v26:readbuf,v27:mutbuf,v28:u64,v29:u64,v30:u64,v31:u64,v32:u64)
  v33:bool = compare.lt(v32,v30)
  branch v33 b4(v26,v27,v28,v29,v30,v31,v32) b5(v26,v27,v31)
block b4(v34:readbuf,v35:mutbuf,v36:u64,v37:u64,v38:u64,v39:u64,v40:u64)
  v48:u64 = const() {"value":37040}
  v49:u64 = int.add.wrap(v37,v48)
  v50:u64 = const() {"value":24}
  v51:u64 = int.mul.wrap(v40,v50)
  v52:u64 = int.add.wrap(v49,v51)
  v53:u64 = call(v34,v52) {"function":"qmodulec0_f39"}
  v54:u64 = int.add.wrap(v36,v50)
  v55:u64 = const() {"value":0}
  jump b6(v34,v35,v36,v37,v38,v39,v40,v53,v54,v55,v55)
block b5(v41:readbuf,v42:mutbuf,v46:u64)
  ret(v46)
block b6(v56:readbuf,v57:mutbuf,v58:u64,v59:u64,v60:u64,v61:u64,v62:u64,v63:u64,v64:u64,v65:u64,v66:u64)
  v67:bool = compare.lt(v65,v60)
  branch v67 b7(v56,v57,v58,v59,v60,v61,v62,v63,v64,v65,v66) b8(v56,v57,v58,v59,v60,v61,v62,v66)
block b7(v68:readbuf,v69:mutbuf,v70:u64,v71:u64,v72:u64,v73:u64,v74:u64,v75:u64,v76:u64,v77:u64,v78:u64)
  v90:u64 = const() {"value":16777216}
  v91:u64 = call(v69,v76,v90) {"function":"qmodulea0_f23"}
  v92:u64 = call(v68,v69,v75,v91) {"function":"qmoduleg0_f33"}
  v93:u64 = const() {"value":0}
  v94:bool = compare.ne(v92,v93)
  v95:u64 = select(v94,v76,v78)
  v96:u64 = call(v69,v76) {"function":"qmodulec0_f22"}
  v97:u64 = const() {"value":1}
  v98:u64 = int.add.wrap(v77,v97)
  jump b6(v68,v69,v70,v71,v72,v73,v74,v75,v96,v98,v95)
block b8(v79:readbuf,v80:mutbuf,v81:u64,v82:u64,v83:u64,v84:u64,v85:u64,v89:u64)
  v99:u64 = const() {"value":0}
  v100:bool = compare.eq(v89,v99)
  branch v100 b9(v79,v80) b10(v79,v80,v81,v82,v83,v84,v85,v89)
block b9(v101:readbuf,v102:mutbuf)
  v123:u64 = const() {"value":211}
  v124:u64 = call(v102,v123) {"function":"qmodulea0_f7"}
  v125:u64 = const() {"value":0}
  ret(v125)
block b10(v112:readbuf,v113:mutbuf,v114:u64,v115:u64,v116:u64,v117:u64,v118:u64,v122:u64)
  v126:u64 = const() {"value":8}
  v127:u64 = int.mul.wrap(v118,v126)
  v128:u64 = int.add.wrap(v117,v127)
  v129:u64 = call(v113,v128,v122) {"function":"qmodulec0_f40"}
  v130:u64 = const() {"value":1}
  v131:u64 = int.add.wrap(v118,v130)
  jump b3(v112,v113,v114,v115,v116,v117,v131)
end
fn qmodulek0_f38(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":2048}
  v4:u64 = const() {"value":4194304}
  v5:u64 = bit.or(v3,v4)
  v6:u64 = const() {"value":8388608}
  v7:u64 = bit.or(v5,v6)
  v8:u64 = const() {"value":1204}
  v9:u64 = call(v1,v2,v7,v8) {"function":"qmodulek0_f1"}
  v10:u64 = const() {"value":0}
  v11:bool = compare.eq(v9,v10)
  branch v11 b1(v0,v1) b2(v0,v1,v2)
block b1(v12:readbuf,v13:mutbuf)
  v18:u64 = const() {"value":0}
  ret(v18)
block b2(v15:readbuf,v16:mutbuf,v17:u64)
  v19:u64 = const() {"value":4194304}
  v20:u64 = call(v16,v17,v19) {"function":"qmodulea0_f23"}
  v21:u64 = call(v16,v20) {"function":"qmoduleg0_f38"}
  v22:u64 = const() {"value":0}
  v23:bool = compare.eq(v21,v22)
  branch v23 b3(v15,v16) b4(v15,v16,v17,v21)
block b3(v24:readbuf,v25:mutbuf)
  v32:u64 = const() {"value":0}
  ret(v32)
block b4(v28:readbuf,v29:mutbuf,v30:u64,v31:u64)
  v33:u64 = const() {"value":8}
  v34:u64 = int.add.wrap(v31,v33)
  v35:u64 = call(v29,v34) {"function":"qmodulec0_f41"}
  v36:u64 = call(v28,v35) {"function":"qmoduleg0_f28"}
  v37:u64 = const() {"value":2}
  v38:bool = compare.ne(v36,v37)
  branch v38 b5(v28,v29) b6(v28,v29,v30,v31)
block b5(v39:readbuf,v40:mutbuf)
  v47:u64 = const() {"value":205}
  v48:u64 = call(v40,v47) {"function":"qmodulea0_f7"}
  v49:u64 = const() {"value":0}
  ret(v49)
block b6(v43:readbuf,v44:mutbuf,v45:u64,v46:u64)
  v50:u64 = const() {"value":8388608}
  v51:u64 = call(v44,v45,v50) {"function":"qmodulea0_f23"}
  v52:u64 = call(v44,v51) {"function":"qmodulec0_f19"}
  v53:u64 = const() {"value":5}
  v54:bool = compare.ne(v52,v53)
  branch v54 b7(v43,v44) b8(v43,v44,v45,v46,v51)
block b7(v55:readbuf,v56:mutbuf)
  v65:u64 = const() {"value":206}
  v66:u64 = call(v56,v65) {"function":"qmodulea0_f7"}
  v67:u64 = const() {"value":0}
  ret(v67)
block b8(v60:readbuf,v61:mutbuf,v62:u64,v63:u64,v64:u64)
  v68:u64 = call(v60,v61,v64,v63,v62) {"function":"qmodulek0_f35"}
  v69:u64 = const() {"value":0}
  v70:bool = compare.eq(v68,v69)
  branch v70 b9(v60,v61) b10(v60,v61,v62,v63,v64)
block b9(v71:readbuf,v72:mutbuf)
  v81:u64 = const() {"value":0}
  ret(v81)
block b10(v76:readbuf,v77:mutbuf,v78:u64,v79:u64,v80:u64)
  v82:u64 = const() {"value":8}
  v83:u64 = int.add.wrap(v79,v82)
  v84:u64 = call(v77,v83) {"function":"qmodulec0_f41"}
  v85:u64 = call(v84) {"function":"qmodulec0_f17"}
  v86:u64 = call(v76,v77,v80,v85) {"function":"qmodulek0_f37"}
  v87:u64 = const() {"value":0}
  v88:bool = compare.eq(v86,v87)
  branch v88 b11(v76,v77) b12(v76,v77,v78,v79,v85,v86)
block b11(v89:readbuf,v90:mutbuf)
  v103:u64 = const() {"value":0}
  ret(v103)
block b12(v96:readbuf,v97:mutbuf,v98:u64,v99:u64,v101:u64,v102:u64)
  v104:u64 = call(v96,v97) {"function":"qmodulek0_f34"}
  v105:u64 = const() {"value":4096}
  v106:u64 = const() {"value":768}
  v107:u64 = int.add.wrap(v105,v106)
  v108:u64 = call(v97,v107,v98) {"function":"qmodulec0_f40"}
  v109:u64 = const() {"value":776}
  v110:u64 = int.add.wrap(v105,v109)
  v111:u64 = call(v97,v110,v99) {"function":"qmodulec0_f40"}
  v112:u64 = const() {"value":784}
  v113:u64 = int.add.wrap(v105,v112)
  v114:u64 = call(v97,v113,v101) {"function":"qmodulec0_f40"}
  v115:u64 = const() {"value":792}
  v116:u64 = int.add.wrap(v105,v115)
  v117:u64 = call(v97,v116,v104) {"function":"qmodulec0_f40"}
  v118:u64 = const() {"value":800}
  v119:u64 = int.add.wrap(v105,v118)
  v120:u64 = call(v97,v119,v102) {"function":"qmodulec0_f40"}
  v121:u64 = const() {"value":808}
  v122:u64 = int.add.wrap(v105,v121)
  v123:u64 = const() {"value":1}
  v124:u64 = call(v97,v122,v123) {"function":"qmodulec0_f40"}
  v125:u64 = const() {"value":816}
  v126:u64 = int.add.wrap(v105,v125)
  v127:u64 = const() {"value":0}
  v128:u64 = call(v97,v126,v127) {"function":"qmodulec0_f40"}
  v129:u64 = const() {"value":824}
  v130:u64 = int.add.wrap(v105,v129)
  v131:u64 = const() {"value":37032}
  v132:u64 = int.add.wrap(v101,v131)
  v133:u64 = call(v96,v132) {"function":"qmodulec0_f39"}
  v134:u64 = call(v97,v130,v133) {"function":"qmodulec0_f40"}
  v135:u64 = const() {"value":832}
  v136:u64 = int.add.wrap(v105,v135)
  v137:u64 = const() {"value":8}
  v138:u64 = int.add.wrap(v104,v137)
  v139:u64 = call(v97,v138) {"function":"qmodulec0_f41"}
  v140:u64 = call(v97,v136,v139) {"function":"qmodulec0_f40"}
  v141:u64 = const() {"value":840}
  v142:u64 = int.add.wrap(v105,v141)
  v143:u64 = const() {"value":400}
  v144:u64 = int.add.wrap(v105,v143)
  v145:u64 = call(v97,v144) {"function":"qmodulec0_f41"}
  v146:u64 = call(v97,v142,v145) {"function":"qmodulec0_f40"}
  v147:u64 = const() {"value":848}
  v148:u64 = int.add.wrap(v105,v147)
  v149:u64 = const() {"value":408}
  v150:u64 = int.add.wrap(v105,v149)
  v151:u64 = call(v97,v150) {"function":"qmodulec0_f41"}
  v152:u64 = call(v97,v148,v151) {"function":"qmodulec0_f40"}
  ret(v123)
end
fn qmodulek0_f39(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":8}
  v3:u64 = int.mul.wrap(v1,v2)
  v4:u64 = call(v0,v3) {"function":"qmodulec0_f42"}
  v5:u64 = const() {"value":0}
  jump b1(v0,v1,v4,v5)
block b1(v6:mutbuf,v7:u64,v8:u64,v9:u64)
  v10:bool = compare.lt(v9,v7)
  branch v10 b2(v6,v7,v8,v9) b3(v6,v8)
block b2(v11:mutbuf,v12:u64,v13:u64,v14:u64)
  v19:u64 = call(v11) {"function":"qmodulea0_f12"}
  v20:u64 = const() {"value":0}
  v21:bool = compare.eq(v19,v20)
  branch v21 b4(v11) b5(v11,v12,v13,v14,v19)
block b3(v15:mutbuf,v17:u64)
  ret(v17)
block b4(v22:mutbuf)
  v32:u64 = const() {"value":0}
  ret(v32)
block b5(v27:mutbuf,v28:u64,v29:u64,v30:u64,v31:u64)
  v33:u64 = const() {"value":8}
  v34:u64 = int.mul.wrap(v30,v33)
  v35:u64 = int.add.wrap(v29,v34)
  v36:u64 = call(v27,v35,v31) {"function":"qmodulec0_f40"}
  v37:u64 = const() {"value":1}
  v38:u64 = int.add.wrap(v30,v37)
  jump b1(v27,v28,v29,v38)
end
fn qmodulek0_f40(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64)
  v7:u64 = call(v0) {"function":"qmodulec0_f48"}
  v8:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4,v5,v6,v7,v8)
block b1(v9:mutbuf,v10:u64,v11:u64,v12:u64,v13:u64,v14:u64,v15:u64,v16:u64,v17:u64)
  v18:bool = compare.lt(v17,v13)
  branch v18 b2(v9,v10,v11,v12,v13,v14,v15,v16,v17) b3(v9,v10,v14,v15,v16)
block b2(v19:mutbuf,v20:u64,v21:u64,v22:u64,v23:u64,v24:u64,v25:u64,v26:u64,v27:u64)
  v37:u64 = const() {"value":8}
  v38:u64 = int.mul.wrap(v27,v37)
  v39:u64 = int.add.wrap(v21,v38)
  v40:u64 = call(v19,v39) {"function":"qmodulec0_f41"}
  v41:u64 = int.add.wrap(v22,v38)
  v42:u64 = call(v19,v41) {"function":"qmodulec0_f41"}
  v43:u64 = call(v19,v40,v42) {"function":"qmoduleg0_f51"}
  v44:u64 = call(v19,v26,v43) {"function":"qmodulec0_f50"}
  v45:u64 = const() {"value":1}
  v46:u64 = int.add.wrap(v27,v45)
  jump b1(v19,v20,v21,v22,v23,v24,v25,v26,v46)
block b3(v28:mutbuf,v29:u64,v33:u64,v34:u64,v35:u64)
  v47:u64 = call(v28) {"function":"qmodulea0_f50"}
  v48:u64 = const() {"value":9}
  v49:u64 = call(v28,v48) {"function":"qmodulea0_f36"}
  v50:u64 = call(v28,v47,v49,v29) {"function":"qmodulea0_f53"}
  v51:u64 = const() {"value":4}
  v52:u64 = call(v28,v51) {"function":"qmodulea0_f36"}
  v53:u64 = call(v28,v47,v52,v35) {"function":"qmodulea0_f53"}
  v54:u64 = const() {"value":10}
  v55:u64 = call(v28,v54) {"function":"qmodulea0_f36"}
  v56:u64 = call(v28,v47,v55,v33) {"function":"qmodulea0_f53"}
  v57:u64 = const() {"value":0}
  v58:bool = compare.ne(v34,v57)
  branch v58 b4(v28,v34,v47) b6(v28,v47)
block b4(v59:mutbuf,v65:u64,v68:u64)
  v79:u64 = const() {"value":11}
  v80:u64 = call(v59,v79) {"function":"qmodulea0_f36"}
  v81:u64 = call(v59,v68,v80,v65) {"function":"qmodulea0_f53"}
  jump b6(v59,v68)
block b6(v82:mutbuf,v91:u64)
  ret(v91)
end
fn qmodulek0_f41(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":8}
  v6:u64 = int.mul.wrap(v4,v5)
  v7:u64 = call(v0,v6) {"function":"qmodulec0_f42"}
  v8:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4,v7,v8)
block b1(v9:mutbuf,v10:u64,v11:u64,v12:u64,v13:u64,v14:u64,v15:u64)
  v16:bool = compare.lt(v15,v13)
  branch v16 b2(v9,v10,v11,v12,v13,v14,v15) b3(v9,v14)
block b2(v17:mutbuf,v18:u64,v19:u64,v20:u64,v21:u64,v22:u64,v23:u64)
  v31:u64 = const() {"value":8}
  v32:u64 = int.mul.wrap(v23,v31)
  v33:u64 = int.add.wrap(v20,v32)
  v34:u64 = call(v17,v33) {"function":"qmodulec0_f41"}
  v35:u64 = call(v17,v18,v19,v34) {"function":"qmodulek0_f31"}
  v36:u64 = const() {"value":0}
  v37:bool = compare.eq(v35,v36)
  branch v37 b4(v17) b5(v17,v18,v19,v20,v21,v22,v23,v35)
block b3(v24:mutbuf,v29:u64)
  ret(v29)
block b4(v38:mutbuf)
  v54:u64 = const() {"value":0}
  ret(v54)
block b5(v46:mutbuf,v47:u64,v48:u64,v49:u64,v50:u64,v51:u64,v52:u64,v53:u64)
  v55:u64 = const() {"value":8}
  v56:u64 = int.mul.wrap(v52,v55)
  v57:u64 = int.add.wrap(v51,v56)
  v58:u64 = call(v46,v57,v53) {"function":"qmodulec0_f40"}
  v59:u64 = const() {"value":1}
  v60:u64 = int.add.wrap(v52,v59)
  jump b1(v46,v47,v48,v49,v50,v51,v60)
end
fn qmodulek0_f42(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64)
  v6:u64 = call(v0) {"function":"qmodulec0_f48"}
  v7:u64 = const() {"value":0}
  v8:bool = compare.ne(v3,v7)
  branch v8 b1(v0,v1,v2,v3,v4,v5,v6) b5(v0,v1,v4,v5,v6)
block b1(v9:mutbuf,v10:u64,v11:u64,v12:u64,v13:u64,v14:u64,v15:u64)
  v23:u64 = call(v9,v13,v14,v11,v12) {"function":"qmodulek0_f41"}
  v24:u64 = const() {"value":0}
  v25:bool = compare.eq(v23,v24)
  branch v25 b3(v9) b4(v9,v10,v12,v13,v14,v15,v23)
block b3(v26:mutbuf)
  v42:u64 = const() {"value":0}
  ret(v42)
block b4(v34:mutbuf,v35:u64,v37:u64,v38:u64,v39:u64,v40:u64,v41:u64)
  v43:u64 = call(v34,v40,v41,v37) {"function":"qmoduleg0_f98"}
  jump b5(v34,v35,v38,v39,v40)
block b5(v44:mutbuf,v45:u64,v48:u64,v49:u64,v50:u64)
  v51:u64 = call(v44,v45) {"function":"qmodulec0_f21"}
  v52:u64 = call(v51) {"function":"qmodulek0_f5"}
  v53:u64 = const() {"value":16}
  v54:u64 = int.mul.wrap(v52,v53)
  v55:u64 = call(v44,v54) {"function":"qmodulec0_f42"}
  v56:u64 = const() {"value":24}
  v57:u64 = int.add.wrap(v45,v56)
  v58:u64 = const() {"value":0}
  jump b6(v44,v45,v48,v49,v50,v52,v55,v57,v58)
block b6(v59:mutbuf,v60:u64,v63:u64,v64:u64,v65:u64,v66:u64,v67:u64,v68:u64,v69:u64)
  v70:u64 = call(v59,v60) {"function":"qmodulec0_f21"}
  v71:bool = compare.lt(v69,v70)
  branch v71 b7(v59,v60,v63,v64,v65,v66,v67,v68,v69) b8(v59,v65)
block b7(v72:mutbuf,v73:u64,v76:u64,v77:u64,v78:u64,v79:u64,v80:u64,v81:u64,v82:u64)
  v94:u64 = call(v72,v81) {"function":"qmoduleg0_f38"}
  v95:u64 = const() {"value":0}
  v96:bool = compare.eq(v94,v95)
  branch v96 b9(v72) b10(v72,v73,v76,v77,v78,v79,v80,v81,v82,v94)
block b8(v83:mutbuf,v89:u64)
  ret(v89)
block b9(v97:mutbuf)
  v121:u64 = const() {"value":0}
  ret(v121)
block b10(v109:mutbuf,v110:u64,v113:u64,v114:u64,v115:u64,v116:u64,v117:u64,v118:u64,v119:u64,v120:u64)
  v122:u64 = const() {"value":24}
  v123:u64 = int.add.wrap(v120,v122)
  v124:u64 = call(v109,v123) {"function":"qmodulec0_f41"}
  v125:u64 = const() {"value":0}
  v126:bool = compare.ne(v124,v125)
  branch v126 b11(v109,v110,v113,v114,v115,v116,v117,v118,v119,v120,v124) b18(v109,v110,v113,v114,v115,v116,v117,v118,v119)
block b11(v127:mutbuf,v128:u64,v131:u64,v132:u64,v133:u64,v134:u64,v135:u64,v136:u64,v137:u64,v138:u64,v139:u64)
  v153:u64 = const() {"value":1}
  v154:u64 = int.sub.wrap(v134,v153)
  v155:u64 = call(v127,v135,v154,v138) {"function":"qmodulek0_f6"}
  v156:u64 = const() {"value":8}
  v157:u64 = int.add.wrap(v155,v156)
  v158:u64 = call(v127,v157) {"function":"qmodulec0_f41"}
  v159:u64 = call(v127,v155) {"function":"qmodulec0_f41"}
  v160:u64 = const() {"value":0}
  v161:bool = compare.eq(v159,v160)
  branch v161 b13(v127,v128,v131,v132,v133,v134,v135,v136,v137,v138,v139,v155) b17(v127,v128,v131,v132,v133,v134,v135,v136,v137,v139,v158)
block b13(v162:mutbuf,v163:u64,v166:u64,v167:u64,v168:u64,v169:u64,v170:u64,v171:u64,v172:u64,v173:u64,v174:u64,v175:u64)
  v192:u64 = const() {"value":16}
  v193:u64 = int.add.wrap(v173,v192)
  v194:u64 = call(v162,v193) {"function":"qmodulec0_f41"}
  v195:u64 = call(v162,v166,v167,v194,v174) {"function":"qmodulek0_f41"}
  v196:u64 = const() {"value":0}
  v197:bool = compare.eq(v195,v196)
  branch v197 b15(v162) b16(v162,v163,v166,v167,v168,v169,v170,v171,v172,v173,v174,v175,v195)
block b15(v198:mutbuf)
  v228:u64 = const() {"value":0}
  ret(v228)
block b16(v213:mutbuf,v214:u64,v217:u64,v218:u64,v219:u64,v220:u64,v221:u64,v222:u64,v223:u64,v224:u64,v225:u64,v226:u64,v227:u64)
  v229:u64 = call(v213,v226,v224) {"function":"qmodulec0_f40"}
  v230:u64 = const() {"value":8}
  v231:u64 = int.add.wrap(v226,v230)
  v232:u64 = call(v213,v231,v227) {"function":"qmodulec0_f40"}
  jump b17(v213,v214,v217,v218,v219,v220,v221,v222,v223,v225,v227)
block b17(v233:mutbuf,v234:u64,v237:u64,v238:u64,v239:u64,v240:u64,v241:u64,v242:u64,v243:u64,v245:u64,v247:u64)
  v248:u64 = call(v233,v239,v247,v245) {"function":"qmoduleg0_f98"}
  jump b18(v233,v234,v237,v238,v239,v240,v241,v242,v243)
block b18(v249:mutbuf,v250:u64,v253:u64,v254:u64,v255:u64,v256:u64,v257:u64,v258:u64,v259:u64)
  v262:u64 = call(v249,v258) {"function":"qmodulec0_f22"}
  v263:u64 = const() {"value":1}
  v264:u64 = int.add.wrap(v259,v263)
  jump b6(v249,v250,v253,v254,v255,v256,v257,v262,v264)
end
fn qmodulek0_f43(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":4096}
  v2:u64 = const() {"value":792}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = call(v0,v3) {"function":"qmodulec0_f41"}
  v5:u64 = const() {"value":856}
  v6:u64 = int.add.wrap(v1,v5)
  v7:u64 = call(v0,v6) {"function":"qmodulec0_f41"}
  v8:u64 = const() {"value":0}
  jump b1(v0,v4,v7,v8)
block b1(v9:mutbuf,v10:u64,v11:u64,v12:u64)
  v13:u64 = const() {"value":4096}
  v14:u64 = const() {"value":864}
  v15:u64 = int.add.wrap(v13,v14)
  v16:u64 = call(v9,v15) {"function":"qmodulec0_f41"}
  v17:bool = compare.lt(v12,v16)
  branch v17 b2(v9,v10,v11,v12) b3(v9)
block b2(v18:mutbuf,v19:u64,v20:u64,v21:u64)
  v26:u64 = const() {"value":8}
  v27:u64 = int.mul.wrap(v21,v26)
  v28:u64 = int.add.wrap(v20,v27)
  v29:u64 = call(v18,v28) {"function":"qmodulec0_f41"}
  v30:u64 = call(v18,v19,v29) {"function":"qmodulek0_f30"}
  v31:u64 = const() {"value":18446744073709551615}
  v32:bool = compare.eq(v30,v31)
  branch v32 b4(v18) b5(v18,v19,v20,v21,v30)
block b3(v22:mutbuf)
  v58:u64 = const() {"value":1}
  ret(v58)
block b4(v33:mutbuf)
  v43:u64 = const() {"value":0}
  ret(v43)
block b5(v38:mutbuf,v39:u64,v40:u64,v41:u64,v42:u64)
  v44:u64 = const() {"value":40}
  v45:u64 = int.add.wrap(v39,v44)
  v46:u64 = call(v38,v45) {"function":"qmodulec0_f41"}
  v47:u64 = const() {"value":8}
  v48:u64 = int.mul.wrap(v42,v47)
  v49:u64 = int.add.wrap(v46,v48)
  v50:u64 = const() {"value":4096}
  v51:u64 = const() {"value":816}
  v52:u64 = int.add.wrap(v50,v51)
  v53:u64 = call(v38,v52) {"function":"qmodulec0_f41"}
  v54:u64 = const() {"value":1}
  v55:u64 = int.add.wrap(v53,v54)
  v56:u64 = call(v38,v49,v55) {"function":"qmodulec0_f40"}
  v57:u64 = int.add.wrap(v41,v54)
  jump b1(v38,v39,v40,v57)
end
fn qmodulek0_f44(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":4096}
  v3:u64 = const() {"value":792}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = call(v1,v4) {"function":"qmodulec0_f41"}
  v6:u64 = const() {"value":776}
  v7:u64 = int.add.wrap(v2,v6)
  v8:u64 = call(v1,v7) {"function":"qmodulec0_f41"}
  v9:u64 = const() {"value":1}
  jump b1(v0,v1,v5,v8,v9)
block b1(v10:readbuf,v11:mutbuf,v12:u64,v13:u64,v14:u64)
  v15:u64 = const() {"value":24}
  v16:u64 = int.add.wrap(v13,v15)
  v17:u64 = call(v11,v16) {"function":"qmodulec0_f41"}
  v18:bool = compare.lt(v14,v17)
  branch v18 b2(v10,v11,v12,v13,v14) b3(v10,v11)
block b2(v19:readbuf,v20:mutbuf,v21:u64,v22:u64,v23:u64)
  v29:u64 = const() {"value":16}
  v30:u64 = int.add.wrap(v22,v29)
  v31:u64 = call(v20,v30) {"function":"qmodulec0_f41"}
  v32:u64 = const() {"value":8}
  v33:u64 = int.mul.wrap(v23,v32)
  v34:u64 = int.add.wrap(v31,v33)
  v35:u64 = call(v20,v34) {"function":"qmodulec0_f41"}
  v36:u64 = call(v20,v21,v35) {"function":"qmodulek0_f30"}
  v37:u64 = const() {"value":18446744073709551615}
  v38:bool = compare.eq(v36,v37)
  branch v38 b4(v19,v20) b5(v19,v20,v21,v22,v23,v36)
block b3(v24:readbuf,v25:mutbuf)
  v155:u64 = const() {"value":1}
  ret(v155)
block b4(v39:readbuf,v40:mutbuf)
  v51:u64 = const() {"value":0}
  ret(v51)
block b5(v45:readbuf,v46:mutbuf,v47:u64,v48:u64,v49:u64,v50:u64)
  v52:u64 = const() {"value":40}
  v53:u64 = int.add.wrap(v47,v52)
  v54:u64 = call(v46,v53) {"function":"qmodulec0_f41"}
  v55:u64 = const() {"value":8}
  v56:u64 = int.mul.wrap(v50,v55)
  v57:u64 = int.add.wrap(v54,v56)
  v58:u64 = call(v46,v57) {"function":"qmodulec0_f41"}
  v59:u64 = const() {"value":4096}
  v60:u64 = const() {"value":816}
  v61:u64 = int.add.wrap(v59,v60)
  v62:u64 = call(v46,v61) {"function":"qmodulec0_f41"}
  v63:u64 = const() {"value":1}
  v64:u64 = int.add.wrap(v62,v63)
  v65:bool = compare.ne(v58,v64)
  branch v65 b6(v45,v46,v47,v48,v49,v50) b13(v45,v46,v47,v48,v49)
block b6(v66:readbuf,v67:mutbuf,v68:u64,v69:u64,v70:u64,v71:u64)
  v78:u64 = const() {"value":4096}
  v79:u64 = const() {"value":784}
  v80:u64 = int.add.wrap(v78,v79)
  v81:u64 = call(v67,v80) {"function":"qmodulec0_f41"}
  v82:u64 = const() {"value":160}
  v83:u64 = int.add.wrap(v81,v82)
  v84:u64 = const() {"value":8}
  v85:u64 = int.mul.wrap(v70,v84)
  v86:u64 = int.add.wrap(v83,v85)
  v87:u64 = call(v66,v86) {"function":"qmodulec0_f39"}
  v88:u64 = const() {"value":13}
  v89:bool = compare.eq(v87,v88)
  v90:u64 = const() {"value":16}
  v91:bool = compare.eq(v87,v90)
  v92:bool = bool.or(v89,v91)
  branch v92 b8(v66,v67,v68,v69,v70,v71) b9(v66,v67,v68,v69,v70,v87)
block b8(v93:readbuf,v94:mutbuf,v95:u64,v96:u64,v97:u64,v98:u64)
  v107:u64 = const() {"value":67}
  v108:u64 = const() {"value":4096}
  v109:u64 = const() {"value":896}
  v110:u64 = int.add.wrap(v108,v109)
  v111:u64 = call(v94,v110) {"function":"qmodulec0_f41"}
  v112:u64 = const() {"value":8}
  v113:u64 = int.mul.wrap(v98,v112)
  v114:u64 = int.add.wrap(v111,v113)
  v115:u64 = const() {"value":1}
  v116:u64 = const() {"value":0}
  v117:u64 = call(v94,v107,v114,v115,v116,v116) {"function":"qmoduleg0_f53"}
  jump b13(v93,v94,v95,v96,v97)
block b9(v100:readbuf,v101:mutbuf,v102:u64,v103:u64,v104:u64,v106:u64)
  v118:u64 = const() {"value":14}
  v119:bool = compare.eq(v106,v118)
  v120:u64 = const() {"value":15}
  v121:bool = compare.eq(v106,v120)
  v122:bool = bool.or(v119,v121)
  branch v122 b10(v100,v101) b13(v100,v101,v102,v103,v104)
block b10(v123:readbuf,v124:mutbuf)
  v137:u64 = const() {"value":65}
  v138:u64 = call(v124,v137) {"function":"qmodulea0_f7"}
  v139:u64 = const() {"value":0}
  ret(v139)
block b13(v147:readbuf,v148:mutbuf,v149:u64,v150:u64,v151:u64)
  v153:u64 = const() {"value":1}
  v154:u64 = int.add.wrap(v151,v153)
  jump b1(v147,v148,v149,v150,v154)
end
fn qmodulek0_f45(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":4096}
  v3:u64 = const() {"value":784}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = call(v1,v4) {"function":"qmodulec0_f41"}
  v6:u64 = const() {"value":37040}
  v7:u64 = int.add.wrap(v5,v6)
  v8:u64 = const() {"value":816}
  v9:u64 = int.add.wrap(v2,v8)
  v10:u64 = call(v1,v9) {"function":"qmodulec0_f41"}
  v11:u64 = const() {"value":24}
  v12:u64 = int.mul.wrap(v10,v11)
  v13:u64 = int.add.wrap(v7,v12)
  v14:u64 = const() {"value":4264}
  v15:u64 = int.add.wrap(v5,v14)
  v16:u64 = const() {"value":8}
  v17:u64 = int.add.wrap(v13,v16)
  v18:u64 = call(v0,v17) {"function":"qmodulec0_f39"}
  v19:u64 = const() {"value":16}
  v20:u64 = int.mul.wrap(v18,v19)
  v21:u64 = int.add.wrap(v15,v20)
  v22:u64 = int.add.wrap(v13,v19)
  v23:u64 = call(v0,v22) {"function":"qmodulec0_f39"}
  v24:u64 = const() {"value":872}
  v25:u64 = int.add.wrap(v2,v24)
  v26:u64 = call(v1,v25,v21) {"function":"qmodulec0_f40"}
  v27:u64 = const() {"value":880}
  v28:u64 = int.add.wrap(v2,v27)
  v29:u64 = call(v1,v28,v23) {"function":"qmodulec0_f40"}
  v30:u64 = const() {"value":0}
  jump b1(v0,v1,v21,v23,v30,v30)
block b1(v31:readbuf,v32:mutbuf,v35:u64,v36:u64,v37:u64,v38:u64)
  v39:bool = compare.lt(v37,v36)
  branch v39 b2(v31,v32,v35,v36,v37,v38) b3(v31,v32,v38)
block b2(v40:readbuf,v41:mutbuf,v44:u64,v45:u64,v46:u64,v47:u64)
  v56:u64 = const() {"value":16}
  v57:u64 = int.mul.wrap(v46,v56)
  v58:u64 = int.add.wrap(v44,v57)
  v59:u64 = const() {"value":8}
  v60:u64 = int.add.wrap(v58,v59)
  v61:u64 = call(v40,v60) {"function":"qmodulec0_f39"}
  v62:u64 = call(v40,v61) {"function":"qmoduleg0_f29"}
  v63:u64 = int.add.wrap(v47,v62)
  v64:u64 = const() {"value":1}
  v65:u64 = int.add.wrap(v46,v64)
  jump b1(v40,v41,v44,v45,v65,v63)
block b3(v48:readbuf,v49:mutbuf,v55:u64)
  v66:u64 = const() {"value":4096}
  v67:u64 = const() {"value":856}
  v68:u64 = int.add.wrap(v66,v67)
  v69:u64 = const() {"value":776}
  v70:u64 = int.add.wrap(v66,v69)
  v71:u64 = call(v49,v70) {"function":"qmodulec0_f41"}
  v72:u64 = const() {"value":16}
  v73:u64 = int.add.wrap(v71,v72)
  v74:u64 = call(v49,v73) {"function":"qmodulec0_f41"}
  v75:u64 = const() {"value":808}
  v76:u64 = int.add.wrap(v66,v75)
  v77:u64 = call(v49,v76) {"function":"qmodulec0_f41"}
  v78:u64 = const() {"value":8}
  v79:u64 = int.mul.wrap(v77,v78)
  v80:u64 = int.add.wrap(v74,v79)
  v81:u64 = call(v49,v68,v80) {"function":"qmodulec0_f40"}
  v82:u64 = const() {"value":864}
  v83:u64 = int.add.wrap(v66,v82)
  v84:u64 = call(v49,v83,v55) {"function":"qmodulec0_f40"}
  v85:u64 = const() {"value":888}
  v86:u64 = int.add.wrap(v66,v85)
  v87:u64 = const() {"value":800}
  v88:u64 = int.add.wrap(v66,v87)
  v89:u64 = call(v49,v88) {"function":"qmodulec0_f41"}
  v90:u64 = const() {"value":816}
  v91:u64 = int.add.wrap(v66,v90)
  v92:u64 = call(v49,v91) {"function":"qmodulec0_f41"}
  v93:u64 = int.mul.wrap(v92,v78)
  v94:u64 = int.add.wrap(v89,v93)
  v95:u64 = call(v49,v94) {"function":"qmodulec0_f41"}
  v96:u64 = call(v49,v86,v95) {"function":"qmodulec0_f40"}
  v97:u64 = const() {"value":0}
  ret(v97)
end
fn qmodulek0_f46(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":4096}
  v3:u64 = const() {"value":792}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = call(v1,v4) {"function":"qmodulec0_f41"}
  v6:u64 = const() {"value":888}
  v7:u64 = int.add.wrap(v2,v6)
  v8:u64 = call(v1,v7) {"function":"qmodulec0_f41"}
  v9:u64 = const() {"value":65536}
  v10:u64 = call(v1,v8,v9) {"function":"qmodulea0_f23"}
  v11:u64 = call(v1,v8,v2) {"function":"qmodulea0_f23"}
  v12:u64 = const() {"value":872}
  v13:u64 = int.add.wrap(v2,v12)
  v14:u64 = call(v1,v13) {"function":"qmodulec0_f41"}
  v15:u64 = const() {"value":880}
  v16:u64 = int.add.wrap(v2,v15)
  v17:u64 = call(v1,v16) {"function":"qmodulec0_f41"}
  v18:u64 = const() {"value":776}
  v19:u64 = int.add.wrap(v2,v18)
  v20:u64 = call(v1,v19) {"function":"qmodulec0_f41"}
  v21:u64 = call(v0,v1,v10,v11,v14,v17,v20) {"function":"qmodulek0_f10"}
  v22:u64 = const() {"value":0}
  v23:bool = compare.eq(v21,v22)
  branch v23 b1(v0,v1) b2(v0,v1,v5,v8)
block b1(v24:readbuf,v25:mutbuf)
  v32:u64 = const() {"value":0}
  ret(v32)
block b2(v28:readbuf,v29:mutbuf,v30:u64,v31:u64)
  v33:u64 = call(v29,v30) {"function":"qmodulec0_f41"}
  v34:u64 = call(v29,v33) {"function":"qmodulek0_f39"}
  v35:u64 = const() {"value":0}
  v36:bool = compare.eq(v34,v35)
  branch v36 b3(v28,v29) b4(v28,v29,v30,v31,v34)
block b3(v37:readbuf,v38:mutbuf)
  v47:u64 = const() {"value":0}
  ret(v47)
block b4(v42:readbuf,v43:mutbuf,v44:u64,v45:u64,v46:u64)
  v48:u64 = call(v43) {"function":"qmodulea0_f12"}
  v49:u64 = const() {"value":0}
  v50:bool = compare.eq(v48,v49)
  branch v50 b5(v42,v43) b6(v42,v43,v44,v45,v46,v48)
block b5(v51:readbuf,v52:mutbuf)
  v63:u64 = const() {"value":0}
  ret(v63)
block b6(v57:readbuf,v58:mutbuf,v59:u64,v60:u64,v61:u64,v62:u64)
  v64:u64 = call(v58) {"function":"qmodulec0_f48"}
  v65:u64 = const() {"value":16}
  v66:u64 = int.add.wrap(v59,v65)
  v67:u64 = call(v58,v66) {"function":"qmodulec0_f41"}
  v68:u64 = call(v58,v59) {"function":"qmodulec0_f41"}
  v69:u64 = const() {"value":0}
  v70:u64 = call(v58,v62,v61,v67,v68,v64,v69) {"function":"qmodulek0_f40"}
  v71:u64 = const() {"value":4096}
  v72:u64 = const() {"value":896}
  v73:u64 = int.add.wrap(v71,v72)
  v74:u64 = call(v58,v73,v61) {"function":"qmodulec0_f40"}
  v75:u64 = const() {"value":904}
  v76:u64 = int.add.wrap(v71,v75)
  v77:u64 = call(v58,v76,v70) {"function":"qmodulec0_f40"}
  v78:u64 = const() {"value":912}
  v79:u64 = int.add.wrap(v71,v78)
  v80:u64 = call(v58,v79,v64) {"function":"qmodulec0_f40"}
  v81:u64 = const() {"value":920}
  v82:u64 = int.add.wrap(v71,v81)
  v83:u64 = call(v58,v82,v62) {"function":"qmodulec0_f40"}
  v84:u64 = call(v58) {"function":"qmodulek0_f43"}
  v85:bool = compare.eq(v84,v69)
  branch v85 b7(v57,v58) b8(v57,v58,v59,v60,v61,v64,v70)
block b7(v86:readbuf,v87:mutbuf)
  v102:u64 = const() {"value":0}
  ret(v102)
block b8(v94:readbuf,v95:mutbuf,v96:u64,v97:u64,v98:u64,v100:u64,v101:u64)
  v103:u64 = const() {"value":4096}
  v104:u64 = const() {"value":408}
  v105:u64 = int.add.wrap(v103,v104)
  v106:u64 = call(v95,v105,v100) {"function":"qmodulec0_f40"}
  v107:u64 = call(v94,v95) {"function":"qmodulek0_f44"}
  v108:u64 = const() {"value":0}
  v109:bool = compare.eq(v107,v108)
  branch v109 b9(v94,v95) b10(v94,v95,v96,v97,v98,v101)
block b9(v110:readbuf,v111:mutbuf)
  v126:u64 = const() {"value":4096}
  v127:u64 = const() {"value":408}
  v128:u64 = int.add.wrap(v126,v127)
  v129:u64 = const() {"value":848}
  v130:u64 = int.add.wrap(v126,v129)
  v131:u64 = call(v111,v130) {"function":"qmodulec0_f41"}
  v132:u64 = call(v111,v128,v131) {"function":"qmodulec0_f40"}
  v133:u64 = const() {"value":0}
  ret(v133)
block b10(v118:readbuf,v119:mutbuf,v120:u64,v121:u64,v122:u64,v125:u64)
  v134:u64 = const() {"value":4096}
  v135:u64 = call(v119,v121,v134) {"function":"qmodulea0_f23"}
  v136:u64 = const() {"value":856}
  v137:u64 = int.add.wrap(v134,v136)
  v138:u64 = call(v119,v137) {"function":"qmodulec0_f41"}
  v139:u64 = const() {"value":864}
  v140:u64 = int.add.wrap(v134,v139)
  v141:u64 = call(v119,v140) {"function":"qmodulec0_f41"}
  v142:u64 = call(v119,v135,v138,v141,v120,v122) {"function":"qmodulek0_f42"}
  v143:u64 = const() {"value":408}
  v144:u64 = int.add.wrap(v134,v143)
  v145:u64 = const() {"value":848}
  v146:u64 = int.add.wrap(v134,v145)
  v147:u64 = call(v119,v146) {"function":"qmodulec0_f41"}
  v148:u64 = call(v119,v144,v147) {"function":"qmodulec0_f40"}
  v149:u64 = const() {"value":0}
  v150:bool = compare.eq(v142,v149)
  branch v150 b11(v118,v119) b12(v118,v119,v121,v125,v142)
block b11(v151:readbuf,v152:mutbuf)
  v169:u64 = const() {"value":0}
  ret(v169)
block b12(v160:readbuf,v161:mutbuf,v163:u64,v167:u64,v168:u64)
  v170:u64 = const() {"value":65536}
  v171:u64 = call(v161,v163,v170) {"function":"qmodulea0_f23"}
  v172:u64 = call(v161,v171) {"function":"qmodulec0_f44"}
  v173:u64 = call(v161,v172,v168) {"function":"qmodulek0_f13"}
  v174:u64 = const() {"value":11}
  v175:u64 = call(v161,v174) {"function":"qmodulea0_f36"}
  v176:u64 = call(v161,v167,v175,v173) {"function":"qmodulea0_f53"}
  v177:u64 = const() {"value":4096}
  v178:u64 = const() {"value":392}
  v179:u64 = int.add.wrap(v177,v178)
  v180:u64 = call(v161,v179) {"function":"qmodulec0_f41"}
  v181:u64 = call(v161,v180,v167) {"function":"qmodulec0_f50"}
  v182:u64 = const() {"value":1}
  ret(v182)
end
fn qmodulek0_f47(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0) {"function":"qmodulec0_f48"}
  v4:u64 = call(v0,v3,v1,v2) {"function":"qmoduleg0_f98"}
  ret(v3)
end
fn qmodulek0_f48(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = call(v0) {"function":"qmodulea0_f50"}
  v2:u64 = const() {"value":12}
  v3:u64 = call(v0,v2) {"function":"qmodulea0_f36"}
  v4:u64 = const() {"value":79}
  v5:u64 = call(v0,v4) {"function":"qmodulea0_f36"}
  v6:u64 = call(v0,v1,v3,v5) {"function":"qmodulea0_f53"}
  v7:u64 = const() {"value":22}
  v8:u64 = call(v0,v7) {"function":"qmodulea0_f36"}
  v9:u64 = const() {"value":81}
  v10:u64 = call(v0,v9) {"function":"qmodulea0_f36"}
  v11:u64 = call(v0,v1,v8,v10) {"function":"qmodulea0_f53"}
  ret(v1)
end
fn qmodulek0_f49(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":4096}
  v3:u64 = const() {"value":792}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = call(v0,v4) {"function":"qmodulec0_f41"}
  v6:u64 = call(v0,v5) {"function":"qmodulec0_f41"}
  v7:u64 = call(v0,v6) {"function":"qmodulek0_f39"}
  v8:u64 = const() {"value":0}
  v9:bool = compare.eq(v7,v8)
  branch v9 b1(v0) b2(v0,v1,v5,v7)
block b1(v10:mutbuf)
  v18:u64 = const() {"value":0}
  ret(v18)
block b2(v14:mutbuf,v15:u64,v16:u64,v17:u64)
  v19:u64 = call(v14) {"function":"qmodulea0_f12"}
  v20:u64 = const() {"value":0}
  v21:bool = compare.eq(v19,v20)
  branch v21 b3(v14) b4(v14,v15,v16,v17,v19)
block b3(v22:mutbuf)
  v32:u64 = const() {"value":0}
  ret(v32)
block b4(v27:mutbuf,v28:u64,v29:u64,v30:u64,v31:u64)
  v33:u64 = const() {"value":4096}
  v34:u64 = const() {"value":816}
  v35:u64 = int.add.wrap(v33,v34)
  v36:u64 = call(v27,v35) {"function":"qmodulec0_f41"}
  v37:u64 = const() {"value":1}
  v38:u64 = int.add.wrap(v36,v37)
  v39:u64 = const() {"value":824}
  v40:u64 = int.add.wrap(v33,v39)
  v41:u64 = call(v27,v40) {"function":"qmodulec0_f41"}
  v42:bool = compare.eq(v38,v41)
  v43:u64 = const() {"value":0}
  v44:u64 = select(v42,v37,v43)
  v45:bool = compare.ne(v44,v43)
  branch v45 b5(v27,v28,v29,v30,v31,v44) b7(v27,v28,v29,v30,v31,v44,v43)
block b5(v46:mutbuf,v47:u64,v48:u64,v49:u64,v50:u64,v51:u64)
  v60:u64 = call(v46) {"function":"qmodulek0_f48"}
  jump b7(v46,v47,v48,v49,v50,v51,v60)
block b7(v61:mutbuf,v62:u64,v63:u64,v64:u64,v65:u64,v66:u64,v67:u64)
  v68:u64 = call(v61) {"function":"qmodulec0_f48"}
  v69:u64 = const() {"value":16}
  v70:u64 = int.add.wrap(v63,v69)
  v71:u64 = call(v61,v70) {"function":"qmodulec0_f41"}
  v72:u64 = call(v61,v63) {"function":"qmodulec0_f41"}
  v73:u64 = call(v61,v65,v64,v71,v72,v68,v67) {"function":"qmodulek0_f40"}
  v74:u64 = const() {"value":4096}
  v75:u64 = const() {"value":920}
  v76:u64 = int.add.wrap(v74,v75)
  v77:u64 = call(v61,v76) {"function":"qmodulec0_f41"}
  v78:u64 = const() {"value":832}
  v79:u64 = int.add.wrap(v74,v78)
  v80:u64 = call(v61,v79) {"function":"qmodulec0_f41"}
  v81:u64 = call(v61,v63) {"function":"qmodulec0_f41"}
  v82:u64 = call(v61,v80,v81) {"function":"qmodulek0_f47"}
  v83:u64 = call(v61,v77,v82) {"function":"qmodulek0_f12"}
  v84:u64 = call(v61,v79) {"function":"qmodulec0_f41"}
  v85:u64 = call(v61,v63) {"function":"qmodulec0_f41"}
  v86:u64 = call(v61,v84,v85) {"function":"qmodulek0_f47"}
  v87:u64 = call(v61,v65,v86) {"function":"qmodulek0_f12"}
  v88:u64 = const() {"value":0}
  v89:bool = compare.ne(v66,v88)
  branch v89 b8(v61,v62,v64,v66,v68,v73,v83,v87) b10(v61,v62,v64,v66,v68,v73,v83,v87)
block b8(v90:mutbuf,v91:u64,v93:u64,v95:u64,v97:u64,v98:u64,v99:u64,v100:u64)
  v112:u64 = const() {"value":4096}
  v113:u64 = const() {"value":392}
  v114:u64 = int.add.wrap(v112,v113)
  v115:u64 = call(v90,v114) {"function":"qmodulec0_f41"}
  v116:u64 = call(v90,v115,v98) {"function":"qmodulec0_f50"}
  jump b10(v90,v91,v93,v95,v97,v98,v99,v100)
block b10(v117:mutbuf,v118:u64,v120:u64,v122:u64,v124:u64,v125:u64,v126:u64,v127:u64)
  v128:u64 = const() {"value":4096}
  v129:u64 = const() {"value":840}
  v130:u64 = int.add.wrap(v128,v129)
  v131:u64 = call(v117,v130) {"function":"qmodulec0_f41"}
  v132:u64 = const() {"value":11}
  v133:u64 = call(v117,v132) {"function":"qmodulea0_f36"}
  v134:u64 = call(v117,v118,v126,v127) {"function":"qmodulek0_f14"}
  v135:u64 = call(v117,v131,v133,v134) {"function":"qmodulea0_f53"}
  v136:u64 = const() {"value":0}
  v137:bool = compare.eq(v122,v136)
  branch v137 b11(v117,v120,v124,v125) b13(v117)
block b11(v138:mutbuf,v141:u64,v145:u64,v146:u64)
  v160:u64 = const() {"value":4096}
  v161:u64 = const() {"value":392}
  v162:u64 = int.add.wrap(v160,v161)
  v163:u64 = call(v138,v162) {"function":"qmodulec0_f41"}
  v164:u64 = call(v138,v163,v146) {"function":"qmodulec0_f50"}
  v165:u64 = const() {"value":832}
  v166:u64 = int.add.wrap(v160,v165)
  v167:u64 = call(v138,v166,v141) {"function":"qmodulec0_f40"}
  v168:u64 = const() {"value":840}
  v169:u64 = int.add.wrap(v160,v168)
  v170:u64 = call(v138,v169,v146) {"function":"qmodulec0_f40"}
  v171:u64 = const() {"value":848}
  v172:u64 = int.add.wrap(v160,v171)
  v173:u64 = call(v138,v172,v145) {"function":"qmodulec0_f40"}
  v174:u64 = const() {"value":400}
  v175:u64 = int.add.wrap(v160,v174)
  v176:u64 = call(v138,v175,v146) {"function":"qmodulec0_f40"}
  v177:u64 = const() {"value":408}
  v178:u64 = int.add.wrap(v160,v177)
  v179:u64 = call(v138,v178,v145) {"function":"qmodulec0_f40"}
  jump b13(v138)
block b13(v180:mutbuf)
  v191:u64 = const() {"value":1}
  ret(v191)
end
fn qmodulek0_f50(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = call(v0,v1) {"function":"qmodulek0_f45"}
  v3:u64 = call(v0,v1) {"function":"qmodulek0_f46"}
  v4:u64 = const() {"value":0}
  v5:bool = compare.eq(v3,v4)
  branch v5 b1(v0,v1) b2(v0,v1)
block b1(v6:readbuf,v7:mutbuf)
  v10:u64 = const() {"value":0}
  ret(v10)
block b2(v8:readbuf,v9:mutbuf)
  v11:u64 = const() {"value":9}
  v12:u64 = const() {"value":4096}
  v13:u64 = const() {"value":816}
  v14:u64 = int.add.wrap(v12,v13)
  v15:u64 = call(v9,v14) {"function":"qmodulec0_f41"}
  v16:u64 = call(v9,v15) {"function":"qmodulec0_f45"}
  v17:u64 = call(v9,v11,v16) {"function":"qmoduleg0_f54"}
  v18:u64 = const() {"value":0}
  v19:bool = compare.eq(v17,v18)
  branch v19 b3(v8,v9) b4(v8,v9,v17)
block b3(v20:readbuf,v21:mutbuf)
  v26:u64 = const() {"value":0}
  ret(v26)
block b4(v23:readbuf,v24:mutbuf,v25:u64)
  v27:u64 = call(v24) {"function":"qmodulea0_f12"}
  v28:u64 = const() {"value":0}
  v29:bool = compare.eq(v27,v28)
  branch v29 b5(v23,v24) b6(v23,v24,v25,v27)
block b5(v30:readbuf,v31:mutbuf)
  v38:u64 = const() {"value":0}
  ret(v38)
block b6(v34:readbuf,v35:mutbuf,v36:u64,v37:u64)
  v39:u64 = const() {"value":4096}
  v40:u64 = const() {"value":792}
  v41:u64 = int.add.wrap(v39,v40)
  v42:u64 = call(v35,v41) {"function":"qmodulec0_f41"}
  v43:u64 = const() {"value":832}
  v44:u64 = int.add.wrap(v39,v43)
  v45:u64 = call(v35,v44) {"function":"qmodulec0_f41"}
  v46:u64 = const() {"value":776}
  v47:u64 = int.add.wrap(v39,v46)
  v48:u64 = call(v35,v47) {"function":"qmodulec0_f41"}
  v49:u64 = const() {"value":16}
  v50:u64 = int.add.wrap(v48,v49)
  v51:u64 = call(v35,v50) {"function":"qmodulec0_f41"}
  v52:u64 = call(v35,v51) {"function":"qmodulec0_f41"}
  v53:u64 = call(v35,v42,v45,v52) {"function":"qmodulek0_f31"}
  v54:u64 = const() {"value":0}
  v55:bool = compare.eq(v53,v54)
  branch v55 b7(v34,v35) b8(v34,v35,v36,v37,v53)
block b7(v56:readbuf,v57:mutbuf)
  v66:u64 = const() {"value":0}
  ret(v66)
block b8(v61:readbuf,v62:mutbuf,v63:u64,v64:u64,v65:u64)
  v67:u64 = const() {"value":75}
  v68:u64 = call(v62,v65,v63) {"function":"qmoduleg0_f44"}
  v69:u64 = const() {"value":2}
  v70:u64 = const() {"value":1}
  v71:u64 = call(v62,v67,v68,v69,v64,v70) {"function":"qmoduleg0_f53"}
  v72:u64 = call(v62,v64) {"function":"qmodulek0_f49"}
  v73:u64 = const() {"value":0}
  v74:bool = compare.eq(v72,v73)
  branch v74 b9(v61,v62) b10(v61,v62)
block b9(v75:readbuf,v76:mutbuf)
  v85:u64 = const() {"value":0}
  ret(v85)
block b10(v80:readbuf,v81:mutbuf)
  v86:u64 = const() {"value":4096}
  v87:u64 = const() {"value":808}
  v88:u64 = int.add.wrap(v86,v87)
  v89:u64 = call(v81,v88) {"function":"qmodulec0_f41"}
  v90:u64 = const() {"value":864}
  v91:u64 = int.add.wrap(v86,v90)
  v92:u64 = call(v81,v91) {"function":"qmodulec0_f41"}
  v93:u64 = int.add.wrap(v89,v92)
  v94:u64 = call(v81,v88,v93) {"function":"qmodulec0_f40"}
  v95:u64 = const() {"value":816}
  v96:u64 = int.add.wrap(v86,v95)
  v97:u64 = call(v81,v96) {"function":"qmodulec0_f41"}
  v98:u64 = const() {"value":1}
  v99:u64 = int.add.wrap(v97,v98)
  v100:u64 = call(v81,v96,v99) {"function":"qmodulec0_f40"}
  ret(v98)
end
fn qmodulek0_f51(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = call(v0,v1,v2) {"function":"qmodulek0_f38"}
  v4:u64 = const() {"value":0}
  v5:bool = compare.eq(v3,v4)
  branch v5 b1(v0,v1) b3(v0,v1)
block b1(v6:readbuf,v7:mutbuf)
  v12:u64 = const() {"value":0}
  ret(v12)
block b3(v13:readbuf,v14:mutbuf)
  v16:u64 = const() {"value":4096}
  v17:u64 = const() {"value":816}
  v18:u64 = int.add.wrap(v16,v17)
  v19:u64 = call(v14,v18) {"function":"qmodulec0_f41"}
  v20:u64 = const() {"value":824}
  v21:u64 = int.add.wrap(v16,v20)
  v22:u64 = call(v14,v21) {"function":"qmodulec0_f41"}
  v23:bool = compare.lt(v19,v22)
  branch v23 b4(v13,v14) b5(v13,v14)
block b4(v24:readbuf,v25:mutbuf)
  v30:u64 = call(v24,v25) {"function":"qmodulek0_f50"}
  v31:u64 = const() {"value":0}
  v32:bool = compare.eq(v30,v31)
  branch v32 b6(v24,v25) b3(v24,v25)
block b5(v27:readbuf,v28:mutbuf)
  v40:u64 = const() {"value":1}
  ret(v40)
block b6(v33:readbuf,v34:mutbuf)
  v39:u64 = const() {"value":0}
  ret(v39)
end
fn qmodulek0_f58(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = call(v0,v2) {"function":"qmodulec0_f18"}
  v4:u64 = const() {"value":0}
  v5:bool = compare.eq(v3,v4)
  branch v5 b1(v0,v1) b2(v0,v1,v2)
block b1(v6:readbuf,v7:mutbuf)
  v12:u64 = call(v7) {"function":"qmodulec0_f38"}
  v13:u64 = const() {"value":0}
  ret(v13)
block b2(v9:readbuf,v10:mutbuf,v11:u64)
  v14:u64 = const() {"value":34816}
  v15:u64 = const() {"value":8}
  v16:u64 = int.mul.wrap(v11,v15)
  v17:u64 = int.add.wrap(v14,v16)
  v18:u64 = call(v10,v17) {"function":"qmodulec0_f41"}
  v19:u64 = const() {"value":0}
  v20:bool = compare.ne(v18,v19)
  branch v20 b3(v9,v10,v18) b4(v9,v10,v11)
block b3(v21:readbuf,v22:mutbuf,v24:u64)
  ret(v24)
block b4(v25:readbuf,v26:mutbuf,v27:u64)
  v29:u64 = call(v25,v27) {"function":"qmoduleg0_f29"}
  v30:u64 = const() {"value":8}
  v31:u64 = int.mul.wrap(v29,v30)
  v32:u64 = call(v26,v31) {"function":"qmodulec0_f42"}
  v33:u64 = const() {"value":0}
  jump b5(v25,v26,v27,v29,v32,v33)
block b5(v34:readbuf,v35:mutbuf,v36:u64,v38:u64,v39:u64,v40:u64)
  v41:bool = compare.lt(v40,v38)
  branch v41 b6(v34,v35,v36,v38,v39,v40) b7(v34,v35,v36,v39)
block b6(v42:readbuf,v43:mutbuf,v44:u64,v46:u64,v47:u64,v48:u64)
  v56:u64 = call(v44) {"function":"qmodulec0_f17"}
  v57:u64 = const() {"value":160}
  v58:u64 = int.add.wrap(v56,v57)
  v59:u64 = const() {"value":8}
  v60:u64 = int.mul.wrap(v48,v59)
  v61:u64 = int.add.wrap(v58,v60)
  v62:u64 = call(v42,v61) {"function":"qmodulec0_f39"}
  v63:u64 = call(v43,v62) {"function":"qmodulea0_f37"}
  v64:u64 = int.add.wrap(v47,v60)
  v65:u64 = call(v43,v64,v63) {"function":"qmodulec0_f40"}
  v66:u64 = const() {"value":1}
  v67:u64 = int.add.wrap(v48,v66)
  jump b5(v42,v43,v44,v46,v47,v67)
block b7(v49:readbuf,v50:mutbuf,v51:u64,v54:u64)
  v68:u64 = const() {"value":34816}
  v69:u64 = const() {"value":8}
  v70:u64 = int.mul.wrap(v51,v69)
  v71:u64 = int.add.wrap(v68,v70)
  v72:u64 = call(v50,v71,v54) {"function":"qmodulec0_f40"}
  ret(v54)
end
fn qz0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":131072}
  v6:bool = compare.gt(v4,v5)
  branch v6 b2(v0,v1,v2,v6) b1(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v15:usize = buffer.len(v9)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":2097152}
  v18:bool = compare.lt(v16,v17)
  jump b2(v7,v8,v9,v18)
block b2(v11:readbuf,v12:mutbuf,v13:mutbuf,v14:bool)
  branch v14 b4(v11,v12,v13,v14) b3(v11,v12,v13)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf)
  v27:usize = buffer.len(v20)
  v28:u64 = int.cast(v27) {"mode":"wrap"}
  v29:u64 = const() {"value":4194304}
  v30:bool = compare.lt(v28,v29)
  jump b4(v19,v20,v21,v30)
block b4(v23:readbuf,v24:mutbuf,v25:mutbuf,v26:bool)
  branch v26 b5(v23,v24,v25) b6(v23,v24,v25)
block b5(v31:readbuf,v32:mutbuf,v33:mutbuf)
  v37:u64 = const() {"value":4294967281}
  v38:u32 = int.cast(v37) {"mode":"wrap"}
  ret(v38)
block b6(v34:readbuf,v35:mutbuf,v36:mutbuf)
  v39:u64 = call(v34,v36) {"function":"qmodulec0_f37"}
  v40:u64 = const() {"value":0}
  v41:bool = compare.eq(v39,v40)
  branch v41 b7(v34,v35,v36) b8(v34,v35,v36)
block b7(v42:readbuf,v43:mutbuf,v44:mutbuf)
  v48:u64 = const() {"value":4294967281}
  v49:u32 = int.cast(v48) {"mode":"wrap"}
  ret(v49)
block b8(v45:readbuf,v46:mutbuf,v47:mutbuf)
  v50:u64 = const() {"value":0}
  v51:u64 = call(v45,v50) {"function":"qmodulez0_f42"}
  v52:u64 = const() {"value":5}
  v53:bool = compare.ne(v51,v52)
  branch v53 b10(v45,v46,v47,v53) b9(v45,v46,v47)
block b9(v54:readbuf,v55:mutbuf,v56:mutbuf)
  v62:u64 = const() {"value":0}
  v63:u64 = call(v54,v62) {"function":"qmodulez0_f45"}
  v64:u64 = const() {"value":11}
  v65:bool = compare.ne(v63,v64)
  jump b10(v54,v55,v56,v65)
block b10(v58:readbuf,v59:mutbuf,v60:mutbuf,v61:bool)
  branch v61 b11(v58,v59,v60) b12(v58,v59,v60)
block b11(v66:readbuf,v67:mutbuf,v68:mutbuf)
  v72:u64 = const() {"value":4294967281}
  v73:u32 = int.cast(v72) {"mode":"wrap"}
  ret(v73)
block b12(v69:readbuf,v70:mutbuf,v71:mutbuf)
  v74:u64 = const() {"value":0}
  jump b13(v69,v70,v71,v74)
block b13(v75:readbuf,v76:mutbuf,v77:mutbuf,v78:u64)
  v79:u64 = const() {"value":192}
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
  v95:u64 = const() {"value":4096}
  v96:u64 = const() {"value":16}
  v97:u64 = int.add.wrap(v95,v96)
  v98:u64 = const() {"value":32768}
  v99:u64 = call(v87,v97,v98) {"function":"qmodulec0_f40"}
  v100:u64 = call(v85,v87) {"function":"qmodulez0_f1"}
  v101:u64 = const() {"value":0}
  v102:bool = compare.eq(v100,v101)
  branch v102 b16(v85,v86,v87) b17(v85,v86,v87)
block b16(v103:readbuf,v104:mutbuf,v105:mutbuf)
  v111:u64 = const() {"value":4294967281}
  v112:u32 = int.cast(v111) {"mode":"wrap"}
  ret(v112)
block b17(v107:readbuf,v108:mutbuf,v109:mutbuf)
  v113:u64 = call(v107,v109) {"function":"qmodulez0_f21"}
  v114:u64 = const() {"value":4096}
  v115:u64 = const() {"value":24}
  v116:u64 = int.add.wrap(v114,v115)
  v117:u64 = const() {"value":64}
  v118:u64 = call(v109,v116,v117) {"function":"qmodulec0_f40"}
  v119:u64 = const() {"value":10}
  v120:u64 = const() {"value":8243118303831663227}
  v121:u64 = const() {"value":14882}
  v122:u64 = const() {"value":0}
  v123:u64 = call(v108,v109,v119,v120,v121,v122) {"function":"qmodulez0_f25"}
  v124:u64 = const() {"value":8}
  v125:u64 = int.add.wrap(v114,v124)
  v126:u64 = call(v109,v125) {"function":"qmodulec0_f41"}
  v127:bool = compare.ne(v126,v122)
  branch v127 b18(v107,v108,v109) b19(v107,v108,v109)
block b18(v128:readbuf,v129:mutbuf,v130:mutbuf)
  v136:u64 = const() {"value":4}
  v137:u64 = const() {"value":1819047278}
  v138:u64 = const() {"value":0}
  v139:u64 = call(v129,v130,v136,v137,v138,v138) {"function":"qmodulez0_f25"}
  jump b20(v128,v129,v130)
block b19(v132:readbuf,v133:mutbuf,v134:mutbuf)
  v140:u64 = call(v132,v133,v134) {"function":"qmodulez0_f32"}
  jump b20(v132,v133,v134)
block b20(v141:readbuf,v142:mutbuf,v143:mutbuf)
  v145:u64 = const() {"value":1}
  v146:u64 = const() {"value":125}
  v147:u64 = const() {"value":0}
  v148:u64 = call(v142,v143,v145,v146,v147,v147) {"function":"qmodulez0_f25"}
  v149:u64 = const() {"value":4096}
  v150:u64 = const() {"value":32}
  v151:u64 = int.add.wrap(v149,v150)
  v152:u64 = call(v143,v151) {"function":"qmodulec0_f41"}
  v153:bool = compare.ne(v152,v147)
  branch v153 b21(v141,v142,v143) b22(v141,v142,v143)
block b21(v154:readbuf,v155:mutbuf,v156:mutbuf)
  v162:u64 = const() {"value":4294967281}
  v163:u32 = int.cast(v162) {"mode":"wrap"}
  ret(v163)
block b22(v158:readbuf,v159:mutbuf,v160:mutbuf)
  v164:u64 = const() {"value":0}
  v165:u64 = const() {"value":3544421178322012488}
  v166:u64 = call(v159,v164,v165) {"function":"qmodulec0_f40"}
  v167:u64 = const() {"value":8}
  v168:u64 = const() {"value":4096}
  v169:u64 = int.add.wrap(v168,v167)
  v170:u64 = call(v160,v169) {"function":"qmodulec0_f41"}
  v171:u64 = call(v159,v167,v170) {"function":"qmodulec0_f40"}
  v172:u64 = const() {"value":16}
  v173:u64 = call(v160,v168) {"function":"qmodulec0_f41"}
  v174:u64 = call(v159,v172,v173) {"function":"qmodulec0_f40"}
  v175:u64 = const() {"value":24}
  v176:u64 = const() {"value":56}
  v177:u64 = int.add.wrap(v168,v176)
  v178:u64 = call(v160,v177) {"function":"qmodulec0_f41"}
  v179:u64 = call(v159,v175,v178) {"function":"qmodulec0_f40"}
  v180:u64 = const() {"value":32}
  v181:u64 = int.add.wrap(v168,v175)
  v182:u64 = call(v160,v181) {"function":"qmodulec0_f41"}
  v183:u64 = const() {"value":64}
  v184:u64 = int.sub.wrap(v182,v183)
  v185:u64 = call(v159,v180,v184) {"function":"qmodulec0_f40"}
  v186:u64 = const() {"value":40}
  v187:u64 = call(v159,v186,v164) {"function":"qmodulec0_f40"}
  v188:u64 = const() {"value":48}
  v189:u64 = call(v159,v188,v164) {"function":"qmodulec0_f40"}
  v190:u64 = call(v159,v176,v164) {"function":"qmodulec0_f40"}
  v191:u64 = call(v160,v181) {"function":"qmodulec0_f41"}
  v192:u32 = int.cast(v191) {"mode":"wrap"}
  ret(v192)
end
fn qmodulez0_f1(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  v3:u64 = call(v0,v2,v2) {"function":"qmodulez0_f46"}
  v4:u64 = call(v0,v3) {"function":"qmodulez0_f2"}
  v5:u64 = const() {"value":8192}
  v6:bool = compare.gt(v4,v5)
  branch v6 b1(v0,v1) b2(v0,v1,v4)
block b1(v7:readbuf,v8:mutbuf)
  v13:u64 = const() {"value":0}
  ret(v13)
block b2(v10:readbuf,v11:mutbuf,v12:u64)
  v14:u64 = const() {"value":0}
  v15:u64 = const() {"value":1}
  v16:u64 = call(v10,v14,v15) {"function":"qmodulez0_f46"}
  v17:u64 = call(v10,v16) {"function":"qmodulez0_f49"}
  v18:bool = compare.eq(v17,v14)
  branch v18 b3(v10,v11) b4(v10,v11,v12,v17)
block b3(v19:readbuf,v20:mutbuf)
  v27:u64 = const() {"value":0}
  ret(v27)
block b4(v23:readbuf,v24:mutbuf,v25:u64,v26:u64)
  v28:u64 = const() {"value":4096}
  v29:u64 = call(v24,v28,v25) {"function":"qmodulec0_f40"}
  v30:u64 = const() {"value":48}
  v31:u64 = int.add.wrap(v28,v30)
  v32:u64 = call(v24,v31,v26) {"function":"qmodulec0_f40"}
  v33:u64 = const() {"value":0}
  v34:u64 = const() {"value":2}
  v35:u64 = call(v23,v33,v34) {"function":"qmodulez0_f46"}
  v36:u64 = const() {"value":8192}
  v37:u64 = call(v23,v24,v35,v36) {"function":"qmodulez0_f4"}
  v38:u64 = const() {"value":3}
  v39:u64 = call(v23,v33,v38) {"function":"qmodulez0_f46"}
  v40:u64 = const() {"value":12288}
  v41:u64 = call(v23,v24,v39,v40) {"function":"qmodulez0_f4"}
  v42:u64 = const() {"value":4}
  v43:u64 = call(v23,v33,v42) {"function":"qmodulez0_f46"}
  v44:u64 = const() {"value":16384}
  v45:u64 = call(v23,v24,v43,v44) {"function":"qmodulez0_f4"}
  v46:u64 = const() {"value":5}
  v47:u64 = call(v23,v33,v46) {"function":"qmodulez0_f46"}
  v48:u64 = const() {"value":20480}
  v49:u64 = call(v23,v24,v47,v48) {"function":"qmodulez0_f4"}
  v50:u64 = const() {"value":512}
  v51:bool = compare.gt(v37,v50)
  v52:bool = compare.gt(v41,v50)
  v53:bool = bool.or(v51,v52)
  v54:bool = compare.gt(v45,v50)
  v55:bool = bool.or(v53,v54)
  v56:bool = compare.gt(v49,v50)
  v57:bool = bool.or(v55,v56)
  branch v57 b5(v23,v24) b6(v23,v24,v26,v37,v41,v45,v49)
block b5(v58:readbuf,v59:mutbuf)
  v74:u64 = const() {"value":0}
  ret(v74)
block b6(v66:readbuf,v67:mutbuf,v69:u64,v70:u64,v71:u64,v72:u64,v73:u64)
  v75:u64 = int.add.wrap(v71,v72)
  v76:u64 = const() {"value":2}
  v77:u64 = int.add.wrap(v75,v76)
  v78:bool = compare.ne(v70,v77)
  v79:u64 = const() {"value":1}
  v80:u64 = int.add.wrap(v75,v79)
  v81:bool = compare.ne(v73,v80)
  v82:bool = bool.or(v78,v81)
  branch v82 b7(v66,v67) b8(v66,v67,v69,v70,v71,v72,v73)
block b7(v83:readbuf,v84:mutbuf)
  v99:u64 = const() {"value":0}
  ret(v99)
block b8(v91:readbuf,v92:mutbuf,v94:u64,v95:u64,v96:u64,v97:u64,v98:u64)
  v100:u64 = const() {"value":8192}
  v101:u64 = call(v92,v100) {"function":"qmodulec0_f41"}
  v102:u64 = const() {"value":7}
  v103:bool = compare.ne(v101,v102)
  branch v103 b10(v91,v92,v94,v95,v96,v97,v98,v103) b9(v91,v92,v94,v95,v96,v97,v98)
block b9(v104:readbuf,v105:mutbuf,v107:u64,v108:u64,v109:u64,v110:u64,v111:u64)
  v122:u64 = const() {"value":8192}
  v123:u64 = const() {"value":8}
  v124:u64 = int.add.wrap(v122,v123)
  v125:u64 = call(v105,v124) {"function":"qmodulec0_f41"}
  v126:u64 = const() {"value":13}
  v127:bool = compare.ne(v125,v126)
  jump b10(v104,v105,v107,v108,v109,v110,v111,v127)
block b10(v113:readbuf,v114:mutbuf,v116:u64,v117:u64,v118:u64,v119:u64,v120:u64,v121:bool)
  branch v121 b12(v113,v114,v116,v117,v118,v119,v120,v121) b11(v113,v114,v116,v117,v118,v119,v120)
block b11(v128:readbuf,v129:mutbuf,v131:u64,v132:u64,v133:u64,v134:u64,v135:u64)
  v146:u64 = const() {"value":20480}
  v147:u64 = call(v129,v146) {"function":"qmodulec0_f41"}
  v148:u64 = const() {"value":9}
  v149:bool = compare.ne(v147,v148)
  jump b12(v128,v129,v131,v132,v133,v134,v135,v149)
block b12(v137:readbuf,v138:mutbuf,v140:u64,v141:u64,v142:u64,v143:u64,v144:u64,v145:bool)
  branch v145 b13(v137,v138) b14(v137,v138,v140,v141,v142,v143,v144)
block b13(v150:readbuf,v151:mutbuf)
  v166:u64 = const() {"value":0}
  ret(v166)
block b14(v158:readbuf,v159:mutbuf,v161:u64,v162:u64,v163:u64,v164:u64,v165:u64)
  v167:u64 = const() {"value":0}
  jump b15(v158,v159,v161,v162,v163,v164,v165,v167)
block b15(v168:readbuf,v169:mutbuf,v171:u64,v172:u64,v173:u64,v174:u64,v175:u64,v176:u64)
  v177:u64 = int.add.wrap(v173,v174)
  v178:bool = compare.lt(v176,v177)
  branch v178 b16(v168,v169,v171,v172,v173,v174,v175,v176) b17(v168,v169,v171,v172,v173,v174,v175)
block b16(v179:readbuf,v180:mutbuf,v182:u64,v183:u64,v184:u64,v185:u64,v186:u64,v187:u64)
  v197:u64 = const() {"value":16384}
  v198:u64 = int.sub.wrap(v187,v184)
  v199:u64 = const() {"value":8}
  v200:u64 = int.mul.wrap(v198,v199)
  v201:u64 = int.add.wrap(v197,v200)
  v202:bool = compare.lt(v187,v184)
  v203:u64 = const() {"value":12288}
  v204:u64 = int.mul.wrap(v187,v199)
  v205:u64 = int.add.wrap(v203,v204)
  v206:u64 = select(v202,v205,v201)
  v207:u64 = const() {"value":8192}
  v208:u64 = const() {"value":2}
  v209:u64 = int.add.wrap(v187,v208)
  v210:u64 = int.mul.wrap(v209,v199)
  v211:u64 = int.add.wrap(v207,v210)
  v212:u64 = call(v180,v211) {"function":"qmodulec0_f41"}
  v213:u64 = call(v180,v206) {"function":"qmodulec0_f41"}
  v214:bool = compare.ne(v212,v213)
  branch v214 b18(v179,v180) b19(v179,v180,v182,v183,v184,v185,v186,v187)
block b17(v188:readbuf,v189:mutbuf,v191:u64,v192:u64,v193:u64,v194:u64,v195:u64)
  v238:u64 = const() {"value":4096}
  v239:u64 = const() {"value":64}
  v240:u64 = int.add.wrap(v238,v239)
  v241:u64 = call(v189,v240,v192) {"function":"qmodulec0_f40"}
  v242:u64 = const() {"value":72}
  v243:u64 = int.add.wrap(v238,v242)
  v244:u64 = call(v189,v243,v193) {"function":"qmodulec0_f40"}
  v245:u64 = const() {"value":80}
  v246:u64 = int.add.wrap(v238,v245)
  v247:u64 = call(v189,v246,v194) {"function":"qmodulec0_f40"}
  v248:u64 = const() {"value":88}
  v249:u64 = int.add.wrap(v238,v248)
  v250:u64 = call(v189,v249,v195) {"function":"qmodulec0_f40"}
  v251:u64 = const() {"value":0}
  v252:u64 = const() {"value":6}
  v253:u64 = call(v188,v251,v252) {"function":"qmodulez0_f46"}
  v254:u64 = call(v188,v253) {"function":"qmodulez0_f42"}
  v255:u64 = const() {"value":5}
  v256:bool = compare.ne(v254,v255)
  branch v256 b21(v188,v189,v191,v192,v193,v194,v253,v256) b20(v188,v189,v191,v192,v193,v194,v253)
block b18(v215:readbuf,v216:mutbuf)
  v235:u64 = const() {"value":0}
  ret(v235)
block b19(v225:readbuf,v226:mutbuf,v228:u64,v229:u64,v230:u64,v231:u64,v232:u64,v233:u64)
  v236:u64 = const() {"value":1}
  v237:u64 = int.add.wrap(v233,v236)
  jump b15(v225,v226,v228,v229,v230,v231,v232,v237)
block b20(v257:readbuf,v258:mutbuf,v260:u64,v261:u64,v262:u64,v263:u64,v266:u64)
  v279:u64 = call(v257,v266) {"function":"qmodulez0_f45"}
  v280:u64 = const() {"value":2}
  v281:bool = compare.ne(v279,v280)
  jump b21(v257,v258,v260,v261,v262,v263,v266,v281)
block b21(v268:readbuf,v269:mutbuf,v271:u64,v272:u64,v273:u64,v274:u64,v277:u64,v278:bool)
  branch v278 b22(v268,v269) b23(v268,v269,v271,v272,v273,v274,v277)
block b22(v282:readbuf,v283:mutbuf)
  v302:u64 = const() {"value":0}
  ret(v302)
block b23(v292:readbuf,v293:mutbuf,v295:u64,v296:u64,v297:u64,v298:u64,v301:u64)
  v303:u64 = const() {"value":0}
  v304:u64 = const() {"value":1}
  jump b24(v292,v293,v295,v296,v297,v298,v303,v301,v303,v304)
block b24(v305:readbuf,v306:mutbuf,v308:u64,v309:u64,v310:u64,v311:u64,v313:u64,v314:u64,v315:u64,v316:u64)
  v317:u64 = const() {"value":2}
  v318:bool = compare.lt(v313,v317)
  branch v318 b25(v305,v306,v308,v309,v310,v311,v313,v314,v315,v316) b26(v305,v306,v308,v309)
block b25(v319:readbuf,v320:mutbuf,v322:u64,v323:u64,v324:u64,v325:u64,v327:u64,v328:u64,v329:u64,v330:u64)
  v343:u64 = call(v319,v328,v327) {"function":"qmodulez0_f46"}
  v344:u64 = call(v319,v343) {"function":"qmodulez0_f42"}
  v345:u64 = const() {"value":5}
  v346:bool = compare.ne(v344,v345)
  branch v346 b28(v319,v320,v322,v323,v324,v325,v327,v328,v329,v330,v343,v346) b27(v319,v320,v322,v323,v324,v325,v327,v328,v329,v330,v343)
block b26(v331:readbuf,v332:mutbuf,v334:u64,v335:u64)
  v896:u64 = const() {"value":0}
  v897:u64 = const() {"value":7}
  v898:u64 = call(v331,v896,v897) {"function":"qmodulez0_f46"}
  v899:u64 = const() {"value":8}
  v900:u64 = call(v331,v896,v899) {"function":"qmodulez0_f46"}
  v901:u64 = call(v331,v898) {"function":"qmodulez0_f3"}
  v902:bool = compare.eq(v901,v896)
  branch v902 b54(v331,v332,v334,v335,v898,v900,v902) b53(v331,v332,v334,v335,v898,v900)
block b27(v347:readbuf,v348:mutbuf,v350:u64,v351:u64,v352:u64,v353:u64,v355:u64,v356:u64,v357:u64,v358:u64,v359:u64)
  v375:u64 = call(v347,v359) {"function":"qmodulez0_f45"}
  v376:u64 = const() {"value":2}
  v377:bool = compare.ne(v375,v376)
  jump b28(v347,v348,v350,v351,v352,v353,v355,v356,v357,v358,v359,v377)
block b28(v361:readbuf,v362:mutbuf,v364:u64,v365:u64,v366:u64,v367:u64,v369:u64,v370:u64,v371:u64,v372:u64,v373:u64,v374:bool)
  branch v374 b29(v361,v362) b30(v361,v362,v364,v365,v366,v367,v369,v370,v371,v372,v373)
block b29(v378:readbuf,v379:mutbuf)
  v404:u64 = const() {"value":0}
  ret(v404)
block b30(v391:readbuf,v392:mutbuf,v394:u64,v395:u64,v396:u64,v397:u64,v399:u64,v400:u64,v401:u64,v402:u64,v403:u64)
  v405:u64 = const() {"value":0}
  v406:u64 = call(v391,v403,v405) {"function":"qmodulez0_f46"}
  v407:u64 = const() {"value":1}
  v408:u64 = call(v391,v403,v407) {"function":"qmodulez0_f46"}
  v409:u64 = call(v391,v408) {"function":"qmodulez0_f42"}
  v410:u64 = const() {"value":5}
  v411:bool = compare.ne(v409,v410)
  branch v411 b32(v391,v392,v394,v395,v396,v397,v399,v400,v401,v402,v406,v408,v411) b31(v391,v392,v394,v395,v396,v397,v399,v400,v401,v402,v406,v408)
block b31(v412:readbuf,v413:mutbuf,v415:u64,v416:u64,v417:u64,v418:u64,v420:u64,v421:u64,v422:u64,v423:u64,v425:u64,v426:u64)
  v444:u64 = call(v412,v426) {"function":"qmodulez0_f45"}
  v445:u64 = const() {"value":1}
  v446:bool = compare.ne(v444,v445)
  jump b32(v412,v413,v415,v416,v417,v418,v420,v421,v422,v423,v425,v426,v446)
block b32(v428:readbuf,v429:mutbuf,v431:u64,v432:u64,v433:u64,v434:u64,v436:u64,v437:u64,v438:u64,v439:u64,v441:u64,v442:u64,v443:bool)
  branch v443 b33(v428,v429) b34(v428,v429,v431,v432,v433,v434,v436,v437,v438,v439,v441,v442)
block b33(v447:readbuf,v448:mutbuf)
  v477:u64 = const() {"value":0}
  ret(v477)
block b34(v462:readbuf,v463:mutbuf,v465:u64,v466:u64,v467:u64,v468:u64,v470:u64,v471:u64,v472:u64,v473:u64,v475:u64,v476:u64)
  v478:u64 = const() {"value":0}
  v479:u64 = call(v462,v476,v478) {"function":"qmodulez0_f46"}
  v480:u64 = const() {"value":12288}
  v481:u64 = const() {"value":1}
  v482:u64 = const() {"value":5}
  v483:u64 = const() {"value":521375147378}
  v484:u64 = call(v462,v475,v482,v483,v478,v478) {"function":"qmodulez0_f47"}
  v485:bool = compare.ne(v484,v478)
  branch v485 b35(v462,v463,v465,v466,v467,v468,v470,v471,v472,v473,v479) b36(v462,v463,v465,v466,v467,v468,v470,v471,v472,v473,v475,v479,v480,v467,v481)
block b35(v486:readbuf,v487:mutbuf,v489:u64,v490:u64,v491:u64,v492:u64,v494:u64,v495:u64,v496:u64,v497:u64,v501:u64)
  v524:u64 = const() {"value":16384}
  v525:u64 = const() {"value":2}
  v526:u64 = const() {"value":4096}
  v527:u64 = const() {"value":112}
  v528:u64 = int.add.wrap(v526,v527)
  v529:u64 = call(v487,v528,v494) {"function":"qmodulec0_f40"}
  v530:u64 = const() {"value":104}
  v531:u64 = int.add.wrap(v526,v530)
  v532:u64 = call(v487,v531,v497) {"function":"qmodulec0_f40"}
  jump b39(v486,v487,v489,v490,v491,v492,v494,v495,v496,v497,v501,v524,v492,v525)
block b36(v505:readbuf,v506:mutbuf,v508:u64,v509:u64,v510:u64,v511:u64,v513:u64,v514:u64,v515:u64,v516:u64,v518:u64,v520:u64,v521:u64,v522:u64,v523:u64)
  v533:u64 = const() {"value":7}
  v534:u64 = const() {"value":29113321536775536}
  v535:u64 = const() {"value":0}
  v536:u64 = call(v505,v518,v533,v534,v535,v535) {"function":"qmodulez0_f47"}
  v537:bool = compare.ne(v536,v535)
  branch v537 b37(v505,v506,v508,v509,v510,v511,v513,v514,v515,v516,v520,v521,v522,v523) b38(v505,v506)
block b37(v538:readbuf,v539:mutbuf,v541:u64,v542:u64,v543:u64,v544:u64,v546:u64,v547:u64,v548:u64,v549:u64,v553:u64,v554:u64,v555:u64,v556:u64)
  v576:u64 = const() {"value":4096}
  v577:u64 = const() {"value":96}
  v578:u64 = int.add.wrap(v576,v577)
  v579:u64 = call(v539,v578,v549) {"function":"qmodulec0_f40"}
  jump b39(v538,v539,v541,v542,v543,v544,v546,v547,v548,v549,v553,v554,v555,v556)
block b38(v557:readbuf,v558:mutbuf)
  v580:u64 = const() {"value":0}
  ret(v580)
block b39(v581:readbuf,v582:mutbuf,v584:u64,v585:u64,v586:u64,v587:u64,v589:u64,v590:u64,v591:u64,v592:u64,v596:u64,v597:u64,v598:u64,v599:u64)
  v600:u64 = bit.and(v591,v599)
  v601:u64 = const() {"value":0}
  v602:bool = compare.ne(v600,v601)
  branch v602 b41(v581,v582,v584,v585,v586,v587,v589,v590,v591,v592,v596,v597,v598,v599,v602) b40(v581,v582,v584,v585,v586,v587,v589,v590,v591,v592,v596,v597,v598,v599)
block b40(v603:readbuf,v604:mutbuf,v606:u64,v607:u64,v608:u64,v609:u64,v611:u64,v612:u64,v613:u64,v614:u64,v618:u64,v619:u64,v620:u64,v621:u64)
  v643:u64 = call(v603,v618) {"function":"qmodulez0_f42"}
  v644:u64 = const() {"value":5}
  v645:bool = compare.ne(v643,v644)
  jump b41(v603,v604,v606,v607,v608,v609,v611,v612,v613,v614,v618,v619,v620,v621,v645)
block b41(v623:readbuf,v624:mutbuf,v626:u64,v627:u64,v628:u64,v629:u64,v631:u64,v632:u64,v633:u64,v634:u64,v638:u64,v639:u64,v640:u64,v641:u64,v642:bool)
  branch v642 b43(v623,v624,v626,v627,v628,v629,v631,v632,v633,v634,v638,v639,v640,v641,v642) b42(v623,v624,v626,v627,v628,v629,v631,v632,v633,v634,v638,v639,v640,v641)
block b42(v646:readbuf,v647:mutbuf,v649:u64,v650:u64,v651:u64,v652:u64,v654:u64,v655:u64,v656:u64,v657:u64,v661:u64,v662:u64,v663:u64,v664:u64)
  v686:u64 = call(v646,v661) {"function":"qmodulez0_f45"}
  v687:bool = compare.ne(v686,v663)
  jump b43(v646,v647,v649,v650,v651,v652,v654,v655,v656,v657,v661,v662,v663,v664,v687)
block b43(v666:readbuf,v667:mutbuf,v669:u64,v670:u64,v671:u64,v672:u64,v674:u64,v675:u64,v676:u64,v677:u64,v681:u64,v682:u64,v683:u64,v684:u64,v685:bool)
  branch v685 b44(v666,v667) b45(v666,v667,v669,v670,v671,v672,v674,v675,v676,v677,v681,v682,v683,v684)
block b44(v688:readbuf,v689:mutbuf)
  v726:u64 = const() {"value":0}
  ret(v726)
block b45(v707:readbuf,v708:mutbuf,v710:u64,v711:u64,v712:u64,v713:u64,v715:u64,v716:u64,v717:u64,v718:u64,v722:u64,v723:u64,v724:u64,v725:u64)
  v727:u64 = bit.or(v717,v725)
  v728:u64 = const() {"value":0}
  jump b46(v707,v708,v710,v711,v712,v713,v715,v716,v727,v718,v722,v723,v724,v728)
block b46(v729:readbuf,v730:mutbuf,v732:u64,v733:u64,v734:u64,v735:u64,v737:u64,v738:u64,v739:u64,v740:u64,v744:u64,v745:u64,v746:u64,v748:u64)
  v749:bool = compare.lt(v748,v746)
  branch v749 b47(v729,v730,v732,v733,v734,v735,v737,v738,v739,v740,v744,v745,v746,v748) b48(v729,v730,v732,v733,v734,v735,v737,v738,v739,v740,v746)
block b47(v750:readbuf,v751:mutbuf,v753:u64,v754:u64,v755:u64,v756:u64,v758:u64,v759:u64,v760:u64,v761:u64,v765:u64,v766:u64,v767:u64,v769:u64)
  v790:u64 = call(v750,v765,v769) {"function":"qmodulez0_f46"}
  v791:u64 = call(v750,v790) {"function":"qmodulez0_f48"}
  v792:u64 = const() {"value":8}
  v793:u64 = int.mul.wrap(v769,v792)
  v794:u64 = int.add.wrap(v766,v793)
  v795:u64 = call(v751,v794) {"function":"qmodulec0_f41"}
  v796:bool = compare.ne(v791,v795)
  branch v796 b50(v750,v751,v753,v754,v755,v756,v758,v759,v760,v761,v765,v766,v767,v769,v796) b49(v750,v751,v753,v754,v755,v756,v758,v759,v760,v761,v765,v766,v767,v769,v791)
block b48(v770:readbuf,v771:mutbuf,v773:u64,v774:u64,v775:u64,v776:u64,v778:u64,v779:u64,v780:u64,v781:u64,v787:u64)
  v893:u64 = int.add.wrap(v781,v787)
  v894:u64 = const() {"value":1}
  v895:u64 = int.add.wrap(v778,v894)
  jump b24(v770,v771,v773,v774,v775,v776,v895,v779,v780,v893)
block b49(v797:readbuf,v798:mutbuf,v800:u64,v801:u64,v802:u64,v803:u64,v805:u64,v806:u64,v807:u64,v808:u64,v812:u64,v813:u64,v814:u64,v816:u64,v817:u64)
  v841:u64 = const() {"value":20480}
  v842:u64 = int.add.wrap(v808,v816)
  v843:u64 = const() {"value":8}
  v844:u64 = int.mul.wrap(v842,v843)
  v845:u64 = int.add.wrap(v841,v844)
  v846:u64 = call(v798,v845) {"function":"qmodulec0_f41"}
  v847:bool = compare.ne(v817,v846)
  jump b50(v797,v798,v800,v801,v802,v803,v805,v806,v807,v808,v812,v813,v814,v816,v847)
block b50(v819:readbuf,v820:mutbuf,v822:u64,v823:u64,v824:u64,v825:u64,v827:u64,v828:u64,v829:u64,v830:u64,v834:u64,v835:u64,v836:u64,v838:u64,v840:bool)
  branch v840 b51(v819,v820) b52(v819,v820,v822,v823,v824,v825,v827,v828,v829,v830,v834,v835,v836,v838)
block b51(v848:readbuf,v849:mutbuf)
  v890:u64 = const() {"value":0}
  ret(v890)
block b52(v869:readbuf,v870:mutbuf,v872:u64,v873:u64,v874:u64,v875:u64,v877:u64,v878:u64,v879:u64,v880:u64,v884:u64,v885:u64,v886:u64,v888:u64)
  v891:u64 = const() {"value":1}
  v892:u64 = int.add.wrap(v888,v891)
  jump b46(v869,v870,v872,v873,v874,v875,v877,v878,v879,v880,v884,v885,v886,v892)
block b53(v903:readbuf,v904:mutbuf,v906:u64,v907:u64,v915:u64,v916:u64)
  v933:u64 = call(v903,v916) {"function":"qmodulez0_f3"}
  v934:u64 = const() {"value":0}
  v935:bool = compare.eq(v933,v934)
  jump b54(v903,v904,v906,v907,v915,v916,v935)
block b54(v918:readbuf,v919:mutbuf,v921:u64,v922:u64,v930:u64,v931:u64,v932:bool)
  branch v932 b55(v918,v919) b56(v918,v919,v921,v922,v930,v931)
block b55(v936:readbuf,v937:mutbuf)
  v964:u64 = const() {"value":0}
  ret(v964)
block b56(v950:readbuf,v951:mutbuf,v953:u64,v954:u64,v962:u64,v963:u64)
  v965:u64 = const() {"value":4096}
  v966:u64 = const() {"value":120}
  v967:u64 = int.add.wrap(v965,v966)
  v968:u64 = call(v951,v967,v962) {"function":"qmodulec0_f40"}
  v969:u64 = const() {"value":128}
  v970:u64 = int.add.wrap(v965,v969)
  v971:u64 = call(v951,v970,v963) {"function":"qmodulec0_f40"}
  v972:u64 = const() {"value":0}
  v973:u64 = const() {"value":9}
  v974:u64 = call(v950,v972,v973) {"function":"qmodulez0_f46"}
  v975:u64 = call(v950,v974) {"function":"qmodulez0_f5"}
  v976:u64 = const() {"value":10}
  v977:u64 = call(v950,v972,v976) {"function":"qmodulez0_f46"}
  v978:u64 = call(v950,v977) {"function":"qmodulez0_f5"}
  v979:u64 = const() {"value":15}
  v980:bool = compare.gt(v975,v979)
  v981:bool = compare.gt(v978,v979)
  v982:bool = bool.or(v980,v981)
  branch v982 b57(v950,v951) b58(v950,v951,v953,v954,v975,v978)
block b57(v983:readbuf,v984:mutbuf)
  v1015:u64 = const() {"value":0}
  ret(v1015)
block b58(v999:readbuf,v1000:mutbuf,v1002:u64,v1003:u64,v1013:u64,v1014:u64)
  v1016:u64 = const() {"value":8}
  v1017:u64 = const() {"value":2}
  v1018:bool = compare.eq(v1002,v1017)
  v1019:u64 = bit.or(v1016,v1013)
  v1020:u64 = select(v1018,v1019,v1016)
  v1021:u64 = const() {"value":3}
  v1022:bool = compare.eq(v1002,v1021)
  v1023:u64 = bit.or(v1020,v1014)
  v1024:u64 = select(v1022,v1023,v1020)
  v1025:u64 = const() {"value":0}
  jump b59(v999,v1000,v1003,v1025,v1024)
block b59(v1026:readbuf,v1027:mutbuf,v1030:u64,v1034:u64,v1042:u64)
  v1043:bool = compare.lt(v1034,v1030)
  branch v1043 b60(v1026,v1027,v1030,v1034,v1042) b61(v1026,v1027,v1042)
block b60(v1044:readbuf,v1045:mutbuf,v1048:u64,v1052:u64,v1060:u64)
  v1078:u64 = const() {"value":8192}
  v1079:u64 = const() {"value":8}
  v1080:u64 = int.mul.wrap(v1052,v1079)
  v1081:u64 = int.add.wrap(v1078,v1080)
  v1082:u64 = call(v1045,v1081) {"function":"qmodulec0_f41"}
  v1083:u64 = const() {"value":13}
  v1084:bool = compare.eq(v1082,v1083)
  v1085:u64 = const() {"value":16}
  v1086:bool = compare.eq(v1082,v1085)
  v1087:bool = bool.or(v1084,v1086)
  v1088:u64 = const() {"value":1}
  v1089:u64 = bit.or(v1060,v1088)
  v1090:u64 = select(v1087,v1089,v1060)
  v1091:u64 = int.add.wrap(v1052,v1088)
  jump b59(v1044,v1045,v1048,v1091,v1090)
block b61(v1061:readbuf,v1062:mutbuf,v1077:u64)
  v1092:u64 = const() {"value":4096}
  v1093:u64 = const() {"value":136}
  v1094:u64 = int.add.wrap(v1092,v1093)
  v1095:u64 = call(v1062,v1094,v1077) {"function":"qmodulec0_f40"}
  v1096:u64 = const() {"value":1}
  ret(v1096)
end
fn qmodulez0_f2(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"qmodulez0_f42"}
  v3:u64 = const() {"value":2}
  v4:bool = compare.ne(v2,v3)
  branch v4 b2(v0,v1,v4) b1(v0,v1)
block b1(v5:readbuf,v6:u64)
  v11:u64 = call(v5,v6) {"function":"qmodulez0_f43"}
  v12:u64 = const() {"value":1}
  v13:bool = compare.lt(v11,v12)
  jump b2(v5,v6,v13)
block b2(v8:readbuf,v9:u64,v10:bool)
  branch v10 b4(v8,v9,v10) b3(v8,v9)
block b3(v14:readbuf,v15:u64)
  v20:u64 = call(v14,v15) {"function":"qmodulez0_f43"}
  v21:u64 = const() {"value":4}
  v22:bool = compare.gt(v20,v21)
  jump b4(v14,v15,v22)
block b4(v17:readbuf,v18:u64,v19:bool)
  branch v19 b5(v17) b6(v17,v18)
block b5(v23:readbuf)
  v27:u64 = const() {"value":18446744073709551615}
  ret(v27)
block b6(v25:readbuf,v26:u64)
  v28:u64 = const() {"value":0}
  jump b7(v25,v26,v28,v28)
block b7(v29:readbuf,v30:u64,v31:u64,v32:u64)
  v33:u64 = call(v29,v30) {"function":"qmodulez0_f43"}
  v34:bool = compare.lt(v32,v33)
  branch v34 b8(v29,v30,v31,v32) b9(v29,v31)
block b8(v35:readbuf,v36:u64,v37:u64,v38:u64)
  v43:u64 = const() {"value":16}
  v44:u64 = int.add.wrap(v36,v43)
  v45:u64 = int.add.wrap(v44,v38)
  v46:usize = int.cast(v45) {"mode":"wrap"}
  v47:u8 = buffer.load(v35,v46)
  v48:u64 = int.cast(v47) {"mode":"wrap"}
  v49:u64 = const() {"value":48}
  v50:bool = compare.lt(v48,v49)
  v51:u64 = const() {"value":57}
  v52:bool = compare.gt(v48,v51)
  v53:bool = bool.or(v50,v52)
  branch v53 b10(v35) b11(v35,v36,v37,v38,v48)
block b9(v39:readbuf,v41:u64)
  ret(v41)
block b10(v54:readbuf)
  v64:u64 = const() {"value":18446744073709551615}
  ret(v64)
block b11(v59:readbuf,v60:u64,v61:u64,v62:u64,v63:u64)
  v65:u64 = const() {"value":10}
  v66:u64 = int.mul.wrap(v61,v65)
  v67:u64 = int.add.wrap(v66,v63)
  v68:u64 = const() {"value":48}
  v69:u64 = int.sub.wrap(v67,v68)
  v70:u64 = const() {"value":1}
  v71:u64 = int.add.wrap(v62,v70)
  jump b7(v59,v60,v69,v71)
end
fn qmodulez0_f3(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"qmodulez0_f42"}
  v3:u64 = const() {"value":4}
  v4:bool = compare.ne(v2,v3)
  branch v4 b2(v0,v1,v4) b1(v0,v1)
block b1(v5:readbuf,v6:u64)
  v11:u64 = call(v5,v6) {"function":"qmodulez0_f43"}
  v12:u64 = const() {"value":1}
  v13:bool = compare.lt(v11,v12)
  jump b2(v5,v6,v13)
block b2(v8:readbuf,v9:u64,v10:bool)
  branch v10 b4(v8,v9,v10) b3(v8,v9)
block b3(v14:readbuf,v15:u64)
  v20:u64 = call(v14,v15) {"function":"qmodulez0_f43"}
  v21:u64 = const() {"value":128}
  v22:bool = compare.gt(v20,v21)
  jump b4(v14,v15,v22)
block b4(v17:readbuf,v18:u64,v19:bool)
  branch v19 b5(v17) b6(v17,v18)
block b5(v23:readbuf)
  v27:u64 = const() {"value":0}
  ret(v27)
block b6(v25:readbuf,v26:u64)
  v28:u64 = const() {"value":0}
  jump b7(v25,v26,v28)
block b7(v29:readbuf,v30:u64,v31:u64)
  v32:u64 = call(v29,v30) {"function":"qmodulez0_f43"}
  v33:bool = compare.lt(v31,v32)
  branch v33 b8(v29,v30,v31) b9(v29)
block b8(v34:readbuf,v35:u64,v36:u64)
  v40:u64 = const() {"value":16}
  v41:u64 = int.add.wrap(v35,v40)
  v42:u64 = int.add.wrap(v41,v36)
  v43:usize = int.cast(v42) {"mode":"wrap"}
  v44:u8 = buffer.load(v34,v43)
  v45:u64 = int.cast(v44) {"mode":"wrap"}
  v46:u64 = const() {"value":65}
  v47:bool = compare.ge(v45,v46)
  v48:u64 = const() {"value":90}
  v49:bool = compare.le(v45,v48)
  v50:bool = bool.and(v47,v49)
  v51:u64 = const() {"value":97}
  v52:bool = compare.ge(v45,v51)
  v53:u64 = const() {"value":122}
  v54:bool = compare.le(v45,v53)
  v55:bool = bool.and(v52,v54)
  v56:bool = bool.or(v50,v55)
  v57:u64 = const() {"value":95}
  v58:bool = compare.eq(v45,v57)
  v59:bool = bool.or(v56,v58)
  v60:u64 = const() {"value":0}
  v61:bool = compare.ne(v36,v60)
  v62:u64 = const() {"value":48}
  v63:bool = compare.ge(v45,v62)
  v64:u64 = const() {"value":57}
  v65:bool = compare.le(v45,v64)
  v66:bool = bool.and(v63,v65)
  v67:bool = bool.or(v59,v66)
  v68:bool = select(v61,v67,v59)
  v69:bool = const() {"value":false}
  v70:bool = compare.eq(v68,v69)
  branch v70 b10(v34) b11(v34,v35,v36)
block b9(v37:readbuf)
  v84:u64 = const() {"value":1}
  ret(v84)
block b10(v71:readbuf)
  v81:u64 = const() {"value":0}
  ret(v81)
block b11(v76:readbuf,v77:u64,v78:u64)
  v82:u64 = const() {"value":1}
  v83:u64 = int.add.wrap(v78,v82)
  jump b7(v76,v77,v83)
end
fn qmodulez0_f4(v0:readbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = call(v0,v2) {"function":"qmodulez0_f42"}
  v5:u64 = const() {"value":5}
  v6:bool = compare.ne(v4,v5)
  branch v6 b2(v0,v1,v2,v3,v6) b1(v0,v1,v2,v3)
block b1(v7:readbuf,v8:mutbuf,v9:u64,v10:u64)
  v17:u64 = call(v7,v9) {"function":"qmodulez0_f45"}
  v18:u64 = const() {"value":512}
  v19:bool = compare.gt(v17,v18)
  jump b2(v7,v8,v9,v10,v19)
block b2(v12:readbuf,v13:mutbuf,v14:u64,v15:u64,v16:bool)
  branch v16 b3(v12,v13) b4(v12,v13,v14,v15)
block b3(v20:readbuf,v21:mutbuf)
  v28:u64 = const() {"value":18446744073709551615}
  ret(v28)
block b4(v24:readbuf,v25:mutbuf,v26:u64,v27:u64)
  v29:u64 = const() {"value":0}
  jump b5(v24,v25,v26,v27,v29)
block b5(v30:readbuf,v31:mutbuf,v32:u64,v33:u64,v34:u64)
  v35:u64 = call(v30,v32) {"function":"qmodulez0_f45"}
  v36:bool = compare.lt(v34,v35)
  branch v36 b6(v30,v31,v32,v33,v34) b7(v30,v31,v32)
block b6(v37:readbuf,v38:mutbuf,v39:u64,v40:u64,v41:u64)
  v47:u64 = call(v37,v39,v41) {"function":"qmodulez0_f46"}
  v48:u64 = call(v37,v47) {"function":"qmodulez0_f48"}
  v49:u64 = const() {"value":0}
  v50:bool = compare.eq(v48,v49)
  branch v50 b8(v37,v38) b9(v37,v38,v39,v40,v41,v48)
block b7(v42:readbuf,v43:mutbuf,v44:u64)
  v70:u64 = call(v42,v44) {"function":"qmodulez0_f45"}
  ret(v70)
block b8(v51:readbuf,v52:mutbuf)
  v63:u64 = const() {"value":18446744073709551615}
  ret(v63)
block b9(v57:readbuf,v58:mutbuf,v59:u64,v60:u64,v61:u64,v62:u64)
  v64:u64 = const() {"value":8}
  v65:u64 = int.mul.wrap(v61,v64)
  v66:u64 = int.add.wrap(v60,v65)
  v67:u64 = call(v58,v66,v62) {"function":"qmodulec0_f40"}
  v68:u64 = const() {"value":1}
  v69:u64 = int.add.wrap(v61,v68)
  jump b5(v57,v58,v59,v60,v69)
end
fn qmodulez0_f5(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"qmodulez0_f42"}
  v3:u64 = const() {"value":5}
  v4:bool = compare.ne(v2,v3)
  branch v4 b2(v0,v1,v4) b1(v0,v1)
block b1(v5:readbuf,v6:u64)
  v11:u64 = call(v5,v6) {"function":"qmodulez0_f45"}
  v12:u64 = const() {"value":4}
  v13:bool = compare.gt(v11,v12)
  jump b2(v5,v6,v13)
block b2(v8:readbuf,v9:u64,v10:bool)
  branch v10 b3(v8) b4(v8,v9)
block b3(v14:readbuf)
  v18:u64 = const() {"value":18446744073709551615}
  ret(v18)
block b4(v16:readbuf,v17:u64)
  v19:u64 = const() {"value":0}
  jump b5(v16,v17,v19,v19)
block b5(v20:readbuf,v21:u64,v22:u64,v23:u64)
  v24:u64 = call(v20,v21) {"function":"qmodulez0_f45"}
  v25:bool = compare.lt(v23,v24)
  branch v25 b6(v20,v21,v22,v23) b7(v20,v22)
block b6(v26:readbuf,v27:u64,v28:u64,v29:u64)
  v34:u64 = call(v26,v27,v29) {"function":"qmodulez0_f46"}
  v35:u64 = call(v26,v34) {"function":"qmodulez0_f50"}
  v36:u64 = const() {"value":0}
  v37:bool = compare.eq(v35,v36)
  v38:u64 = bit.and(v28,v35)
  v39:bool = compare.ne(v38,v36)
  v40:bool = bool.or(v37,v39)
  branch v40 b8(v26) b9(v26,v27,v28,v29,v35)
block b7(v30:readbuf,v32:u64)
  ret(v32)
block b8(v41:readbuf)
  v51:u64 = const() {"value":18446744073709551615}
  ret(v51)
block b9(v46:readbuf,v47:u64,v48:u64,v49:u64,v50:u64)
  v52:u64 = bit.or(v48,v50)
  v53:u64 = const() {"value":1}
  v54:u64 = int.add.wrap(v49,v53)
  jump b5(v46,v47,v52,v54)
end
fn qmodulez0_f6(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":4096}
  v3:u64 = const() {"value":8}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = call(v0,v4) {"function":"qmodulec0_f41"}
  v6:u64 = const() {"value":0}
  v7:bool = compare.eq(v5,v6)
  branch v7 b1(v0,v1) b3(v0)
block b1(v8:mutbuf,v9:u64)
  v12:u64 = const() {"value":4096}
  v13:u64 = const() {"value":8}
  v14:u64 = int.add.wrap(v12,v13)
  v15:u64 = call(v8,v14,v9) {"function":"qmodulec0_f40"}
  jump b3(v8)
block b3(v16:mutbuf)
  v18:u64 = const() {"value":0}
  ret(v18)
end
fn qmodulez0_f7(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":4096}
  v2:u64 = const() {"value":8}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = call(v0,v3) {"function":"qmodulec0_f41"}
  v5:u64 = const() {"value":0}
  v6:bool = compare.ne(v4,v5)
  branch v6 b1(v0) b2(v0)
block b1(v7:mutbuf)
  v9:u64 = const() {"value":0}
  ret(v9)
block b2(v8:mutbuf)
  v10:u64 = const() {"value":4096}
  v11:u64 = call(v8,v10) {"function":"qmodulec0_f41"}
  v12:u64 = const() {"value":8192}
  v13:bool = compare.ge(v11,v12)
  branch v13 b3(v8) b4(v8,v11)
block b3(v14:mutbuf)
  v18:u64 = const() {"value":1}
  v19:u64 = call(v14,v18) {"function":"qmodulez0_f6"}
  ret(v19)
block b4(v16:mutbuf,v17:u64)
  v20:u64 = const() {"value":4096}
  v21:u64 = const() {"value":1}
  v22:u64 = int.add.wrap(v17,v21)
  v23:u64 = call(v16,v20,v22) {"function":"qmodulec0_f40"}
  ret(v22)
end
fn qmodulez0_f8(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":4096}
  v3:u64 = const() {"value":16}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = call(v0,v4) {"function":"qmodulec0_f41"}
  v6:u64 = const() {"value":2097152}
  v7:bool = compare.gt(v5,v6)
  v8:u64 = int.sub.wrap(v6,v5)
  v9:bool = compare.gt(v1,v8)
  v10:bool = bool.or(v7,v9)
  branch v10 b1(v0) b2(v0,v1,v5)
block b1(v11:mutbuf)
  v17:u64 = const() {"value":4}
  v18:u64 = call(v11,v17) {"function":"qmodulez0_f6"}
  v19:u64 = const() {"value":0}
  ret(v19)
block b2(v14:mutbuf,v15:u64,v16:u64)
  v20:u64 = const() {"value":4096}
  v21:u64 = const() {"value":16}
  v22:u64 = int.add.wrap(v20,v21)
  v23:u64 = int.add.wrap(v16,v15)
  v24:u64 = call(v14,v22,v23) {"function":"qmodulec0_f40"}
  ret(v16)
end
fn qmodulez0_f9(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":8}
  v3:u64 = call(v0,v2) {"function":"qmodulez0_f8"}
  v4:u64 = call(v0,v3,v1) {"function":"qmodulec0_f40"}
  ret(v3)
end
fn qmodulez0_f10(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":16}
  v4:u64 = call(v0,v3) {"function":"qmodulez0_f8"}
  v5:u64 = call(v0,v4,v1) {"function":"qmodulec0_f40"}
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v4,v6)
  v8:u64 = call(v0,v7,v2) {"function":"qmodulec0_f40"}
  ret(v4)
end
fn qmodulez0_f11(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = const() {"value":24}
  v5:u64 = call(v0,v4) {"function":"qmodulez0_f8"}
  v6:u64 = call(v0,v5,v1) {"function":"qmodulec0_f40"}
  v7:u64 = const() {"value":8}
  v8:u64 = int.add.wrap(v5,v7)
  v9:u64 = call(v0,v8,v2) {"function":"qmodulec0_f40"}
  v10:u64 = const() {"value":16}
  v11:u64 = int.add.wrap(v5,v10)
  v12:u64 = call(v0,v11,v3) {"function":"qmodulec0_f40"}
  ret(v5)
end
fn qmodulez0_f12(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64)
  v5:u64 = int.add.wrap(v2,v4)
  v6:u64 = const() {"value":8}
  v7:u64 = int.mul.wrap(v5,v6)
  v8:u64 = call(v0,v7) {"function":"qmodulez0_f8"}
  v9:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4,v8,v9)
block b1(v10:mutbuf,v11:u64,v12:u64,v13:u64,v14:u64,v15:u64,v16:u64)
  v17:u64 = int.add.wrap(v12,v14)
  v18:bool = compare.lt(v16,v17)
  branch v18 b2(v10,v11,v12,v13,v14,v15,v16) b3(v10,v15)
block b2(v19:mutbuf,v20:u64,v21:u64,v22:u64,v23:u64,v24:u64,v25:u64)
  v33:u64 = int.sub.wrap(v25,v21)
  v34:u64 = const() {"value":8}
  v35:u64 = int.mul.wrap(v33,v34)
  v36:u64 = int.add.wrap(v22,v35)
  v37:bool = compare.lt(v25,v21)
  v38:u64 = int.mul.wrap(v25,v34)
  v39:u64 = int.add.wrap(v20,v38)
  v40:u64 = select(v37,v39,v36)
  v41:u64 = int.add.wrap(v24,v38)
  v42:u64 = call(v19,v40) {"function":"qmodulec0_f41"}
  v43:u64 = call(v19,v41,v42) {"function":"qmodulec0_f40"}
  v44:u64 = const() {"value":1}
  v45:u64 = int.add.wrap(v25,v44)
  jump b1(v19,v20,v21,v22,v23,v24,v45)
block b3(v26:mutbuf,v31:u64)
  ret(v31)
end
fn qmodulez0_f13(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":8}
  v3:u64 = int.mul.wrap(v1,v2)
  v4:u64 = call(v0,v3) {"function":"qmodulez0_f8"}
  v5:u64 = const() {"value":0}
  jump b1(v0,v1,v4,v5)
block b1(v6:mutbuf,v7:u64,v8:u64,v9:u64)
  v10:bool = compare.lt(v9,v7)
  branch v10 b2(v6,v7,v8,v9) b3(v6,v8)
block b2(v11:mutbuf,v12:u64,v13:u64,v14:u64)
  v19:u64 = const() {"value":8}
  v20:u64 = int.mul.wrap(v14,v19)
  v21:u64 = int.add.wrap(v13,v20)
  v22:u64 = call(v11) {"function":"qmodulez0_f7"}
  v23:u64 = call(v11,v21,v22) {"function":"qmodulec0_f40"}
  v24:u64 = const() {"value":1}
  v25:u64 = int.add.wrap(v14,v24)
  jump b1(v11,v12,v13,v25)
block b3(v15:mutbuf,v17:u64)
  ret(v17)
end
fn qmodulez0_f14(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = const() {"value":4096}
  v5:u64 = const() {"value":40}
  v6:u64 = int.add.wrap(v4,v5)
  v7:u64 = call(v0,v6) {"function":"qmodulec0_f41"}
  v8:u64 = const() {"value":5}
  v9:bool = compare.ge(v7,v8)
  branch v9 b1(v0) b2(v0,v1,v2,v3,v7)
block b1(v10:mutbuf)
  v20:u64 = const() {"value":4}
  v21:u64 = call(v10,v20) {"function":"qmodulez0_f6"}
  v22:u64 = const() {"value":24576}
  ret(v22)
block b2(v15:mutbuf,v16:u64,v17:u64,v18:u64,v19:u64)
  v23:u64 = const() {"value":24576}
  v24:u64 = const() {"value":128}
  v25:u64 = int.mul.wrap(v19,v24)
  v26:u64 = int.add.wrap(v23,v25)
  v27:u64 = const() {"value":4096}
  v28:u64 = const() {"value":40}
  v29:u64 = int.add.wrap(v27,v28)
  v30:u64 = const() {"value":1}
  v31:u64 = int.add.wrap(v19,v30)
  v32:u64 = call(v15,v29,v31) {"function":"qmodulec0_f40"}
  v33:u64 = const() {"value":0}
  jump b3(v15,v16,v17,v18,v26,v33)
block b3(v34:mutbuf,v35:u64,v36:u64,v37:u64,v39:u64,v40:u64)
  v41:u64 = const() {"value":128}
  v42:bool = compare.lt(v40,v41)
  branch v42 b4(v34,v35,v36,v37,v39,v40) b5(v34,v35,v36,v37,v39)
block b4(v43:mutbuf,v44:u64,v45:u64,v46:u64,v48:u64,v49:u64)
  v57:u64 = int.add.wrap(v48,v49)
  v58:u64 = const() {"value":0}
  v59:u64 = call(v43,v57,v58) {"function":"qmodulec0_f40"}
  v60:u64 = const() {"value":8}
  v61:u64 = int.add.wrap(v49,v60)
  jump b3(v43,v44,v45,v46,v48,v61)
block b5(v50:mutbuf,v51:u64,v52:u64,v53:u64,v55:u64)
  v62:u64 = const() {"value":0}
  v63:bool = compare.eq(v53,v62)
  branch v63 b6(v50,v51,v52,v53,v55) b8(v50,v51,v52,v53,v55,v62)
block b6(v64:mutbuf,v65:u64,v66:u64,v67:u64,v69:u64)
  v80:u64 = call(v64) {"function":"qmodulez0_f7"}
  jump b8(v64,v65,v66,v67,v69,v80)
block b8(v81:mutbuf,v82:u64,v83:u64,v84:u64,v86:u64,v88:u64)
  v89:u64 = call(v81,v83) {"function":"qmodulez0_f13"}
  v90:u64 = const() {"value":0}
  v91:bool = compare.ne(v84,v90)
  branch v91 b9(v81,v82,v83,v86,v89) b11(v81,v82,v83,v86,v88,v89)
block b9(v92:mutbuf,v93:u64,v94:u64,v97:u64,v100:u64)
  v110:u64 = call(v92) {"function":"qmodulez0_f7"}
  jump b11(v92,v93,v94,v97,v110,v100)
block b11(v111:mutbuf,v112:u64,v113:u64,v116:u64,v118:u64,v119:u64)
  v120:u64 = call(v111,v116,v118) {"function":"qmodulec0_f40"}
  v121:u64 = const() {"value":8}
  v122:u64 = int.add.wrap(v116,v121)
  v123:u64 = call(v111,v122,v119) {"function":"qmodulec0_f40"}
  v124:u64 = const() {"value":16}
  v125:u64 = int.add.wrap(v116,v124)
  v126:u64 = call(v111,v125,v112) {"function":"qmodulec0_f40"}
  v127:u64 = const() {"value":24}
  v128:u64 = int.add.wrap(v116,v127)
  v129:u64 = call(v111,v128,v113) {"function":"qmodulec0_f40"}
  ret(v116)
end
fn qmodulez0_f15(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64,v8:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64,v8:u64)
  v9:u64 = const() {"value":64}
  v10:u64 = call(v0,v9) {"function":"qmodulez0_f8"}
  v11:u64 = call(v0,v10,v2) {"function":"qmodulec0_f40"}
  v12:u64 = const() {"value":8}
  v13:u64 = int.add.wrap(v10,v12)
  v14:u64 = call(v0,v13,v3) {"function":"qmodulec0_f40"}
  v15:u64 = const() {"value":16}
  v16:u64 = int.add.wrap(v10,v15)
  v17:u64 = call(v0,v16,v4) {"function":"qmodulec0_f40"}
  v18:u64 = const() {"value":24}
  v19:u64 = int.add.wrap(v10,v18)
  v20:u64 = call(v0,v19,v5) {"function":"qmodulec0_f40"}
  v21:u64 = const() {"value":32}
  v22:u64 = int.add.wrap(v10,v21)
  v23:u64 = call(v0,v22,v6) {"function":"qmodulec0_f40"}
  v24:u64 = const() {"value":40}
  v25:u64 = int.add.wrap(v10,v24)
  v26:u64 = call(v0,v25,v7) {"function":"qmodulec0_f40"}
  v27:u64 = const() {"value":48}
  v28:u64 = int.add.wrap(v10,v27)
  v29:u64 = call(v0,v28,v8) {"function":"qmodulec0_f40"}
  v30:u64 = const() {"value":56}
  v31:u64 = int.add.wrap(v10,v30)
  v32:u64 = const() {"value":0}
  v33:u64 = call(v0,v31,v32) {"function":"qmodulec0_f40"}
  v34:u64 = int.add.wrap(v1,v24)
  v35:u64 = call(v0,v34) {"function":"qmodulec0_f41"}
  v36:bool = compare.eq(v35,v32)
  branch v36 b1(v0,v1,v10) b2(v0,v1,v10,v35)
block b1(v37:mutbuf,v38:u64,v46:u64)
  v59:u64 = const() {"value":32}
  v60:u64 = int.add.wrap(v38,v59)
  v61:u64 = call(v37,v60,v46) {"function":"qmodulec0_f40"}
  jump b3(v37,v38,v46)
block b2(v48:mutbuf,v49:u64,v57:u64,v58:u64)
  v62:u64 = const() {"value":56}
  v63:u64 = int.add.wrap(v58,v62)
  v64:u64 = call(v48,v63,v57) {"function":"qmodulec0_f40"}
  jump b3(v48,v49,v57)
block b3(v65:mutbuf,v66:u64,v74:u64)
  v76:u64 = const() {"value":40}
  v77:u64 = int.add.wrap(v66,v76)
  v78:u64 = call(v65,v77,v74) {"function":"qmodulec0_f40"}
  v79:u64 = const() {"value":0}
  ret(v79)
end
fn qmodulez0_f16(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = call(v0) {"function":"qmodulez0_f7"}
  v5:u64 = const() {"value":1}
  v6:u64 = const() {"value":0}
  v7:u64 = call(v0,v4) {"function":"qmodulez0_f9"}
  v8:u64 = call(v0,v2) {"function":"qmodulez0_f9"}
  v9:u64 = call(v0,v1,v5,v6,v6,v7,v8,v5,v3) {"function":"qmodulez0_f15"}
  ret(v4)
end
fn qmodulez0_f17(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = const() {"value":48}
  v5:u64 = int.add.wrap(v1,v4)
  v6:u64 = const() {"value":1}
  v7:u64 = call(v0,v5,v6) {"function":"qmodulec0_f40"}
  v8:u64 = const() {"value":56}
  v9:u64 = int.add.wrap(v1,v8)
  v10:u64 = call(v0,v9,v2) {"function":"qmodulec0_f40"}
  v11:u64 = const() {"value":64}
  v12:u64 = int.add.wrap(v1,v11)
  v13:u64 = call(v0,v12,v3) {"function":"qmodulec0_f40"}
  v14:u64 = const() {"value":0}
  ret(v14)
end
fn qmodulez0_f18(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64)
  v7:u64 = const() {"value":48}
  v8:u64 = int.add.wrap(v1,v7)
  v9:u64 = const() {"value":3}
  v10:u64 = call(v0,v8,v9) {"function":"qmodulec0_f40"}
  v11:u64 = const() {"value":56}
  v12:u64 = int.add.wrap(v1,v11)
  v13:u64 = call(v0,v12,v2) {"function":"qmodulec0_f40"}
  v14:u64 = const() {"value":72}
  v15:u64 = int.add.wrap(v1,v14)
  v16:u64 = call(v0,v15,v3) {"function":"qmodulec0_f40"}
  v17:u64 = const() {"value":80}
  v18:u64 = int.add.wrap(v1,v17)
  v19:u64 = call(v0,v18,v4) {"function":"qmodulec0_f40"}
  v20:u64 = const() {"value":88}
  v21:u64 = int.add.wrap(v1,v20)
  v22:u64 = const() {"value":24}
  v23:u64 = int.add.wrap(v3,v22)
  v24:u64 = call(v0,v23) {"function":"qmodulec0_f41"}
  v25:u64 = call(v0,v21,v24) {"function":"qmodulec0_f40"}
  v26:u64 = const() {"value":96}
  v27:u64 = int.add.wrap(v1,v26)
  v28:u64 = call(v0,v27,v5) {"function":"qmodulec0_f40"}
  v29:u64 = const() {"value":104}
  v30:u64 = int.add.wrap(v1,v29)
  v31:u64 = call(v0,v30,v6) {"function":"qmodulec0_f40"}
  v32:u64 = const() {"value":112}
  v33:u64 = int.add.wrap(v1,v32)
  v34:u64 = int.add.wrap(v5,v22)
  v35:u64 = call(v0,v34) {"function":"qmodulec0_f41"}
  v36:u64 = call(v0,v33,v35) {"function":"qmodulec0_f40"}
  v37:u64 = const() {"value":0}
  ret(v37)
end
fn qmodulez0_f19(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4,v5)
block b1(v6:mutbuf,v7:u64,v8:u64,v9:u64,v10:u64,v11:u64)
  v12:bool = compare.lt(v11,v10)
  branch v12 b2(v6,v7,v8,v9,v10,v11) b3(v6)
block b2(v13:mutbuf,v14:u64,v15:u64,v16:u64,v17:u64,v18:u64)
  v25:u64 = const() {"value":8}
  v26:u64 = int.mul.wrap(v18,v25)
  v27:u64 = int.add.wrap(v16,v26)
  v28:u64 = call(v13,v27) {"function":"qmodulec0_f41"}
  v29:u64 = const() {"value":13}
  v30:bool = compare.eq(v28,v29)
  v31:u64 = const() {"value":16}
  v32:bool = compare.eq(v28,v31)
  v33:bool = bool.or(v30,v32)
  branch v33 b4(v13,v14,v15,v16,v17,v18) b5(v13,v14,v15,v16,v17,v18,v28)
block b3(v19:mutbuf)
  v92:u64 = const() {"value":0}
  ret(v92)
block b4(v34:mutbuf,v35:u64,v36:u64,v37:u64,v38:u64,v39:u64)
  v48:u64 = const() {"value":5}
  v49:u64 = const() {"value":8}
  v50:u64 = int.mul.wrap(v39,v49)
  v51:u64 = int.add.wrap(v36,v50)
  v52:u64 = const() {"value":1}
  v53:u64 = const() {"value":0}
  v54:u64 = call(v34,v35,v48,v51,v52,v53,v53,v53,v53) {"function":"qmodulez0_f15"}
  jump b9(v34,v35,v36,v37,v38,v39)
block b5(v41:mutbuf,v42:u64,v43:u64,v44:u64,v45:u64,v46:u64,v47:u64)
  v55:u64 = const() {"value":14}
  v56:bool = compare.eq(v47,v55)
  v57:u64 = const() {"value":15}
  v58:bool = compare.eq(v47,v57)
  v59:bool = bool.or(v56,v58)
  branch v59 b6(v41,v42,v43,v44,v45,v46) b9(v41,v42,v43,v44,v45,v46)
block b6(v60:mutbuf,v61:u64,v62:u64,v63:u64,v64:u64,v65:u64)
  v74:u64 = const() {"value":3}
  v75:u64 = call(v60,v74) {"function":"qmodulez0_f6"}
  jump b9(v60,v61,v62,v63,v64,v65)
block b9(v83:mutbuf,v84:u64,v85:u64,v86:u64,v87:u64,v88:u64)
  v90:u64 = const() {"value":1}
  v91:u64 = int.add.wrap(v88,v90)
  jump b1(v83,v84,v85,v86,v87,v91)
end
fn qmodulez0_f20(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = const() {"value":8}
  v5:u64 = int.mul.wrap(v3,v4)
  v6:u64 = call(v0,v5) {"function":"qmodulez0_f8"}
  v7:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v6,v7)
block b1(v8:mutbuf,v9:u64,v10:u64,v11:u64,v12:u64,v13:u64)
  v14:bool = compare.lt(v13,v11)
  branch v14 b2(v8,v9,v10,v11,v12,v13) b3(v8,v12)
block b2(v15:mutbuf,v16:u64,v17:u64,v18:u64,v19:u64,v20:u64)
  v27:u64 = const() {"value":8}
  v28:u64 = int.mul.wrap(v20,v27)
  v29:u64 = int.add.wrap(v17,v28)
  v30:u64 = call(v15,v29) {"function":"qmodulec0_f41"}
  v31:u64 = const() {"value":0}
  v32:u64 = const() {"value":13}
  v33:bool = compare.eq(v30,v32)
  branch v33 b4(v15,v16,v17,v18,v19,v20) b5(v15,v16,v17,v18,v19,v20,v30,v31)
block b3(v21:mutbuf,v25:u64)
  ret(v25)
block b4(v34:mutbuf,v35:u64,v36:u64,v37:u64,v38:u64,v39:u64)
  v50:u64 = const() {"value":12}
  v51:u64 = const() {"value":0}
  v52:u64 = call(v34,v35,v50,v51) {"function":"qmodulez0_f16"}
  v53:u64 = call(v34) {"function":"qmodulez0_f7"}
  v54:u64 = call(v34) {"function":"qmodulez0_f7"}
  v55:u64 = const() {"value":7}
  v56:u64 = call(v34,v52) {"function":"qmodulez0_f9"}
  v57:u64 = const() {"value":1}
  v58:u64 = call(v34,v53,v54) {"function":"qmodulez0_f10"}
  v59:u64 = const() {"value":13}
  v60:u64 = call(v34,v59,v57) {"function":"qmodulez0_f10"}
  v61:u64 = const() {"value":2}
  v62:u64 = call(v34,v35,v55,v56,v57,v58,v60,v61,v51) {"function":"qmodulez0_f15"}
  jump b12(v34,v35,v36,v37,v38,v39,v53)
block b5(v42:mutbuf,v43:u64,v44:u64,v45:u64,v46:u64,v47:u64,v48:u64,v49:u64)
  v63:u64 = const() {"value":16}
  v64:bool = compare.eq(v48,v63)
  branch v64 b6(v42,v43,v44,v45,v46,v47) b7(v42,v43,v44,v45,v46,v47,v48,v49)
block b6(v65:mutbuf,v66:u64,v67:u64,v68:u64,v69:u64,v70:u64)
  v81:u64 = call(v65) {"function":"qmodulez0_f7"}
  v82:u64 = const() {"value":8}
  v83:u64 = const() {"value":0}
  v84:u64 = call(v65,v81) {"function":"qmodulez0_f9"}
  v85:u64 = const() {"value":16}
  v86:u64 = call(v65,v85) {"function":"qmodulez0_f9"}
  v87:u64 = const() {"value":1}
  v88:u64 = call(v65,v66,v82,v83,v83,v84,v86,v87,v83) {"function":"qmodulez0_f15"}
  jump b12(v65,v66,v67,v68,v69,v70,v81)
block b7(v73:mutbuf,v74:u64,v75:u64,v76:u64,v77:u64,v78:u64,v79:u64,v80:u64)
  v89:u64 = const() {"value":14}
  v90:bool = compare.eq(v79,v89)
  v91:u64 = const() {"value":15}
  v92:bool = compare.eq(v79,v91)
  v93:bool = bool.or(v90,v92)
  branch v93 b8(v73,v74,v75,v76,v77,v78,v80) b9(v73,v74,v75,v76,v77,v78,v79)
block b8(v94:mutbuf,v95:u64,v96:u64,v97:u64,v98:u64,v99:u64,v101:u64)
  v110:u64 = const() {"value":2}
  v111:u64 = call(v94,v110) {"function":"qmodulez0_f6"}
  jump b12(v94,v95,v96,v97,v98,v99,v101)
block b9(v102:mutbuf,v103:u64,v104:u64,v105:u64,v106:u64,v107:u64,v108:u64)
  v112:u64 = const() {"value":0}
  v113:u64 = call(v102,v103,v108,v112) {"function":"qmodulez0_f16"}
  jump b12(v102,v103,v104,v105,v106,v107,v113)
block b12(v130:mutbuf,v131:u64,v132:u64,v133:u64,v134:u64,v135:u64,v137:u64)
  v138:u64 = const() {"value":8}
  v139:u64 = int.mul.wrap(v135,v138)
  v140:u64 = int.add.wrap(v134,v139)
  v141:u64 = call(v130,v140,v137) {"function":"qmodulec0_f40"}
  v142:u64 = const() {"value":1}
  v143:u64 = int.add.wrap(v135,v142)
  jump b1(v130,v131,v132,v133,v134,v143)
end
fn qmodulez0_f21(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":4096}
  v3:u64 = const() {"value":56}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = call(v1) {"function":"qmodulez0_f7"}
  v6:u64 = call(v1,v4,v5) {"function":"qmodulec0_f40"}
  v7:u64 = const() {"value":64}
  v8:u64 = int.add.wrap(v2,v7)
  v9:u64 = call(v1,v8) {"function":"qmodulec0_f41"}
  v10:u64 = const() {"value":8192}
  v11:u64 = const() {"value":0}
  v12:u64 = call(v1,v10,v9,v11) {"function":"qmodulez0_f14"}
  v13:u64 = const() {"value":1}
  v14:u64 = call(v1,v10,v9,v13) {"function":"qmodulez0_f14"}
  v15:u64 = const() {"value":48}
  v16:u64 = int.add.wrap(v14,v15)
  v17:u64 = const() {"value":2}
  v18:u64 = call(v1,v16,v17) {"function":"qmodulec0_f40"}
  v19:u64 = int.add.wrap(v2,v15)
  v20:u64 = call(v1,v19) {"function":"qmodulec0_f41"}
  v21:u64 = const() {"value":3}
  v22:bool = compare.eq(v20,v21)
  branch v22 b1(v0,v1,v12,v14) b2(v0,v1,v9,v12,v14,v20)
block b1(v23:readbuf,v24:mutbuf,v26:u64,v27:u64)
  v35:u64 = call(v24,v26,v27) {"function":"qmodulez0_f23"}
  v36:u64 = const() {"value":0}
  ret(v36)
block b2(v29:readbuf,v30:mutbuf,v31:u64,v32:u64,v33:u64,v34:u64)
  v37:u64 = const() {"value":8192}
  v38:u64 = const() {"value":0}
  v39:u64 = call(v30,v37,v31,v38) {"function":"qmodulez0_f14"}
  v40:u64 = const() {"value":2}
  v41:bool = compare.eq(v34,v40)
  v42:u64 = const() {"value":1}
  v43:u64 = select(v41,v42,v38)
  v44:u64 = const() {"value":4}
  v45:bool = compare.eq(v34,v44)
  v46:u64 = select(v45,v40,v43)
  v47:u64 = const() {"value":5}
  v48:bool = compare.eq(v34,v47)
  v49:u64 = const() {"value":3}
  v50:u64 = select(v48,v49,v46)
  v51:u64 = const() {"value":7}
  v52:u64 = call(v30,v32,v51,v50) {"function":"qmodulez0_f16"}
  v53:u64 = call(v30) {"function":"qmodulez0_f7"}
  v54:u64 = const() {"value":8}
  v55:u64 = int.add.wrap(v32,v54)
  v56:u64 = call(v30,v55) {"function":"qmodulec0_f41"}
  v57:u64 = call(v30,v56) {"function":"qmodulec0_f41"}
  v58:u64 = call(v30,v57,v52) {"function":"qmodulez0_f10"}
  v59:u64 = call(v30,v53) {"function":"qmodulez0_f9"}
  v60:u64 = call(v30,v42) {"function":"qmodulez0_f9"}
  v61:u64 = call(v30,v32,v40,v58,v40,v59,v60,v42,v38) {"function":"qmodulez0_f15"}
  v62:u64 = call(v30,v32,v53,v39,v56,v33,v56) {"function":"qmodulez0_f18"}
  v63:u64 = int.add.wrap(v39,v54)
  v64:u64 = call(v30,v63) {"function":"qmodulec0_f41"}
  v65:u64 = const() {"value":4096}
  v66:u64 = const() {"value":72}
  v67:u64 = int.add.wrap(v65,v66)
  v68:u64 = call(v30,v67) {"function":"qmodulec0_f41"}
  v69:u64 = const() {"value":80}
  v70:u64 = int.add.wrap(v65,v69)
  v71:u64 = call(v30,v70) {"function":"qmodulec0_f41"}
  v72:bool = compare.eq(v34,v42)
  branch v72 b3(v29,v30,v31,v39,v64) b4(v29,v30,v31,v34,v39,v64,v68,v71)
block b3(v73:readbuf,v74:mutbuf,v75:u64,v79:u64,v84:u64)
  v101:u64 = const() {"value":7}
  v102:u64 = const() {"value":1}
  v103:u64 = call(v74,v79,v101,v102) {"function":"qmodulez0_f16"}
  v104:u64 = call(v74,v103) {"function":"qmodulez0_f9"}
  v105:u64 = const() {"value":8}
  v106:u64 = int.add.wrap(v84,v105)
  v107:u64 = int.sub.wrap(v75,v102)
  v108:u64 = call(v74,v104,v102,v106,v107) {"function":"qmodulez0_f12"}
  v109:u64 = call(v74,v79,v108,v75) {"function":"qmodulez0_f17"}
  jump b11(v73,v74)
block b4(v87:readbuf,v88:mutbuf,v89:u64,v92:u64,v93:u64,v98:u64,v99:u64,v100:u64)
  v110:u64 = const() {"value":4}
  v111:bool = compare.eq(v92,v110)
  branch v111 b5(v87,v88,v93,v98,v99,v100) b6(v87,v88,v89,v92,v93,v98)
block b5(v112:readbuf,v113:mutbuf,v118:u64,v123:u64,v124:u64,v125:u64)
  v140:u64 = const() {"value":8}
  v141:u64 = int.add.wrap(v123,v140)
  v142:u64 = const() {"value":8192}
  v143:u64 = int.add.wrap(v142,v140)
  v144:u64 = const() {"value":1}
  v145:u64 = int.add.wrap(v124,v144)
  v146:u64 = call(v113,v118,v141,v143,v145) {"function":"qmodulez0_f19"}
  v147:u64 = const() {"value":2}
  v148:u64 = int.add.wrap(v124,v147)
  v149:u64 = int.mul.wrap(v148,v140)
  v150:u64 = int.add.wrap(v123,v149)
  v151:u64 = call(v113,v118,v150,v125) {"function":"qmodulez0_f17"}
  jump b11(v112,v113)
block b6(v126:readbuf,v127:mutbuf,v128:u64,v131:u64,v132:u64,v137:u64)
  v152:u64 = const() {"value":5}
  v153:bool = compare.eq(v131,v152)
  branch v153 b7(v126,v127,v128,v132,v137) b8(v126,v127,v132)
block b7(v154:readbuf,v155:mutbuf,v156:u64,v160:u64,v165:u64)
  v182:u64 = const() {"value":8}
  v183:u64 = int.add.wrap(v165,v182)
  v184:u64 = const() {"value":8192}
  v185:u64 = int.add.wrap(v184,v182)
  v186:u64 = const() {"value":1}
  v187:u64 = int.sub.wrap(v156,v186)
  v188:u64 = call(v155,v160,v183,v185,v187) {"function":"qmodulez0_f19"}
  v189:u64 = const() {"value":0}
  v190:u64 = call(v155,v160,v189,v189) {"function":"qmodulez0_f17"}
  jump b11(v154,v155)
block b8(v168:readbuf,v169:mutbuf,v174:u64)
  v191:u64 = call(v169,v174) {"function":"qmodulez0_f22"}
  jump b11(v168,v169)
block b11(v220:readbuf,v221:mutbuf)
  v234:u64 = const() {"value":0}
  ret(v234)
end
fn qmodulez0_f22(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":8}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = call(v0,v3) {"function":"qmodulec0_f41"}
  v5:u64 = const() {"value":4096}
  v6:u64 = const() {"value":72}
  v7:u64 = int.add.wrap(v5,v6)
  v8:u64 = call(v0,v7) {"function":"qmodulec0_f41"}
  v9:u64 = const() {"value":80}
  v10:u64 = int.add.wrap(v5,v9)
  v11:u64 = call(v0,v10) {"function":"qmodulec0_f41"}
  v12:u64 = const() {"value":88}
  v13:u64 = int.add.wrap(v5,v12)
  v14:u64 = call(v0,v13) {"function":"qmodulec0_f41"}
  v15:u64 = int.add.wrap(v4,v2)
  v16:u64 = call(v0,v15) {"function":"qmodulec0_f41"}
  v17:u64 = const() {"value":2}
  v18:u64 = int.add.wrap(v8,v17)
  v19:u64 = int.mul.wrap(v18,v2)
  v20:u64 = int.add.wrap(v4,v19)
  v21:u64 = const() {"value":16384}
  v22:u64 = call(v0,v1,v20,v21,v11) {"function":"qmodulez0_f19"}
  v23:u64 = call(v0,v14) {"function":"qmodulez0_f13"}
  v24:u64 = const() {"value":6}
  v25:u64 = const() {"value":16}
  v26:u64 = int.add.wrap(v4,v25)
  v27:u64 = const() {"value":20480}
  v28:u64 = const() {"value":120}
  v29:u64 = int.add.wrap(v5,v28)
  v30:u64 = call(v0,v29) {"function":"qmodulec0_f41"}
  v31:u64 = call(v0,v1,v24,v26,v8,v23,v27,v14,v30) {"function":"qmodulez0_f15"}
  v32:u64 = const() {"value":9}
  v33:u64 = const() {"value":1}
  v34:u64 = call(v0,v1,v32,v33) {"function":"qmodulez0_f16"}
  v35:u64 = call(v0) {"function":"qmodulez0_f7"}
  v36:u64 = const() {"value":3}
  v37:u64 = call(v0,v23) {"function":"qmodulec0_f41"}
  v38:u64 = call(v0,v37,v34) {"function":"qmodulez0_f10"}
  v39:u64 = call(v0,v35) {"function":"qmodulez0_f9"}
  v40:u64 = call(v0,v33) {"function":"qmodulez0_f9"}
  v41:u64 = const() {"value":0}
  v42:u64 = call(v0,v1,v36,v38,v17,v39,v40,v33,v41) {"function":"qmodulez0_f15"}
  v43:u64 = const() {"value":13}
  v44:u64 = call(v0,v43) {"function":"qmodulez0_f9"}
  v45:u64 = call(v0,v44,v33,v27,v14) {"function":"qmodulez0_f12"}
  v46:u64 = call(v0,v16) {"function":"qmodulez0_f9"}
  v47:u64 = call(v0,v46,v33,v23,v14) {"function":"qmodulez0_f12"}
  v48:u64 = int.add.wrap(v14,v33)
  v49:u64 = call(v0,v45,v48,v33) {"function":"qmodulez0_f14"}
  v50:u64 = call(v0,v45,v48,v33) {"function":"qmodulez0_f14"}
  v51:u64 = const() {"value":48}
  v52:u64 = int.add.wrap(v50,v51)
  v53:u64 = call(v0,v52,v17) {"function":"qmodulec0_f40"}
  v54:u64 = call(v0,v1,v35,v49,v47,v50,v47) {"function":"qmodulez0_f18"}
  v55:u64 = int.add.wrap(v49,v2)
  v56:u64 = call(v0,v55) {"function":"qmodulec0_f41"}
  v57:u64 = call(v0,v56) {"function":"qmodulec0_f41"}
  v58:u64 = int.add.wrap(v56,v2)
  v59:u64 = const() {"value":112}
  v60:u64 = int.add.wrap(v5,v59)
  v61:u64 = call(v0,v60) {"function":"qmodulec0_f41"}
  v62:u64 = call(v0,v49,v32,v61) {"function":"qmodulez0_f16"}
  v63:u64 = call(v0) {"function":"qmodulez0_f7"}
  v64:u64 = call(v0,v58) {"function":"qmodulec0_f41"}
  v65:u64 = call(v0,v64,v62) {"function":"qmodulez0_f10"}
  v66:u64 = call(v0,v63) {"function":"qmodulez0_f9"}
  v67:u64 = call(v0,v33) {"function":"qmodulez0_f9"}
  v68:u64 = call(v0,v49,v17,v65,v17,v66,v67,v33,v41) {"function":"qmodulez0_f15"}
  v69:u64 = const() {"value":7}
  v70:u64 = call(v0,v49,v69,v17) {"function":"qmodulez0_f16"}
  v71:u64 = call(v0,v49,v69,v33) {"function":"qmodulez0_f16"}
  v72:u64 = call(v0) {"function":"qmodulez0_f7"}
  v73:u64 = const() {"value":4}
  v74:u64 = call(v0,v63,v70,v71) {"function":"qmodulez0_f11"}
  v75:u64 = call(v0,v72) {"function":"qmodulez0_f9"}
  v76:u64 = call(v0,v69) {"function":"qmodulez0_f9"}
  v77:u64 = call(v0,v49,v73,v74,v36,v75,v76,v33,v41) {"function":"qmodulez0_f15"}
  v78:u64 = const() {"value":96}
  v79:u64 = int.add.wrap(v5,v78)
  v80:u64 = call(v0,v79) {"function":"qmodulec0_f41"}
  v81:u64 = int.mul.wrap(v80,v2)
  v82:u64 = int.add.wrap(v58,v81)
  v83:u64 = const() {"value":104}
  v84:u64 = int.add.wrap(v5,v83)
  v85:u64 = call(v0,v84) {"function":"qmodulec0_f41"}
  v86:u64 = int.mul.wrap(v85,v2)
  v87:u64 = int.add.wrap(v58,v86)
  v88:u64 = call(v0,v82,v8,v87,v11) {"function":"qmodulez0_f12"}
  v89:u64 = call(v0,v72,v57) {"function":"qmodulez0_f10"}
  v90:u64 = int.add.wrap(v8,v11)
  v91:u64 = call(v0,v89,v17,v88,v90) {"function":"qmodulez0_f12"}
  v92:u64 = int.add.wrap(v90,v17)
  v93:u64 = call(v0,v49,v91,v92) {"function":"qmodulez0_f17"}
  ret(v41)
end
fn qmodulez0_f23(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":4096}
  v4:u64 = const() {"value":64}
  v5:u64 = int.add.wrap(v3,v4)
  v6:u64 = call(v0,v5) {"function":"qmodulec0_f41"}
  v7:u64 = const() {"value":72}
  v8:u64 = int.add.wrap(v3,v7)
  v9:u64 = call(v0,v8) {"function":"qmodulec0_f41"}
  v10:u64 = const() {"value":80}
  v11:u64 = int.add.wrap(v3,v10)
  v12:u64 = call(v0,v11) {"function":"qmodulec0_f41"}
  v13:u64 = const() {"value":8192}
  v14:u64 = const() {"value":0}
  v15:u64 = call(v0,v13,v6,v14) {"function":"qmodulez0_f14"}
  v16:u64 = call(v0,v13,v6,v14) {"function":"qmodulez0_f14"}
  v17:u64 = call(v0,v13,v6,v14) {"function":"qmodulez0_f14"}
  v18:u64 = const() {"value":8}
  v19:u64 = int.add.wrap(v1,v18)
  v20:u64 = call(v0,v19) {"function":"qmodulec0_f41"}
  v21:u64 = int.add.wrap(v15,v18)
  v22:u64 = call(v0,v21) {"function":"qmodulec0_f41"}
  v23:u64 = int.add.wrap(v16,v18)
  v24:u64 = call(v0,v23) {"function":"qmodulec0_f41"}
  v25:u64 = int.add.wrap(v17,v18)
  v26:u64 = call(v0,v25) {"function":"qmodulec0_f41"}
  v27:u64 = const() {"value":7}
  v28:u64 = const() {"value":2}
  v29:u64 = call(v0,v1,v27,v28) {"function":"qmodulez0_f16"}
  v30:u64 = call(v0) {"function":"qmodulez0_f7"}
  v31:u64 = const() {"value":9}
  v32:u64 = call(v0,v20) {"function":"qmodulec0_f41"}
  v33:u64 = call(v0,v32,v29) {"function":"qmodulez0_f10"}
  v34:u64 = call(v0,v30) {"function":"qmodulez0_f9"}
  v35:u64 = const() {"value":1}
  v36:u64 = call(v0,v35) {"function":"qmodulez0_f9"}
  v37:u64 = call(v0,v1,v31,v33,v28,v34,v36,v35,v14) {"function":"qmodulez0_f15"}
  v38:u64 = call(v0,v1,v30,v15,v20,v16,v20) {"function":"qmodulez0_f18"}
  v39:u64 = const() {"value":3}
  v40:u64 = call(v0,v16,v27,v39) {"function":"qmodulez0_f16"}
  v41:u64 = call(v0) {"function":"qmodulez0_f7"}
  v42:u64 = call(v0,v24) {"function":"qmodulec0_f41"}
  v43:u64 = call(v0,v42,v40) {"function":"qmodulez0_f10"}
  v44:u64 = call(v0,v41) {"function":"qmodulez0_f9"}
  v45:u64 = call(v0,v35) {"function":"qmodulez0_f9"}
  v46:u64 = call(v0,v16,v39,v43,v28,v44,v45,v35,v14) {"function":"qmodulez0_f15"}
  v47:u64 = call(v0,v16,v41,v17,v24,v2,v24) {"function":"qmodulez0_f18"}
  v48:u64 = call(v0,v17,v26,v6) {"function":"qmodulez0_f17"}
  v49:u64 = const() {"value":6}
  v50:u64 = const() {"value":16}
  v51:u64 = int.add.wrap(v22,v50)
  v52:u64 = const() {"value":128}
  v53:u64 = int.add.wrap(v3,v52)
  v54:u64 = call(v0,v53) {"function":"qmodulec0_f41"}
  v55:u64 = call(v0,v15,v49,v51,v9,v14,v14,v14,v54) {"function":"qmodulez0_f15"}
  v56:u64 = int.add.wrap(v9,v28)
  v57:u64 = int.mul.wrap(v56,v18)
  v58:u64 = int.add.wrap(v22,v57)
  v59:u64 = const() {"value":16384}
  v60:u64 = call(v0,v15,v58,v59,v12) {"function":"qmodulez0_f19"}
  v61:u64 = call(v0,v15,v27,v39) {"function":"qmodulez0_f16"}
  v62:u64 = const() {"value":12288}
  v63:u64 = call(v0,v62,v9,v59,v12) {"function":"qmodulez0_f12"}
  v64:u64 = int.add.wrap(v9,v12)
  v65:u64 = call(v0,v15,v63,v64) {"function":"qmodulez0_f20"}
  v66:u64 = int.add.wrap(v22,v18)
  v67:u64 = call(v0,v66) {"function":"qmodulec0_f41"}
  v68:u64 = call(v0,v61,v67) {"function":"qmodulez0_f10"}
  v69:u64 = call(v0,v68,v28,v65,v64) {"function":"qmodulez0_f12"}
  v70:u64 = call(v0,v15,v69,v6) {"function":"qmodulez0_f17"}
  ret(v14)
end
fn qmodulez0_f24(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":4096}
  v4:u64 = const() {"value":24}
  v5:u64 = int.add.wrap(v3,v4)
  v6:u64 = call(v1,v5) {"function":"qmodulec0_f41"}
  v7:u64 = const() {"value":4194304}
  v8:bool = compare.ge(v6,v7)
  branch v8 b1(v0,v1) b2(v0,v1,v2,v6)
block b1(v9:mutbuf,v10:mutbuf)
  v17:u64 = const() {"value":4096}
  v18:u64 = const() {"value":32}
  v19:u64 = int.add.wrap(v17,v18)
  v20:u64 = const() {"value":1}
  v21:u64 = call(v10,v19,v20) {"function":"qmodulec0_f40"}
  jump b3(v9,v10)
block b2(v13:mutbuf,v14:mutbuf,v15:u64,v16:u64)
  v22:usize = int.cast(v16) {"mode":"wrap"}
  v23:u8 = int.cast(v15) {"mode":"wrap"}
  _ = buffer.store(v13,v22,v23)
  v24:u64 = const() {"value":4096}
  v25:u64 = const() {"value":24}
  v26:u64 = int.add.wrap(v24,v25)
  v27:u64 = const() {"value":1}
  v28:u64 = int.add.wrap(v16,v27)
  v29:u64 = call(v14,v26,v28) {"function":"qmodulec0_f40"}
  jump b3(v13,v14)
block b3(v30:mutbuf,v31:mutbuf)
  v34:u64 = const() {"value":0}
  ret(v34)
end
fn qmodulez0_f25(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4,v5,v6)
block b1(v7:mutbuf,v8:mutbuf,v9:u64,v10:u64,v11:u64,v12:u64,v13:u64)
  v14:bool = compare.lt(v13,v9)
  branch v14 b2(v7,v8,v9,v10,v11,v12,v13) b3(v7,v8)
block b2(v15:mutbuf,v16:mutbuf,v17:u64,v18:u64,v19:u64,v20:u64,v21:u64)
  v29:u64 = const() {"value":8}
  v30:bool = compare.ge(v21,v29)
  v31:u64 = select(v30,v19,v18)
  v32:u64 = const() {"value":16}
  v33:bool = compare.ge(v21,v32)
  v34:u64 = select(v33,v20,v31)
  v35:u64 = const() {"value":7}
  v36:u64 = bit.and(v21,v35)
  v37:u64 = int.mul.wrap(v36,v29)
  v38:u64 = int.shr.checked(v34,v37)
  v39:u64 = const() {"value":255}
  v40:u64 = bit.and(v38,v39)
  v41:u64 = call(v15,v16,v40) {"function":"qmodulez0_f24"}
  v42:u64 = const() {"value":1}
  v43:u64 = int.add.wrap(v21,v42)
  jump b1(v15,v16,v17,v18,v19,v20,v43)
block b3(v22:mutbuf,v23:mutbuf)
  v44:u64 = const() {"value":0}
  ret(v44)
end
fn qmodulez0_f26(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":1000}
  v4:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4)
block b1(v5:mutbuf,v6:mutbuf,v7:u64,v8:u64,v9:u64)
  v10:u64 = const() {"value":0}
  v11:bool = compare.ne(v8,v10)
  branch v11 b2(v5,v6,v7,v8,v9) b3(v5,v6)
block b2(v12:mutbuf,v13:mutbuf,v14:u64,v15:u64,v16:u64)
  v22:u64 = const() {"value":0}
  jump b4(v12,v13,v14,v15,v16,v22)
block b3(v17:mutbuf,v18:mutbuf)
  v121:u64 = const() {"value":0}
  ret(v121)
block b4(v23:mutbuf,v24:mutbuf,v25:u64,v26:u64,v27:u64,v28:u64)
  v29:bool = compare.ge(v25,v26)
  branch v29 b5(v23,v24,v25,v26,v27,v28) b6(v23,v24,v25,v26,v27,v28)
block b5(v30:mutbuf,v31:mutbuf,v32:u64,v33:u64,v34:u64,v35:u64)
  v42:u64 = int.sub.wrap(v32,v33)
  v43:u64 = const() {"value":1}
  v44:u64 = int.add.wrap(v35,v43)
  jump b4(v30,v31,v42,v33,v34,v44)
block b6(v36:mutbuf,v37:mutbuf,v38:u64,v39:u64,v40:u64,v41:u64)
  v45:u64 = const() {"value":0}
  v46:bool = compare.ne(v41,v45)
  v47:bool = compare.ne(v40,v45)
  v48:bool = bool.or(v46,v47)
  v49:u64 = const() {"value":1}
  v50:bool = compare.eq(v39,v49)
  v51:bool = bool.or(v48,v50)
  branch v51 b7(v36,v37,v38,v39,v41) b9(v36,v37,v38,v39,v40)
block b7(v52:mutbuf,v53:mutbuf,v54:u64,v55:u64,v57:u64)
  v64:u64 = const() {"value":48}
  v65:u64 = int.add.wrap(v57,v64)
  v66:u64 = call(v52,v53,v65) {"function":"qmodulez0_f24"}
  v67:u64 = const() {"value":1}
  jump b9(v52,v53,v54,v55,v67)
block b9(v68:mutbuf,v69:mutbuf,v70:u64,v71:u64,v72:u64)
  v74:u64 = const() {"value":1000}
  v75:bool = compare.eq(v71,v74)
  branch v75 b10(v68,v69,v70,v72) b11(v68,v69,v70,v71,v72)
block b10(v76:mutbuf,v77:mutbuf,v78:u64,v80:u64)
  v88:u64 = const() {"value":100}
  jump b1(v76,v77,v78,v88,v80)
block b11(v82:mutbuf,v83:mutbuf,v84:u64,v85:u64,v86:u64)
  v89:u64 = const() {"value":100}
  v90:bool = compare.eq(v85,v89)
  branch v90 b12(v82,v83,v84,v86) b13(v82,v83,v84,v85,v86)
block b12(v91:mutbuf,v92:mutbuf,v93:u64,v95:u64)
  v103:u64 = const() {"value":10}
  jump b1(v91,v92,v93,v103,v95)
block b13(v97:mutbuf,v98:mutbuf,v99:u64,v100:u64,v101:u64)
  v104:u64 = const() {"value":10}
  v105:bool = compare.eq(v100,v104)
  v106:u64 = const() {"value":1}
  v107:u64 = const() {"value":0}
  v108:u64 = select(v105,v106,v107)
  jump b1(v97,v98,v99,v108,v101)
end
fn qmodulez0_f27(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":12}
  v4:u64 = const() {"value":8243122710531696674}
  v5:u64 = const() {"value":1600938350}
  v6:u64 = const() {"value":0}
  v7:u64 = call(v0,v1,v3,v4,v5,v6) {"function":"qmodulez0_f25"}
  v8:u64 = call(v0,v1,v2) {"function":"qmodulez0_f26"}
  v9:u64 = const() {"value":34}
  v10:u64 = call(v0,v1,v9) {"function":"qmodulez0_f24"}
  ret(v6)
end
fn qmodulez0_f28(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":34}
  v5:u64 = call(v1,v2,v4) {"function":"qmodulez0_f24"}
  v6:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v6)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf,v10:u64,v11:u64)
  v12:u64 = call(v7,v10) {"function":"qmodulez0_f43"}
  v13:bool = compare.lt(v11,v12)
  branch v13 b2(v7,v8,v9,v10,v11) b3(v7,v8,v9)
block b2(v14:readbuf,v15:mutbuf,v16:mutbuf,v17:u64,v18:u64)
  v24:u64 = const() {"value":16}
  v25:u64 = int.add.wrap(v17,v24)
  v26:u64 = int.add.wrap(v25,v18)
  v27:usize = int.cast(v26) {"mode":"wrap"}
  v28:u8 = buffer.load(v14,v27)
  v29:u64 = int.cast(v28) {"mode":"wrap"}
  v30:u64 = call(v15,v16,v29) {"function":"qmodulez0_f24"}
  v31:u64 = const() {"value":1}
  v32:u64 = int.add.wrap(v18,v31)
  jump b1(v14,v15,v16,v17,v32)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf)
  v33:u64 = const() {"value":34}
  v34:u64 = call(v20,v21,v33) {"function":"qmodulez0_f24"}
  v35:u64 = const() {"value":0}
  ret(v35)
end
fn qmodulez0_f29(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":91}
  v5:u64 = call(v0,v1,v4) {"function":"qmodulez0_f24"}
  v6:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v6)
block b1(v7:mutbuf,v8:mutbuf,v9:u64,v10:u64,v11:u64)
  v12:bool = compare.lt(v11,v10)
  branch v12 b2(v7,v8,v9,v10,v11) b3(v7,v8)
block b2(v13:mutbuf,v14:mutbuf,v15:u64,v16:u64,v17:u64)
  v23:u64 = const() {"value":0}
  v24:bool = compare.ne(v17,v23)
  branch v24 b4(v13,v14,v15,v16,v17) b6(v13,v14,v15,v16,v17)
block b3(v18:mutbuf,v19:mutbuf)
  v49:u64 = const() {"value":93}
  v50:u64 = call(v18,v19,v49) {"function":"qmodulez0_f24"}
  v51:u64 = const() {"value":0}
  ret(v51)
block b4(v25:mutbuf,v26:mutbuf,v27:u64,v28:u64,v29:u64)
  v35:u64 = const() {"value":44}
  v36:u64 = call(v25,v26,v35) {"function":"qmodulez0_f24"}
  jump b6(v25,v26,v27,v28,v29)
block b6(v37:mutbuf,v38:mutbuf,v39:u64,v40:u64,v41:u64)
  v42:u64 = const() {"value":8}
  v43:u64 = int.mul.wrap(v41,v42)
  v44:u64 = int.add.wrap(v39,v43)
  v45:u64 = call(v38,v44) {"function":"qmodulec0_f41"}
  v46:u64 = call(v37,v38,v45) {"function":"qmodulez0_f27"}
  v47:u64 = const() {"value":1}
  v48:u64 = int.add.wrap(v41,v47)
  jump b1(v37,v38,v39,v40,v48)
end
fn qmodulez0_f30(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":91}
  v5:u64 = call(v0,v1,v4) {"function":"qmodulez0_f24"}
  v6:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v6)
block b1(v7:mutbuf,v8:mutbuf,v9:u64,v10:u64,v11:u64)
  v12:bool = compare.lt(v11,v10)
  branch v12 b2(v7,v8,v9,v10,v11) b3(v7,v8)
block b2(v13:mutbuf,v14:mutbuf,v15:u64,v16:u64,v17:u64)
  v23:u64 = const() {"value":0}
  v24:bool = compare.ne(v17,v23)
  branch v24 b4(v13,v14,v15,v16,v17) b6(v13,v14,v15,v16,v17)
block b3(v18:mutbuf,v19:mutbuf)
  v52:u64 = const() {"value":93}
  v53:u64 = call(v18,v19,v52) {"function":"qmodulez0_f24"}
  v54:u64 = const() {"value":0}
  ret(v54)
block b4(v25:mutbuf,v26:mutbuf,v27:u64,v28:u64,v29:u64)
  v35:u64 = const() {"value":44}
  v36:u64 = call(v25,v26,v35) {"function":"qmodulez0_f24"}
  jump b6(v25,v26,v27,v28,v29)
block b6(v37:mutbuf,v38:mutbuf,v39:u64,v40:u64,v41:u64)
  v42:u64 = const() {"value":34}
  v43:u64 = call(v37,v38,v42) {"function":"qmodulez0_f24"}
  v44:u64 = const() {"value":8}
  v45:u64 = int.mul.wrap(v41,v44)
  v46:u64 = int.add.wrap(v39,v45)
  v47:u64 = call(v38,v46) {"function":"qmodulec0_f41"}
  v48:u64 = call(v37,v38,v47) {"function":"qmodulez0_f51"}
  v49:u64 = call(v37,v38,v42) {"function":"qmodulez0_f24"}
  v50:u64 = const() {"value":1}
  v51:u64 = int.add.wrap(v41,v50)
  jump b1(v37,v38,v39,v40,v51)
end
fn qmodulez0_f31(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":91}
  v6:u64 = call(v0,v1,v5) {"function":"qmodulez0_f24"}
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
  v69:u64 = const() {"value":93}
  v70:u64 = call(v21,v22,v69) {"function":"qmodulez0_f24"}
  v71:u64 = const() {"value":0}
  ret(v71)
block b4(v29:mutbuf,v30:mutbuf,v31:u64,v32:u64,v33:u64,v34:u64)
  v41:u64 = const() {"value":44}
  v42:u64 = call(v29,v30,v41) {"function":"qmodulez0_f24"}
  jump b6(v29,v30,v31,v32,v33,v34)
block b6(v43:mutbuf,v44:mutbuf,v45:u64,v46:u64,v47:u64,v48:u64)
  v49:u64 = const() {"value":8}
  v50:u64 = const() {"value":4189022123868430971}
  v51:u64 = const() {"value":0}
  v52:u64 = call(v43,v44,v49,v50,v51,v51) {"function":"qmodulez0_f25"}
  v53:u64 = int.mul.wrap(v48,v49)
  v54:u64 = int.add.wrap(v45,v53)
  v55:u64 = call(v44,v54) {"function":"qmodulec0_f41"}
  v56:u64 = call(v43,v44,v55) {"function":"qmodulez0_f27"}
  v57:u64 = const() {"value":9}
  v58:u64 = const() {"value":4189022137156379180}
  v59:u64 = const() {"value":34}
  v60:u64 = call(v43,v44,v57,v58,v59,v51) {"function":"qmodulez0_f25"}
  v61:u64 = int.add.wrap(v46,v53)
  v62:u64 = call(v44,v61) {"function":"qmodulec0_f41"}
  v63:u64 = call(v43,v44,v62) {"function":"qmodulez0_f51"}
  v64:u64 = const() {"value":2}
  v65:u64 = const() {"value":32034}
  v66:u64 = call(v43,v44,v64,v65,v51,v51) {"function":"qmodulez0_f25"}
  v67:u64 = const() {"value":1}
  v68:u64 = int.add.wrap(v48,v67)
  jump b1(v43,v44,v45,v46,v47,v68)
end
fn qmodulez0_f32(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:u64 = const() {"value":8}
  v4:u64 = const() {"value":4189022123868430971}
  v5:u64 = const() {"value":0}
  v6:u64 = call(v1,v2,v3,v4,v5,v5) {"function":"qmodulez0_f25"}
  v7:u64 = const() {"value":4096}
  v8:u64 = const() {"value":56}
  v9:u64 = int.add.wrap(v7,v8)
  v10:u64 = call(v2,v9) {"function":"qmodulec0_f41"}
  v11:u64 = call(v1,v2,v10) {"function":"qmodulez0_f27"}
  v12:u64 = const() {"value":10}
  v13:u64 = const() {"value":8317411230712078892}
  v14:u64 = const() {"value":14882}
  v15:u64 = call(v1,v2,v12,v13,v14,v5) {"function":"qmodulez0_f25"}
  v16:u64 = const() {"value":24576}
  v17:u64 = int.add.wrap(v16,v3)
  v18:u64 = call(v2,v17) {"function":"qmodulec0_f41"}
  v19:u64 = const() {"value":8192}
  v20:u64 = const() {"value":64}
  v21:u64 = int.add.wrap(v7,v20)
  v22:u64 = call(v2,v21) {"function":"qmodulec0_f41"}
  v23:u64 = call(v1,v2,v18,v19,v22) {"function":"qmodulez0_f31"}
  v24:u64 = const() {"value":11}
  v25:u64 = const() {"value":7958552634295722540}
  v26:u64 = const() {"value":3809907}
  v27:u64 = call(v1,v2,v24,v25,v26,v5) {"function":"qmodulez0_f25"}
  v28:u64 = const() {"value":48}
  v29:u64 = int.add.wrap(v7,v28)
  v30:u64 = call(v2,v29) {"function":"qmodulec0_f41"}
  v31:u64 = const() {"value":4}
  v32:bool = compare.eq(v30,v31)
  branch v32 b1(v0,v1,v2) b2(v0,v1,v2,v30)
block b1(v33:readbuf,v34:mutbuf,v35:mutbuf)
  v41:u64 = const() {"value":16384}
  v42:u64 = const() {"value":4096}
  v43:u64 = const() {"value":80}
  v44:u64 = int.add.wrap(v42,v43)
  v45:u64 = call(v35,v44) {"function":"qmodulec0_f41"}
  v46:u64 = call(v34,v35,v41,v45) {"function":"qmodulez0_f30"}
  jump b6(v33,v34,v35)
block b2(v37:readbuf,v38:mutbuf,v39:mutbuf,v40:u64)
  v47:u64 = const() {"value":5}
  v48:bool = compare.eq(v40,v47)
  branch v48 b3(v37,v38,v39) b4(v37,v38,v39)
block b3(v49:readbuf,v50:mutbuf,v51:mutbuf)
  v57:u64 = const() {"value":0}
  v58:u64 = call(v50,v51,v57,v57) {"function":"qmodulez0_f30"}
  jump b6(v49,v50,v51)
block b4(v53:readbuf,v54:mutbuf,v55:mutbuf)
  v59:u64 = const() {"value":8192}
  v60:u64 = const() {"value":4096}
  v61:u64 = const() {"value":64}
  v62:u64 = int.add.wrap(v60,v61)
  v63:u64 = call(v55,v62) {"function":"qmodulec0_f41"}
  v64:u64 = call(v54,v55,v59,v63) {"function":"qmodulez0_f30"}
  jump b6(v53,v54,v55)
block b6(v69:readbuf,v70:mutbuf,v71:mutbuf)
  v73:u64 = const() {"value":11}
  v74:u64 = const() {"value":8386658421572969004}
  v75:u64 = const() {"value":3809907}
  v76:u64 = const() {"value":0}
  v77:u64 = call(v70,v71,v73,v74,v75,v76) {"function":"qmodulez0_f25"}
  v78:u64 = const() {"value":4096}
  v79:u64 = const() {"value":136}
  v80:u64 = int.add.wrap(v78,v79)
  v81:u64 = call(v71,v80) {"function":"qmodulec0_f41"}
  v82:u64 = call(v70,v71,v81) {"function":"qmodulez0_f33"}
  v83:u64 = const() {"value":9}
  v84:u64 = const() {"value":2484142513865433644}
  v85:u64 = const() {"value":58}
  v86:u64 = call(v70,v71,v83,v84,v85,v76) {"function":"qmodulez0_f25"}
  v87:u64 = const() {"value":24576}
  v88:u64 = call(v71,v87) {"function":"qmodulec0_f41"}
  v89:u64 = call(v70,v71,v88) {"function":"qmodulez0_f27"}
  v90:u64 = const() {"value":8316850467080643116}
  v91:u64 = const() {"value":5978658}
  v92:u64 = call(v70,v71,v73,v90,v91,v76) {"function":"qmodulez0_f25"}
  v93:u64 = call(v69,v70,v71,v87) {"function":"qmodulez0_f34"}
  v94:u64 = const() {"value":2}
  jump b7(v69,v70,v71,v94)
block b7(v95:readbuf,v96:mutbuf,v97:mutbuf,v99:u64)
  v100:u64 = const() {"value":4096}
  v101:u64 = const() {"value":40}
  v102:u64 = int.add.wrap(v100,v101)
  v103:u64 = call(v97,v102) {"function":"qmodulec0_f41"}
  v104:bool = compare.lt(v99,v103)
  branch v104 b8(v95,v96,v97,v99) b9(v95,v96,v97)
block b8(v105:readbuf,v106:mutbuf,v107:mutbuf,v109:u64)
  v115:u64 = const() {"value":44}
  v116:u64 = call(v106,v107,v115) {"function":"qmodulez0_f24"}
  v117:u64 = const() {"value":24576}
  v118:u64 = const() {"value":128}
  v119:u64 = int.mul.wrap(v109,v118)
  v120:u64 = int.add.wrap(v117,v119)
  v121:u64 = call(v105,v106,v107,v120) {"function":"qmodulez0_f34"}
  v122:u64 = const() {"value":1}
  v123:u64 = int.add.wrap(v109,v122)
  jump b7(v105,v106,v107,v123)
block b9(v110:readbuf,v111:mutbuf,v112:mutbuf)
  v124:u64 = const() {"value":44}
  v125:u64 = call(v111,v112,v124) {"function":"qmodulez0_f24"}
  v126:u64 = const() {"value":24576}
  v127:u64 = const() {"value":128}
  v128:u64 = int.add.wrap(v126,v127)
  v129:u64 = call(v110,v111,v112,v128) {"function":"qmodulez0_f34"}
  v130:u64 = const() {"value":2}
  v131:u64 = const() {"value":32093}
  v132:u64 = const() {"value":0}
  v133:u64 = call(v111,v112,v130,v131,v132,v132) {"function":"qmodulez0_f25"}
  ret(v132)
end
fn qmodulez0_f33(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":91}
  v4:u64 = call(v0,v1,v3) {"function":"qmodulez0_f24"}
  v5:u64 = const() {"value":0}
  v6:u64 = const() {"value":1}
  v7:u64 = bit.and(v2,v6)
  v8:bool = compare.ne(v7,v5)
  branch v8 b1(v0,v1,v2) b3(v0,v1,v2,v5)
block b1(v9:mutbuf,v10:mutbuf,v11:u64)
  v17:u64 = const() {"value":7}
  v18:u64 = const() {"value":9679479419724066}
  v19:u64 = const() {"value":0}
  v20:u64 = call(v9,v10,v17,v18,v19,v19) {"function":"qmodulez0_f25"}
  v21:u64 = const() {"value":1}
  jump b3(v9,v10,v11,v21)
block b3(v22:mutbuf,v23:mutbuf,v24:u64,v25:u64)
  v26:u64 = const() {"value":2}
  v27:u64 = bit.and(v24,v26)
  v28:u64 = const() {"value":0}
  v29:bool = compare.ne(v27,v28)
  branch v29 b4(v22,v23,v24,v25) b9(v22,v23,v24,v25)
block b4(v30:mutbuf,v31:mutbuf,v32:u64,v33:u64)
  v38:u64 = const() {"value":0}
  v39:bool = compare.ne(v33,v38)
  branch v39 b6(v30,v31,v32) b8(v30,v31,v32)
block b6(v40:mutbuf,v41:mutbuf,v42:u64)
  v48:u64 = const() {"value":44}
  v49:u64 = call(v40,v41,v48) {"function":"qmodulez0_f24"}
  jump b8(v40,v41,v42)
block b8(v50:mutbuf,v51:mutbuf,v52:u64)
  v54:u64 = const() {"value":6}
  v55:u64 = const() {"value":37814526112290}
  v56:u64 = const() {"value":0}
  v57:u64 = call(v50,v51,v54,v55,v56,v56) {"function":"qmodulez0_f25"}
  v58:u64 = const() {"value":1}
  jump b9(v50,v51,v52,v58)
block b9(v59:mutbuf,v60:mutbuf,v61:u64,v62:u64)
  v63:u64 = const() {"value":8}
  v64:u64 = bit.and(v61,v63)
  v65:u64 = const() {"value":0}
  v66:bool = compare.ne(v64,v65)
  branch v66 b10(v59,v60,v61,v62) b15(v59,v60,v61,v62)
block b10(v67:mutbuf,v68:mutbuf,v69:u64,v70:u64)
  v75:u64 = const() {"value":0}
  v76:bool = compare.ne(v70,v75)
  branch v76 b12(v67,v68,v69) b14(v67,v68,v69)
block b12(v77:mutbuf,v78:mutbuf,v79:u64)
  v85:u64 = const() {"value":44}
  v86:u64 = call(v77,v78,v85) {"function":"qmodulez0_f24"}
  jump b14(v77,v78,v79)
block b14(v87:mutbuf,v88:mutbuf,v89:u64)
  v91:u64 = const() {"value":6}
  v92:u64 = const() {"value":37866066572322}
  v93:u64 = const() {"value":0}
  v94:u64 = call(v87,v88,v91,v92,v93,v93) {"function":"qmodulez0_f25"}
  v95:u64 = const() {"value":1}
  jump b15(v87,v88,v89,v95)
block b15(v96:mutbuf,v97:mutbuf,v98:u64,v99:u64)
  v100:u64 = const() {"value":4}
  v101:u64 = bit.and(v98,v100)
  v102:u64 = const() {"value":0}
  v103:bool = compare.ne(v101,v102)
  branch v103 b16(v96,v97,v99) b21(v96,v97)
block b16(v104:mutbuf,v105:mutbuf,v107:u64)
  v112:u64 = const() {"value":0}
  v113:bool = compare.ne(v107,v112)
  branch v113 b18(v104,v105) b20(v104,v105)
block b18(v114:mutbuf,v115:mutbuf)
  v122:u64 = const() {"value":44}
  v123:u64 = call(v114,v115,v122) {"function":"qmodulez0_f24"}
  jump b20(v114,v115)
block b20(v124:mutbuf,v125:mutbuf)
  v128:u64 = const() {"value":7}
  v129:u64 = const() {"value":9681699867883298}
  v130:u64 = const() {"value":0}
  v131:u64 = call(v124,v125,v128,v129,v130,v130) {"function":"qmodulez0_f25"}
  jump b21(v124,v125)
block b21(v132:mutbuf,v133:mutbuf)
  v136:u64 = const() {"value":93}
  v137:u64 = call(v132,v133,v136) {"function":"qmodulez0_f24"}
  v138:u64 = const() {"value":0}
  ret(v138)
end
fn qmodulez0_f34(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":6}
  v5:u64 = const() {"value":63919387910779}
  v6:u64 = const() {"value":0}
  v7:u64 = call(v1,v2,v4,v5,v6,v6) {"function":"qmodulez0_f25"}
  v8:u64 = call(v2,v3) {"function":"qmodulec0_f41"}
  v9:u64 = call(v1,v2,v8) {"function":"qmodulez0_f27"}
  v10:u64 = const() {"value":10}
  v11:u64 = const() {"value":8317411230712078892}
  v12:u64 = const() {"value":14882}
  v13:u64 = call(v1,v2,v10,v11,v12,v6) {"function":"qmodulez0_f25"}
  v14:u64 = const() {"value":8}
  v15:u64 = int.add.wrap(v3,v14)
  v16:u64 = call(v2,v15) {"function":"qmodulec0_f41"}
  v17:u64 = const() {"value":16}
  v18:u64 = int.add.wrap(v3,v17)
  v19:u64 = call(v2,v18) {"function":"qmodulec0_f41"}
  v20:u64 = const() {"value":24}
  v21:u64 = int.add.wrap(v3,v20)
  v22:u64 = call(v2,v21) {"function":"qmodulec0_f41"}
  v23:u64 = call(v1,v2,v16,v19,v22) {"function":"qmodulez0_f31"}
  v24:u64 = const() {"value":6573604485303575084}
  v25:u64 = call(v1,v2,v14,v24,v6,v6) {"function":"qmodulez0_f25"}
  v26:u64 = const() {"value":32}
  v27:u64 = int.add.wrap(v3,v26)
  v28:u64 = call(v2,v27) {"function":"qmodulec0_f41"}
  jump b1(v0,v1,v2,v3,v28,v6)
block b1(v29:readbuf,v30:mutbuf,v31:mutbuf,v32:u64,v33:u64,v34:u64)
  v35:u64 = const() {"value":0}
  v36:bool = compare.ne(v33,v35)
  branch v36 b2(v29,v30,v31,v32,v33,v34) b3(v29,v30,v31,v32)
block b2(v37:readbuf,v38:mutbuf,v39:mutbuf,v40:u64,v41:u64,v42:u64)
  v49:u64 = const() {"value":0}
  v50:bool = compare.ne(v42,v49)
  branch v50 b4(v37,v38,v39,v40,v41) b6(v37,v38,v39,v40,v41)
block b3(v43:readbuf,v44:mutbuf,v45:mutbuf,v46:u64)
  v76:u64 = const() {"value":9}
  v77:u64 = const() {"value":2480764749816671325}
  v78:u64 = const() {"value":58}
  v79:u64 = const() {"value":0}
  v80:u64 = call(v44,v45,v76,v77,v78,v79) {"function":"qmodulez0_f25"}
  v81:u64 = call(v44,v45,v46) {"function":"qmodulez0_f37"}
  v82:u64 = const() {"value":125}
  v83:u64 = call(v44,v45,v82) {"function":"qmodulez0_f24"}
  ret(v79)
block b4(v51:readbuf,v52:mutbuf,v53:mutbuf,v54:u64,v55:u64)
  v63:u64 = const() {"value":44}
  v64:u64 = call(v52,v53,v63) {"function":"qmodulez0_f24"}
  jump b6(v51,v52,v53,v54,v55)
block b6(v65:readbuf,v66:mutbuf,v67:mutbuf,v68:u64,v69:u64)
  v71:u64 = call(v65,v66,v67,v69) {"function":"qmodulez0_f35"}
  v72:u64 = const() {"value":1}
  v73:u64 = const() {"value":56}
  v74:u64 = int.add.wrap(v69,v73)
  v75:u64 = call(v67,v74) {"function":"qmodulec0_f41"}
  jump b1(v65,v66,v67,v68,v75,v72)
end
fn qmodulez0_f35(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = call(v2,v3) {"function":"qmodulec0_f41"}
  v5:u64 = const() {"value":7}
  v6:u64 = const() {"value":9634068797792891}
  v7:u64 = const() {"value":0}
  v8:u64 = call(v1,v2,v5,v6,v7,v7) {"function":"qmodulez0_f25"}
  v9:u64 = call(v1,v2,v4) {"function":"qmodulez0_f52"}
  v10:u64 = const() {"value":9}
  v11:u64 = const() {"value":2482441560564837410}
  v12:u64 = const() {"value":58}
  v13:u64 = call(v1,v2,v10,v11,v12,v7) {"function":"qmodulez0_f25"}
  v14:u64 = const() {"value":8}
  v15:u64 = int.add.wrap(v3,v14)
  v16:u64 = call(v2,v15) {"function":"qmodulec0_f41"}
  v17:u64 = const() {"value":16}
  v18:u64 = int.add.wrap(v3,v17)
  v19:u64 = call(v2,v18) {"function":"qmodulec0_f41"}
  v20:u64 = call(v1,v2,v16,v19) {"function":"qmodulez0_f29"}
  v21:u64 = const() {"value":16363432230986284}
  v22:u64 = call(v1,v2,v5,v21,v7,v7) {"function":"qmodulez0_f25"}
  v23:u64 = const() {"value":24}
  v24:u64 = int.add.wrap(v3,v23)
  v25:u64 = call(v2,v24) {"function":"qmodulec0_f41"}
  v26:u64 = const() {"value":32}
  v27:u64 = int.add.wrap(v3,v26)
  v28:u64 = call(v2,v27) {"function":"qmodulec0_f41"}
  v29:u64 = const() {"value":40}
  v30:u64 = int.add.wrap(v3,v29)
  v31:u64 = call(v2,v30) {"function":"qmodulec0_f41"}
  v32:u64 = call(v1,v2,v25,v28,v31) {"function":"qmodulez0_f31"}
  v33:u64 = const() {"value":10}
  v34:u64 = const() {"value":2482453664105570860}
  v35:u64 = const() {"value":31546}
  v36:u64 = call(v1,v2,v33,v34,v35,v7) {"function":"qmodulez0_f25"}
  v37:u64 = const() {"value":1}
  v38:bool = compare.eq(v4,v37)
  branch v38 b1(v0,v1,v2,v3,v4) b9(v0,v1,v2,v3,v4)
block b1(v39:readbuf,v40:mutbuf,v41:mutbuf,v42:u64,v43:u64)
  v49:u64 = const() {"value":8}
  v50:u64 = const() {"value":4189022158411888162}
  v51:u64 = const() {"value":0}
  v52:u64 = call(v40,v41,v49,v50,v51,v51) {"function":"qmodulez0_f25"}
  v53:u64 = const() {"value":32}
  v54:u64 = int.add.wrap(v42,v53)
  v55:u64 = call(v41,v54) {"function":"qmodulec0_f41"}
  v56:u64 = call(v41,v55) {"function":"qmodulec0_f41"}
  v57:u64 = const() {"value":1}
  v58:bool = compare.eq(v56,v57)
  branch v58 b3(v39,v40,v41,v42,v43) b4(v39,v40,v41,v42,v43,v56)
block b3(v59:readbuf,v60:mutbuf,v61:mutbuf,v62:u64,v63:u64)
  v71:u64 = const() {"value":5}
  v72:u64 = const() {"value":435728179558}
  v73:u64 = const() {"value":0}
  v74:u64 = call(v60,v61,v71,v72,v73,v73) {"function":"qmodulez0_f25"}
  jump b9(v59,v60,v61,v62,v63)
block b4(v65:readbuf,v66:mutbuf,v67:mutbuf,v68:u64,v69:u64,v70:u64)
  v75:u64 = const() {"value":2}
  v76:bool = compare.eq(v70,v75)
  branch v76 b5(v65,v66,v67,v68,v69) b6(v65,v66,v67,v68,v69)
block b5(v77:readbuf,v78:mutbuf,v79:mutbuf,v80:u64,v81:u64)
  v89:u64 = const() {"value":4}
  v90:u64 = const() {"value":1819047278}
  v91:u64 = const() {"value":0}
  v92:u64 = call(v78,v79,v89,v90,v91,v91) {"function":"qmodulez0_f25"}
  jump b9(v77,v78,v79,v80,v81)
block b6(v83:readbuf,v84:mutbuf,v85:mutbuf,v86:u64,v87:u64)
  v93:u64 = const() {"value":48}
  v94:u64 = int.add.wrap(v86,v93)
  v95:u64 = call(v85,v94) {"function":"qmodulec0_f41"}
  v96:u64 = call(v84,v85,v95) {"function":"qmodulez0_f26"}
  jump b9(v83,v84,v85,v86,v87)
block b9(v109:readbuf,v110:mutbuf,v111:mutbuf,v112:u64,v113:u64)
  v114:u64 = const() {"value":6}
  v115:bool = compare.eq(v113,v114)
  branch v115 b10(v109,v110,v111,v112) b12(v109,v110,v111)
block b10(v116:readbuf,v117:mutbuf,v118:mutbuf,v119:u64)
  v126:u64 = const() {"value":11}
  v127:u64 = const() {"value":8028075781168391714}
  v128:u64 = const() {"value":3809902}
  v129:u64 = const() {"value":0}
  v130:u64 = call(v117,v118,v126,v127,v128,v129) {"function":"qmodulez0_f25"}
  v131:u64 = const() {"value":48}
  v132:u64 = int.add.wrap(v119,v131)
  v133:u64 = call(v118,v132) {"function":"qmodulec0_f41"}
  v134:u64 = call(v116,v117,v118,v133) {"function":"qmodulez0_f28"}
  jump b12(v116,v117,v118)
block b12(v135:readbuf,v136:mutbuf,v137:mutbuf)
  v140:u64 = const() {"value":2}
  v141:u64 = const() {"value":32125}
  v142:u64 = const() {"value":0}
  v143:u64 = call(v136,v137,v140,v141,v142,v142) {"function":"qmodulez0_f25"}
  ret(v142)
end
fn qmodulez0_f36(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":10}
  v6:u64 = const() {"value":8387223622006350459}
  v7:u64 = const() {"value":14882}
  v8:u64 = const() {"value":0}
  v9:u64 = call(v0,v1,v5,v6,v7,v8) {"function":"qmodulez0_f25"}
  v10:u64 = call(v1,v2) {"function":"qmodulec0_f41"}
  v11:u64 = call(v0,v1,v10) {"function":"qmodulez0_f27"}
  v12:u64 = const() {"value":8}
  v13:u64 = const() {"value":4189037491545776684}
  v14:u64 = call(v0,v1,v12,v13,v8,v8) {"function":"qmodulez0_f25"}
  v15:u64 = call(v0,v1,v3,v4) {"function":"qmodulez0_f29"}
  v16:u64 = const() {"value":125}
  v17:u64 = call(v0,v1,v16) {"function":"qmodulez0_f24"}
  ret(v8)
end
fn qmodulez0_f37(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":48}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = call(v1,v4) {"function":"qmodulec0_f41"}
  v6:u64 = const() {"value":1}
  v7:bool = compare.eq(v5,v6)
  branch v7 b1(v0,v1,v2) b2(v0,v1,v2,v5)
block b1(v8:mutbuf,v9:mutbuf,v10:u64)
  v16:u64 = const() {"value":21}
  v17:u64 = const() {"value":8224199789121577595}
  v18:u64 = const() {"value":7809653117978571877}
  v19:u64 = const() {"value":249686091125}
  v20:u64 = call(v8,v9,v16,v17,v18,v19) {"function":"qmodulez0_f25"}
  v21:u64 = const() {"value":56}
  v22:u64 = int.add.wrap(v10,v21)
  v23:u64 = call(v9,v22) {"function":"qmodulec0_f41"}
  v24:u64 = const() {"value":64}
  v25:u64 = int.add.wrap(v10,v24)
  v26:u64 = call(v9,v25) {"function":"qmodulec0_f41"}
  v27:u64 = call(v8,v9,v23,v26) {"function":"qmodulez0_f29"}
  v28:u64 = const() {"value":125}
  v29:u64 = call(v8,v9,v28) {"function":"qmodulez0_f24"}
  jump b6(v8,v9)
block b2(v12:mutbuf,v13:mutbuf,v14:u64,v15:u64)
  v30:u64 = const() {"value":2}
  v31:bool = compare.eq(v15,v30)
  branch v31 b3(v12,v13) b4(v12,v13,v14)
block b3(v32:mutbuf,v33:mutbuf)
  v40:u64 = const() {"value":24}
  v41:u64 = const() {"value":8368314977197433467}
  v42:u64 = const() {"value":8026296533856051570}
  v43:u64 = const() {"value":7310315410017117540}
  v44:u64 = call(v32,v33,v40,v41,v42,v43) {"function":"qmodulez0_f25"}
  v45:u64 = const() {"value":3}
  v46:u64 = const() {"value":8200818}
  v47:u64 = const() {"value":0}
  v48:u64 = call(v32,v33,v45,v46,v47,v47) {"function":"qmodulez0_f25"}
  jump b6(v32,v33)
block b4(v36:mutbuf,v37:mutbuf,v38:u64)
  v49:u64 = const() {"value":22}
  v50:u64 = const() {"value":7071278284514730619}
  v51:u64 = const() {"value":2462380928004940146}
  v52:u64 = const() {"value":63919388258147}
  v53:u64 = call(v36,v37,v49,v50,v51,v52) {"function":"qmodulez0_f25"}
  v54:u64 = const() {"value":56}
  v55:u64 = int.add.wrap(v38,v54)
  v56:u64 = call(v37,v55) {"function":"qmodulec0_f41"}
  v57:u64 = call(v36,v37,v56) {"function":"qmodulez0_f27"}
  v58:u64 = const() {"value":8}
  v59:u64 = const() {"value":4189031985231176236}
  v60:u64 = const() {"value":0}
  v61:u64 = call(v36,v37,v58,v59,v60,v60) {"function":"qmodulez0_f25"}
  v62:u64 = const() {"value":72}
  v63:u64 = int.add.wrap(v38,v62)
  v64:u64 = call(v37,v63) {"function":"qmodulec0_f41"}
  v65:u64 = const() {"value":80}
  v66:u64 = int.add.wrap(v38,v65)
  v67:u64 = call(v37,v66) {"function":"qmodulec0_f41"}
  v68:u64 = const() {"value":88}
  v69:u64 = int.add.wrap(v38,v68)
  v70:u64 = call(v37,v69) {"function":"qmodulec0_f41"}
  v71:u64 = call(v36,v37,v64,v67,v70) {"function":"qmodulez0_f36"}
  v72:u64 = const() {"value":4189022149822194220}
  v73:u64 = call(v36,v37,v58,v72,v60,v60) {"function":"qmodulez0_f25"}
  v74:u64 = const() {"value":96}
  v75:u64 = int.add.wrap(v38,v74)
  v76:u64 = call(v37,v75) {"function":"qmodulec0_f41"}
  v77:u64 = const() {"value":104}
  v78:u64 = int.add.wrap(v38,v77)
  v79:u64 = call(v37,v78) {"function":"qmodulec0_f41"}
  v80:u64 = const() {"value":112}
  v81:u64 = int.add.wrap(v38,v80)
  v82:u64 = call(v37,v81) {"function":"qmodulec0_f41"}
  v83:u64 = call(v36,v37,v76,v79,v82) {"function":"qmodulez0_f36"}
  v84:u64 = const() {"value":125}
  v85:u64 = call(v36,v37,v84) {"function":"qmodulez0_f24"}
  jump b6(v36,v37)
block b6(v90:mutbuf,v91:mutbuf)
  v94:u64 = const() {"value":0}
  ret(v94)
end
fn qmodulez0_f42(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"qmodulec0_f39"}
  ret(v2)
end
fn qmodulez0_f43(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = const() {"value":8}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = call(v0,v3) {"function":"qmodulec0_f39"}
  ret(v4)
end
fn qmodulez0_f44(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = const() {"value":16}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = call(v0,v1) {"function":"qmodulez0_f43"}
  v5:u64 = int.add.wrap(v3,v4)
  ret(v5)
end
fn qmodulez0_f45(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = const() {"value":16}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = call(v0,v3) {"function":"qmodulec0_f39"}
  ret(v4)
end
fn qmodulez0_f46(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":24}
  v4:u64 = int.add.wrap(v1,v3)
  jump b1(v0,v2,v4)
block b1(v5:readbuf,v7:u64,v8:u64)
  v9:u64 = const() {"value":0}
  v10:bool = compare.ne(v7,v9)
  branch v10 b2(v5,v7,v8) b3(v5,v8)
block b2(v11:readbuf,v13:u64,v14:u64)
  v19:u64 = call(v11,v14) {"function":"qmodulez0_f44"}
  v20:u64 = const() {"value":1}
  v21:u64 = int.sub.wrap(v13,v20)
  jump b1(v11,v21,v19)
block b3(v15:readbuf,v18:u64)
  ret(v18)
end
fn qmodulez0_f47(v0:readbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64)
  v6:u64 = call(v0,v1) {"function":"qmodulez0_f42"}
  v7:u64 = const() {"value":4}
  v8:bool = compare.ne(v6,v7)
  branch v8 b2(v0,v1,v2,v3,v4,v5,v8) b1(v0,v1,v2,v3,v4,v5)
block b1(v9:readbuf,v10:u64,v11:u64,v12:u64,v13:u64,v14:u64)
  v23:u64 = call(v9,v10) {"function":"qmodulez0_f43"}
  v24:bool = compare.ne(v23,v11)
  jump b2(v9,v10,v11,v12,v13,v14,v24)
block b2(v16:readbuf,v17:u64,v18:u64,v19:u64,v20:u64,v21:u64,v22:bool)
  branch v22 b3(v16) b4(v16,v17,v18,v19,v20,v21)
block b3(v25:readbuf)
  v37:u64 = const() {"value":0}
  ret(v37)
block b4(v31:readbuf,v32:u64,v33:u64,v34:u64,v35:u64,v36:u64)
  v38:u64 = const() {"value":0}
  jump b5(v31,v32,v33,v34,v35,v36,v38)
block b5(v39:readbuf,v40:u64,v41:u64,v42:u64,v43:u64,v44:u64,v45:u64)
  v46:bool = compare.lt(v45,v41)
  branch v46 b6(v39,v40,v41,v42,v43,v44,v45) b7(v39)
block b6(v47:readbuf,v48:u64,v49:u64,v50:u64,v51:u64,v52:u64,v53:u64)
  v61:u64 = const() {"value":8}
  v62:bool = compare.ge(v53,v61)
  v63:u64 = select(v62,v51,v50)
  v64:u64 = const() {"value":16}
  v65:bool = compare.ge(v53,v64)
  v66:u64 = select(v65,v52,v63)
  v67:u64 = int.add.wrap(v48,v64)
  v68:u64 = int.add.wrap(v67,v53)
  v69:usize = int.cast(v68) {"mode":"wrap"}
  v70:u8 = buffer.load(v47,v69)
  v71:u64 = int.cast(v70) {"mode":"wrap"}
  v72:u64 = const() {"value":7}
  v73:u64 = bit.and(v53,v72)
  v74:u64 = int.mul.wrap(v73,v61)
  v75:u64 = int.shr.checked(v66,v74)
  v76:u64 = const() {"value":255}
  v77:u64 = bit.and(v75,v76)
  v78:bool = compare.ne(v71,v77)
  branch v78 b8(v47) b9(v47,v48,v49,v50,v51,v52,v53)
block b7(v54:readbuf)
  v98:u64 = const() {"value":1}
  ret(v98)
block b8(v79:readbuf)
  v95:u64 = const() {"value":0}
  ret(v95)
block b9(v87:readbuf,v88:u64,v89:u64,v90:u64,v91:u64,v92:u64,v93:u64)
  v96:u64 = const() {"value":1}
  v97:u64 = int.add.wrap(v93,v96)
  jump b5(v87,v88,v89,v90,v91,v92,v97)
end
fn qmodulez0_f48(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = const() {"value":4}
  v3:u64 = const() {"value":1819242338}
  v4:u64 = const() {"value":0}
  v5:u64 = call(v0,v1,v2,v3,v4,v4) {"function":"qmodulez0_f47"}
  v6:bool = compare.ne(v5,v4)
  branch v6 b1(v0) b2(v0,v1)
block b1(v7:readbuf)
  v11:u64 = const() {"value":1}
  ret(v11)
block b2(v9:readbuf,v10:u64)
  v12:u64 = const() {"value":4}
  v13:u64 = const() {"value":1953066613}
  v14:u64 = const() {"value":0}
  v15:u64 = call(v9,v10,v12,v13,v14,v14) {"function":"qmodulez0_f47"}
  v16:bool = compare.ne(v15,v14)
  branch v16 b3(v9) b4(v9,v10)
block b3(v17:readbuf)
  v21:u64 = const() {"value":2}
  ret(v21)
block b4(v19:readbuf,v20:u64)
  v22:u64 = const() {"value":2}
  v23:u64 = const() {"value":14441}
  v24:u64 = const() {"value":0}
  v25:u64 = call(v19,v20,v22,v23,v24,v24) {"function":"qmodulez0_f47"}
  v26:bool = compare.ne(v25,v24)
  branch v26 b5(v19) b6(v19,v20)
block b5(v27:readbuf)
  v31:u64 = const() {"value":3}
  ret(v31)
block b6(v29:readbuf,v30:u64)
  v32:u64 = const() {"value":3}
  v33:u64 = const() {"value":3551593}
  v34:u64 = const() {"value":0}
  v35:u64 = call(v29,v30,v32,v33,v34,v34) {"function":"qmodulez0_f47"}
  v36:bool = compare.ne(v35,v34)
  branch v36 b7(v29) b8(v29,v30)
block b7(v37:readbuf)
  v41:u64 = const() {"value":4}
  ret(v41)
block b8(v39:readbuf,v40:u64)
  v42:u64 = const() {"value":3}
  v43:u64 = const() {"value":3289961}
  v44:u64 = const() {"value":0}
  v45:u64 = call(v39,v40,v42,v43,v44,v44) {"function":"qmodulez0_f47"}
  v46:bool = compare.ne(v45,v44)
  branch v46 b9(v39) b10(v39,v40)
block b9(v47:readbuf)
  v51:u64 = const() {"value":5}
  ret(v51)
block b10(v49:readbuf,v50:u64)
  v52:u64 = const() {"value":3}
  v53:u64 = const() {"value":3421801}
  v54:u64 = const() {"value":0}
  v55:u64 = call(v49,v50,v52,v53,v54,v54) {"function":"qmodulez0_f47"}
  v56:bool = compare.ne(v55,v54)
  branch v56 b11(v49) b12(v49,v50)
block b11(v57:readbuf)
  v61:u64 = const() {"value":6}
  ret(v61)
block b12(v59:readbuf,v60:u64)
  v62:u64 = const() {"value":2}
  v63:u64 = const() {"value":14453}
  v64:u64 = const() {"value":0}
  v65:u64 = call(v59,v60,v62,v63,v64,v64) {"function":"qmodulez0_f47"}
  v66:bool = compare.ne(v65,v64)
  branch v66 b13(v59) b14(v59,v60)
block b13(v67:readbuf)
  v71:u64 = const() {"value":7}
  ret(v71)
block b14(v69:readbuf,v70:u64)
  v72:u64 = const() {"value":3}
  v73:u64 = const() {"value":3551605}
  v74:u64 = const() {"value":0}
  v75:u64 = call(v69,v70,v72,v73,v74,v74) {"function":"qmodulez0_f47"}
  v76:bool = compare.ne(v75,v74)
  branch v76 b15(v69) b16(v69,v70)
block b15(v77:readbuf)
  v81:u64 = const() {"value":8}
  ret(v81)
block b16(v79:readbuf,v80:u64)
  v82:u64 = const() {"value":3}
  v83:u64 = const() {"value":3289973}
  v84:u64 = const() {"value":0}
  v85:u64 = call(v79,v80,v82,v83,v84,v84) {"function":"qmodulez0_f47"}
  v86:bool = compare.ne(v85,v84)
  branch v86 b17(v79) b18(v79,v80)
block b17(v87:readbuf)
  v91:u64 = const() {"value":9}
  ret(v91)
block b18(v89:readbuf,v90:u64)
  v92:u64 = const() {"value":3}
  v93:u64 = const() {"value":3421813}
  v94:u64 = const() {"value":0}
  v95:u64 = call(v89,v90,v92,v93,v94,v94) {"function":"qmodulez0_f47"}
  v96:bool = compare.ne(v95,v94)
  branch v96 b19(v89) b20(v89,v90)
block b19(v97:readbuf)
  v101:u64 = const() {"value":10}
  ret(v101)
block b20(v99:readbuf,v100:u64)
  v102:u64 = const() {"value":5}
  v103:u64 = const() {"value":435845428073}
  v104:u64 = const() {"value":0}
  v105:u64 = call(v99,v100,v102,v103,v104,v104) {"function":"qmodulez0_f47"}
  v106:bool = compare.ne(v105,v104)
  branch v106 b21(v99) b22(v99,v100)
block b21(v107:readbuf)
  v111:u64 = const() {"value":11}
  ret(v111)
block b22(v109:readbuf,v110:u64)
  v112:u64 = const() {"value":5}
  v113:u64 = const() {"value":435845428085}
  v114:u64 = const() {"value":0}
  v115:u64 = call(v109,v110,v112,v113,v114,v114) {"function":"qmodulez0_f47"}
  v116:bool = compare.ne(v115,v114)
  branch v116 b23(v109) b24(v109,v110)
block b23(v117:readbuf)
  v121:u64 = const() {"value":12}
  ret(v121)
block b24(v119:readbuf,v120:u64)
  v122:u64 = const() {"value":6}
  v123:u64 = const() {"value":125779835254114}
  v124:u64 = const() {"value":0}
  v125:u64 = call(v119,v120,v122,v123,v124,v124) {"function":"qmodulez0_f47"}
  v126:bool = compare.ne(v125,v124)
  branch v126 b25(v119) b26(v119,v120)
block b25(v127:readbuf)
  v131:u64 = const() {"value":13}
  ret(v131)
block b26(v129:readbuf,v130:u64)
  v132:u64 = const() {"value":7}
  v133:u64 = const() {"value":28839513075836274}
  v134:u64 = const() {"value":0}
  v135:u64 = call(v129,v130,v132,v133,v134,v134) {"function":"qmodulez0_f47"}
  v136:bool = compare.ne(v135,v134)
  branch v136 b27(v129) b28(v129,v130)
block b27(v137:readbuf)
  v141:u64 = const() {"value":14}
  ret(v141)
block b28(v139:readbuf,v140:u64)
  v142:u64 = const() {"value":6}
  v143:u64 = const() {"value":112654349006189}
  v144:u64 = const() {"value":0}
  v145:u64 = call(v139,v140,v142,v143,v144,v144) {"function":"qmodulez0_f47"}
  v146:bool = compare.ne(v145,v144)
  branch v146 b29(v139) b30(v139,v140)
block b29(v147:readbuf)
  v151:u64 = const() {"value":15}
  ret(v151)
block b30(v149:readbuf,v150:u64)
  v152:u64 = const() {"value":5}
  v153:u64 = const() {"value":474214393955}
  v154:u64 = const() {"value":0}
  v155:u64 = call(v149,v150,v152,v153,v154,v154) {"function":"qmodulez0_f47"}
  v156:bool = compare.ne(v155,v154)
  v157:u64 = const() {"value":16}
  v158:u64 = select(v156,v157,v154)
  ret(v158)
end
fn qmodulez0_f49(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = const() {"value":5}
  v3:u64 = const() {"value":500135195763}
  v4:u64 = const() {"value":0}
  v5:u64 = call(v0,v1,v2,v3,v4,v4) {"function":"qmodulez0_f47"}
  v6:bool = compare.ne(v5,v4)
  branch v6 b1(v0) b2(v0,v1)
block b1(v7:readbuf)
  v11:u64 = const() {"value":1}
  ret(v11)
block b2(v9:readbuf,v10:u64)
  v12:u64 = const() {"value":4}
  v13:u64 = const() {"value":1819045744}
  v14:u64 = const() {"value":0}
  v15:u64 = call(v9,v10,v12,v13,v14,v14) {"function":"qmodulez0_f47"}
  v16:bool = compare.ne(v15,v14)
  branch v16 b3(v9) b4(v9,v10)
block b3(v17:readbuf)
  v21:u64 = const() {"value":2}
  ret(v21)
block b4(v19:readbuf,v20:u64)
  v22:u64 = const() {"value":6}
  v23:u64 = const() {"value":119182715674979}
  v24:u64 = const() {"value":0}
  v25:u64 = call(v19,v20,v22,v23,v24,v24) {"function":"qmodulez0_f47"}
  v26:bool = compare.ne(v25,v24)
  branch v26 b5(v19) b6(v19,v20)
block b5(v27:readbuf)
  v31:u64 = const() {"value":3}
  ret(v31)
block b6(v29:readbuf,v30:u64)
  v32:u64 = const() {"value":4}
  v33:u64 = const() {"value":1852403562}
  v34:u64 = const() {"value":0}
  v35:u64 = call(v29,v30,v32,v33,v34,v34) {"function":"qmodulez0_f47"}
  v36:bool = compare.ne(v35,v34)
  branch v36 b7(v29) b8(v29,v30)
block b7(v37:readbuf)
  v41:u64 = const() {"value":4}
  ret(v41)
block b8(v39:readbuf,v40:u64)
  v42:u64 = const() {"value":5}
  v43:u64 = const() {"value":435728378979}
  v44:u64 = const() {"value":0}
  v45:u64 = call(v39,v40,v42,v43,v44,v44) {"function":"qmodulez0_f47"}
  v46:bool = compare.ne(v45,v44)
  v47:u64 = select(v46,v42,v44)
  ret(v47)
end
fn qmodulez0_f50(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = const() {"value":5}
  v3:u64 = const() {"value":427071138913}
  v4:u64 = const() {"value":0}
  v5:u64 = call(v0,v1,v2,v3,v4,v4) {"function":"qmodulez0_f47"}
  v6:bool = compare.ne(v5,v4)
  branch v6 b1(v0) b2(v0,v1)
block b1(v7:readbuf)
  v11:u64 = const() {"value":1}
  ret(v11)
block b2(v9:readbuf,v10:u64)
  v12:u64 = const() {"value":4}
  v13:u64 = const() {"value":1684104562}
  v14:u64 = const() {"value":0}
  v15:u64 = call(v9,v10,v12,v13,v14,v14) {"function":"qmodulez0_f47"}
  v16:bool = compare.ne(v15,v14)
  branch v16 b3(v9) b4(v9,v10)
block b3(v17:readbuf)
  v21:u64 = const() {"value":2}
  ret(v21)
block b4(v19:readbuf,v20:u64)
  v22:u64 = const() {"value":5}
  v23:u64 = const() {"value":435744764535}
  v24:u64 = const() {"value":0}
  v25:u64 = call(v19,v20,v22,v23,v24,v24) {"function":"qmodulez0_f47"}
  v26:bool = compare.ne(v25,v24)
  branch v26 b5(v19) b6(v19,v20)
block b5(v27:readbuf)
  v31:u64 = const() {"value":4}
  ret(v31)
block b6(v29:readbuf,v30:u64)
  v32:u64 = const() {"value":4}
  v33:u64 = const() {"value":1885434484}
  v34:u64 = const() {"value":0}
  v35:u64 = call(v29,v30,v32,v33,v34,v34) {"function":"qmodulez0_f47"}
  v36:bool = compare.ne(v35,v34)
  v37:u64 = const() {"value":8}
  v38:u64 = select(v36,v37,v34)
  ret(v38)
end
fn qmodulez0_f51(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":1}
  v4:bool = compare.eq(v2,v3)
  branch v4 b1(v0,v1) b2(v0,v1,v2)
block b1(v5:mutbuf,v6:mutbuf)
  v11:u64 = const() {"value":4}
  v12:u64 = const() {"value":1819242338}
  v13:u64 = const() {"value":0}
  v14:u64 = call(v5,v6,v11,v12,v13,v13) {"function":"qmodulez0_f25"}
  ret(v14)
block b2(v8:mutbuf,v9:mutbuf,v10:u64)
  v15:u64 = const() {"value":2}
  v16:bool = compare.eq(v10,v15)
  branch v16 b3(v8,v9) b4(v8,v9,v10)
block b3(v17:mutbuf,v18:mutbuf)
  v23:u64 = const() {"value":4}
  v24:u64 = const() {"value":1953066613}
  v25:u64 = const() {"value":0}
  v26:u64 = call(v17,v18,v23,v24,v25,v25) {"function":"qmodulez0_f25"}
  ret(v26)
block b4(v20:mutbuf,v21:mutbuf,v22:u64)
  v27:u64 = const() {"value":3}
  v28:bool = compare.eq(v22,v27)
  branch v28 b5(v20,v21) b6(v20,v21,v22)
block b5(v29:mutbuf,v30:mutbuf)
  v35:u64 = const() {"value":2}
  v36:u64 = const() {"value":14441}
  v37:u64 = const() {"value":0}
  v38:u64 = call(v29,v30,v35,v36,v37,v37) {"function":"qmodulez0_f25"}
  ret(v38)
block b6(v32:mutbuf,v33:mutbuf,v34:u64)
  v39:u64 = const() {"value":4}
  v40:bool = compare.eq(v34,v39)
  branch v40 b7(v32,v33) b8(v32,v33,v34)
block b7(v41:mutbuf,v42:mutbuf)
  v47:u64 = const() {"value":3}
  v48:u64 = const() {"value":3551593}
  v49:u64 = const() {"value":0}
  v50:u64 = call(v41,v42,v47,v48,v49,v49) {"function":"qmodulez0_f25"}
  ret(v50)
block b8(v44:mutbuf,v45:mutbuf,v46:u64)
  v51:u64 = const() {"value":5}
  v52:bool = compare.eq(v46,v51)
  branch v52 b9(v44,v45) b10(v44,v45,v46)
block b9(v53:mutbuf,v54:mutbuf)
  v59:u64 = const() {"value":3}
  v60:u64 = const() {"value":3289961}
  v61:u64 = const() {"value":0}
  v62:u64 = call(v53,v54,v59,v60,v61,v61) {"function":"qmodulez0_f25"}
  ret(v62)
block b10(v56:mutbuf,v57:mutbuf,v58:u64)
  v63:u64 = const() {"value":6}
  v64:bool = compare.eq(v58,v63)
  branch v64 b11(v56,v57) b12(v56,v57,v58)
block b11(v65:mutbuf,v66:mutbuf)
  v71:u64 = const() {"value":3}
  v72:u64 = const() {"value":3421801}
  v73:u64 = const() {"value":0}
  v74:u64 = call(v65,v66,v71,v72,v73,v73) {"function":"qmodulez0_f25"}
  ret(v74)
block b12(v68:mutbuf,v69:mutbuf,v70:u64)
  v75:u64 = const() {"value":7}
  v76:bool = compare.eq(v70,v75)
  branch v76 b13(v68,v69) b14(v68,v69,v70)
block b13(v77:mutbuf,v78:mutbuf)
  v83:u64 = const() {"value":2}
  v84:u64 = const() {"value":14453}
  v85:u64 = const() {"value":0}
  v86:u64 = call(v77,v78,v83,v84,v85,v85) {"function":"qmodulez0_f25"}
  ret(v86)
block b14(v80:mutbuf,v81:mutbuf,v82:u64)
  v87:u64 = const() {"value":8}
  v88:bool = compare.eq(v82,v87)
  branch v88 b15(v80,v81) b16(v80,v81,v82)
block b15(v89:mutbuf,v90:mutbuf)
  v95:u64 = const() {"value":3}
  v96:u64 = const() {"value":3551605}
  v97:u64 = const() {"value":0}
  v98:u64 = call(v89,v90,v95,v96,v97,v97) {"function":"qmodulez0_f25"}
  ret(v98)
block b16(v92:mutbuf,v93:mutbuf,v94:u64)
  v99:u64 = const() {"value":9}
  v100:bool = compare.eq(v94,v99)
  branch v100 b17(v92,v93) b18(v92,v93,v94)
block b17(v101:mutbuf,v102:mutbuf)
  v107:u64 = const() {"value":3}
  v108:u64 = const() {"value":3289973}
  v109:u64 = const() {"value":0}
  v110:u64 = call(v101,v102,v107,v108,v109,v109) {"function":"qmodulez0_f25"}
  ret(v110)
block b18(v104:mutbuf,v105:mutbuf,v106:u64)
  v111:u64 = const() {"value":10}
  v112:bool = compare.eq(v106,v111)
  branch v112 b19(v104,v105) b20(v104,v105,v106)
block b19(v113:mutbuf,v114:mutbuf)
  v119:u64 = const() {"value":3}
  v120:u64 = const() {"value":3421813}
  v121:u64 = const() {"value":0}
  v122:u64 = call(v113,v114,v119,v120,v121,v121) {"function":"qmodulez0_f25"}
  ret(v122)
block b20(v116:mutbuf,v117:mutbuf,v118:u64)
  v123:u64 = const() {"value":11}
  v124:bool = compare.eq(v118,v123)
  branch v124 b21(v116,v117) b22(v116,v117,v118)
block b21(v125:mutbuf,v126:mutbuf)
  v131:u64 = const() {"value":5}
  v132:u64 = const() {"value":435845428073}
  v133:u64 = const() {"value":0}
  v134:u64 = call(v125,v126,v131,v132,v133,v133) {"function":"qmodulez0_f25"}
  ret(v134)
block b22(v128:mutbuf,v129:mutbuf,v130:u64)
  v135:u64 = const() {"value":12}
  v136:bool = compare.eq(v130,v135)
  branch v136 b23(v128,v129) b24(v128,v129,v130)
block b23(v137:mutbuf,v138:mutbuf)
  v143:u64 = const() {"value":5}
  v144:u64 = const() {"value":435845428085}
  v145:u64 = const() {"value":0}
  v146:u64 = call(v137,v138,v143,v144,v145,v145) {"function":"qmodulez0_f25"}
  ret(v146)
block b24(v140:mutbuf,v141:mutbuf,v142:u64)
  v147:u64 = const() {"value":13}
  v148:bool = compare.eq(v142,v147)
  branch v148 b25(v140,v141) b26(v140,v141,v142)
block b25(v149:mutbuf,v150:mutbuf)
  v155:u64 = const() {"value":6}
  v156:u64 = const() {"value":125779835254114}
  v157:u64 = const() {"value":0}
  v158:u64 = call(v149,v150,v155,v156,v157,v157) {"function":"qmodulez0_f25"}
  ret(v158)
block b26(v152:mutbuf,v153:mutbuf,v154:u64)
  v159:u64 = const() {"value":14}
  v160:bool = compare.eq(v154,v159)
  branch v160 b27(v152,v153) b28(v152,v153,v154)
block b27(v161:mutbuf,v162:mutbuf)
  v167:u64 = const() {"value":7}
  v168:u64 = const() {"value":28839513075836274}
  v169:u64 = const() {"value":0}
  v170:u64 = call(v161,v162,v167,v168,v169,v169) {"function":"qmodulez0_f25"}
  ret(v170)
block b28(v164:mutbuf,v165:mutbuf,v166:u64)
  v171:u64 = const() {"value":15}
  v172:bool = compare.eq(v166,v171)
  branch v172 b29(v164,v165) b30(v164,v165,v166)
block b29(v173:mutbuf,v174:mutbuf)
  v179:u64 = const() {"value":6}
  v180:u64 = const() {"value":112654349006189}
  v181:u64 = const() {"value":0}
  v182:u64 = call(v173,v174,v179,v180,v181,v181) {"function":"qmodulez0_f25"}
  ret(v182)
block b30(v176:mutbuf,v177:mutbuf,v178:u64)
  v183:u64 = const() {"value":16}
  v184:bool = compare.eq(v178,v183)
  branch v184 b31(v176,v177) b32(v176,v177)
block b31(v185:mutbuf,v186:mutbuf)
  v191:u64 = const() {"value":5}
  v192:u64 = const() {"value":474214393955}
  v193:u64 = const() {"value":0}
  v194:u64 = call(v185,v186,v191,v192,v193,v193) {"function":"qmodulez0_f25"}
  ret(v194)
block b32(v188:mutbuf,v189:mutbuf)
  v195:u64 = const() {"value":0}
  ret(v195)
end
fn qmodulez0_f52(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":1}
  v4:bool = compare.eq(v2,v3)
  branch v4 b1(v0,v1) b2(v0,v1,v2)
block b1(v5:mutbuf,v6:mutbuf)
  v11:u64 = const() {"value":5}
  v12:u64 = const() {"value":500152823651}
  v13:u64 = const() {"value":0}
  v14:u64 = call(v5,v6,v11,v12,v13,v13) {"function":"qmodulez0_f25"}
  ret(v14)
block b2(v8:mutbuf,v9:mutbuf,v10:u64)
  v15:u64 = const() {"value":2}
  v16:bool = compare.eq(v10,v15)
  branch v16 b3(v8,v9) b4(v8,v9,v10)
block b3(v17:mutbuf,v18:mutbuf)
  v23:u64 = const() {"value":10}
  v24:u64 = const() {"value":3343204061216075619}
  v25:u64 = const() {"value":29029}
  v26:u64 = const() {"value":0}
  v27:u64 = call(v17,v18,v23,v24,v25,v26) {"function":"qmodulez0_f25"}
  ret(v27)
block b4(v20:mutbuf,v21:mutbuf,v22:u64)
  v28:u64 = const() {"value":3}
  v29:bool = compare.eq(v22,v28)
  branch v29 b5(v20,v21) b6(v20,v21,v22)
block b5(v30:mutbuf,v31:mutbuf)
  v36:u64 = const() {"value":10}
  v37:u64 = const() {"value":3343204061216075619}
  v38:u64 = const() {"value":25964}
  v39:u64 = const() {"value":0}
  v40:u64 = call(v30,v31,v36,v37,v38,v39) {"function":"qmodulez0_f25"}
  ret(v40)
block b6(v33:mutbuf,v34:mutbuf,v35:u64)
  v41:u64 = const() {"value":4}
  v42:bool = compare.eq(v35,v41)
  branch v42 b7(v33,v34) b8(v33,v34,v35)
block b7(v43:mutbuf,v44:mutbuf)
  v49:u64 = const() {"value":6}
  v50:u64 = const() {"value":127970252186995}
  v51:u64 = const() {"value":0}
  v52:u64 = call(v43,v44,v49,v50,v51,v51) {"function":"qmodulez0_f25"}
  ret(v52)
block b8(v46:mutbuf,v47:mutbuf,v48:u64)
  v53:u64 = const() {"value":5}
  v54:bool = compare.eq(v48,v53)
  branch v54 b9(v46,v47) b10(v46,v47,v48)
block b9(v55:mutbuf,v56:mutbuf)
  v61:u64 = const() {"value":10}
  v62:u64 = const() {"value":8242764286857738095}
  v63:u64 = const() {"value":28783}
  v64:u64 = const() {"value":0}
  v65:u64 = call(v55,v56,v61,v62,v63,v64) {"function":"qmodulez0_f25"}
  ret(v65)
block b10(v58:mutbuf,v59:mutbuf,v60:u64)
  v66:u64 = const() {"value":6}
  v67:bool = compare.eq(v60,v66)
  branch v67 b11(v58,v59) b12(v58,v59,v60)
block b11(v68:mutbuf,v69:mutbuf)
  v74:u64 = const() {"value":4}
  v75:u64 = const() {"value":1819042147}
  v76:u64 = const() {"value":0}
  v77:u64 = call(v68,v69,v74,v75,v76,v76) {"function":"qmodulez0_f25"}
  ret(v77)
block b12(v71:mutbuf,v72:mutbuf,v73:u64)
  v78:u64 = const() {"value":7}
  v79:bool = compare.eq(v73,v78)
  branch v79 b13(v71,v72) b14(v71,v72,v73)
block b13(v80:mutbuf,v81:mutbuf)
  v86:u64 = const() {"value":14}
  v87:u64 = const() {"value":8371754537163584866}
  v88:u64 = const() {"value":131277527153010}
  v89:u64 = const() {"value":0}
  v90:u64 = call(v80,v81,v86,v87,v88,v89) {"function":"qmodulez0_f25"}
  ret(v90)
block b14(v83:mutbuf,v84:mutbuf,v85:u64)
  v91:u64 = const() {"value":8}
  v92:bool = compare.eq(v85,v91)
  branch v92 b15(v83,v84) b16(v83,v84,v85)
block b15(v93:mutbuf,v94:mutbuf)
  v99:u64 = const() {"value":11}
  v100:u64 = const() {"value":7882757774531192931}
  v101:u64 = const() {"value":7959664}
  v102:u64 = const() {"value":0}
  v103:u64 = call(v93,v94,v99,v100,v101,v102) {"function":"qmodulez0_f25"}
  ret(v103)
block b16(v96:mutbuf,v97:mutbuf,v98:u64)
  v104:u64 = const() {"value":9}
  v105:bool = compare.eq(v98,v104)
  branch v105 b17(v96,v97) b18(v96,v97)
block b17(v106:mutbuf,v107:mutbuf)
  v112:u64 = const() {"value":10}
  v113:u64 = const() {"value":3343204061216075619}
  v114:u64 = const() {"value":29804}
  v115:u64 = const() {"value":0}
  v116:u64 = call(v106,v107,v112,v113,v114,v115) {"function":"qmodulez0_f25"}
  ret(v116)
block b18(v109:mutbuf,v110:mutbuf)
  v117:u64 = const() {"value":0}
  ret(v117)
end
