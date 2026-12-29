fn p0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v2)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":65536}
  v6:bool = compare.lt(v4,v5)
  branch v6 b1(v0,v1,v2) b2(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v13:u64 = const() {"value":4294967293}
  v14:u32 = int.cast(v13) {"mode":"wrap"}
  ret(v14)
block b2(v10:readbuf,v11:mutbuf,v12:mutbuf)
  v15:usize = buffer.len(v10)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":8388608}
  v18:bool = compare.gt(v16,v17)
  branch v18 b3(v10,v11,v12) b4(v10,v11,v12)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf)
  v25:u64 = const() {"value":4294967294}
  v26:u32 = int.cast(v25) {"mode":"wrap"}
  ret(v26)
block b4(v22:readbuf,v23:mutbuf,v24:mutbuf)
  v27:u64 = const() {"value":0}
  v28:u64 = const() {"value":136}
  v29:usize = int.cast(v28) {"mode":"wrap"}
  v30:u64 = buffer.load.u64.le(v24,v29)
  v31:u64 = const() {"value":1}
  v32:bool = compare.eq(v30,v31)
  v33:u64 = select(v32,v31,v27)
  v34:u64 = const() {"value":256}
  v35:usize = int.cast(v27) {"mode":"wrap"}
  v36:usize = int.cast(v34) {"mode":"wrap"}
  v37:u8 = int.cast(v27) {"mode":"wrap"}
  _ = buffer.fill_range(v24,v35,v36,v37)
  _ = buffer.store.u64.le(v24,v29,v33)
  v38:u64 = call(v22) {"function":"modulep0_f22"}
  v39:bool = compare.ne(v38,v27)
  branch v39 b5(v22,v23,v24,v38) b6(v22,v23,v24)
block b5(v40:readbuf,v41:mutbuf,v42:mutbuf,v44:u64)
  v50:u32 = int.cast(v44) {"mode":"wrap"}
  ret(v50)
block b6(v45:readbuf,v46:mutbuf,v47:mutbuf)
  v51:u64 = const() {"value":0}
  v52:u64 = const() {"value":1}
  jump b7(v45,v46,v47,v51,v52)
block b7(v53:readbuf,v54:mutbuf,v55:mutbuf,v58:u64,v59:u64)
  v60:usize = buffer.len(v53)
  v61:u64 = int.cast(v60) {"mode":"wrap"}
  v62:bool = compare.lt(v58,v61)
  branch v62 b10(v53,v54,v55,v58,v59,v58) b9(v53,v54,v55)
block b9(v70:readbuf,v71:mutbuf,v72:mutbuf)
  v336:u64 = const() {"value":48}
  v337:usize = int.cast(v336) {"mode":"wrap"}
  v338:u64 = buffer.load.u64.le(v72,v337)
  v339:u64 = const() {"value":1}
  v340:bool = compare.ne(v338,v339)
  branch v340 b28(v70,v71,v72) b29(v70,v71,v72)
block b10(v77:readbuf,v78:mutbuf,v79:mutbuf,v82:u64,v83:u64,v84:u64)
  v85:usize = buffer.len(v77)
  v86:u64 = int.cast(v85) {"mode":"wrap"}
  v87:bool = compare.lt(v84,v86)
  branch v87 b11(v77,v78,v79,v82,v83,v84) b12(v77,v78,v79,v82,v83,v84,v87)
block b11(v88:readbuf,v89:mutbuf,v90:mutbuf,v93:u64,v94:u64,v95:u64)
  v106:usize = int.cast(v95) {"mode":"wrap"}
  v107:u8 = buffer.load(v88,v106)
  v108:u64 = int.cast(v107) {"mode":"wrap"}
  v109:u64 = const() {"value":10}
  v110:bool = compare.ne(v108,v109)
  jump b12(v88,v89,v90,v93,v94,v95,v110)
block b12(v97:readbuf,v98:mutbuf,v99:mutbuf,v102:u64,v103:u64,v104:u64,v105:bool)
  branch v105 b13(v97,v98,v99,v102,v103,v104) b14(v97,v98,v99,v102,v103,v104)
block b13(v111:readbuf,v112:mutbuf,v113:mutbuf,v116:u64,v117:u64,v118:u64)
  v127:u64 = const() {"value":1}
  v128:u64 = int.add.wrap(v118,v127)
  jump b10(v111,v112,v113,v116,v117,v128)
block b14(v119:readbuf,v120:mutbuf,v121:mutbuf,v124:u64,v125:u64,v126:u64)
  v129:bool = compare.gt(v126,v124)
  branch v129 b15(v119,v120,v121,v124,v125,v126,v126) b16(v119,v120,v121,v124,v125,v126,v126,v129)
block b15(v130:readbuf,v131:mutbuf,v132:mutbuf,v135:u64,v136:u64,v137:u64,v138:u64)
  v150:u64 = const() {"value":1}
  v151:u64 = int.sub.wrap(v138,v150)
  v152:usize = int.cast(v151) {"mode":"wrap"}
  v153:u8 = buffer.load(v130,v152)
  v154:u64 = int.cast(v153) {"mode":"wrap"}
  v155:u64 = const() {"value":13}
  v156:bool = compare.eq(v154,v155)
  jump b16(v130,v131,v132,v135,v136,v137,v138,v156)
block b16(v140:readbuf,v141:mutbuf,v142:mutbuf,v145:u64,v146:u64,v147:u64,v148:u64,v149:bool)
  v157:u64 = const() {"value":1}
  v158:u64 = int.sub.wrap(v148,v157)
  v159:u64 = select(v149,v158,v148)
  v160:u64 = const() {"value":112}
  v161:usize = int.cast(v160) {"mode":"wrap"}
  _ = buffer.store.u64.le(v142,v161,v146)
  v162:u64 = const() {"value":120}
  v163:usize = int.cast(v162) {"mode":"wrap"}
  _ = buffer.store.u64.le(v142,v163,v145)
  v164:u64 = const() {"value":216}
  v165:u64 = const() {"value":0}
  v166:usize = int.cast(v164) {"mode":"wrap"}
  _ = buffer.store.u64.le(v142,v166,v165)
  v167:u64 = call(v140,v141,v142,v145,v159) {"function":"modulep0_f1"}
  v168:bool = compare.ne(v167,v165)
  branch v168 b17(v140,v141,v142,v167) b18(v140,v141,v142,v146,v147)
block b17(v169:readbuf,v170:mutbuf,v171:mutbuf,v178:u64)
  v189:u32 = int.cast(v178) {"mode":"wrap"}
  ret(v189)
block b18(v179:readbuf,v180:mutbuf,v181:mutbuf,v185:u64,v186:u64)
  v190:u64 = const() {"value":8}
  v191:usize = int.cast(v190) {"mode":"wrap"}
  v192:u64 = buffer.load.u64.le(v181,v191)
  v193:u64 = const() {"value":0}
  v194:bool = compare.ne(v192,v193)
  branch v194 b19(v179,v180,v181) b20(v179,v180,v181,v185,v186)
block b19(v195:readbuf,v196:mutbuf,v197:mutbuf)
  v215:u64 = const() {"value":8}
  v216:usize = int.cast(v215) {"mode":"wrap"}
  v217:u64 = buffer.load.u64.le(v197,v216)
  v218:u32 = int.cast(v217) {"mode":"wrap"}
  ret(v218)
block b20(v205:readbuf,v206:mutbuf,v207:mutbuf,v211:u64,v212:u64)
  v219:u64 = const() {"value":16}
  v220:usize = int.cast(v219) {"mode":"wrap"}
  v221:u64 = buffer.load.u64.le(v207,v220)
  v222:u64 = const() {"value":2}
  v223:bool = compare.eq(v221,v222)
  branch v223 b21(v205,v206,v207,v211,v212) b22(v205,v206,v207,v211,v212,v223)
block b21(v224:readbuf,v225:mutbuf,v226:mutbuf,v230:u64,v231:u64)
  v246:u64 = const() {"value":216}
  v247:usize = int.cast(v246) {"mode":"wrap"}
  v248:u64 = buffer.load.u64.le(v226,v247)
  v249:u64 = const() {"value":0}
  v250:bool = compare.ne(v248,v249)
  jump b22(v224,v225,v226,v230,v231,v250)
block b22(v235:readbuf,v236:mutbuf,v237:mutbuf,v241:u64,v242:u64,v245:bool)
  branch v245 b23(v235,v236,v237,v241,v242) b27(v235,v236,v237,v241,v242)
block b23(v251:readbuf,v252:mutbuf,v253:mutbuf,v257:u64,v258:u64)
  v271:u64 = const() {"value":216}
  v272:usize = int.cast(v271) {"mode":"wrap"}
  v273:u64 = buffer.load.u64.le(v253,v272)
  v274:u64 = const() {"value":224}
  v275:usize = int.cast(v274) {"mode":"wrap"}
  v276:u64 = buffer.load.u64.le(v253,v275)
  v277:u64 = int.add.wrap(v276,v273)
  v278:u64 = const() {"value":248}
  v279:usize = int.cast(v278) {"mode":"wrap"}
  v280:u64 = buffer.load.u64.le(v253,v279)
  v281:u64 = const() {"value":1}
  v282:u64 = int.add.wrap(v280,v281)
  v283:u64 = const() {"value":16385}
  v284:bool = compare.gt(v273,v283)
  v285:u64 = const() {"value":1048576}
  v286:bool = compare.gt(v277,v285)
  v287:bool = bool.or(v284,v286)
  v288:u64 = const() {"value":16384}
  v289:bool = compare.ge(v282,v288)
  v290:bool = bool.or(v287,v289)
  branch v290 b25(v251,v252,v253) b26(v251,v252,v253,v257,v258,v277,v282)
block b25(v291:readbuf,v292:mutbuf,v293:mutbuf)
  v317:u64 = const() {"value":4294967294}
  v318:u32 = int.cast(v317) {"mode":"wrap"}
  ret(v318)
block b26(v304:readbuf,v305:mutbuf,v306:mutbuf,v310:u64,v311:u64,v315:u64,v316:u64)
  v319:u64 = const() {"value":224}
  v320:usize = int.cast(v319) {"mode":"wrap"}
  _ = buffer.store.u64.le(v306,v320,v315)
  v321:u64 = const() {"value":248}
  v322:usize = int.cast(v321) {"mode":"wrap"}
  _ = buffer.store.u64.le(v306,v322,v316)
  jump b27(v304,v305,v306,v310,v311)
block b27(v323:readbuf,v324:mutbuf,v325:mutbuf,v329:u64,v330:u64)
  v333:u64 = const() {"value":1}
  v334:u64 = int.add.wrap(v330,v333)
  v335:u64 = int.add.wrap(v329,v333)
  jump b7(v323,v324,v325,v334,v335)
block b28(v341:readbuf,v342:mutbuf,v343:mutbuf)
  v355:u64 = const() {"value":4294967295}
  v356:u32 = int.cast(v355) {"mode":"wrap"}
  ret(v356)
block b29(v348:readbuf,v349:mutbuf,v350:mutbuf)
  v357:u64 = const() {"value":24}
  v358:usize = int.cast(v357) {"mode":"wrap"}
  v359:u64 = buffer.load.u64.le(v350,v358)
  v360:u64 = const() {"value":0}
  v361:bool = compare.eq(v359,v360)
  branch v361 b30(v348,v349,v350) b31(v348,v349,v350)
block b30(v362:readbuf,v363:mutbuf,v364:mutbuf)
  v376:u64 = const() {"value":16}
  v377:u64 = const() {"value":7598807797348049452}
  v378:u64 = const() {"value":9033476732819304047}
  v379:u64 = const() {"value":0}
  v380:u64 = call(v363,v364,v376,v377,v378,v379,v379,v379,v379) {"function":"modulep0_f29"}
  jump b32(v362,v363,v364)
block b31(v369:readbuf,v370:mutbuf,v371:mutbuf)
  v381:u64 = const() {"value":2}
  v382:u64 = const() {"value":32093}
  v383:u64 = const() {"value":0}
  v384:u64 = call(v370,v371,v381,v382,v383,v383,v383,v383,v383) {"function":"modulep0_f29"}
  jump b32(v369,v370,v371)
block b32(v385:readbuf,v386:mutbuf,v387:mutbuf)
  v392:u64 = const() {"value":8}
  v393:usize = int.cast(v392) {"mode":"wrap"}
  v394:u64 = buffer.load.u64.le(v387,v393)
  v395:u64 = const() {"value":0}
  v396:bool = compare.ne(v394,v395)
  branch v396 b33(v385,v386,v387) b34(v385,v386,v387)
block b33(v397:readbuf,v398:mutbuf,v399:mutbuf)
  v411:u64 = const() {"value":8}
  v412:usize = int.cast(v411) {"mode":"wrap"}
  v413:u64 = buffer.load.u64.le(v399,v412)
  v414:u32 = int.cast(v413) {"mode":"wrap"}
  ret(v414)
block b34(v404:readbuf,v405:mutbuf,v406:mutbuf)
  v415:u64 = const() {"value":0}
  v416:usize = int.cast(v415) {"mode":"wrap"}
  v417:u64 = buffer.load.u64.le(v406,v416)
  v418:u32 = int.cast(v417) {"mode":"wrap"}
  ret(v418)
end
fn modulep0_f1(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64)
  v5:u64 = call(v0,v3,v4) {"function":"modulep0_f15"}
  v6:u64 = call(v0,v5,v4) {"function":"modulep0_f16"}
  v7:bool = compare.eq(v5,v6)
  branch v7 b1(v0,v1,v2) b2(v0,v1,v2,v5,v6)
block b1(v8:readbuf,v9:mutbuf,v10:mutbuf)
  v18:u64 = const() {"value":0}
  ret(v18)
block b2(v13:readbuf,v14:mutbuf,v15:mutbuf,v16:u64,v17:u64)
  v19:u64 = const() {"value":48}
  v20:usize = int.cast(v19) {"mode":"wrap"}
  v21:u64 = buffer.load.u64.le(v15,v20)
  v22:u64 = const() {"value":0}
  v23:bool = compare.eq(v21,v22)
  branch v23 b3(v13,v14,v15,v16,v17) b4(v13,v14,v15,v16,v17,v21)
block b3(v24:readbuf,v25:mutbuf,v26:mutbuf,v27:u64,v28:u64)
  v36:usize = int.cast(v27) {"mode":"wrap"}
  v37:u8 = buffer.load(v24,v36)
  v38:u64 = int.cast(v37) {"mode":"wrap"}
  v39:u64 = const() {"value":35}
  v40:bool = compare.eq(v38,v39)
  branch v40 b5(v24,v25,v26) b6(v24,v25,v26,v27,v28)
block b4(v30:readbuf,v31:mutbuf,v32:mutbuf,v33:u64,v34:u64,v35:u64)
  v58:u64 = const() {"value":16}
  v59:usize = int.cast(v58) {"mode":"wrap"}
  v60:u64 = buffer.load.u64.le(v32,v59)
  v61:u64 = const() {"value":2}
  v62:bool = compare.eq(v60,v61)
  branch v62 b7(v30,v31,v32,v33,v34,v35) b11(v30,v31,v32,v33,v34,v35)
block b5(v41:readbuf,v42:mutbuf,v43:mutbuf)
  v53:u64 = const() {"value":56}
  v54:u64 = const() {"value":1}
  v55:usize = int.cast(v53) {"mode":"wrap"}
  _ = buffer.store.u64.le(v43,v55,v54)
  v56:u64 = const() {"value":0}
  ret(v56)
block b6(v47:readbuf,v48:mutbuf,v49:mutbuf,v50:u64,v51:u64)
  v57:u64 = call(v47,v48,v49,v50,v51) {"function":"modulep0_f2"}
  ret(v57)
block b7(v63:readbuf,v64:mutbuf,v65:mutbuf,v66:u64,v67:u64,v68:u64)
  v75:u64 = call(v63,v66,v67) {"function":"modulep0_f26"}
  v76:u64 = call(v63,v66,v75) {"function":"modulep0_f16"}
  v77:bool = compare.eq(v66,v76)
  branch v77 b9(v63,v64,v65) b11(v63,v64,v65,v66,v76,v68)
block b9(v78:readbuf,v79:mutbuf,v80:mutbuf)
  v90:u64 = const() {"value":0}
  ret(v90)
block b11(v91:readbuf,v92:mutbuf,v93:mutbuf,v94:u64,v95:u64,v96:u64)
  v97:u64 = const() {"value":1}
  v98:bool = compare.eq(v96,v97)
  branch v98 b12(v91,v92,v93,v94,v95) b13(v91,v92,v93,v94,v95,v96)
block b12(v99:readbuf,v100:mutbuf,v101:mutbuf,v102:u64,v103:u64)
  v111:u64 = const() {"value":8}
  v112:u64 = const() {"value":2914801418683578469}
  v113:u64 = const() {"value":0}
  v114:u64 = call(v99,v102,v103,v111,v112,v113,v113) {"function":"modulep0_f28"}
  v115:u64 = const() {"value":1}
  v116:bool = compare.eq(v114,v115)
  branch v116 b14(v99,v100,v101,v102,v103) b15(v99,v100,v101,v102,v103)
block b13(v105:readbuf,v106:mutbuf,v107:mutbuf,v108:u64,v109:u64,v110:u64)
  v209:u64 = const() {"value":3}
  v210:u64 = const() {"value":6581861}
  v211:u64 = const() {"value":0}
  v212:u64 = call(v105,v108,v109,v209,v210,v211,v211) {"function":"modulep0_f28"}
  v213:u64 = const() {"value":1}
  v214:bool = compare.eq(v212,v213)
  branch v214 b22(v105,v106,v107,v108,v109,v110) b23(v105,v106,v107,v108,v109,v110,v214)
block b14(v117:readbuf,v118:mutbuf,v119:mutbuf,v120:u64,v121:u64)
  v129:u64 = const() {"value":24}
  v130:usize = int.cast(v129) {"mode":"wrap"}
  v131:u64 = buffer.load.u64.le(v119,v130)
  v132:u64 = const() {"value":0}
  v133:bool = compare.ne(v131,v132)
  branch v133 b17(v117,v118,v119,v120,v121,v133) b16(v117,v118,v119,v120,v121)
block b15(v123:readbuf,v124:mutbuf,v125:mutbuf,v126:u64,v127:u64)
  v208:u64 = call(v123,v124,v125,v126,v127) {"function":"modulep0_f3"}
  ret(v208)
block b16(v134:readbuf,v135:mutbuf,v136:mutbuf,v137:u64,v138:u64)
  v148:u64 = const() {"value":56}
  v149:usize = int.cast(v148) {"mode":"wrap"}
  v150:u64 = buffer.load.u64.le(v136,v149)
  v151:u64 = const() {"value":0}
  v152:bool = compare.ne(v150,v151)
  jump b17(v134,v135,v136,v137,v138,v152)
block b17(v141:readbuf,v142:mutbuf,v143:mutbuf,v144:u64,v145:u64,v147:bool)
  branch v147 b18(v141,v142,v143) b19(v141,v142,v143,v144,v145)
block b18(v153:readbuf,v154:mutbuf,v155:mutbuf)
  v165:u64 = const() {"value":4294967295}
  ret(v165)
block b19(v159:readbuf,v160:mutbuf,v161:mutbuf,v162:u64,v163:u64)
  v166:u64 = const() {"value":7}
  v167:u64 = int.add.wrap(v162,v166)
  v168:u64 = call(v159,v167,v163) {"function":"modulep0_f13"}
  v169:u64 = const() {"value":1}
  v170:u64 = int.add.wrap(v168,v169)
  v171:bool = compare.ne(v170,v163)
  branch v171 b20(v159,v160,v161) b21(v159,v160,v161,v162,v163,v168)
block b20(v172:readbuf,v173:mutbuf,v174:mutbuf)
  v186:u64 = const() {"value":4294967295}
  ret(v186)
block b21(v179:readbuf,v180:mutbuf,v181:mutbuf,v182:u64,v183:u64,v185:u64)
  v187:u64 = const() {"value":11}
  v188:u64 = const() {"value":8390891584591569452}
  v189:u64 = const() {"value":3809907}
  v190:u64 = const() {"value":0}
  v191:u64 = call(v180,v181,v187,v188,v189,v190,v190,v190,v190) {"function":"modulep0_f29"}
  v192:u64 = const() {"value":2}
  v193:u64 = const() {"value":18446744073709551615}
  v194:u64 = const() {"value":1}
  v195:u64 = call(v181,v192,v192,v190,v182,v183,v193,v193,v194) {"function":"modulep0_f21"}
  v196:u64 = const() {"value":8}
  v197:u64 = int.add.wrap(v182,v196)
  v198:u64 = call(v179,v180,v181,v197,v185,v190,v190) {"function":"modulep0_f9"}
  v199:u64 = const() {"value":216}
  v200:u64 = const() {"value":10}
  v201:u64 = const() {"value":232}
  v202:usize = int.cast(v201) {"mode":"wrap"}
  v203:u64 = buffer.load.u64.le(v181,v202)
  v204:u64 = int.add.wrap(v200,v203)
  v205:usize = int.cast(v199) {"mode":"wrap"}
  _ = buffer.store.u64.le(v181,v205,v204)
  v206:u64 = const() {"value":56}
  v207:usize = int.cast(v206) {"mode":"wrap"}
  _ = buffer.store.u64.le(v181,v207,v194)
  ret(v198)
block b22(v215:readbuf,v216:mutbuf,v217:mutbuf,v218:u64,v219:u64,v220:u64)
  v229:u64 = int.sub.wrap(v219,v218)
  v230:u64 = const() {"value":3}
  v231:bool = compare.eq(v229,v230)
  jump b23(v215,v216,v217,v218,v219,v220,v231)
block b23(v222:readbuf,v223:mutbuf,v224:mutbuf,v225:u64,v226:u64,v227:u64,v228:bool)
  branch v228 b24(v222,v223,v224,v227) b25(v222,v223,v224,v225,v226,v227)
block b24(v232:readbuf,v233:mutbuf,v234:mutbuf,v237:u64)
  v244:u64 = const() {"value":4}
  v245:bool = compare.ne(v237,v244)
  branch v245 b26(v232,v233,v234) b27(v232,v233,v234)
block b25(v238:readbuf,v239:mutbuf,v240:mutbuf,v241:u64,v242:u64,v243:u64)
  v269:u64 = const() {"value":5}
  v270:u64 = const() {"value":461229747298}
  v271:u64 = const() {"value":0}
  v272:u64 = call(v238,v241,v242,v269,v270,v271,v271) {"function":"modulep0_f28"}
  v273:u64 = const() {"value":1}
  v274:bool = compare.eq(v272,v273)
  branch v274 b28(v238,v239,v240,v241,v242,v243) b29(v238,v239,v240,v241,v242,v243,v274)
block b26(v246:readbuf,v247:mutbuf,v248:mutbuf)
  v258:u64 = const() {"value":4294967295}
  ret(v258)
block b27(v252:readbuf,v253:mutbuf,v254:mutbuf)
  v259:u64 = const() {"value":2}
  v260:u64 = const() {"value":32093}
  v261:u64 = const() {"value":0}
  v262:u64 = call(v253,v254,v259,v260,v261,v261,v261,v261,v261) {"function":"modulep0_f29"}
  v263:u64 = const() {"value":216}
  v264:u64 = const() {"value":4}
  v265:usize = int.cast(v263) {"mode":"wrap"}
  _ = buffer.store.u64.le(v254,v265,v264)
  v266:u64 = const() {"value":48}
  v267:u64 = const() {"value":1}
  v268:usize = int.cast(v266) {"mode":"wrap"}
  _ = buffer.store.u64.le(v254,v268,v267)
  ret(v261)
block b28(v275:readbuf,v276:mutbuf,v277:mutbuf,v278:u64,v279:u64,v280:u64)
  v289:u64 = const() {"value":5}
  v290:u64 = int.add.wrap(v278,v289)
  v291:u64 = call(v275,v290,v279) {"function":"modulep0_f17"}
  v292:bool = compare.gt(v291,v290)
  jump b29(v275,v276,v277,v278,v279,v280,v292)
block b29(v282:readbuf,v283:mutbuf,v284:mutbuf,v285:u64,v286:u64,v287:u64,v288:bool)
  branch v288 b30(v282,v283,v284,v285,v286) b31(v282,v283,v284,v285,v286,v287)
block b30(v293:readbuf,v294:mutbuf,v295:mutbuf,v296:u64,v297:u64)
  v305:u64 = call(v293,v294,v295,v296,v297) {"function":"modulep0_f4"}
  ret(v305)
block b31(v299:readbuf,v300:mutbuf,v301:mutbuf,v302:u64,v303:u64,v304:u64)
  v306:u64 = const() {"value":3}
  v307:bool = compare.ne(v304,v306)
  branch v307 b32(v299,v300,v301) b33(v299,v300,v301,v302,v303)
block b32(v308:readbuf,v309:mutbuf,v310:mutbuf)
  v320:u64 = const() {"value":4294967295}
  ret(v320)
block b33(v314:readbuf,v315:mutbuf,v316:mutbuf,v317:u64,v318:u64)
  v321:u64 = call(v314,v315,v316,v317,v318) {"function":"modulep0_f5"}
  ret(v321)
end
fn modulep0_f2(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64)
  v5:u64 = const() {"value":0}
  v6:u64 = const() {"value":10}
  v7:u64 = const() {"value":3345456959416527208}
  v8:u64 = const() {"value":12662}
  v9:u64 = call(v0,v3,v4,v6,v7,v8,v5) {"function":"modulep0_f28"}
  v10:u64 = const() {"value":1}
  v11:bool = compare.eq(v9,v10)
  v12:u64 = select(v11,v10,v5)
  v13:u64 = const() {"value":12918}
  v14:u64 = call(v0,v3,v4,v6,v7,v13,v5) {"function":"modulep0_f28"}
  v15:bool = compare.eq(v14,v10)
  v16:u64 = const() {"value":2}
  v17:u64 = select(v15,v16,v12)
  v18:bool = compare.eq(v17,v5)
  branch v18 b2(v0,v1,v2,v3,v4,v17,v18) b1(v0,v1,v2,v3,v4,v17)
block b1(v19:readbuf,v20:mutbuf,v21:mutbuf,v22:u64,v23:u64,v24:u64)
  v33:u64 = const() {"value":10}
  v34:u64 = int.add.wrap(v22,v33)
  v35:bool = compare.ge(v34,v23)
  jump b2(v19,v20,v21,v22,v23,v24,v35)
block b2(v26:readbuf,v27:mutbuf,v28:mutbuf,v29:u64,v30:u64,v31:u64,v32:bool)
  branch v32 b4(v26,v27,v28,v29,v30,v31,v32) b3(v26,v27,v28,v29,v30,v31)
block b3(v36:readbuf,v37:mutbuf,v38:mutbuf,v39:u64,v40:u64,v41:u64)
  v50:u64 = const() {"value":10}
  v51:u64 = int.add.wrap(v39,v50)
  v52:u64 = call(v36,v51,v40) {"function":"modulep0_f17"}
  v53:bool = compare.eq(v52,v51)
  jump b4(v36,v37,v38,v39,v40,v41,v53)
block b4(v43:readbuf,v44:mutbuf,v45:mutbuf,v46:u64,v47:u64,v48:u64,v49:bool)
  branch v49 b5(v43,v44,v45) b6(v43,v44,v45,v46,v47,v48)
block b5(v54:readbuf,v55:mutbuf,v56:mutbuf)
  v66:u64 = const() {"value":4294967295}
  ret(v66)
block b6(v60:readbuf,v61:mutbuf,v62:mutbuf,v63:u64,v64:u64,v65:u64)
  v67:u64 = const() {"value":1}
  v68:bool = compare.eq(v65,v67)
  branch v68 b7(v60,v61,v62,v63,v64,v65) b8(v60,v61,v62,v63,v64,v65,v68)
block b7(v69:readbuf,v70:mutbuf,v71:mutbuf,v72:u64,v73:u64,v74:u64)
  v83:u64 = const() {"value":56}
  v84:usize = int.cast(v83) {"mode":"wrap"}
  v85:u64 = buffer.load.u64.le(v71,v84)
  v86:u64 = const() {"value":0}
  v87:bool = compare.ne(v85,v86)
  jump b8(v69,v70,v71,v72,v73,v74,v87)
block b8(v76:readbuf,v77:mutbuf,v78:mutbuf,v79:u64,v80:u64,v81:u64,v82:bool)
  branch v82 b9(v76,v77,v78) b10(v76,v77,v78,v79,v80,v81)
block b9(v88:readbuf,v89:mutbuf,v90:mutbuf)
  v100:u64 = const() {"value":4294967295}
  ret(v100)
block b10(v94:readbuf,v95:mutbuf,v96:mutbuf,v97:u64,v98:u64,v99:u64)
  v101:u64 = const() {"value":2}
  v102:bool = compare.eq(v99,v101)
  branch v102 b11(v94,v95,v96,v97,v98,v99) b13(v94,v95,v96,v97,v98,v99)
block b11(v103:readbuf,v104:mutbuf,v105:mutbuf,v106:u64,v107:u64,v108:u64)
  v115:u64 = call(v103,v106,v107) {"function":"modulep0_f26"}
  v116:u64 = call(v103,v106,v115) {"function":"modulep0_f16"}
  jump b13(v103,v104,v105,v106,v116,v108)
block b13(v117:readbuf,v118:mutbuf,v119:mutbuf,v120:u64,v121:u64,v122:u64)
  v123:u64 = const() {"value":10}
  v124:u64 = int.add.wrap(v120,v123)
  v125:u64 = call(v117,v124,v121) {"function":"modulep0_f17"}
  v126:u64 = const() {"value":20}
  v127:u64 = int.add.wrap(v125,v126)
  v128:bool = compare.ge(v127,v121)
  branch v128 b15(v117,v118,v119,v121,v122,v125,v128) b14(v117,v118,v119,v121,v122,v125)
block b14(v129:readbuf,v130:mutbuf,v131:mutbuf,v133:u64,v134:u64,v135:u64)
  v145:u64 = const() {"value":19}
  v146:u64 = const() {"value":7595371767660569960}
  v147:u64 = const() {"value":7021788497383009889}
  v148:u64 = const() {"value":7745133}
  v149:u64 = call(v129,v135,v133,v145,v146,v147,v148) {"function":"modulep0_f28"}
  v150:u64 = const() {"value":0}
  v151:bool = compare.eq(v149,v150)
  jump b15(v129,v130,v131,v133,v134,v135,v151)
block b15(v137:readbuf,v138:mutbuf,v139:mutbuf,v141:u64,v142:u64,v143:u64,v144:bool)
  branch v144 b16(v137,v138,v139) b17(v137,v138,v139,v141,v142,v143)
block b16(v152:readbuf,v153:mutbuf,v154:mutbuf)
  v166:u64 = const() {"value":4294967295}
  ret(v166)
block b17(v159:readbuf,v160:mutbuf,v161:mutbuf,v163:u64,v164:u64,v165:u64)
  v167:u64 = const() {"value":19}
  v168:u64 = int.add.wrap(v165,v167)
  v169:usize = int.cast(v168) {"mode":"wrap"}
  v170:u8 = buffer.load(v159,v169)
  v171:u64 = int.cast(v170) {"mode":"wrap"}
  v172:u64 = const() {"value":54}
  v173:bool = compare.lt(v171,v172)
  v174:u64 = const() {"value":57}
  v175:bool = compare.gt(v171,v174)
  v176:bool = bool.or(v173,v175)
  branch v176 b18(v159,v160,v161) b19(v159,v160,v161,v163,v164,v165,v171)
block b18(v177:readbuf,v178:mutbuf,v179:mutbuf)
  v193:u64 = const() {"value":4294967295}
  ret(v193)
block b19(v185:readbuf,v186:mutbuf,v187:mutbuf,v189:u64,v190:u64,v191:u64,v192:u64)
  v194:u64 = const() {"value":20}
  v195:u64 = int.add.wrap(v191,v194)
  v196:u64 = call(v185,v195,v189) {"function":"modulep0_f17"}
  v197:bool = compare.eq(v196,v195)
  branch v197 b21(v185,v186,v187,v189,v190,v191,v192,v196,v197) b20(v185,v186,v187,v189,v190,v191,v192,v196)
block b20(v198:readbuf,v199:mutbuf,v200:mutbuf,v202:u64,v203:u64,v204:u64,v205:u64,v206:u64)
  v218:bool = compare.eq(v206,v202)
  jump b21(v198,v199,v200,v202,v203,v204,v205,v206,v218)
block b21(v208:readbuf,v209:mutbuf,v210:mutbuf,v212:u64,v213:u64,v214:u64,v215:u64,v216:u64,v217:bool)
  branch v217 b23(v208,v209,v210,v212,v213,v214,v215,v216,v217) b22(v208,v209,v210,v212,v213,v214,v215,v216)
block b22(v219:readbuf,v220:mutbuf,v221:mutbuf,v223:u64,v224:u64,v225:u64,v226:u64,v227:u64)
  v239:u64 = call(v219,v227,v223) {"function":"modulep0_f24"}
  v240:bool = compare.ne(v239,v223)
  jump b23(v219,v220,v221,v223,v224,v225,v226,v227,v240)
block b23(v229:readbuf,v230:mutbuf,v231:mutbuf,v233:u64,v234:u64,v235:u64,v236:u64,v237:u64,v238:bool)
  branch v238 b24(v229,v230,v231) b25(v229,v230,v231,v233,v234,v235,v236,v237)
block b24(v241:readbuf,v242:mutbuf,v243:mutbuf)
  v259:u64 = const() {"value":4294967295}
  ret(v259)
block b25(v250:readbuf,v251:mutbuf,v252:mutbuf,v254:u64,v255:u64,v256:u64,v257:u64,v258:u64)
  v260:u64 = const() {"value":11}
  v261:u64 = const() {"value":7020378893159965307}
  v262:u64 = const() {"value":2243106}
  v263:u64 = const() {"value":0}
  v264:u64 = call(v251,v252,v260,v261,v262,v263,v263,v263,v263) {"function":"modulep0_f29"}
  v265:u64 = const() {"value":20}
  v266:u64 = int.add.wrap(v256,v265)
  v267:u64 = call(v250,v251,v252,v256,v266) {"function":"modulep0_f19"}
  v268:u64 = const() {"value":12}
  v269:u64 = const() {"value":7815263158106467362}
  v270:u64 = const() {"value":574235237}
  v271:u64 = call(v251,v252,v268,v269,v270,v263,v263,v263,v263) {"function":"modulep0_f29"}
  v272:u64 = call(v250,v251,v252,v258,v254) {"function":"modulep0_f19"}
  v273:u64 = const() {"value":34}
  v274:u64 = call(v251,v252,v273) {"function":"modulep0_f20"}
  v275:u64 = const() {"value":16}
  v276:usize = int.cast(v275) {"mode":"wrap"}
  _ = buffer.store.u64.le(v252,v276,v255)
  v277:u64 = const() {"value":48}
  v278:u64 = const() {"value":1}
  v279:usize = int.cast(v277) {"mode":"wrap"}
  _ = buffer.store.u64.le(v252,v279,v278)
  v280:u64 = const() {"value":56}
  v281:usize = int.cast(v280) {"mode":"wrap"}
  _ = buffer.store.u64.le(v252,v281,v263)
  v282:u64 = const() {"value":128}
  v283:usize = int.cast(v282) {"mode":"wrap"}
  _ = buffer.store.u64.le(v252,v283,v257)
  v284:u64 = const() {"value":216}
  v285:u64 = const() {"value":33}
  v286:u64 = int.add.wrap(v285,v254)
  v287:u64 = int.sub.wrap(v286,v258)
  v288:usize = int.cast(v284) {"mode":"wrap"}
  _ = buffer.store.u64.le(v252,v288,v287)
  v289:u64 = call(v252,v278,v278,v263,v258,v254,v258,v254,v263) {"function":"modulep0_f21"}
  ret(v263)
end
fn modulep0_f3(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64)
  v5:u64 = const() {"value":2}
  v6:u64 = const() {"value":28262}
  v7:u64 = const() {"value":0}
  v8:u64 = call(v0,v3,v4,v5,v6,v7,v7) {"function":"modulep0_f28"}
  v9:bool = compare.eq(v8,v7)
  branch v9 b2(v0,v1,v2,v3,v4,v9) b1(v0,v1,v2,v3,v4)
block b1(v10:readbuf,v11:mutbuf,v12:mutbuf,v13:u64,v14:u64)
  v22:u64 = const() {"value":2}
  v23:u64 = int.add.wrap(v13,v22)
  v24:u64 = call(v10,v23,v14) {"function":"modulep0_f17"}
  v25:bool = compare.eq(v24,v23)
  jump b2(v10,v11,v12,v13,v14,v25)
block b2(v16:readbuf,v17:mutbuf,v18:mutbuf,v19:u64,v20:u64,v21:bool)
  branch v21 b3(v16,v17,v18) b4(v16,v17,v18,v19,v20)
block b3(v26:readbuf,v27:mutbuf,v28:mutbuf)
  v36:u64 = const() {"value":4294967295}
  ret(v36)
block b4(v31:readbuf,v32:mutbuf,v33:mutbuf,v34:u64,v35:u64)
  v37:u64 = const() {"value":24}
  v38:usize = int.cast(v37) {"mode":"wrap"}
  v39:u64 = buffer.load.u64.le(v33,v38)
  v40:u64 = const() {"value":1024}
  v41:bool = compare.ge(v39,v40)
  branch v41 b5(v31,v32,v33) b6(v31,v32,v33,v34,v35,v39)
block b5(v42:readbuf,v43:mutbuf,v44:mutbuf)
  v54:u64 = const() {"value":4294967294}
  ret(v54)
block b6(v48:readbuf,v49:mutbuf,v50:mutbuf,v51:u64,v52:u64,v53:u64)
  v55:u64 = const() {"value":2}
  v56:u64 = int.add.wrap(v51,v55)
  v57:u64 = call(v48,v56,v52) {"function":"modulep0_f17"}
  v58:u64 = call(v48,v57,v52) {"function":"modulep0_f24"}
  v59:u64 = call(v48,v58,v52) {"function":"modulep0_f13"}
  v60:bool = compare.eq(v58,v57)
  v61:u64 = const() {"value":18446744073709551615}
  v62:bool = compare.eq(v59,v61)
  v63:bool = bool.or(v60,v62)
  branch v63 b7(v48,v49,v50) b8(v48,v49,v50,v51,v52,v53,v57,v58,v59)
block b7(v64:readbuf,v65:mutbuf,v66:mutbuf)
  v82:u64 = const() {"value":4294967295}
  ret(v82)
block b8(v73:readbuf,v74:mutbuf,v75:mutbuf,v76:u64,v77:u64,v78:u64,v79:u64,v80:u64,v81:u64)
  v83:u64 = const() {"value":24}
  v84:u64 = const() {"value":1}
  v85:u64 = int.add.wrap(v78,v84)
  v86:usize = int.cast(v83) {"mode":"wrap"}
  _ = buffer.store.u64.le(v75,v86,v85)
  v87:u64 = const() {"value":48}
  v88:u64 = const() {"value":2}
  v89:usize = int.cast(v87) {"mode":"wrap"}
  _ = buffer.store.u64.le(v75,v89,v88)
  v90:u64 = const() {"value":96}
  v91:u64 = const() {"value":0}
  v92:usize = int.cast(v90) {"mode":"wrap"}
  _ = buffer.store.u64.le(v75,v92,v91)
  v93:u64 = const() {"value":160}
  v94:usize = int.cast(v93) {"mode":"wrap"}
  _ = buffer.store.u64.le(v75,v94,v79)
  v95:u64 = const() {"value":168}
  v96:usize = int.cast(v95) {"mode":"wrap"}
  _ = buffer.store.u64.le(v75,v96,v80)
  v97:u64 = const() {"value":216}
  v98:u64 = const() {"value":30}
  v99:u64 = int.add.wrap(v98,v80)
  v100:u64 = int.sub.wrap(v99,v79)
  v101:usize = int.cast(v97) {"mode":"wrap"}
  _ = buffer.store.u64.le(v75,v101,v100)
  v102:u64 = const() {"value":3}
  v103:u64 = const() {"value":18446744073709551615}
  v104:u64 = call(v75,v102,v102,v91,v76,v77,v103,v103,v84) {"function":"modulep0_f21"}
  v105:bool = compare.eq(v78,v91)
  branch v105 b9(v73,v74,v75,v77,v79,v80,v81) b10(v73,v74,v75,v77,v79,v80,v81)
block b9(v106:readbuf,v107:mutbuf,v108:mutbuf,v110:u64,v112:u64,v113:u64,v114:u64)
  v124:u64 = const() {"value":14}
  v125:u64 = const() {"value":7598807797348049452}
  v126:u64 = const() {"value":100305244221039}
  v127:u64 = const() {"value":0}
  v128:u64 = call(v107,v108,v124,v125,v126,v127,v127,v127,v127) {"function":"modulep0_f29"}
  jump b11(v106,v107,v108,v110,v112,v113,v114)
block b10(v115:readbuf,v116:mutbuf,v117:mutbuf,v119:u64,v121:u64,v122:u64,v123:u64)
  v129:u64 = const() {"value":44}
  v130:u64 = call(v116,v117,v129) {"function":"modulep0_f20"}
  jump b11(v115,v116,v117,v119,v121,v122,v123)
block b11(v131:readbuf,v132:mutbuf,v133:mutbuf,v135:u64,v137:u64,v138:u64,v139:u64)
  v140:u64 = const() {"value":9}
  v141:u64 = const() {"value":4189022123868430971}
  v142:u64 = const() {"value":34}
  v143:u64 = const() {"value":0}
  v144:u64 = call(v132,v133,v140,v141,v142,v143,v143,v143,v143) {"function":"modulep0_f29"}
  v145:u64 = call(v131,v132,v133,v137,v138) {"function":"modulep0_f19"}
  v146:u64 = const() {"value":11}
  v147:u64 = const() {"value":7881706585693760546}
  v148:u64 = const() {"value":3809907}
  v149:u64 = call(v132,v133,v146,v147,v148,v143,v143,v143,v143) {"function":"modulep0_f29"}
  v150:u64 = const() {"value":1}
  v151:u64 = int.add.wrap(v138,v150)
  v152:u64 = call(v131,v132,v133,v151,v139,v150,v146) {"function":"modulep0_f9"}
  v153:u64 = const() {"value":216}
  v154:usize = int.cast(v153) {"mode":"wrap"}
  v155:u64 = buffer.load.u64.le(v133,v154)
  v156:u64 = const() {"value":232}
  v157:usize = int.cast(v156) {"mode":"wrap"}
  v158:u64 = buffer.load.u64.le(v133,v157)
  v159:u64 = int.add.wrap(v155,v158)
  _ = buffer.store.u64.le(v133,v154,v159)
  v160:bool = compare.ne(v152,v143)
  branch v160 b12(v131,v132,v133,v152) b13(v131,v132,v133,v135,v138,v139)
block b12(v161:readbuf,v162:mutbuf,v163:mutbuf,v170:u64)
  ret(v170)
block b13(v171:readbuf,v172:mutbuf,v173:mutbuf,v175:u64,v178:u64,v179:u64)
  v181:u64 = const() {"value":64}
  v182:u64 = const() {"value":1}
  v183:u64 = int.add.wrap(v178,v182)
  v184:usize = int.cast(v181) {"mode":"wrap"}
  _ = buffer.store.u64.le(v173,v184,v183)
  v185:u64 = const() {"value":72}
  v186:usize = int.cast(v185) {"mode":"wrap"}
  _ = buffer.store.u64.le(v173,v186,v179)
  v187:u64 = int.add.wrap(v179,v182)
  v188:u64 = call(v171,v187,v175) {"function":"modulep0_f17"}
  v189:u64 = const() {"value":2}
  v190:u64 = const() {"value":15917}
  v191:u64 = const() {"value":0}
  v192:u64 = call(v171,v188,v175,v189,v190,v191,v191) {"function":"modulep0_f28"}
  v193:bool = compare.eq(v192,v191)
  branch v193 b14(v171,v172,v173) b15(v171,v172,v173,v175,v188)
block b14(v194:readbuf,v195:mutbuf,v196:mutbuf)
  v216:u64 = const() {"value":4294967295}
  ret(v216)
block b15(v205:readbuf,v206:mutbuf,v207:mutbuf,v209:u64,v215:u64)
  v217:u64 = const() {"value":2}
  v218:u64 = int.add.wrap(v215,v217)
  v219:u64 = call(v205,v218,v209) {"function":"modulep0_f17"}
  v220:u64 = call(v205,v219,v209) {"function":"modulep0_f13"}
  v221:u64 = const() {"value":18446744073709551615}
  v222:bool = compare.eq(v220,v221)
  branch v222 b16(v205,v206,v207) b17(v205,v206,v207,v209,v219,v220)
block b16(v223:readbuf,v224:mutbuf,v225:mutbuf)
  v245:u64 = const() {"value":4294967295}
  ret(v245)
block b17(v234:readbuf,v235:mutbuf,v236:mutbuf,v238:u64,v241:u64,v242:u64)
  v246:u64 = const() {"value":11}
  v247:u64 = const() {"value":7958552634295722540}
  v248:u64 = const() {"value":3809907}
  v249:u64 = const() {"value":0}
  v250:u64 = call(v235,v236,v246,v247,v248,v249,v249,v249,v249) {"function":"modulep0_f29"}
  v251:u64 = const() {"value":1}
  v252:u64 = int.add.wrap(v241,v251)
  v253:u64 = call(v234,v235,v236,v252,v242,v249,v249) {"function":"modulep0_f9"}
  v254:u64 = const() {"value":216}
  v255:usize = int.cast(v254) {"mode":"wrap"}
  v256:u64 = buffer.load.u64.le(v236,v255)
  v257:u64 = const() {"value":232}
  v258:usize = int.cast(v257) {"mode":"wrap"}
  v259:u64 = buffer.load.u64.le(v236,v258)
  v260:u64 = int.add.wrap(v256,v259)
  _ = buffer.store.u64.le(v236,v255,v260)
  v261:bool = compare.ne(v253,v249)
  branch v261 b18(v234,v235,v236,v253) b19(v234,v235,v236,v238,v242)
block b18(v262:readbuf,v263:mutbuf,v264:mutbuf,v271:u64)
  ret(v271)
block b19(v273:readbuf,v274:mutbuf,v275:mutbuf,v277:u64,v281:u64)
  v284:u64 = const() {"value":1}
  v285:u64 = int.add.wrap(v281,v284)
  v286:u64 = call(v273,v285,v277) {"function":"modulep0_f17"}
  v287:bool = compare.eq(v286,v285)
  branch v287 b21(v273,v274,v275,v277,v286,v287) b20(v273,v274,v275,v277,v286)
block b20(v288:readbuf,v289:mutbuf,v290:mutbuf,v292:u64,v298:u64)
  v312:u64 = const() {"value":8}
  v313:u64 = const() {"value":2914801354090636901}
  v314:u64 = const() {"value":0}
  v315:u64 = call(v288,v298,v292,v312,v313,v314,v314) {"function":"modulep0_f28"}
  v316:bool = compare.eq(v315,v314)
  jump b21(v288,v289,v290,v292,v298,v316)
block b21(v300:readbuf,v301:mutbuf,v302:mutbuf,v304:u64,v310:u64,v311:bool)
  branch v311 b22(v300,v301,v302) b23(v300,v301,v302,v304,v310)
block b22(v317:readbuf,v318:mutbuf,v319:mutbuf)
  v339:u64 = const() {"value":4294967295}
  ret(v339)
block b23(v328:readbuf,v329:mutbuf,v330:mutbuf,v332:u64,v338:u64)
  v340:u64 = const() {"value":7}
  v341:u64 = int.add.wrap(v338,v340)
  v342:u64 = call(v328,v341,v332) {"function":"modulep0_f13"}
  v343:u64 = const() {"value":18446744073709551615}
  v344:bool = compare.eq(v342,v343)
  branch v344 b24(v328,v329,v330) b25(v328,v329,v330,v332,v341,v342)
block b24(v345:readbuf,v346:mutbuf,v347:mutbuf)
  v367:u64 = const() {"value":4294967295}
  ret(v367)
block b25(v356:readbuf,v357:mutbuf,v358:mutbuf,v360:u64,v363:u64,v364:u64)
  v368:u64 = const() {"value":11}
  v369:u64 = const() {"value":8386658421572969004}
  v370:u64 = const() {"value":3809907}
  v371:u64 = const() {"value":0}
  v372:u64 = call(v357,v358,v368,v369,v370,v371,v371,v371,v371) {"function":"modulep0_f29"}
  v373:u64 = const() {"value":1}
  v374:u64 = int.add.wrap(v363,v373)
  v375:u64 = call(v356,v357,v358,v374,v364,v371,v371) {"function":"modulep0_f9"}
  v376:u64 = const() {"value":216}
  v377:usize = int.cast(v376) {"mode":"wrap"}
  v378:u64 = buffer.load.u64.le(v358,v377)
  v379:u64 = const() {"value":232}
  v380:usize = int.cast(v379) {"mode":"wrap"}
  v381:u64 = buffer.load.u64.le(v358,v380)
  v382:u64 = int.add.wrap(v378,v381)
  _ = buffer.store.u64.le(v358,v377,v382)
  v383:bool = compare.ne(v375,v371)
  branch v383 b26(v356,v357,v358,v375) b27(v356,v357,v358,v360,v364)
block b26(v384:readbuf,v385:mutbuf,v386:mutbuf,v393:u64)
  ret(v393)
block b27(v395:readbuf,v396:mutbuf,v397:mutbuf,v399:u64,v403:u64)
  v406:u64 = const() {"value":1}
  v407:u64 = int.add.wrap(v403,v406)
  v408:u64 = call(v395,v407,v399) {"function":"modulep0_f17"}
  v409:bool = compare.eq(v408,v407)
  branch v409 b29(v395,v396,v397,v399,v408,v409) b28(v395,v396,v397,v399,v408)
block b28(v410:readbuf,v411:mutbuf,v412:mutbuf,v414:u64,v420:u64)
  v434:u64 = const() {"value":6}
  v435:u64 = const() {"value":44502076386917}
  v436:u64 = const() {"value":0}
  v437:u64 = call(v410,v420,v414,v434,v435,v436,v436) {"function":"modulep0_f28"}
  v438:bool = compare.eq(v437,v436)
  jump b29(v410,v411,v412,v414,v420,v438)
block b29(v422:readbuf,v423:mutbuf,v424:mutbuf,v426:u64,v432:u64,v433:bool)
  branch v433 b30(v422,v423,v424) b31(v422,v423,v424,v426,v432)
block b30(v439:readbuf,v440:mutbuf,v441:mutbuf)
  v461:u64 = const() {"value":4294967295}
  ret(v461)
block b31(v450:readbuf,v451:mutbuf,v452:mutbuf,v454:u64,v460:u64)
  v462:u64 = const() {"value":6}
  v463:u64 = int.add.wrap(v460,v462)
  v464:u64 = call(v450,v463,v454) {"function":"modulep0_f24"}
  v465:bool = compare.eq(v464,v463)
  branch v465 b33(v450,v451,v452,v454,v463,v464,v465) b32(v450,v451,v452,v454,v463,v464)
block b32(v466:readbuf,v467:mutbuf,v468:mutbuf,v470:u64,v472:u64,v474:u64)
  v490:bool = compare.ge(v474,v470)
  jump b33(v466,v467,v468,v470,v472,v474,v490)
block b33(v478:readbuf,v479:mutbuf,v480:mutbuf,v482:u64,v484:u64,v486:u64,v489:bool)
  branch v489 b35(v478,v479,v480,v482,v484,v486,v489) b34(v478,v479,v480,v482,v484,v486)
block b34(v491:readbuf,v492:mutbuf,v493:mutbuf,v495:u64,v497:u64,v499:u64)
  v515:usize = int.cast(v499) {"mode":"wrap"}
  v516:u8 = buffer.load(v491,v515)
  v517:u64 = int.cast(v516) {"mode":"wrap"}
  v518:u64 = const() {"value":41}
  v519:bool = compare.ne(v517,v518)
  jump b35(v491,v492,v493,v495,v497,v499,v519)
block b35(v503:readbuf,v504:mutbuf,v505:mutbuf,v507:u64,v509:u64,v511:u64,v514:bool)
  branch v514 b36(v503,v504,v505) b37(v503,v504,v505,v507,v509,v511)
block b36(v520:readbuf,v521:mutbuf,v522:mutbuf)
  v542:u64 = const() {"value":4294967295}
  ret(v542)
block b37(v531:readbuf,v532:mutbuf,v533:mutbuf,v535:u64,v537:u64,v539:u64)
  v543:u64 = const() {"value":10}
  v544:u64 = const() {"value":2484142513865433644}
  v545:u64 = const() {"value":8762}
  v546:u64 = const() {"value":0}
  v547:u64 = call(v532,v533,v543,v544,v545,v546,v546,v546,v546) {"function":"modulep0_f29"}
  v548:u64 = call(v531,v532,v533,v537,v539) {"function":"modulep0_f19"}
  v549:u64 = const() {"value":34}
  v550:u64 = call(v532,v533,v549) {"function":"modulep0_f20"}
  v551:u64 = const() {"value":80}
  v552:usize = int.cast(v551) {"mode":"wrap"}
  _ = buffer.store.u64.le(v533,v552,v537)
  v553:u64 = const() {"value":88}
  v554:usize = int.cast(v553) {"mode":"wrap"}
  _ = buffer.store.u64.le(v533,v554,v539)
  v555:u64 = const() {"value":216}
  v556:usize = int.cast(v555) {"mode":"wrap"}
  v557:u64 = buffer.load.u64.le(v533,v556)
  v558:u64 = int.add.wrap(v557,v539)
  v559:u64 = int.sub.wrap(v558,v537)
  _ = buffer.store.u64.le(v533,v556,v559)
  v560:u64 = const() {"value":1}
  v561:u64 = int.add.wrap(v539,v560)
  v562:u64 = call(v531,v561,v535) {"function":"modulep0_f17"}
  v563:bool = compare.ne(v562,v535)
  branch v563 b38(v531,v532,v533,v535,v539,v562) b52(v531,v532,v533)
block b38(v564:readbuf,v565:mutbuf,v566:mutbuf,v568:u64,v572:u64,v574:u64)
  v586:u64 = const() {"value":1}
  v587:u64 = int.add.wrap(v572,v586)
  v588:bool = compare.eq(v574,v587)
  branch v588 b41(v564,v565,v566,v568,v574,v588) b40(v564,v565,v566,v568,v574)
block b40(v589:readbuf,v590:mutbuf,v591:mutbuf,v593:u64,v599:u64)
  v613:u64 = const() {"value":13}
  v614:u64 = const() {"value":7809081716759618930}
  v615:u64 = const() {"value":173735305583}
  v616:u64 = const() {"value":0}
  v617:u64 = call(v589,v599,v593,v613,v614,v615,v616) {"function":"modulep0_f28"}
  v618:bool = compare.eq(v617,v616)
  jump b41(v589,v590,v591,v593,v599,v618)
block b41(v601:readbuf,v602:mutbuf,v603:mutbuf,v605:u64,v611:u64,v612:bool)
  branch v612 b43(v601,v602,v603,v605,v611,v612) b42(v601,v602,v603,v605,v611)
block b42(v619:readbuf,v620:mutbuf,v621:mutbuf,v623:u64,v629:u64)
  v643:u64 = const() {"value":128}
  v644:usize = int.cast(v643) {"mode":"wrap"}
  v645:u64 = buffer.load.u64.le(v621,v644)
  v646:u64 = const() {"value":56}
  v647:bool = compare.lt(v645,v646)
  jump b43(v619,v620,v621,v623,v629,v647)
block b43(v631:readbuf,v632:mutbuf,v633:mutbuf,v635:u64,v641:u64,v642:bool)
  branch v642 b44(v631,v632,v633) b45(v631,v632,v633,v635,v641)
block b44(v648:readbuf,v649:mutbuf,v650:mutbuf)
  v670:u64 = const() {"value":4294967295}
  ret(v670)
block b45(v659:readbuf,v660:mutbuf,v661:mutbuf,v663:u64,v669:u64)
  v671:u64 = const() {"value":12}
  v672:u64 = int.add.wrap(v669,v671)
  v673:u64 = call(v659,v672,v663) {"function":"modulep0_f13"}
  v674:u64 = const() {"value":1}
  v675:u64 = int.add.wrap(v673,v674)
  v676:bool = compare.ne(v675,v663)
  branch v676 b46(v659,v660,v661) b47(v659,v660,v661,v673,v669)
block b46(v677:readbuf,v678:mutbuf,v679:mutbuf)
  v699:u64 = const() {"value":4294967295}
  ret(v699)
block b47(v688:readbuf,v689:mutbuf,v690:mutbuf,v696:u64,v698:u64)
  v700:u64 = const() {"value":13}
  v701:u64 = int.add.wrap(v698,v700)
  v702:u64 = const() {"value":257}
  v703:u64 = const() {"value":2}
  v704:u64 = call(v688,v690,v701,v696,v702,v703) {"function":"modulep0_f11"}
  v705:u64 = const() {"value":0}
  v706:bool = compare.ne(v704,v705)
  branch v706 b48(v688,v689,v690,v704) b49(v688,v689,v690,v696,v698)
block b48(v707:readbuf,v708:mutbuf,v709:mutbuf,v716:u64)
  ret(v716)
block b49(v718:readbuf,v719:mutbuf,v720:mutbuf,v726:u64,v728:u64)
  v729:u64 = const() {"value":13}
  v730:u64 = int.add.wrap(v728,v729)
  v731:u64 = call(v718,v720,v730,v726) {"function":"modulep0_f10"}
  v732:u64 = const() {"value":0}
  v733:bool = compare.eq(v731,v732)
  branch v733 b50(v718,v719,v720) b51(v718,v719,v720,v726,v728)
block b50(v734:readbuf,v735:mutbuf,v736:mutbuf)
  v756:u64 = const() {"value":4294967295}
  ret(v756)
block b51(v745:readbuf,v746:mutbuf,v747:mutbuf,v753:u64,v755:u64)
  v757:u64 = const() {"value":16}
  v758:u64 = const() {"value":7958552634295722540}
  v759:u64 = const() {"value":4189037521326271583}
  v760:u64 = const() {"value":0}
  v761:u64 = call(v746,v747,v757,v758,v759,v760,v760,v760,v760) {"function":"modulep0_f29"}
  v762:u64 = const() {"value":13}
  v763:u64 = int.add.wrap(v755,v762)
  v764:u64 = call(v745,v746,v747,v763,v753) {"function":"modulep0_f19"}
  v765:u64 = const() {"value":216}
  v766:usize = int.cast(v765) {"mode":"wrap"}
  v767:u64 = buffer.load.u64.le(v747,v766)
  v768:u64 = const() {"value":15}
  v769:u64 = int.add.wrap(v767,v768)
  v770:u64 = call(v745,v763,v753) {"function":"modulep0_f12"}
  v771:u64 = int.add.wrap(v769,v770)
  _ = buffer.store.u64.le(v747,v766,v771)
  jump b52(v745,v746,v747)
block b52(v772:readbuf,v773:mutbuf,v774:mutbuf)
  v783:u64 = const() {"value":11}
  v784:u64 = const() {"value":8316850467080643116}
  v785:u64 = const() {"value":5978658}
  v786:u64 = const() {"value":0}
  v787:u64 = call(v773,v774,v783,v784,v785,v786,v786,v786,v786) {"function":"modulep0_f29"}
  ret(v786)
end
fn modulep0_f4(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64)
  v5:u64 = const() {"value":48}
  v6:usize = int.cast(v5) {"mode":"wrap"}
  v7:u64 = buffer.load.u64.le(v2,v6)
  v8:u64 = const() {"value":3}
  v9:bool = compare.eq(v7,v8)
  branch v9 b1(v0,v1,v2) b2(v0,v1,v2,v3,v4)
block b1(v10:readbuf,v11:mutbuf,v12:mutbuf)
  v20:u64 = const() {"value":4294967295}
  ret(v20)
block b2(v15:readbuf,v16:mutbuf,v17:mutbuf,v18:u64,v19:u64)
  v21:u64 = const() {"value":32}
  v22:usize = int.cast(v21) {"mode":"wrap"}
  v23:u64 = buffer.load.u64.le(v17,v22)
  v24:u64 = const() {"value":12288}
  v25:bool = compare.ge(v23,v24)
  branch v25 b3(v15,v16,v17) b4(v15,v16,v17,v18,v19,v23)
block b3(v26:readbuf,v27:mutbuf,v28:mutbuf)
  v38:u64 = const() {"value":4294967294}
  ret(v38)
block b4(v32:readbuf,v33:mutbuf,v34:mutbuf,v35:u64,v36:u64,v37:u64)
  v39:u64 = const() {"value":5}
  v40:u64 = int.add.wrap(v35,v39)
  v41:u64 = call(v32,v40,v36) {"function":"modulep0_f17"}
  v42:u64 = call(v32,v41,v36) {"function":"modulep0_f24"}
  v43:u64 = call(v32,v42,v36) {"function":"modulep0_f13"}
  v44:bool = compare.eq(v42,v41)
  v45:u64 = const() {"value":1}
  v46:u64 = int.add.wrap(v43,v45)
  v47:bool = compare.ne(v46,v36)
  v48:bool = bool.or(v44,v47)
  branch v48 b5(v32,v33,v34) b6(v32,v33,v34,v35,v36,v37,v41,v42,v43)
block b5(v49:readbuf,v50:mutbuf,v51:mutbuf)
  v67:u64 = const() {"value":4294967295}
  ret(v67)
block b6(v58:readbuf,v59:mutbuf,v60:mutbuf,v61:u64,v62:u64,v63:u64,v64:u64,v65:u64,v66:u64)
  v68:u64 = const() {"value":96}
  v69:usize = int.cast(v68) {"mode":"wrap"}
  v70:u64 = buffer.load.u64.le(v60,v69)
  v71:u64 = const() {"value":0}
  v72:bool = compare.ne(v70,v71)
  branch v72 b7(v58,v59,v60,v61,v62,v63,v64,v65,v66) b9(v58,v59,v60,v61,v62,v63,v64,v65,v66)
block b7(v73:readbuf,v74:mutbuf,v75:mutbuf,v76:u64,v77:u64,v78:u64,v79:u64,v80:u64,v81:u64)
  v91:u64 = const() {"value":44}
  v92:u64 = call(v74,v75,v91) {"function":"modulep0_f20"}
  jump b9(v73,v74,v75,v76,v77,v78,v79,v80,v81)
block b9(v93:readbuf,v94:mutbuf,v95:mutbuf,v96:u64,v97:u64,v98:u64,v99:u64,v100:u64,v101:u64)
  v102:u64 = const() {"value":96}
  v103:usize = int.cast(v102) {"mode":"wrap"}
  v104:u64 = buffer.load.u64.le(v95,v103)
  v105:u64 = const() {"value":1}
  v106:u64 = int.add.wrap(v104,v105)
  _ = buffer.store.u64.le(v95,v103,v106)
  v107:u64 = const() {"value":48}
  v108:u64 = const() {"value":3}
  v109:usize = int.cast(v107) {"mode":"wrap"}
  _ = buffer.store.u64.le(v95,v109,v108)
  v110:u64 = const() {"value":176}
  v111:usize = int.cast(v110) {"mode":"wrap"}
  _ = buffer.store.u64.le(v95,v111,v99)
  v112:u64 = const() {"value":184}
  v113:usize = int.cast(v112) {"mode":"wrap"}
  _ = buffer.store.u64.le(v95,v113,v100)
  v114:u64 = const() {"value":216}
  v115:u64 = const() {"value":9}
  v116:u64 = int.add.wrap(v115,v100)
  v117:u64 = int.sub.wrap(v116,v99)
  v118:usize = int.cast(v114) {"mode":"wrap"}
  _ = buffer.store.u64.le(v95,v118,v117)
  v119:u64 = const() {"value":4}
  v120:u64 = const() {"value":0}
  v121:u64 = const() {"value":18446744073709551615}
  v122:u64 = call(v95,v119,v119,v120,v96,v97,v121,v121,v105) {"function":"modulep0_f21"}
  v123:u64 = const() {"value":7}
  v124:u64 = const() {"value":9634068596073083}
  v125:u64 = call(v94,v95,v123,v124,v120,v120,v120,v120,v120) {"function":"modulep0_f29"}
  v126:u64 = call(v93,v94,v95,v99,v100) {"function":"modulep0_f19"}
  v127:u64 = const() {"value":11}
  v128:u64 = const() {"value":7881706585693760546}
  v129:u64 = const() {"value":3809907}
  v130:u64 = call(v94,v95,v127,v128,v129,v120,v120,v120,v120) {"function":"modulep0_f29"}
  v131:u64 = int.add.wrap(v100,v105)
  v132:u64 = call(v93,v131,v101) {"function":"modulep0_f17"}
  v133:bool = compare.lt(v132,v101)
  branch v133 b10(v93,v94,v95,v98,v99,v100,v101,v132) b11(v93,v94,v95,v98,v99,v100,v101,v132,v133)
block b10(v134:readbuf,v135:mutbuf,v136:mutbuf,v139:u64,v140:u64,v141:u64,v142:u64,v143:u64)
  v158:usize = int.cast(v143) {"mode":"wrap"}
  v159:u8 = buffer.load(v134,v158)
  v160:u64 = int.cast(v159) {"mode":"wrap"}
  v161:u64 = const() {"value":42}
  v162:bool = compare.eq(v160,v161)
  jump b11(v134,v135,v136,v139,v140,v141,v142,v143,v162)
block b11(v146:readbuf,v147:mutbuf,v148:mutbuf,v151:u64,v152:u64,v153:u64,v154:u64,v155:u64,v157:bool)
  branch v157 b12(v146,v147,v148,v151,v152,v153,v154,v155) b13(v146,v147,v148,v151,v152,v153,v154,v157)
block b12(v163:readbuf,v164:mutbuf,v165:mutbuf,v168:u64,v169:u64,v170:u64,v171:u64,v172:u64)
  v187:u64 = const() {"value":1}
  v188:u64 = int.add.wrap(v172,v187)
  v189:u64 = call(v163,v188,v171) {"function":"modulep0_f17"}
  v190:bool = compare.eq(v189,v171)
  jump b13(v163,v164,v165,v168,v169,v170,v171,v190)
block b13(v175:readbuf,v176:mutbuf,v177:mutbuf,v180:u64,v181:u64,v182:u64,v183:u64,v186:bool)
  branch v186 b14(v175,v176,v177,v180,v181,v182,v183) b15(v175,v176,v177,v180,v182,v183)
block b14(v191:readbuf,v192:mutbuf,v193:mutbuf,v196:u64,v197:u64,v198:u64,v199:u64)
  v213:u64 = const() {"value":16}
  v214:usize = int.cast(v213) {"mode":"wrap"}
  v215:u64 = buffer.load.u64.le(v193,v214)
  v216:u64 = const() {"value":2}
  v217:bool = compare.ne(v215,v216)
  branch v217 b17(v191,v192,v193,v196,v198,v199,v217) b16(v191,v192,v193,v196,v197,v198,v199)
block b15(v202:readbuf,v203:mutbuf,v204:mutbuf,v207:u64,v209:u64,v210:u64)
  v288:u64 = const() {"value":1}
  v289:u64 = int.add.wrap(v209,v288)
  v290:u64 = const() {"value":12}
  v291:u64 = call(v202,v203,v204,v289,v210,v288,v290) {"function":"modulep0_f9"}
  jump b20(v202,v203,v204,v207,v291)
block b16(v218:readbuf,v219:mutbuf,v220:mutbuf,v223:u64,v224:u64,v225:u64,v226:u64)
  v242:u64 = const() {"value":80}
  v243:usize = int.cast(v242) {"mode":"wrap"}
  v244:u64 = buffer.load.u64.le(v220,v243)
  v245:u64 = const() {"value":88}
  v246:usize = int.cast(v245) {"mode":"wrap"}
  v247:u64 = buffer.load.u64.le(v220,v246)
  v248:u64 = call(v218,v224,v225,v244,v247) {"function":"modulep0_f27"}
  v249:u64 = const() {"value":0}
  v250:bool = compare.eq(v248,v249)
  jump b17(v218,v219,v220,v223,v225,v226,v250)
block b17(v230:readbuf,v231:mutbuf,v232:mutbuf,v235:u64,v237:u64,v238:u64,v241:bool)
  branch v241 b18(v230,v231,v232) b19(v230,v231,v232,v235,v237,v238)
block b18(v251:readbuf,v252:mutbuf,v253:mutbuf)
  v273:u64 = const() {"value":4294967295}
  ret(v273)
block b19(v262:readbuf,v263:mutbuf,v264:mutbuf,v267:u64,v269:u64,v270:u64)
  v274:u64 = const() {"value":192}
  v275:u64 = const() {"value":1}
  v276:u64 = int.add.wrap(v269,v275)
  v277:usize = int.cast(v274) {"mode":"wrap"}
  _ = buffer.store.u64.le(v264,v277,v276)
  v278:u64 = const() {"value":200}
  v279:usize = int.cast(v278) {"mode":"wrap"}
  _ = buffer.store.u64.le(v264,v279,v270)
  v280:u64 = const() {"value":64}
  v281:usize = int.cast(v280) {"mode":"wrap"}
  v282:u64 = buffer.load.u64.le(v264,v281)
  v283:u64 = const() {"value":72}
  v284:usize = int.cast(v283) {"mode":"wrap"}
  v285:u64 = buffer.load.u64.le(v264,v284)
  v286:u64 = const() {"value":26}
  v287:u64 = call(v262,v263,v264,v282,v285,v275,v286) {"function":"modulep0_f9"}
  jump b20(v262,v263,v264,v267,v287)
block b20(v292:readbuf,v293:mutbuf,v294:mutbuf,v297:u64,v302:u64)
  v303:u64 = const() {"value":0}
  v304:bool = compare.ne(v302,v303)
  branch v304 b21(v292,v293,v294,v302) b22(v292,v293,v294,v297)
block b21(v305:readbuf,v306:mutbuf,v307:mutbuf,v315:u64)
  ret(v315)
block b22(v316:readbuf,v317:mutbuf,v318:mutbuf,v321:u64)
  v327:u64 = const() {"value":8}
  v328:u64 = const() {"value":6573604485303575084}
  v329:u64 = const() {"value":0}
  v330:u64 = call(v317,v318,v327,v328,v329,v329,v329,v329,v329) {"function":"modulep0_f29"}
  v331:u64 = const() {"value":216}
  v332:usize = int.cast(v331) {"mode":"wrap"}
  v333:u64 = buffer.load.u64.le(v318,v332)
  v334:u64 = const() {"value":232}
  v335:usize = int.cast(v334) {"mode":"wrap"}
  v336:u64 = buffer.load.u64.le(v318,v335)
  v337:u64 = int.add.wrap(v333,v336)
  _ = buffer.store.u64.le(v318,v332,v337)
  v338:u64 = const() {"value":32}
  v339:u64 = const() {"value":1}
  v340:u64 = int.add.wrap(v321,v339)
  v341:usize = int.cast(v338) {"mode":"wrap"}
  _ = buffer.store.u64.le(v318,v341,v340)
  v342:u64 = const() {"value":104}
  v343:usize = int.cast(v342) {"mode":"wrap"}
  _ = buffer.store.u64.le(v318,v343,v329)
  ret(v329)
end
fn modulep0_f5(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64)
  v5:u64 = const() {"value":4}
  v6:u64 = const() {"value":678716786}
  v7:u64 = const() {"value":0}
  v8:u64 = call(v0,v3,v4,v5,v6,v7,v7) {"function":"modulep0_f28"}
  v9:u64 = const() {"value":1}
  v10:bool = compare.eq(v8,v9)
  branch v10 b1(v0,v1,v2,v3,v4) b2(v0,v1,v2,v3,v4)
block b1(v11:readbuf,v12:mutbuf,v13:mutbuf,v14:u64,v15:u64)
  v21:u64 = const() {"value":3}
  v22:u64 = int.add.wrap(v14,v21)
  v23:u64 = call(v11,v22,v15) {"function":"modulep0_f13"}
  v24:u64 = const() {"value":1}
  v25:u64 = int.add.wrap(v23,v24)
  v26:bool = compare.ne(v25,v15)
  branch v26 b3(v11,v12,v13) b4(v11,v12,v13,v14,v15,v23)
block b2(v16:readbuf,v17:mutbuf,v18:mutbuf,v19:u64,v20:u64)
  v84:u64 = const() {"value":4}
  v85:u64 = const() {"value":1886221674}
  v86:u64 = const() {"value":0}
  v87:u64 = call(v16,v19,v20,v84,v85,v86,v86) {"function":"modulep0_f28"}
  v88:u64 = const() {"value":1}
  v89:bool = compare.eq(v87,v88)
  branch v89 b7(v16,v17,v18,v19,v20) b8(v16,v17,v18,v19,v20,v89)
block b3(v27:readbuf,v28:mutbuf,v29:mutbuf)
  v39:u64 = const() {"value":4294967295}
  ret(v39)
block b4(v33:readbuf,v34:mutbuf,v35:mutbuf,v36:u64,v37:u64,v38:u64)
  v40:u64 = const() {"value":30}
  v41:u64 = const() {"value":2480764749816671325}
  v42:u64 = const() {"value":2466321612234980154}
  v43:u64 = const() {"value":7022838241882826098}
  v44:u64 = const() {"value":63919639328108}
  v45:u64 = const() {"value":0}
  v46:u64 = call(v34,v35,v40,v41,v42,v43,v44,v45,v45) {"function":"modulep0_f29"}
  v47:u64 = const() {"value":4}
  v48:u64 = int.add.wrap(v36,v47)
  v49:u64 = const() {"value":15}
  v50:u64 = call(v33,v34,v35,v48,v38,v45,v49) {"function":"modulep0_f9"}
  v51:u64 = const() {"value":216}
  v52:u64 = const() {"value":8}
  v53:u64 = const() {"value":232}
  v54:usize = int.cast(v53) {"mode":"wrap"}
  v55:u64 = buffer.load.u64.le(v35,v54)
  v56:u64 = int.add.wrap(v52,v55)
  v57:usize = int.cast(v51) {"mode":"wrap"}
  _ = buffer.store.u64.le(v35,v57,v56)
  v58:bool = compare.ne(v50,v45)
  branch v58 b5(v33,v34,v35,v50) b6(v33,v34,v35,v36,v37)
block b5(v59:readbuf,v60:mutbuf,v61:mutbuf,v65:u64)
  ret(v65)
block b6(v66:readbuf,v67:mutbuf,v68:mutbuf,v69:u64,v70:u64)
  v73:u64 = const() {"value":2}
  v74:u64 = const() {"value":32125}
  v75:u64 = const() {"value":0}
  v76:u64 = call(v67,v68,v73,v74,v75,v75,v75,v75,v75) {"function":"modulep0_f29"}
  v77:u64 = const() {"value":6}
  v78:u64 = const() {"value":18446744073709551615}
  v79:u64 = const() {"value":1}
  v80:u64 = call(v68,v77,v77,v75,v69,v70,v78,v78,v79) {"function":"modulep0_f21"}
  v81:u64 = const() {"value":48}
  v82:u64 = const() {"value":4}
  v83:usize = int.cast(v81) {"mode":"wrap"}
  _ = buffer.store.u64.le(v68,v83,v82)
  ret(v75)
block b7(v90:readbuf,v91:mutbuf,v92:mutbuf,v93:u64,v94:u64)
  v102:u64 = const() {"value":4}
  v103:u64 = int.add.wrap(v93,v102)
  v104:u64 = call(v90,v103,v94) {"function":"modulep0_f17"}
  v105:bool = compare.gt(v104,v103)
  jump b8(v90,v91,v92,v93,v94,v105)
block b8(v96:readbuf,v97:mutbuf,v98:mutbuf,v99:u64,v100:u64,v101:bool)
  branch v101 b9(v96,v97,v98,v99,v100) b10(v96,v97,v98,v99,v100)
block b9(v106:readbuf,v107:mutbuf,v108:mutbuf,v109:u64,v110:u64)
  v116:u64 = const() {"value":22}
  v117:u64 = const() {"value":2480764749816671325}
  v118:u64 = const() {"value":2466321612234980154}
  v119:u64 = const() {"value":48526426731882}
  v120:u64 = const() {"value":0}
  v121:u64 = call(v107,v108,v116,v117,v118,v119,v120,v120,v120) {"function":"modulep0_f29"}
  v122:u64 = const() {"value":216}
  v123:u64 = const() {"value":10}
  v124:usize = int.cast(v122) {"mode":"wrap"}
  _ = buffer.store.u64.le(v108,v124,v123)
  v125:u64 = const() {"value":4}
  v126:u64 = int.add.wrap(v109,v125)
  v127:u64 = call(v106,v126,v110) {"function":"modulep0_f17"}
  v128:u64 = const() {"value":21}
  v129:u64 = call(v106,v107,v108,v127,v110,v128) {"function":"modulep0_f8"}
  v130:bool = compare.ne(v129,v110)
  branch v130 b11(v106,v107,v108) b12(v106,v107,v108,v109,v110)
block b10(v111:readbuf,v112:mutbuf,v113:mutbuf,v114:u64,v115:u64)
  v155:u64 = const() {"value":6}
  v156:u64 = const() {"value":114776262931042}
  v157:u64 = const() {"value":0}
  v158:u64 = call(v111,v114,v115,v155,v156,v157,v157) {"function":"modulep0_f28"}
  v159:u64 = const() {"value":1}
  v160:bool = compare.eq(v158,v159)
  branch v160 b13(v111,v112,v113,v114,v115) b14(v111,v112,v113,v114,v115,v160)
block b11(v131:readbuf,v132:mutbuf,v133:mutbuf)
  v143:u64 = const() {"value":4294967295}
  ret(v143)
block b12(v137:readbuf,v138:mutbuf,v139:mutbuf,v140:u64,v141:u64)
  v144:u64 = const() {"value":2}
  v145:u64 = const() {"value":32125}
  v146:u64 = const() {"value":0}
  v147:u64 = call(v138,v139,v144,v145,v146,v146,v146,v146,v146) {"function":"modulep0_f29"}
  v148:u64 = const() {"value":6}
  v149:u64 = const() {"value":18446744073709551615}
  v150:u64 = const() {"value":1}
  v151:u64 = call(v139,v148,v148,v146,v140,v141,v149,v149,v150) {"function":"modulep0_f21"}
  v152:u64 = const() {"value":48}
  v153:u64 = const() {"value":4}
  v154:usize = int.cast(v152) {"mode":"wrap"}
  _ = buffer.store.u64.le(v139,v154,v153)
  ret(v146)
block b13(v161:readbuf,v162:mutbuf,v163:mutbuf,v164:u64,v165:u64)
  v173:u64 = const() {"value":6}
  v174:u64 = int.add.wrap(v164,v173)
  v175:u64 = call(v161,v174,v165) {"function":"modulep0_f17"}
  v176:bool = compare.gt(v175,v174)
  jump b14(v161,v162,v163,v164,v165,v176)
block b14(v167:readbuf,v168:mutbuf,v169:mutbuf,v170:u64,v171:u64,v172:bool)
  branch v172 b15(v167,v168,v169,v170,v171) b16(v167,v168,v169,v170,v171)
block b15(v177:readbuf,v178:mutbuf,v179:mutbuf,v180:u64,v181:u64)
  v187:u64 = const() {"value":6}
  v188:u64 = int.add.wrap(v180,v187)
  v189:u64 = call(v177,v188,v181) {"function":"modulep0_f17"}
  v190:u64 = call(v177,v189,v181) {"function":"modulep0_f24"}
  v191:bool = compare.eq(v190,v189)
  branch v191 b18(v177,v178,v179,v180,v181,v189,v190,v191) b17(v177,v178,v179,v180,v181,v189,v190)
block b16(v182:readbuf,v183:mutbuf,v184:mutbuf,v185:u64,v186:u64)
  v324:u64 = const() {"value":4}
  v325:u64 = const() {"value":1885434484}
  v326:u64 = const() {"value":0}
  v327:u64 = call(v182,v185,v186,v324,v325,v326,v326) {"function":"modulep0_f28"}
  v328:u64 = const() {"value":1}
  v329:bool = compare.eq(v327,v328)
  branch v329 b27(v182,v183,v184,v185,v186) b28(v182,v183,v184,v185,v186,v329)
block b17(v192:readbuf,v193:mutbuf,v194:mutbuf,v195:u64,v196:u64,v197:u64,v198:u64)
  v208:u64 = call(v192,v198,v196) {"function":"modulep0_f17"}
  v209:bool = compare.eq(v208,v198)
  jump b18(v192,v193,v194,v195,v196,v197,v198,v209)
block b18(v200:readbuf,v201:mutbuf,v202:mutbuf,v203:u64,v204:u64,v205:u64,v206:u64,v207:bool)
  branch v207 b19(v200,v201,v202) b20(v200,v201,v202,v203,v204,v205,v206)
block b19(v210:readbuf,v211:mutbuf,v212:mutbuf)
  v224:u64 = const() {"value":4294967295}
  ret(v224)
block b20(v217:readbuf,v218:mutbuf,v219:mutbuf,v220:u64,v221:u64,v222:u64,v223:u64)
  v225:u64 = const() {"value":32}
  v226:u64 = const() {"value":2480764749816671325}
  v227:u64 = const() {"value":2466321612234980154}
  v228:u64 = const() {"value":3180219063139922530}
  v229:u64 = const() {"value":2466321560683635490}
  v230:u64 = const() {"value":0}
  v231:u64 = call(v218,v219,v225,v226,v227,v228,v229,v230,v230) {"function":"modulep0_f29"}
  v232:u64 = call(v217,v218,v219,v222,v223) {"function":"modulep0_f19"}
  v233:u64 = const() {"value":8}
  v234:u64 = const() {"value":19}
  v235:u64 = call(v219,v233,v234,v230,v222,v223,v222,v223,v230) {"function":"modulep0_f21"}
  v236:u64 = const() {"value":216}
  v237:u64 = const() {"value":16}
  v238:u64 = int.add.wrap(v237,v223)
  v239:u64 = int.sub.wrap(v238,v222)
  v240:usize = int.cast(v236) {"mode":"wrap"}
  _ = buffer.store.u64.le(v219,v240,v239)
  v241:u64 = const() {"value":10}
  v242:u64 = const() {"value":2481031944027122722}
  v243:u64 = const() {"value":31546}
  v244:u64 = call(v218,v219,v241,v242,v243,v230,v230,v230,v230) {"function":"modulep0_f29"}
  v245:u64 = call(v217,v223,v221) {"function":"modulep0_f17"}
  v246:u64 = const() {"value":22}
  v247:u64 = call(v217,v218,v219,v245,v221,v246) {"function":"modulep0_f8"}
  v248:u64 = const() {"value":18446744073709551615}
  v249:bool = compare.eq(v247,v248)
  branch v249 b22(v217,v218,v219,v220,v221,v247,v249) b21(v217,v218,v219,v220,v221,v247)
block b21(v250:readbuf,v251:mutbuf,v252:mutbuf,v253:u64,v254:u64,v257:u64)
  v268:u64 = call(v250,v257,v254) {"function":"modulep0_f17"}
  v269:bool = compare.eq(v268,v257)
  jump b22(v250,v251,v252,v253,v254,v257,v269)
block b22(v259:readbuf,v260:mutbuf,v261:mutbuf,v262:u64,v263:u64,v266:u64,v267:bool)
  branch v267 b23(v259,v260,v261) b24(v259,v260,v261,v262,v263,v266)
block b23(v270:readbuf,v271:mutbuf,v272:mutbuf)
  v286:u64 = const() {"value":4294967295}
  ret(v286)
block b24(v278:readbuf,v279:mutbuf,v280:mutbuf,v281:u64,v282:u64,v285:u64)
  v287:u64 = const() {"value":10}
  v288:u64 = const() {"value":2478514079327726717}
  v289:u64 = const() {"value":31546}
  v290:u64 = const() {"value":0}
  v291:u64 = call(v279,v280,v287,v288,v289,v290,v290,v290,v290) {"function":"modulep0_f29"}
  v292:u64 = call(v278,v285,v282) {"function":"modulep0_f17"}
  v293:u64 = const() {"value":23}
  v294:u64 = call(v278,v279,v280,v292,v282,v293) {"function":"modulep0_f8"}
  v295:bool = compare.ne(v294,v282)
  branch v295 b25(v278,v279,v280) b26(v278,v279,v280,v281,v282)
block b25(v296:readbuf,v297:mutbuf,v298:mutbuf)
  v312:u64 = const() {"value":4294967295}
  ret(v312)
block b26(v304:readbuf,v305:mutbuf,v306:mutbuf,v307:u64,v308:u64)
  v313:u64 = const() {"value":3}
  v314:u64 = const() {"value":8224125}
  v315:u64 = const() {"value":0}
  v316:u64 = call(v305,v306,v313,v314,v315,v315,v315,v315,v315) {"function":"modulep0_f29"}
  v317:u64 = const() {"value":6}
  v318:u64 = const() {"value":18446744073709551615}
  v319:u64 = const() {"value":1}
  v320:u64 = call(v306,v317,v317,v315,v307,v308,v318,v318,v319) {"function":"modulep0_f21"}
  v321:u64 = const() {"value":48}
  v322:u64 = const() {"value":4}
  v323:usize = int.cast(v321) {"mode":"wrap"}
  _ = buffer.store.u64.le(v306,v323,v322)
  ret(v315)
block b27(v330:readbuf,v331:mutbuf,v332:mutbuf,v333:u64,v334:u64)
  v342:u64 = const() {"value":4}
  v343:u64 = int.add.wrap(v333,v342)
  v344:u64 = call(v330,v343,v334) {"function":"modulep0_f17"}
  v345:bool = compare.gt(v344,v343)
  jump b28(v330,v331,v332,v333,v334,v345)
block b28(v336:readbuf,v337:mutbuf,v338:mutbuf,v339:u64,v340:u64,v341:bool)
  branch v341 b29(v336,v337,v338,v339,v340) b30(v336,v337,v338,v339,v340)
block b29(v346:readbuf,v347:mutbuf,v348:mutbuf,v349:u64,v350:u64)
  v356:u64 = const() {"value":4}
  v357:u64 = int.add.wrap(v349,v356)
  v358:u64 = call(v346,v357,v350) {"function":"modulep0_f17"}
  v359:bool = compare.eq(v358,v350)
  branch v359 b32(v346,v347,v348,v349,v350,v358,v359) b31(v346,v347,v348,v349,v350,v358)
block b30(v351:readbuf,v352:mutbuf,v353:mutbuf,v354:u64,v355:u64)
  v412:u64 = call(v351,v352,v353,v354,v355) {"function":"modulep0_f6"}
  ret(v412)
block b31(v360:readbuf,v361:mutbuf,v362:mutbuf,v363:u64,v364:u64,v365:u64)
  v374:u64 = call(v360,v365,v364) {"function":"modulep0_f24"}
  v375:bool = compare.ne(v374,v364)
  jump b32(v360,v361,v362,v363,v364,v365,v375)
block b32(v367:readbuf,v368:mutbuf,v369:mutbuf,v370:u64,v371:u64,v372:u64,v373:bool)
  branch v373 b33(v367,v368,v369) b34(v367,v368,v369,v370,v371,v372)
block b33(v376:readbuf,v377:mutbuf,v378:mutbuf)
  v388:u64 = const() {"value":4294967295}
  ret(v388)
block b34(v382:readbuf,v383:mutbuf,v384:mutbuf,v385:u64,v386:u64,v387:u64)
  v389:u64 = const() {"value":30}
  v390:u64 = const() {"value":2480764749816671325}
  v391:u64 = const() {"value":2466321612234980154}
  v392:u64 = const() {"value":7143320485388972660}
  v393:u64 = const() {"value":37633080517743}
  v394:u64 = const() {"value":0}
  v395:u64 = call(v383,v384,v389,v390,v391,v392,v393,v394,v394) {"function":"modulep0_f29"}
  v396:u64 = call(v382,v383,v384,v387,v386) {"function":"modulep0_f19"}
  v397:u64 = const() {"value":3}
  v398:u64 = const() {"value":8224034}
  v399:u64 = call(v383,v384,v397,v398,v394,v394,v394,v394,v394) {"function":"modulep0_f29"}
  v400:u64 = const() {"value":216}
  v401:u64 = const() {"value":8}
  v402:u64 = int.add.wrap(v401,v386)
  v403:u64 = int.sub.wrap(v402,v387)
  v404:usize = int.cast(v400) {"mode":"wrap"}
  _ = buffer.store.u64.le(v384,v404,v403)
  v405:u64 = const() {"value":6}
  v406:u64 = const() {"value":18446744073709551615}
  v407:u64 = const() {"value":1}
  v408:u64 = call(v384,v405,v405,v394,v385,v386,v406,v406,v407) {"function":"modulep0_f21"}
  v409:u64 = const() {"value":48}
  v410:u64 = const() {"value":4}
  v411:usize = int.cast(v409) {"mode":"wrap"}
  _ = buffer.store.u64.le(v384,v411,v410)
  ret(v394)
end
fn modulep0_f6(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64)
  jump b1(v0,v1,v2,v3,v4,v3)
block b1(v5:readbuf,v6:mutbuf,v7:mutbuf,v8:u64,v9:u64,v10:u64)
  v11:bool = compare.lt(v10,v9)
  branch v11 b2(v5,v6,v7,v8,v9,v10) b3(v5,v6,v7,v8,v9,v10,v11)
block b2(v12:readbuf,v13:mutbuf,v14:mutbuf,v15:u64,v16:u64,v17:u64)
  v26:usize = int.cast(v17) {"mode":"wrap"}
  v27:u8 = buffer.load(v12,v26)
  v28:u64 = int.cast(v27) {"mode":"wrap"}
  v29:u64 = const() {"value":61}
  v30:bool = compare.ne(v28,v29)
  jump b3(v12,v13,v14,v15,v16,v17,v30)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf,v22:u64,v23:u64,v24:u64,v25:bool)
  branch v25 b4(v19,v20,v21,v22,v23,v24) b5(v19,v20,v21,v22,v23,v24)
block b4(v31:readbuf,v32:mutbuf,v33:mutbuf,v34:u64,v35:u64,v36:u64)
  v43:u64 = const() {"value":1}
  v44:u64 = int.add.wrap(v36,v43)
  jump b1(v31,v32,v33,v34,v35,v44)
block b5(v37:readbuf,v38:mutbuf,v39:mutbuf,v40:u64,v41:u64,v42:u64)
  v45:bool = compare.eq(v42,v40)
  v46:bool = compare.eq(v42,v41)
  v47:bool = bool.or(v45,v46)
  branch v47 b6(v37,v38,v39) b7(v37,v38,v39,v40,v41,v42)
block b6(v48:readbuf,v49:mutbuf,v50:mutbuf)
  v60:u64 = const() {"value":4294967295}
  ret(v60)
block b7(v54:readbuf,v55:mutbuf,v56:mutbuf,v57:u64,v58:u64,v59:u64)
  v61:u64 = const() {"value":40}
  v62:usize = int.cast(v61) {"mode":"wrap"}
  v63:u64 = buffer.load.u64.le(v56,v62)
  v64:u64 = const() {"value":61440}
  v65:bool = compare.ge(v63,v64)
  branch v65 b8(v54,v55,v56) b9(v54,v55,v56,v57,v58,v59,v63)
block b8(v66:readbuf,v67:mutbuf,v68:mutbuf)
  v80:u64 = const() {"value":4294967294}
  ret(v80)
block b9(v73:readbuf,v74:mutbuf,v75:mutbuf,v76:u64,v77:u64,v78:u64,v79:u64)
  v81:u64 = const() {"value":5}
  v82:u64 = const() {"value":0}
  v83:u64 = const() {"value":18446744073709551615}
  v84:u64 = const() {"value":1}
  v85:u64 = call(v75,v81,v81,v82,v76,v77,v83,v83,v84) {"function":"modulep0_f21"}
  v86:u64 = const() {"value":104}
  v87:usize = int.cast(v86) {"mode":"wrap"}
  v88:u64 = buffer.load.u64.le(v75,v87)
  v89:bool = compare.ne(v88,v82)
  branch v89 b10(v73,v74,v75,v76,v77,v78,v79) b12(v73,v74,v75,v76,v77,v78,v79)
block b10(v90:readbuf,v91:mutbuf,v92:mutbuf,v93:u64,v94:u64,v95:u64,v96:u64)
  v104:u64 = const() {"value":44}
  v105:u64 = call(v91,v92,v104) {"function":"modulep0_f20"}
  jump b12(v90,v91,v92,v93,v94,v95,v96)
block b12(v106:readbuf,v107:mutbuf,v108:mutbuf,v109:u64,v110:u64,v111:u64,v112:u64)
  v113:u64 = const() {"value":7}
  v114:u64 = const() {"value":16363432230986363}
  v115:u64 = const() {"value":0}
  v116:u64 = call(v107,v108,v113,v114,v115,v115,v115,v115,v115) {"function":"modulep0_f29"}
  v117:u64 = const() {"value":216}
  v118:u64 = const() {"value":8}
  v119:usize = int.cast(v117) {"mode":"wrap"}
  _ = buffer.store.u64.le(v108,v119,v118)
  v120:u64 = call(v106,v109,v111) {"function":"modulep0_f17"}
  v121:bool = compare.lt(v120,v111)
  branch v121 b13(v106,v107,v108,v109,v110,v111,v112,v120) b14(v106,v107,v108,v109,v110,v111,v112,v120,v121)
block b13(v122:readbuf,v123:mutbuf,v124:mutbuf,v125:u64,v126:u64,v127:u64,v128:u64,v129:u64)
  v140:usize = int.cast(v129) {"mode":"wrap"}
  v141:u8 = buffer.load(v122,v140)
  v142:u64 = int.cast(v141) {"mode":"wrap"}
  v143:u64 = const() {"value":95}
  v144:bool = compare.eq(v142,v143)
  jump b14(v122,v123,v124,v125,v126,v127,v128,v129,v144)
block b14(v131:readbuf,v132:mutbuf,v133:mutbuf,v134:u64,v135:u64,v136:u64,v137:u64,v138:u64,v139:bool)
  branch v139 b15(v131,v132,v133,v134,v135,v136,v137,v138) b16(v131,v132,v133,v134,v135,v136,v137,v139)
block b15(v145:readbuf,v146:mutbuf,v147:mutbuf,v148:u64,v149:u64,v150:u64,v151:u64,v152:u64)
  v163:u64 = const() {"value":1}
  v164:u64 = int.add.wrap(v152,v163)
  v165:u64 = call(v145,v164,v150) {"function":"modulep0_f17"}
  v166:bool = compare.eq(v165,v150)
  jump b16(v145,v146,v147,v148,v149,v150,v151,v166)
block b16(v154:readbuf,v155:mutbuf,v156:mutbuf,v157:u64,v158:u64,v159:u64,v160:u64,v162:bool)
  v167:u64 = const() {"value":1}
  v168:u64 = int.add.wrap(v159,v167)
  v169:u64 = call(v154,v168,v158) {"function":"modulep0_f17"}
  v170:u64 = const() {"value":16}
  v171:usize = int.cast(v170) {"mode":"wrap"}
  v172:u64 = buffer.load.u64.le(v156,v171)
  v173:u64 = const() {"value":2}
  v174:bool = compare.eq(v172,v173)
  branch v174 b17(v154,v155,v156,v157,v158,v159,v160,v162,v169) b18(v154,v155,v156,v157,v158,v159,v160,v162,v169,v174)
block b17(v175:readbuf,v176:mutbuf,v177:mutbuf,v178:u64,v179:u64,v180:u64,v181:u64,v183:bool,v184:u64)
  v197:u64 = const() {"value":5}
  v198:u64 = const() {"value":500152823651}
  v199:u64 = const() {"value":0}
  v200:u64 = call(v175,v184,v179,v197,v198,v199,v199) {"function":"modulep0_f28"}
  v201:u64 = const() {"value":1}
  v202:bool = compare.eq(v200,v201)
  jump b18(v175,v176,v177,v178,v179,v180,v181,v183,v184,v202)
block b18(v186:readbuf,v187:mutbuf,v188:mutbuf,v189:u64,v190:u64,v191:u64,v192:u64,v194:bool,v195:u64,v196:bool)
  branch v196 b19(v186,v187,v188,v189,v190,v191,v192,v194,v195) b20(v186,v187,v188,v189,v190,v191,v192,v194,v195,v196)
block b19(v203:readbuf,v204:mutbuf,v205:mutbuf,v206:u64,v207:u64,v208:u64,v209:u64,v211:bool,v212:u64)
  v225:u64 = const() {"value":5}
  v226:u64 = int.add.wrap(v212,v225)
  v227:u64 = call(v203,v226,v207) {"function":"modulep0_f17"}
  v228:bool = compare.gt(v227,v226)
  jump b20(v203,v204,v205,v206,v207,v208,v209,v211,v212,v228)
block b20(v214:readbuf,v215:mutbuf,v216:mutbuf,v217:u64,v218:u64,v219:u64,v220:u64,v222:bool,v223:u64,v224:bool)
  branch v222 b21(v214,v215,v216,v218,v220,v223,v224) b22(v214,v215,v216,v217,v218,v219,v220,v223,v224)
block b21(v229:readbuf,v230:mutbuf,v231:mutbuf,v233:u64,v235:u64,v238:u64,v239:bool)
  branch v239 b23(v229,v230,v231) b24(v229,v230,v231,v233,v235,v238,v239)
block b22(v240:readbuf,v241:mutbuf,v242:mutbuf,v243:u64,v244:u64,v245:u64,v246:u64,v249:u64,v250:bool)
  v281:u64 = const() {"value":1}
  v282:u64 = const() {"value":13}
  v283:u64 = call(v240,v241,v242,v243,v245,v281,v282) {"function":"modulep0_f9"}
  v284:u64 = const() {"value":216}
  v285:u64 = const() {"value":8}
  v286:u64 = const() {"value":232}
  v287:usize = int.cast(v286) {"mode":"wrap"}
  v288:u64 = buffer.load.u64.le(v242,v287)
  v289:u64 = int.add.wrap(v285,v288)
  v290:usize = int.cast(v284) {"mode":"wrap"}
  _ = buffer.store.u64.le(v242,v290,v289)
  v291:u64 = const() {"value":0}
  v292:bool = compare.ne(v283,v291)
  branch v292 b25(v240,v241,v242,v283) b27(v240,v241,v242,v244,v246,v249,v250)
block b23(v251:readbuf,v252:mutbuf,v253:mutbuf)
  v273:u64 = const() {"value":4294967295}
  ret(v273)
block b24(v262:readbuf,v263:mutbuf,v264:mutbuf,v266:u64,v268:u64,v271:u64,v272:bool)
  v274:u64 = const() {"value":2}
  v275:u64 = const() {"value":23899}
  v276:u64 = const() {"value":0}
  v277:u64 = call(v263,v264,v274,v275,v276,v276,v276,v276,v276) {"function":"modulep0_f29"}
  v278:u64 = const() {"value":216}
  v279:u64 = const() {"value":9}
  v280:usize = int.cast(v278) {"mode":"wrap"}
  _ = buffer.store.u64.le(v264,v280,v279)
  jump b27(v262,v263,v264,v266,v268,v271,v272)
block b25(v293:readbuf,v294:mutbuf,v295:mutbuf,v304:u64)
  ret(v304)
block b27(v317:readbuf,v318:mutbuf,v319:mutbuf,v321:u64,v323:u64,v326:u64,v327:bool)
  branch v327 b28(v317,v318,v319,v321,v323,v326) b29(v317,v318,v319,v321,v323,v326)
block b28(v328:readbuf,v329:mutbuf,v330:mutbuf,v332:u64,v334:u64,v337:u64)
  v350:u64 = const() {"value":5}
  v351:u64 = int.add.wrap(v337,v350)
  v352:u64 = call(v328,v351,v332) {"function":"modulep0_f17"}
  v353:u64 = call(v328,v352,v332) {"function":"modulep0_f23"}
  v354:u64 = const() {"value":0}
  v355:bool = compare.eq(v353,v354)
  branch v355 b30(v328,v329,v330) b31(v328,v329,v330,v332,v334,v352)
block b29(v339:readbuf,v340:mutbuf,v341:mutbuf,v343:u64,v345:u64,v348:u64)
  v406:u64 = const() {"value":16}
  v407:usize = int.cast(v406) {"mode":"wrap"}
  v408:u64 = buffer.load.u64.le(v341,v407)
  v409:u64 = const() {"value":2}
  v410:bool = compare.eq(v408,v409)
  branch v410 b32(v339,v340,v341,v343,v345,v348) b33(v339,v340,v341,v343,v345,v348,v410)
block b30(v356:readbuf,v357:mutbuf,v358:mutbuf)
  v380:u64 = const() {"value":4294967295}
  ret(v380)
block b31(v368:readbuf,v369:mutbuf,v370:mutbuf,v372:u64,v374:u64,v379:u64)
  v381:u64 = const() {"value":41}
  v382:u64 = const() {"value":7143335878552658476}
  v383:u64 = const() {"value":6999205297381404271}
  v384:u64 = const() {"value":3196811615747139442}
  v385:u64 = const() {"value":4189037538825232674}
  v386:u64 = const() {"value":2478516278289375867}
  v387:u64 = const() {"value":58}
  v388:u64 = call(v369,v370,v381,v382,v383,v384,v385,v386,v387) {"function":"modulep0_f29"}
  v389:u64 = call(v368,v369,v370,v379,v372) {"function":"modulep0_f19"}
  v390:u64 = const() {"value":2}
  v391:u64 = const() {"value":32125}
  v392:u64 = const() {"value":0}
  v393:u64 = call(v369,v370,v390,v391,v392,v392,v392,v392,v392) {"function":"modulep0_f29"}
  v394:u64 = const() {"value":216}
  v395:usize = int.cast(v394) {"mode":"wrap"}
  v396:u64 = buffer.load.u64.le(v370,v395)
  v397:u64 = const() {"value":16}
  v398:u64 = int.add.wrap(v396,v397)
  v399:u64 = call(v368,v379,v372) {"function":"modulep0_f12"}
  v400:u64 = int.add.wrap(v398,v399)
  _ = buffer.store.u64.le(v370,v395,v400)
  v401:u64 = const() {"value":14}
  v402:u64 = const() {"value":27}
  v403:u64 = const() {"value":18446744073709551615}
  v404:u64 = const() {"value":1}
  v405:u64 = call(v370,v401,v402,v392,v379,v372,v403,v403,v404) {"function":"modulep0_f21"}
  jump b64(v368,v369,v370,v374)
block b32(v411:readbuf,v412:mutbuf,v413:mutbuf,v415:u64,v417:u64,v420:u64)
  v435:u64 = const() {"value":4}
  v436:u64 = const() {"value":1819042147}
  v437:u64 = const() {"value":0}
  v438:u64 = call(v411,v420,v415,v435,v436,v437,v437) {"function":"modulep0_f28"}
  v439:u64 = const() {"value":1}
  v440:bool = compare.eq(v438,v439)
  jump b33(v411,v412,v413,v415,v417,v420,v440)
block b33(v423:readbuf,v424:mutbuf,v425:mutbuf,v427:u64,v429:u64,v432:u64,v434:bool)
  branch v434 b34(v423,v424,v425,v427,v429,v432) b35(v423,v424,v425,v427,v429,v432,v434)
block b34(v441:readbuf,v442:mutbuf,v443:mutbuf,v445:u64,v447:u64,v450:u64)
  v465:u64 = const() {"value":4}
  v466:u64 = int.add.wrap(v450,v465)
  v467:u64 = call(v441,v466,v445) {"function":"modulep0_f17"}
  v468:bool = compare.gt(v467,v466)
  jump b35(v441,v442,v443,v445,v447,v450,v468)
block b35(v453:readbuf,v454:mutbuf,v455:mutbuf,v457:u64,v459:u64,v462:u64,v464:bool)
  branch v464 b36(v453,v454,v455,v457,v459,v462) b37(v453,v454,v455,v457,v459,v462)
block b36(v469:readbuf,v470:mutbuf,v471:mutbuf,v473:u64,v475:u64,v478:u64)
  v493:u64 = const() {"value":4}
  v494:u64 = int.add.wrap(v478,v493)
  v495:u64 = call(v469,v494,v473) {"function":"modulep0_f17"}
  v496:u64 = call(v469,v495,v473) {"function":"modulep0_f24"}
  v497:u64 = call(v469,v496,v473) {"function":"modulep0_f13"}
  v498:bool = compare.eq(v496,v495)
  v499:u64 = const() {"value":1}
  v500:u64 = int.add.wrap(v497,v499)
  v501:bool = compare.ne(v500,v473)
  v502:bool = bool.or(v498,v501)
  branch v502 b38(v469,v470,v471) b39(v469,v470,v471,v475,v495,v496,v497)
block b37(v481:readbuf,v482:mutbuf,v483:mutbuf,v485:u64,v487:u64,v490:u64)
  v605:u64 = call(v481,v490,v485) {"function":"modulep0_f14"}
  v606:u64 = call(v481,v605,v485) {"function":"modulep0_f13"}
  v607:bool = compare.eq(v605,v490)
  v608:u64 = const() {"value":18446744073709551615}
  v609:bool = compare.eq(v606,v608)
  v610:bool = bool.or(v607,v609)
  branch v610 b42(v481,v482,v483) b43(v481,v482,v483,v485,v487,v490,v605,v606)
block b38(v503:readbuf,v504:mutbuf,v505:mutbuf)
  v533:u64 = const() {"value":4294967295}
  ret(v533)
block b39(v518:readbuf,v519:mutbuf,v520:mutbuf,v524:u64,v530:u64,v531:u64,v532:u64)
  v534:u64 = const() {"value":20}
  v535:u64 = const() {"value":7143335878552658476}
  v536:u64 = const() {"value":8241906366016154721}
  v537:u64 = const() {"value":975336295}
  v538:u64 = const() {"value":0}
  v539:u64 = call(v519,v520,v534,v535,v536,v537,v538,v538,v538) {"function":"modulep0_f29"}
  v540:u64 = const() {"value":1}
  v541:u64 = int.add.wrap(v531,v540)
  v542:u64 = const() {"value":14}
  v543:u64 = call(v518,v519,v520,v541,v532,v538,v542) {"function":"modulep0_f9"}
  v544:u64 = const() {"value":216}
  v545:usize = int.cast(v544) {"mode":"wrap"}
  v546:u64 = buffer.load.u64.le(v520,v545)
  v547:u64 = int.add.wrap(v546,v534)
  v548:u64 = int.add.wrap(v547,v531)
  v549:u64 = int.sub.wrap(v548,v530)
  v550:u64 = const() {"value":232}
  v551:usize = int.cast(v550) {"mode":"wrap"}
  v552:u64 = buffer.load.u64.le(v520,v551)
  v553:u64 = int.add.wrap(v549,v552)
  _ = buffer.store.u64.le(v520,v545,v553)
  v554:bool = compare.ne(v543,v538)
  branch v554 b40(v518,v519,v520,v543) b41(v518,v519,v520,v524,v530,v531)
block b40(v555:readbuf,v556:mutbuf,v557:mutbuf,v570:u64)
  ret(v570)
block b41(v571:readbuf,v572:mutbuf,v573:mutbuf,v577:u64,v583:u64,v584:u64)
  v587:u64 = const() {"value":22}
  v588:u64 = const() {"value":2482453664105570860}
  v589:u64 = const() {"value":8386668381597760314}
  v590:u64 = const() {"value":37633081110377}
  v591:u64 = const() {"value":0}
  v592:u64 = call(v572,v573,v587,v588,v589,v590,v591,v591,v591) {"function":"modulep0_f29"}
  v593:u64 = call(v571,v572,v573,v583,v584) {"function":"modulep0_f19"}
  v594:u64 = const() {"value":3}
  v595:u64 = const() {"value":8224034}
  v596:u64 = call(v572,v573,v594,v595,v591,v591,v591,v591,v591) {"function":"modulep0_f29"}
  v597:u64 = const() {"value":14}
  v598:u64 = const() {"value":27}
  v599:u64 = const() {"value":18446744073709551615}
  v600:u64 = const() {"value":1}
  v601:u64 = call(v573,v597,v598,v591,v583,v584,v599,v599,v600) {"function":"modulep0_f21"}
  v602:u64 = const() {"value":9}
  v603:u64 = const() {"value":20}
  v604:u64 = call(v573,v602,v603,v591,v583,v584,v583,v584,v591) {"function":"modulep0_f21"}
  jump b64(v571,v572,v573,v577)
block b42(v611:readbuf,v612:mutbuf,v613:mutbuf)
  v639:u64 = const() {"value":4294967295}
  ret(v639)
block b43(v625:readbuf,v626:mutbuf,v627:mutbuf,v629:u64,v631:u64,v634:u64,v637:u64,v638:u64)
  v640:u64 = const() {"value":7}
  v641:u64 = const() {"value":9634068797792812}
  v642:u64 = const() {"value":0}
  v643:u64 = call(v626,v627,v640,v641,v642,v642,v642,v642,v642) {"function":"modulep0_f29"}
  v644:u64 = call(v625,v626,v627,v634,v637) {"function":"modulep0_f19"}
  v645:u64 = const() {"value":9}
  v646:u64 = const() {"value":2482441560564837410}
  v647:u64 = const() {"value":58}
  v648:u64 = call(v626,v627,v645,v646,v647,v642,v642,v642,v642) {"function":"modulep0_f29"}
  v649:u64 = const() {"value":1}
  v650:u64 = int.add.wrap(v637,v649)
  v651:u64 = const() {"value":14}
  v652:u64 = call(v625,v626,v627,v650,v638,v642,v651) {"function":"modulep0_f9"}
  v653:u64 = const() {"value":216}
  v654:usize = int.cast(v653) {"mode":"wrap"}
  v655:u64 = buffer.load.u64.le(v627,v654)
  v656:u64 = int.add.wrap(v655,v637)
  v657:u64 = int.sub.wrap(v656,v634)
  v658:u64 = const() {"value":232}
  v659:usize = int.cast(v658) {"mode":"wrap"}
  v660:u64 = buffer.load.u64.le(v627,v659)
  v661:u64 = int.add.wrap(v657,v660)
  _ = buffer.store.u64.le(v627,v654,v661)
  v662:bool = compare.ne(v652,v642)
  branch v662 b44(v625,v626,v627,v652) b45(v625,v626,v627,v629,v631,v634,v637,v638)
block b44(v663:readbuf,v664:mutbuf,v665:mutbuf,v677:u64)
  ret(v677)
block b45(v678:readbuf,v679:mutbuf,v680:mutbuf,v682:u64,v684:u64,v687:u64,v690:u64,v691:u64)
  v693:u64 = const() {"value":9}
  v694:u64 = const() {"value":2482453664105570860}
  v695:u64 = const() {"value":58}
  v696:u64 = const() {"value":0}
  v697:u64 = call(v679,v680,v693,v694,v695,v696,v696,v696,v696) {"function":"modulep0_f29"}
  v698:u64 = const() {"value":1}
  v699:u64 = int.add.wrap(v691,v698)
  v700:u64 = call(v678,v699,v682) {"function":"modulep0_f17"}
  v701:bool = compare.eq(v700,v682)
  branch v701 b46(v678,v679,v680,v684) b47(v678,v679,v680,v682,v684,v687,v690,v691,v700)
block b46(v702:readbuf,v703:mutbuf,v704:mutbuf,v708:u64)
  v734:u64 = const() {"value":2}
  v735:u64 = const() {"value":32123}
  v736:u64 = const() {"value":0}
  v737:u64 = call(v703,v704,v734,v735,v736,v736,v736,v736,v736) {"function":"modulep0_f29"}
  jump b62(v702,v703,v704,v708)
block b47(v718:readbuf,v719:mutbuf,v720:mutbuf,v722:u64,v724:u64,v727:u64,v730:u64,v731:u64,v733:u64)
  v738:u64 = const() {"value":1}
  v739:u64 = int.add.wrap(v731,v738)
  v740:bool = compare.eq(v733,v739)
  branch v740 b49(v718,v719,v720,v722,v724,v727,v730,v733,v740) b48(v718,v719,v720,v722,v724,v727,v730,v733)
block b48(v741:readbuf,v742:mutbuf,v743:mutbuf,v745:u64,v747:u64,v750:u64,v753:u64,v756:u64)
  v775:usize = int.cast(v756) {"mode":"wrap"}
  v776:u8 = buffer.load(v741,v775)
  v777:u64 = int.cast(v776) {"mode":"wrap"}
  v778:u64 = const() {"value":123}
  v779:bool = compare.ne(v777,v778)
  jump b49(v741,v742,v743,v745,v747,v750,v753,v756,v779)
block b49(v758:readbuf,v759:mutbuf,v760:mutbuf,v762:u64,v764:u64,v767:u64,v770:u64,v773:u64,v774:bool)
  branch v774 b50(v758,v759,v760) b51(v758,v759,v760,v762,v764,v767,v770,v773)
block b50(v780:readbuf,v781:mutbuf,v782:mutbuf)
  v812:u64 = const() {"value":4294967295}
  ret(v812)
block b51(v796:readbuf,v797:mutbuf,v798:mutbuf,v800:u64,v802:u64,v805:u64,v808:u64,v811:u64)
  v813:u64 = const() {"value":2048}
  v814:u64 = const() {"value":16}
  v815:u64 = call(v796,v798,v811,v800,v813,v814) {"function":"modulep0_f11"}
  v816:u64 = const() {"value":0}
  v817:bool = compare.ne(v815,v816)
  branch v817 b52(v796,v797,v798,v815) b53(v796,v797,v798,v800,v802,v805,v808,v811)
block b52(v818:readbuf,v819:mutbuf,v820:mutbuf,v832:u64)
  ret(v832)
block b53(v834:readbuf,v835:mutbuf,v836:mutbuf,v838:u64,v840:u64,v843:u64,v846:u64,v849:u64)
  v850:u64 = call(v834,v835,v836,v849,v838) {"function":"modulep0_f19"}
  v851:u64 = call(v834,v849,v838) {"function":"modulep0_f12"}
  v852:u64 = const() {"value":2}
  v853:bool = compare.gt(v851,v852)
  branch v853 b54(v834,v835,v836,v838,v840,v843,v846,v849,v851) b62(v834,v835,v836,v840)
block b54(v854:readbuf,v855:mutbuf,v856:mutbuf,v858:u64,v860:u64,v863:u64,v866:u64,v869:u64,v870:u64)
  v888:u64 = const() {"value":216}
  v889:usize = int.cast(v888) {"mode":"wrap"}
  v890:u64 = buffer.load.u64.le(v856,v889)
  v891:u64 = const() {"value":1}
  v892:u64 = int.add.wrap(v890,v891)
  v893:u64 = int.add.wrap(v892,v870)
  _ = buffer.store.u64.le(v856,v889,v893)
  v894:u64 = const() {"value":13}
  v895:u64 = const() {"value":25}
  v896:u64 = const() {"value":0}
  v897:u64 = const() {"value":18446744073709551615}
  v898:u64 = call(v856,v894,v895,v896,v869,v858,v897,v897,v891) {"function":"modulep0_f21"}
  v899:u64 = int.sub.wrap(v866,v863)
  v900:u64 = const() {"value":4}
  v901:bool = compare.eq(v899,v900)
  branch v901 b56(v854,v855,v856,v858,v860,v863,v866,v869) b57(v854,v855,v856,v858,v860,v869,v901)
block b56(v902:readbuf,v903:mutbuf,v904:mutbuf,v906:u64,v908:u64,v911:u64,v914:u64,v917:u64)
  v938:u64 = const() {"value":4}
  v939:u64 = const() {"value":1819042147}
  v940:u64 = const() {"value":0}
  v941:u64 = call(v902,v911,v914,v938,v939,v940,v940) {"function":"modulep0_f28"}
  v942:u64 = const() {"value":1}
  v943:bool = compare.eq(v941,v942)
  jump b57(v902,v903,v904,v906,v908,v917,v943)
block b57(v920:readbuf,v921:mutbuf,v922:mutbuf,v924:u64,v926:u64,v935:u64,v937:bool)
  branch v937 b58(v920,v921,v922,v924,v926,v935) b62(v920,v921,v922,v926)
block b58(v944:readbuf,v945:mutbuf,v946:mutbuf,v948:u64,v950:u64,v959:u64)
  v978:u64 = call(v944,v946,v959,v948) {"function":"modulep0_f7"}
  jump b62(v944,v945,v946,v950)
block b62(v1013:readbuf,v1014:mutbuf,v1015:mutbuf,v1019:u64)
  v1029:u64 = const() {"value":125}
  v1030:u64 = call(v1014,v1015,v1029) {"function":"modulep0_f20"}
  jump b64(v1013,v1014,v1015,v1019)
block b64(v1046:readbuf,v1047:mutbuf,v1048:mutbuf,v1052:u64)
  v1057:u64 = const() {"value":40}
  v1058:u64 = const() {"value":1}
  v1059:u64 = int.add.wrap(v1052,v1058)
  v1060:usize = int.cast(v1057) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1048,v1060,v1059)
  v1061:u64 = const() {"value":104}
  v1062:usize = int.cast(v1061) {"mode":"wrap"}
  v1063:u64 = buffer.load.u64.le(v1048,v1062)
  v1064:u64 = int.add.wrap(v1063,v1058)
  _ = buffer.store.u64.le(v1048,v1062,v1064)
  v1065:u64 = const() {"value":0}
  ret(v1065)
end
fn modulep0_f7(v0:readbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":136}
  v5:usize = int.cast(v4) {"mode":"wrap"}
  v6:u64 = buffer.load.u64.le(v1,v5)
  v7:u64 = const() {"value":1}
  v8:bool = compare.ne(v6,v7)
  branch v8 b1(v0,v1) b2(v0,v1,v2,v3)
block b1(v9:readbuf,v10:mutbuf)
  v17:u64 = const() {"value":0}
  ret(v17)
block b2(v13:readbuf,v14:mutbuf,v15:u64,v16:u64)
  v18:u64 = const() {"value":0}
  jump b3(v13,v14,v16,v15,v18)
block b3(v19:readbuf,v20:mutbuf,v22:u64,v23:u64,v24:u64)
  v25:bool = compare.lt(v23,v22)
  branch v25 b4(v19,v20,v22,v23,v24) b5(v19,v20)
block b4(v26:readbuf,v27:mutbuf,v29:u64,v30:u64,v31:u64)
  v38:usize = int.cast(v30) {"mode":"wrap"}
  v39:u8 = buffer.load(v26,v38)
  v40:u64 = int.cast(v39) {"mode":"wrap"}
  v41:u64 = const() {"value":34}
  v42:bool = compare.eq(v40,v41)
  branch v42 b6(v26,v27,v29,v30,v31) b7(v26,v27,v29,v30,v31,v40)
block b5(v32:readbuf,v33:mutbuf)
  v409:u64 = const() {"value":0}
  ret(v409)
block b6(v43:readbuf,v44:mutbuf,v46:u64,v47:u64,v48:u64)
  v57:u64 = const() {"value":1}
  v58:u64 = int.add.wrap(v47,v57)
  v59:u64 = const() {"value":0}
  v60:bool = const() {"value":true}
  jump b8(v43,v44,v46,v58,v48,v59,v60,v60)
block b7(v50:readbuf,v51:mutbuf,v53:u64,v54:u64,v55:u64,v56:u64)
  v386:u64 = const() {"value":123}
  v387:bool = compare.eq(v56,v386)
  v388:u64 = const() {"value":91}
  v389:bool = compare.eq(v56,v388)
  v390:bool = bool.or(v387,v389)
  v391:u64 = const() {"value":1}
  v392:u64 = int.add.wrap(v55,v391)
  v393:u64 = select(v390,v392,v55)
  v394:u64 = const() {"value":125}
  v395:bool = compare.eq(v56,v394)
  v396:u64 = const() {"value":93}
  v397:bool = compare.eq(v56,v396)
  v398:bool = bool.or(v395,v397)
  v399:u64 = int.sub.wrap(v393,v391)
  v400:u64 = select(v398,v399,v393)
  v401:u64 = int.add.wrap(v54,v391)
  jump b3(v50,v51,v53,v401,v400)
block b8(v61:readbuf,v62:mutbuf,v64:u64,v65:u64,v66:u64,v68:u64,v69:bool,v70:bool)
  branch v70 b9(v61,v62,v64,v65,v66,v68,v69,v70) b10(v61,v62,v64,v65,v66,v68,v69)
block b9(v71:readbuf,v72:mutbuf,v74:u64,v75:u64,v76:u64,v78:u64,v79:bool,v80:bool)
  v91:u64 = call(v71,v75,v74) {"function":"modulep0_f37"}
  v92:u64 = const() {"value":4294967295}
  v93:u64 = bit.and(v91,v92)
  v94:u64 = const() {"value":32}
  v95:u64 = int.shr.checked(v91,v94)
  v96:u64 = const() {"value":1114112}
  v97:bool = compare.eq(v93,v96)
  branch v97 b11(v71,v72,v74,v95,v76,v78,v79) b12(v71,v72,v74,v95,v76,v93,v78,v79,v80)
block b10(v81:readbuf,v82:mutbuf,v84:u64,v85:u64,v86:u64,v88:u64,v89:bool)
  v169:u64 = const() {"value":1}
  v170:bool = compare.eq(v86,v169)
  v171:bool = bool.and(v170,v89)
  v172:u64 = const() {"value":8}
  v173:bool = compare.eq(v88,v172)
  v174:bool = bool.and(v171,v173)
  branch v174 b16(v81,v82,v84,v85,v86) b3(v81,v82,v84,v85,v86)
block b11(v98:readbuf,v99:mutbuf,v101:u64,v102:u64,v103:u64,v105:u64,v106:bool)
  v120:bool = const() {"value":false}
  jump b8(v98,v99,v101,v102,v103,v105,v106,v120)
block b12(v109:readbuf,v110:mutbuf,v112:u64,v113:u64,v114:u64,v115:u64,v116:u64,v117:bool,v118:bool)
  v121:u64 = const() {"value":8}
  v122:bool = compare.ge(v116,v121)
  branch v122 b14(v109,v110,v112,v113,v114,v116,v117,v118,v122) b13(v109,v110,v112,v113,v114,v115,v116,v117,v118)
block b13(v123:readbuf,v124:mutbuf,v126:u64,v127:u64,v128:u64,v129:u64,v130:u64,v131:bool,v132:bool)
  v147:u64 = const() {"value":7957695015192261990}
  v148:u64 = const() {"value":8}
  v149:u64 = int.mul.wrap(v130,v148)
  v150:u64 = int.shr.checked(v147,v149)
  v151:u64 = const() {"value":255}
  v152:u64 = bit.and(v150,v151)
  v153:bool = compare.ne(v129,v152)
  jump b14(v123,v124,v126,v127,v128,v130,v131,v132,v153)
block b14(v135:readbuf,v136:mutbuf,v138:u64,v139:u64,v140:u64,v142:u64,v143:bool,v144:bool,v146:bool)
  v154:bool = const() {"value":false}
  v155:bool = select(v146,v154,v143)
  v156:u64 = const() {"value":1}
  v157:u64 = int.add.wrap(v142,v156)
  jump b8(v135,v136,v138,v139,v140,v157,v155,v144)
block b16(v175:readbuf,v176:mutbuf,v178:u64,v179:u64,v180:u64)
  v195:u64 = call(v175,v179,v178) {"function":"modulep0_f15"}
  v196:bool = compare.lt(v195,v178)
  branch v196 b18(v175,v176,v178,v179,v180,v195) b19(v175,v176,v178,v179,v180,v195,v196)
block b18(v197:readbuf,v198:mutbuf,v200:u64,v201:u64,v202:u64,v207:u64)
  v221:usize = int.cast(v207) {"mode":"wrap"}
  v222:u8 = buffer.load(v197,v221)
  v223:u64 = int.cast(v222) {"mode":"wrap"}
  v224:u64 = const() {"value":58}
  v225:bool = compare.eq(v223,v224)
  jump b19(v197,v198,v200,v201,v202,v207,v225)
block b19(v209:readbuf,v210:mutbuf,v212:u64,v213:u64,v214:u64,v219:u64,v220:bool)
  branch v220 b20(v209,v210,v212,v213,v214,v219) b3(v209,v210,v212,v213,v214)
block b20(v226:readbuf,v227:mutbuf,v229:u64,v230:u64,v231:u64,v236:u64)
  v248:u64 = const() {"value":1}
  v249:u64 = int.add.wrap(v236,v248)
  v250:u64 = call(v226,v249,v229) {"function":"modulep0_f15"}
  v251:bool = compare.lt(v250,v229)
  branch v251 b22(v226,v227,v229,v230,v231,v250) b23(v226,v227,v229,v230,v231,v250,v251)
block b22(v252:readbuf,v253:mutbuf,v255:u64,v256:u64,v257:u64,v263:u64)
  v278:usize = int.cast(v263) {"mode":"wrap"}
  v279:u8 = buffer.load(v252,v278)
  v280:u64 = int.cast(v279) {"mode":"wrap"}
  v281:u64 = const() {"value":34}
  v282:bool = compare.eq(v280,v281)
  jump b23(v252,v253,v255,v256,v257,v263,v282)
block b23(v265:readbuf,v266:mutbuf,v268:u64,v269:u64,v270:u64,v276:u64,v277:bool)
  branch v277 b24(v265,v266,v268,v276) b3(v265,v266,v268,v269,v270)
block b24(v283:readbuf,v284:mutbuf,v286:u64,v294:u64)
  v307:u64 = const() {"value":1}
  v308:u64 = int.add.wrap(v294,v307)
  v309:bool = const() {"value":true}
  jump b26(v283,v284,v286,v308,v309,v308)
block b26(v310:readbuf,v311:mutbuf,v313:u64,v314:u64,v319:bool,v322:u64)
  branch v319 b27(v310,v311,v313,v314,v319,v322) b28(v310,v311,v314,v322)
block b27(v323:readbuf,v324:mutbuf,v326:u64,v327:u64,v332:bool,v335:u64)
  v349:u64 = call(v323,v327,v326) {"function":"modulep0_f37"}
  v350:u64 = const() {"value":4294967295}
  v351:u64 = bit.and(v349,v350)
  v352:u64 = const() {"value":32}
  v353:u64 = int.shr.checked(v349,v352)
  v354:u64 = const() {"value":1114112}
  v355:bool = compare.eq(v351,v354)
  v356:bool = const() {"value":false}
  v357:bool = select(v355,v356,v332)
  jump b26(v323,v324,v326,v353,v357,v335)
block b28(v336:readbuf,v337:mutbuf,v340:u64,v348:u64)
  v358:u64 = const() {"value":9}
  v359:u64 = const() {"value":20}
  v360:u64 = const() {"value":0}
  v361:u64 = const() {"value":1}
  v362:u64 = int.sub.wrap(v340,v361)
  v363:u64 = const() {"value":2}
  v364:u64 = call(v337,v358,v359,v360,v348,v362,v348,v362,v363) {"function":"modulep0_f21"}
  ret(v360)
end
fn modulep0_f8(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = call(v0,v3,v4) {"function":"modulep0_f24"}
  v7:u64 = call(v0,v6,v4) {"function":"modulep0_f13"}
  v8:bool = compare.eq(v6,v3)
  v9:u64 = const() {"value":18446744073709551615}
  v10:bool = compare.eq(v7,v9)
  v11:bool = bool.or(v8,v10)
  branch v11 b1(v0,v1,v2) b2(v0,v1,v2,v3,v5,v6,v7)
block b1(v12:readbuf,v13:mutbuf,v14:mutbuf)
  v28:u64 = const() {"value":18446744073709551615}
  ret(v28)
block b2(v20:readbuf,v21:mutbuf,v22:mutbuf,v23:u64,v25:u64,v26:u64,v27:u64)
  v29:u64 = const() {"value":10}
  v30:u64 = const() {"value":2482720789563012130}
  v31:u64 = const() {"value":8762}
  v32:u64 = const() {"value":0}
  v33:u64 = call(v21,v22,v29,v30,v31,v32,v32,v32,v32) {"function":"modulep0_f29"}
  v34:u64 = call(v20,v21,v22,v23,v26) {"function":"modulep0_f19"}
  v35:u64 = call(v22,v29,v25,v32,v23,v26,v23,v26,v32) {"function":"modulep0_f21"}
  v36:u64 = const() {"value":9}
  v37:u64 = const() {"value":2482441560564837410}
  v38:u64 = const() {"value":58}
  v39:u64 = call(v21,v22,v36,v37,v38,v32,v32,v32,v32) {"function":"modulep0_f29"}
  v40:u64 = const() {"value":1}
  v41:u64 = int.add.wrap(v26,v40)
  v42:u64 = const() {"value":5}
  v43:u64 = int.sub.wrap(v25,v42)
  v44:u64 = call(v20,v21,v22,v41,v27,v32,v43) {"function":"modulep0_f9"}
  v45:u64 = const() {"value":216}
  v46:usize = int.cast(v45) {"mode":"wrap"}
  v47:u64 = buffer.load.u64.le(v22,v46)
  v48:u64 = int.add.wrap(v47,v26)
  v49:u64 = int.sub.wrap(v48,v23)
  v50:u64 = const() {"value":232}
  v51:usize = int.cast(v50) {"mode":"wrap"}
  v52:u64 = buffer.load.u64.le(v22,v51)
  v53:u64 = int.add.wrap(v49,v52)
  _ = buffer.store.u64.le(v22,v46,v53)
  v54:bool = compare.ne(v44,v32)
  branch v54 b3(v20,v21,v22,v44) b4(v20,v21,v22,v27)
block b3(v55:readbuf,v56:mutbuf,v57:mutbuf,v63:u64)
  v73:u64 = const() {"value":8}
  v74:usize = int.cast(v73) {"mode":"wrap"}
  _ = buffer.store.u64.le(v57,v74,v63)
  v75:u64 = const() {"value":18446744073709551615}
  ret(v75)
block b4(v64:readbuf,v65:mutbuf,v66:mutbuf,v71:u64)
  v76:u64 = const() {"value":1}
  v77:u64 = int.add.wrap(v71,v76)
  ret(v77)
end
fn modulep0_f9(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64,v6:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64,v6:u64)
  v7:u64 = const() {"value":91}
  v8:u64 = call(v1,v2,v7) {"function":"modulep0_f20"}
  v9:u64 = const() {"value":232}
  v10:u64 = const() {"value":0}
  v11:usize = int.cast(v9) {"mode":"wrap"}
  _ = buffer.store.u64.le(v2,v11,v10)
  v12:u64 = call(v0,v3,v4) {"function":"modulep0_f17"}
  jump b1(v0,v1,v2,v4,v5,v6,v12,v10)
block b1(v13:readbuf,v14:mutbuf,v15:mutbuf,v17:u64,v18:u64,v19:u64,v20:u64,v21:u64)
  v22:bool = compare.lt(v20,v17)
  branch v22 b2(v13,v14,v15,v17,v18,v19,v20,v21) b3(v13,v14,v15)
block b2(v23:readbuf,v24:mutbuf,v25:mutbuf,v27:u64,v28:u64,v29:u64,v30:u64,v31:u64)
  v41:u64 = const() {"value":256}
  v42:bool = compare.ge(v31,v41)
  branch v42 b4(v23,v24,v25) b5(v23,v24,v25,v27,v28,v29,v30,v31)
block b3(v32:readbuf,v33:mutbuf,v34:mutbuf)
  v462:u64 = const() {"value":93}
  v463:u64 = call(v33,v34,v462) {"function":"modulep0_f20"}
  v464:u64 = const() {"value":0}
  ret(v464)
block b4(v43:readbuf,v44:mutbuf,v45:mutbuf)
  v61:u64 = const() {"value":4294967294}
  ret(v61)
block b5(v52:readbuf,v53:mutbuf,v54:mutbuf,v56:u64,v57:u64,v58:u64,v59:u64,v60:u64)
  v62:u64 = call(v52,v59,v56) {"function":"modulep0_f24"}
  v63:bool = compare.eq(v62,v59)
  branch v63 b6(v52,v53,v54) b7(v52,v53,v54,v56,v57,v58,v59,v60,v62)
block b6(v64:readbuf,v65:mutbuf,v66:mutbuf)
  v84:u64 = const() {"value":4294967295}
  ret(v84)
block b7(v74:readbuf,v75:mutbuf,v76:mutbuf,v78:u64,v79:u64,v80:u64,v81:u64,v82:u64,v83:u64)
  v85:u64 = const() {"value":232}
  v86:usize = int.cast(v85) {"mode":"wrap"}
  v87:u64 = buffer.load.u64.le(v76,v86)
  v88:u64 = int.add.wrap(v87,v83)
  v89:u64 = int.sub.wrap(v88,v81)
  v90:u64 = const() {"value":0}
  v91:bool = compare.eq(v82,v90)
  v92:u64 = const() {"value":1}
  v93:u64 = select(v91,v90,v92)
  v94:u64 = int.add.wrap(v89,v93)
  _ = buffer.store.u64.le(v76,v86,v94)
  v95:bool = compare.ne(v80,v90)
  branch v95 b8(v74,v75,v76,v78,v79,v80,v81,v82,v83) b13(v74,v75,v76,v78,v79,v80,v81,v82,v83)
block b8(v96:readbuf,v97:mutbuf,v98:mutbuf,v100:u64,v101:u64,v102:u64,v103:u64,v104:u64,v105:u64)
  v116:u64 = const() {"value":1}
  v117:bool = compare.eq(v101,v116)
  v118:u64 = const() {"value":7}
  v119:u64 = const() {"value":8}
  v120:u64 = select(v117,v118,v119)
  v121:u64 = const() {"value":26}
  v122:bool = compare.eq(v102,v121)
  branch v122 b10(v96,v97,v98,v100,v101,v102,v103,v104,v105) b11(v96,v97,v98,v100,v101,v102,v103,v104,v105,v120)
block b10(v123:readbuf,v124:mutbuf,v125:mutbuf,v127:u64,v128:u64,v129:u64,v130:u64,v131:u64,v132:u64)
  v145:u64 = const() {"value":12}
  v146:u64 = const() {"value":192}
  v147:usize = int.cast(v146) {"mode":"wrap"}
  v148:u64 = buffer.load.u64.le(v125,v147)
  v149:u64 = const() {"value":200}
  v150:usize = int.cast(v149) {"mode":"wrap"}
  v151:u64 = buffer.load.u64.le(v125,v150)
  v152:u64 = const() {"value":0}
  v153:u64 = call(v125,v145,v129,v131,v148,v151,v130,v132,v152) {"function":"modulep0_f21"}
  jump b13(v123,v124,v125,v127,v128,v129,v130,v131,v132)
block b11(v134:readbuf,v135:mutbuf,v136:mutbuf,v138:u64,v139:u64,v140:u64,v141:u64,v142:u64,v143:u64,v144:u64)
  v154:u64 = const() {"value":0}
  v155:u64 = call(v136,v144,v140,v142,v141,v143,v141,v143,v154) {"function":"modulep0_f21"}
  jump b13(v134,v135,v136,v138,v139,v140,v141,v142,v143)
block b13(v167:readbuf,v168:mutbuf,v169:mutbuf,v171:u64,v172:u64,v173:u64,v174:u64,v175:u64,v176:u64)
  v177:u64 = const() {"value":0}
  v178:bool = compare.ne(v175,v177)
  branch v178 b14(v167,v168,v169,v171,v172,v173,v174,v175,v176) b16(v167,v168,v169,v171,v172,v173,v174,v175,v176)
block b14(v179:readbuf,v180:mutbuf,v181:mutbuf,v183:u64,v184:u64,v185:u64,v186:u64,v187:u64,v188:u64)
  v199:u64 = const() {"value":44}
  v200:u64 = call(v180,v181,v199) {"function":"modulep0_f20"}
  jump b16(v179,v180,v181,v183,v184,v185,v186,v187,v188)
block b16(v201:readbuf,v202:mutbuf,v203:mutbuf,v205:u64,v206:u64,v207:u64,v208:u64,v209:u64,v210:u64)
  v211:u64 = const() {"value":1}
  v212:bool = compare.eq(v206,v211)
  branch v212 b17(v201,v202,v203,v205,v206,v207,v208,v209,v210) b18(v201,v202,v203,v205,v206,v207,v208,v209,v210)
block b17(v213:readbuf,v214:mutbuf,v215:mutbuf,v217:u64,v218:u64,v219:u64,v220:u64,v221:u64,v222:u64)
  v233:u64 = const() {"value":9}
  v234:u64 = const() {"value":4189022123868430971}
  v235:u64 = const() {"value":34}
  v236:u64 = const() {"value":0}
  v237:u64 = call(v214,v215,v233,v234,v235,v236,v236,v236,v236) {"function":"modulep0_f29"}
  jump b19(v213,v214,v215,v217,v218,v219,v220,v221,v222)
block b18(v223:readbuf,v224:mutbuf,v225:mutbuf,v227:u64,v228:u64,v229:u64,v230:u64,v231:u64,v232:u64)
  v238:u64 = const() {"value":34}
  v239:u64 = call(v224,v225,v238) {"function":"modulep0_f20"}
  jump b19(v223,v224,v225,v227,v228,v229,v230,v231,v232)
block b19(v240:readbuf,v241:mutbuf,v242:mutbuf,v244:u64,v245:u64,v246:u64,v247:u64,v248:u64,v249:u64)
  v250:u64 = call(v240,v241,v242,v247,v249) {"function":"modulep0_f19"}
  v251:u64 = const() {"value":34}
  v252:u64 = call(v241,v242,v251) {"function":"modulep0_f20"}
  v253:u64 = call(v240,v249,v244) {"function":"modulep0_f17"}
  v254:u64 = const() {"value":1}
  v255:bool = compare.eq(v245,v254)
  branch v255 b20(v240,v241,v242,v244,v245,v246,v253,v248) b28(v240,v241,v242,v244,v245,v246,v253,v248)
block b20(v256:readbuf,v257:mutbuf,v258:mutbuf,v260:u64,v261:u64,v262:u64,v263:u64,v264:u64)
  v276:bool = compare.eq(v263,v260)
  branch v276 b23(v256,v257,v258,v260,v261,v262,v263,v264,v276) b22(v256,v257,v258,v260,v261,v262,v263,v264)
block b22(v277:readbuf,v278:mutbuf,v279:mutbuf,v281:u64,v282:u64,v283:u64,v284:u64,v285:u64)
  v299:usize = int.cast(v284) {"mode":"wrap"}
  v300:u8 = buffer.load(v277,v299)
  v301:u64 = int.cast(v300) {"mode":"wrap"}
  v302:u64 = const() {"value":58}
  v303:bool = compare.ne(v301,v302)
  jump b23(v277,v278,v279,v281,v282,v283,v284,v285,v303)
block b23(v288:readbuf,v289:mutbuf,v290:mutbuf,v292:u64,v293:u64,v294:u64,v295:u64,v296:u64,v298:bool)
  branch v298 b24(v288,v289,v290) b25(v288,v289,v290,v292,v293,v294,v295,v296)
block b24(v304:readbuf,v305:mutbuf,v306:mutbuf)
  v324:u64 = const() {"value":4294967295}
  ret(v324)
block b25(v314:readbuf,v315:mutbuf,v316:mutbuf,v318:u64,v319:u64,v320:u64,v321:u64,v322:u64)
  v325:u64 = const() {"value":1}
  v326:u64 = int.add.wrap(v321,v325)
  v327:u64 = call(v314,v326,v318) {"function":"modulep0_f17"}
  v328:u64 = call(v314,v327,v318) {"function":"modulep0_f24"}
  v329:bool = compare.eq(v328,v327)
  branch v329 b26(v314,v315,v316) b27(v314,v315,v316,v318,v319,v320,v327,v322,v328)
block b26(v330:readbuf,v331:mutbuf,v332:mutbuf)
  v350:u64 = const() {"value":4294967295}
  ret(v350)
block b27(v340:readbuf,v341:mutbuf,v342:mutbuf,v344:u64,v345:u64,v346:u64,v347:u64,v348:u64,v349:u64)
  v351:u64 = const() {"value":232}
  v352:usize = int.cast(v351) {"mode":"wrap"}
  v353:u64 = buffer.load.u64.le(v342,v352)
  v354:u64 = const() {"value":1}
  v355:u64 = int.add.wrap(v353,v354)
  v356:u64 = int.add.wrap(v355,v349)
  v357:u64 = int.sub.wrap(v356,v347)
  _ = buffer.store.u64.le(v342,v352,v357)
  v358:u64 = const() {"value":9}
  v359:u64 = const() {"value":4189022137156379180}
  v360:u64 = const() {"value":34}
  v361:u64 = const() {"value":0}
  v362:u64 = call(v341,v342,v358,v359,v360,v361,v361,v361,v361) {"function":"modulep0_f29"}
  v363:u64 = call(v340,v341,v342,v347,v349) {"function":"modulep0_f19"}
  v364:u64 = const() {"value":2}
  v365:u64 = const() {"value":32034}
  v366:u64 = call(v341,v342,v364,v365,v361,v361,v361,v361,v361) {"function":"modulep0_f29"}
  v367:u64 = call(v340,v349,v344) {"function":"modulep0_f17"}
  jump b28(v340,v341,v342,v344,v345,v346,v367,v348)
block b28(v368:readbuf,v369:mutbuf,v370:mutbuf,v372:u64,v373:u64,v374:u64,v375:u64,v376:u64)
  v378:u64 = const() {"value":1}
  v379:u64 = int.add.wrap(v376,v378)
  v380:bool = compare.lt(v375,v372)
  branch v380 b29(v368,v369,v370,v372,v373,v374,v375,v379) b1(v368,v369,v370,v372,v373,v374,v375,v379)
block b29(v381:readbuf,v382:mutbuf,v383:mutbuf,v385:u64,v386:u64,v387:u64,v388:u64,v389:u64)
  v401:usize = int.cast(v388) {"mode":"wrap"}
  v402:u8 = buffer.load(v381,v401)
  v403:u64 = int.cast(v402) {"mode":"wrap"}
  v404:u64 = const() {"value":44}
  v405:bool = compare.ne(v403,v404)
  branch v405 b31(v381,v382,v383) b32(v381,v382,v383,v385,v386,v387,v388,v389)
block b31(v406:readbuf,v407:mutbuf,v408:mutbuf)
  v426:u64 = const() {"value":4294967295}
  ret(v426)
block b32(v416:readbuf,v417:mutbuf,v418:mutbuf,v420:u64,v421:u64,v422:u64,v423:u64,v424:u64)
  v427:u64 = const() {"value":1}
  v428:u64 = int.add.wrap(v423,v427)
  v429:u64 = call(v416,v428,v420) {"function":"modulep0_f17"}
  v430:bool = compare.eq(v429,v420)
  branch v430 b33(v416,v417,v418) b1(v416,v417,v418,v420,v421,v422,v429,v424)
block b33(v431:readbuf,v432:mutbuf,v433:mutbuf)
  v451:u64 = const() {"value":4294967295}
  ret(v451)
end
fn modulep0_f10(v0:readbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = call(v0,v2,v3) {"function":"modulep0_f17"}
  v5:bool = compare.eq(v4,v3)
  branch v5 b2(v0,v1,v3,v4,v5) b1(v0,v1,v3,v4)
block b1(v6:readbuf,v7:mutbuf,v9:u64,v10:u64)
  v18:usize = int.cast(v10) {"mode":"wrap"}
  v19:u8 = buffer.load(v6,v18)
  v20:u64 = int.cast(v19) {"mode":"wrap"}
  v21:u64 = const() {"value":91}
  v22:bool = compare.ne(v20,v21)
  jump b2(v6,v7,v9,v10,v22)
block b2(v12:readbuf,v13:mutbuf,v15:u64,v16:u64,v17:bool)
  branch v17 b3(v12,v13) b4(v12,v13,v15,v16)
block b3(v23:readbuf,v24:mutbuf)
  v33:u64 = const() {"value":0}
  ret(v33)
block b4(v28:readbuf,v29:mutbuf,v31:u64,v32:u64)
  v34:u64 = const() {"value":1}
  v35:u64 = int.add.wrap(v32,v34)
  v36:u64 = call(v28,v35,v31) {"function":"modulep0_f17"}
  v37:u64 = const() {"value":0}
  jump b5(v28,v29,v31,v36,v37)
block b5(v38:readbuf,v39:mutbuf,v41:u64,v42:u64,v43:u64)
  v44:bool = compare.lt(v42,v41)
  branch v44 b6(v38,v39,v41,v42,v43) b7(v38,v39,v41,v42,v43,v44)
block b6(v45:readbuf,v46:mutbuf,v48:u64,v49:u64,v50:u64)
  v59:usize = int.cast(v49) {"mode":"wrap"}
  v60:u8 = buffer.load(v45,v59)
  v61:u64 = int.cast(v60) {"mode":"wrap"}
  v62:u64 = const() {"value":93}
  v63:bool = compare.ne(v61,v62)
  jump b7(v45,v46,v48,v49,v50,v63)
block b7(v52:readbuf,v53:mutbuf,v55:u64,v56:u64,v57:u64,v58:bool)
  branch v58 b8(v52,v53,v55,v56,v57) b9(v52,v53,v55,v56)
block b8(v64:readbuf,v65:mutbuf,v67:u64,v68:u64,v69:u64)
  v76:u64 = const() {"value":256}
  v77:bool = compare.ge(v69,v76)
  branch v77 b10(v64,v65) b11(v64,v65,v67,v68,v69)
block b9(v70:readbuf,v71:mutbuf,v73:u64,v74:u64)
  v395:bool = compare.eq(v74,v73)
  branch v395 b41(v70,v71,v73,v74,v395) b40(v70,v71,v73,v74)
block b10(v78:readbuf,v79:mutbuf)
  v90:u64 = const() {"value":0}
  ret(v90)
block b11(v84:readbuf,v85:mutbuf,v87:u64,v88:u64,v89:u64)
  v91:u64 = const() {"value":4}
  v92:u64 = const() {"value":1819047278}
  v93:u64 = const() {"value":0}
  v94:u64 = call(v84,v88,v87,v91,v92,v93,v93) {"function":"modulep0_f28"}
  v95:u64 = const() {"value":1}
  v96:bool = compare.eq(v94,v95)
  branch v96 b12(v84,v85,v87,v88,v89) b13(v84,v85,v87,v88,v89)
block b12(v97:readbuf,v98:mutbuf,v100:u64,v101:u64,v102:u64)
  v109:u64 = const() {"value":11}
  v110:u64 = const() {"value":24}
  v111:u64 = const() {"value":4}
  v112:u64 = int.add.wrap(v101,v111)
  v113:u64 = const() {"value":18446744073709551615}
  v114:u64 = const() {"value":3}
  v115:u64 = call(v98,v109,v110,v102,v101,v112,v113,v113,v114) {"function":"modulep0_f21"}
  jump b28(v97,v98,v100,v112,v102)
block b13(v103:readbuf,v104:mutbuf,v106:u64,v107:u64,v108:u64)
  v116:usize = int.cast(v107) {"mode":"wrap"}
  v117:u8 = buffer.load(v103,v116)
  v118:u64 = int.cast(v117) {"mode":"wrap"}
  v119:u64 = const() {"value":34}
  v120:bool = compare.ne(v118,v119)
  branch v120 b14(v103,v104) b15(v103,v104,v106,v107,v108)
block b14(v121:readbuf,v122:mutbuf)
  v133:u64 = const() {"value":0}
  ret(v133)
block b15(v127:readbuf,v128:mutbuf,v130:u64,v131:u64,v132:u64)
  v134:u64 = const() {"value":1}
  v135:u64 = int.add.wrap(v131,v134)
  v136:u64 = const() {"value":0}
  v137:bool = const() {"value":true}
  jump b16(v127,v128,v130,v135,v132,v135,v136,v137)
block b16(v138:readbuf,v139:mutbuf,v141:u64,v142:u64,v143:u64,v144:u64,v145:u64,v146:bool)
  branch v146 b17(v138,v139,v141,v142,v143,v144,v145,v146) b18(v138,v139,v141,v142,v143,v144,v145)
block b17(v147:readbuf,v148:mutbuf,v150:u64,v151:u64,v152:u64,v153:u64,v154:u64,v155:bool)
  v165:u64 = call(v147,v151,v150) {"function":"modulep0_f37"}
  v166:u64 = const() {"value":4294967295}
  v167:u64 = bit.and(v165,v166)
  v168:u64 = const() {"value":1114112}
  v169:bool = compare.eq(v167,v168)
  branch v169 b19(v147,v148,v150,v152,v153,v154,v165) b20(v147,v148,v150,v152,v153,v154,v155,v165,v167)
block b18(v156:readbuf,v157:mutbuf,v159:u64,v160:u64,v161:u64,v162:u64,v163:u64)
  v267:u64 = const() {"value":0}
  v268:bool = compare.eq(v163,v267)
  branch v268 b26(v156,v157) b27(v156,v157,v159,v160,v161,v162)
block b19(v170:readbuf,v171:mutbuf,v173:u64,v175:u64,v176:u64,v177:u64,v179:u64)
  v192:bool = const() {"value":false}
  jump b25(v170,v171,v173,v175,v176,v177,v192,v179)
block b20(v181:readbuf,v182:mutbuf,v184:u64,v186:u64,v187:u64,v188:u64,v189:bool,v190:u64,v191:u64)
  v193:u64 = call(v191) {"function":"modulep0_f25"}
  v194:u64 = const() {"value":0}
  v195:bool = compare.eq(v193,v194)
  v196:bool = compare.eq(v188,v194)
  v197:u64 = const() {"value":48}
  v198:bool = compare.lt(v191,v197)
  v199:bool = bool.or(v196,v198)
  v200:u64 = const() {"value":57}
  v201:bool = compare.gt(v191,v200)
  v202:bool = bool.or(v199,v201)
  v203:bool = bool.and(v195,v202)
  branch v203 b21(v181,v182) b22(v181,v182,v184,v186,v187,v188,v189,v190)
block b21(v204:readbuf,v205:mutbuf)
  v226:u64 = const() {"value":0}
  ret(v226)
block b22(v215:readbuf,v216:mutbuf,v218:u64,v220:u64,v221:u64,v222:u64,v223:bool,v224:u64)
  v227:u64 = const() {"value":1}
  v228:u64 = int.add.wrap(v222,v227)
  v229:u64 = const() {"value":128}
  v230:bool = compare.gt(v228,v229)
  branch v230 b23(v215,v216) b25(v215,v216,v218,v220,v221,v228,v223,v224)
block b23(v231:readbuf,v232:mutbuf)
  v253:u64 = const() {"value":0}
  ret(v253)
block b25(v254:readbuf,v255:mutbuf,v257:u64,v259:u64,v260:u64,v261:u64,v262:bool,v263:u64)
  v265:u64 = const() {"value":32}
  v266:u64 = int.shr.checked(v263,v265)
  jump b16(v254,v255,v257,v266,v259,v260,v261,v262)
block b26(v269:readbuf,v270:mutbuf)
  v287:u64 = const() {"value":0}
  ret(v287)
block b27(v278:readbuf,v279:mutbuf,v281:u64,v282:u64,v283:u64,v284:u64)
  v288:u64 = const() {"value":11}
  v289:u64 = const() {"value":24}
  v290:u64 = const() {"value":1}
  v291:u64 = int.sub.wrap(v282,v290)
  v292:u64 = const() {"value":2}
  v293:u64 = call(v279,v288,v289,v283,v284,v291,v284,v291,v292) {"function":"modulep0_f21"}
  jump b28(v278,v279,v281,v282,v283)
block b28(v294:readbuf,v295:mutbuf,v297:u64,v298:u64,v299:u64)
  v300:u64 = const() {"value":1}
  v301:u64 = int.add.wrap(v299,v300)
  v302:u64 = call(v294,v298,v297) {"function":"modulep0_f17"}
  v303:bool = compare.lt(v302,v297)
  branch v303 b29(v294,v295,v297,v302,v301) b30(v294,v295,v297,v302,v301,v303)
block b29(v304:readbuf,v305:mutbuf,v307:u64,v308:u64,v309:u64)
  v318:usize = int.cast(v308) {"mode":"wrap"}
  v319:u8 = buffer.load(v304,v318)
  v320:u64 = int.cast(v319) {"mode":"wrap"}
  v321:u64 = const() {"value":93}
  v322:bool = compare.ne(v320,v321)
  jump b30(v304,v305,v307,v308,v309,v322)
block b30(v311:readbuf,v312:mutbuf,v314:u64,v315:u64,v316:u64,v317:bool)
  branch v317 b31(v311,v312,v314,v315,v316) b5(v311,v312,v314,v315,v316)
block b31(v323:readbuf,v324:mutbuf,v326:u64,v327:u64,v328:u64)
  v335:usize = int.cast(v327) {"mode":"wrap"}
  v336:u8 = buffer.load(v323,v335)
  v337:u64 = int.cast(v336) {"mode":"wrap"}
  v338:u64 = const() {"value":44}
  v339:bool = compare.ne(v337,v338)
  branch v339 b33(v323,v324) b34(v323,v324,v326,v327,v328)
block b33(v340:readbuf,v341:mutbuf)
  v352:u64 = const() {"value":0}
  ret(v352)
block b34(v346:readbuf,v347:mutbuf,v349:u64,v350:u64,v351:u64)
  v353:u64 = const() {"value":1}
  v354:u64 = int.add.wrap(v350,v353)
  v355:u64 = call(v346,v354,v349) {"function":"modulep0_f17"}
  v356:bool = compare.eq(v355,v349)
  branch v356 b36(v346,v347,v349,v355,v351,v356) b35(v346,v347,v349,v355,v351)
block b35(v357:readbuf,v358:mutbuf,v360:u64,v361:u64,v362:u64)
  v371:usize = int.cast(v361) {"mode":"wrap"}
  v372:u8 = buffer.load(v357,v371)
  v373:u64 = int.cast(v372) {"mode":"wrap"}
  v374:u64 = const() {"value":93}
  v375:bool = compare.eq(v373,v374)
  jump b36(v357,v358,v360,v361,v362,v375)
block b36(v364:readbuf,v365:mutbuf,v367:u64,v368:u64,v369:u64,v370:bool)
  branch v370 b37(v364,v365) b5(v364,v365,v367,v368,v369)
block b37(v376:readbuf,v377:mutbuf)
  v388:u64 = const() {"value":0}
  ret(v388)
block b40(v396:readbuf,v397:mutbuf,v399:u64,v400:u64)
  v410:usize = int.cast(v400) {"mode":"wrap"}
  v411:u8 = buffer.load(v396,v410)
  v412:u64 = int.cast(v411) {"mode":"wrap"}
  v413:u64 = const() {"value":93}
  v414:bool = compare.ne(v412,v413)
  jump b41(v396,v397,v399,v400,v414)
block b41(v403:readbuf,v404:mutbuf,v406:u64,v407:u64,v409:bool)
  branch v409 b43(v403,v404,v409) b42(v403,v404,v406,v407)
block b42(v415:readbuf,v416:mutbuf,v418:u64,v419:u64)
  v429:u64 = const() {"value":1}
  v430:u64 = int.add.wrap(v419,v429)
  v431:u64 = call(v415,v430,v418) {"function":"modulep0_f17"}
  v432:bool = compare.ne(v431,v418)
  jump b43(v415,v416,v432)
block b43(v422:readbuf,v423:mutbuf,v428:bool)
  v433:u64 = const() {"value":0}
  v434:u64 = const() {"value":1}
  v435:u64 = select(v428,v433,v434)
  ret(v435)
end
fn modulep0_f11(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64)
  v6:u64 = call(v0,v1,v2,v3,v4,v5) {"function":"modulep0_f30"}
  v7:u64 = const() {"value":2}
  v8:bool = compare.eq(v6,v7)
  branch v8 b1(v0,v1) b2(v0,v1,v6)
block b1(v9:readbuf,v10:mutbuf)
  v23:u64 = const() {"value":4294967294}
  ret(v23)
block b2(v16:readbuf,v17:mutbuf,v22:u64)
  v24:u64 = const() {"value":0}
  v25:bool = compare.ne(v22,v24)
  v26:u64 = const() {"value":4294967295}
  v27:u64 = select(v25,v26,v24)
  ret(v27)
end
fn modulep0_f12(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":0}
  jump b1(v0,v2,v3,v1)
block b1(v4:readbuf,v6:u64,v7:u64,v8:u64)
  v9:bool = compare.lt(v8,v6)
  branch v9 b2(v4,v6,v7,v8) b3(v4,v7)
block b2(v10:readbuf,v12:u64,v13:u64,v14:u64)
  v20:usize = int.cast(v14) {"mode":"wrap"}
  v21:u8 = buffer.load(v10,v20)
  v22:u64 = int.cast(v21) {"mode":"wrap"}
  v23:u64 = const() {"value":32}
  v24:bool = compare.eq(v22,v23)
  v25:u64 = const() {"value":9}
  v26:bool = compare.eq(v22,v25)
  v27:bool = bool.or(v24,v26)
  v28:u64 = const() {"value":10}
  v29:bool = compare.eq(v22,v28)
  v30:bool = bool.or(v27,v29)
  v31:u64 = const() {"value":13}
  v32:bool = compare.eq(v22,v31)
  v33:bool = bool.or(v30,v32)
  branch v33 b4(v10,v12,v13,v14) b5(v10,v12,v13,v14,v22)
block b3(v15:readbuf,v18:u64)
  ret(v18)
block b4(v34:readbuf,v36:u64,v37:u64,v38:u64)
  v46:u64 = const() {"value":1}
  v47:u64 = int.add.wrap(v38,v46)
  jump b1(v34,v36,v37,v47)
block b5(v40:readbuf,v42:u64,v43:u64,v44:u64,v45:u64)
  v48:u64 = const() {"value":34}
  v49:bool = compare.eq(v45,v48)
  branch v49 b6(v40,v42,v43,v44) b7(v40,v42,v43,v44,v45)
block b6(v50:readbuf,v52:u64,v53:u64,v54:u64)
  v62:u64 = const() {"value":2}
  v63:u64 = int.add.wrap(v53,v62)
  v64:u64 = const() {"value":1}
  v65:u64 = int.add.wrap(v54,v64)
  v66:bool = const() {"value":true}
  jump b8(v50,v52,v63,v65,v66)
block b7(v56:readbuf,v58:u64,v59:u64,v60:u64,v61:u64)
  v242:u64 = const() {"value":1}
  v243:u64 = int.add.wrap(v59,v242)
  v244:u64 = const() {"value":45}
  v245:bool = compare.eq(v61,v244)
  branch v245 b22(v56,v58,v243,v60) b23(v56,v58,v243,v60,v245)
block b8(v67:readbuf,v69:u64,v70:u64,v71:u64,v73:bool)
  branch v73 b9(v67,v69,v70,v71,v73) b1(v67,v69,v70,v71)
block b9(v74:readbuf,v76:u64,v77:u64,v78:u64,v80:bool)
  v88:u64 = call(v74,v78,v76) {"function":"modulep0_f37"}
  v89:u64 = const() {"value":4294967295}
  v90:u64 = bit.and(v88,v89)
  v91:u64 = const() {"value":1114112}
  v92:bool = compare.eq(v90,v91)
  branch v92 b11(v74,v76,v77,v88) b12(v74,v76,v77,v80,v88,v90)
block b11(v93:readbuf,v95:u64,v96:u64,v100:u64)
  v111:bool = const() {"value":false}
  jump b21(v93,v95,v96,v111,v100)
block b12(v102:readbuf,v104:u64,v105:u64,v108:bool,v109:u64,v110:u64)
  v112:u64 = const() {"value":1114111}
  v113:bool = compare.gt(v110,v112)
  branch v113 b13(v102) b14(v102,v104,v105,v108,v109,v110)
block b13(v114:readbuf)
  v132:u64 = const() {"value":8388609}
  ret(v132)
block b14(v123:readbuf,v125:u64,v126:u64,v129:bool,v130:u64,v131:u64)
  v133:u64 = const() {"value":1}
  v134:u64 = const() {"value":34}
  v135:bool = compare.eq(v131,v134)
  v136:u64 = const() {"value":92}
  v137:bool = compare.eq(v131,v136)
  v138:bool = bool.or(v135,v137)
  v139:u64 = const() {"value":8}
  v140:bool = compare.eq(v131,v139)
  v141:bool = bool.or(v138,v140)
  v142:u64 = const() {"value":9}
  v143:bool = compare.eq(v131,v142)
  v144:bool = bool.or(v141,v143)
  v145:u64 = const() {"value":10}
  v146:bool = compare.eq(v131,v145)
  v147:bool = bool.or(v144,v146)
  v148:u64 = const() {"value":12}
  v149:bool = compare.eq(v131,v148)
  v150:bool = bool.or(v147,v149)
  v151:u64 = const() {"value":13}
  v152:bool = compare.eq(v131,v151)
  v153:bool = bool.or(v150,v152)
  branch v153 b15(v123,v125,v126,v129,v130) b16(v123,v125,v126,v129,v130,v131,v133)
block b15(v154:readbuf,v156:u64,v157:u64,v160:bool,v161:u64)
  v174:u64 = const() {"value":2}
  jump b20(v154,v156,v157,v160,v161,v174)
block b16(v164:readbuf,v166:u64,v167:u64,v170:bool,v171:u64,v172:u64,v173:u64)
  v175:u64 = const() {"value":32}
  v176:bool = compare.lt(v172,v175)
  branch v176 b17(v164,v166,v167,v170,v171) b18(v164,v166,v167,v170,v171,v172,v173)
block b17(v177:readbuf,v179:u64,v180:u64,v183:bool,v184:u64)
  v197:u64 = const() {"value":6}
  jump b20(v177,v179,v180,v183,v184,v197)
block b18(v187:readbuf,v189:u64,v190:u64,v193:bool,v194:u64,v195:u64,v196:u64)
  v198:u64 = const() {"value":128}
  v199:bool = compare.ge(v195,v198)
  v200:u64 = const() {"value":2}
  v201:u64 = select(v199,v200,v196)
  v202:u64 = const() {"value":2048}
  v203:bool = compare.ge(v195,v202)
  v204:u64 = const() {"value":3}
  v205:u64 = select(v203,v204,v201)
  v206:u64 = const() {"value":65536}
  v207:bool = compare.ge(v195,v206)
  v208:u64 = const() {"value":4}
  v209:u64 = select(v207,v208,v205)
  jump b20(v187,v189,v190,v193,v194,v209)
block b20(v220:readbuf,v222:u64,v223:u64,v226:bool,v227:u64,v229:u64)
  v230:u64 = int.add.wrap(v223,v229)
  jump b21(v220,v222,v230,v226,v227)
block b21(v231:readbuf,v233:u64,v234:u64,v237:bool,v238:u64)
  v240:u64 = const() {"value":32}
  v241:u64 = int.shr.checked(v238,v240)
  jump b8(v231,v233,v234,v241,v237)
block b22(v246:readbuf,v248:u64,v249:u64,v250:u64)
  v260:u64 = const() {"value":1}
  v261:u64 = int.add.wrap(v250,v260)
  v262:bool = compare.lt(v261,v248)
  jump b23(v246,v248,v249,v250,v262)
block b23(v253:readbuf,v255:u64,v256:u64,v257:u64,v259:bool)
  branch v259 b24(v253,v255,v256,v257) b25(v253,v255,v256,v257,v259)
block b24(v263:readbuf,v265:u64,v266:u64,v267:u64)
  v277:u64 = const() {"value":1}
  v278:u64 = int.add.wrap(v267,v277)
  v279:usize = int.cast(v278) {"mode":"wrap"}
  v280:u8 = buffer.load(v263,v279)
  v281:u64 = int.cast(v280) {"mode":"wrap"}
  v282:u64 = const() {"value":48}
  v283:bool = compare.eq(v281,v282)
  jump b25(v263,v265,v266,v267,v283)
block b25(v270:readbuf,v272:u64,v273:u64,v274:u64,v276:bool)
  v284:u64 = const() {"value":1}
  v285:u64 = int.add.wrap(v274,v284)
  v286:u64 = select(v276,v285,v274)
  v287:u64 = int.add.wrap(v286,v284)
  jump b1(v270,v272,v273,v287)
end
fn modulep0_f13(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:bool = compare.ge(v1,v2)
  branch v3 b2(v0,v1,v2,v3) b1(v0,v1,v2)
block b1(v4:readbuf,v5:u64,v6:u64)
  v12:usize = int.cast(v5) {"mode":"wrap"}
  v13:u8 = buffer.load(v4,v12)
  v14:u64 = int.cast(v13) {"mode":"wrap"}
  v15:u64 = const() {"value":40}
  v16:bool = compare.ne(v14,v15)
  jump b2(v4,v5,v6,v16)
block b2(v8:readbuf,v9:u64,v10:u64,v11:bool)
  branch v11 b3(v8) b4(v8,v9,v10)
block b3(v17:readbuf)
  v23:u64 = const() {"value":18446744073709551615}
  ret(v23)
block b4(v20:readbuf,v21:u64,v22:u64)
  v24:u64 = const() {"value":1}
  v25:u64 = int.add.wrap(v21,v24)
  jump b5(v20,v22,v25)
block b5(v26:readbuf,v28:u64,v29:u64)
  v30:bool = compare.lt(v29,v28)
  branch v30 b6(v26,v28,v29) b7(v26,v28,v29,v30)
block b6(v31:readbuf,v33:u64,v34:u64)
  v41:usize = int.cast(v34) {"mode":"wrap"}
  v42:u8 = buffer.load(v31,v41)
  v43:u64 = int.cast(v42) {"mode":"wrap"}
  v44:u64 = const() {"value":41}
  v45:bool = compare.ne(v43,v44)
  jump b7(v31,v33,v34,v45)
block b7(v36:readbuf,v38:u64,v39:u64,v40:bool)
  branch v40 b8(v36,v38,v39) b9(v36,v38,v39)
block b8(v46:readbuf,v48:u64,v49:u64)
  v54:usize = int.cast(v49) {"mode":"wrap"}
  v55:u8 = buffer.load(v46,v54)
  v56:u64 = int.cast(v55) {"mode":"wrap"}
  v57:u64 = const() {"value":40}
  v58:bool = compare.eq(v56,v57)
  branch v58 b10(v46) b11(v46,v48,v49)
block b9(v50:readbuf,v52:u64,v53:u64)
  v70:bool = compare.eq(v53,v52)
  v71:u64 = const() {"value":18446744073709551615}
  v72:u64 = select(v70,v71,v53)
  ret(v72)
block b10(v59:readbuf)
  v67:u64 = const() {"value":18446744073709551615}
  ret(v67)
block b11(v63:readbuf,v65:u64,v66:u64)
  v68:u64 = const() {"value":1}
  v69:u64 = int.add.wrap(v66,v68)
  jump b5(v63,v65,v69)
end
fn modulep0_f14(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:bool = compare.ge(v1,v2)
  branch v3 b2(v0,v1,v2,v3) b1(v0,v1,v2)
block b1(v4:readbuf,v5:u64,v6:u64)
  v12:usize = int.cast(v5) {"mode":"wrap"}
  v13:u8 = buffer.load(v4,v12)
  v14:u64 = int.cast(v13) {"mode":"wrap"}
  v15:u64 = call(v14) {"function":"modulep0_f25"}
  v16:u64 = const() {"value":0}
  v17:bool = compare.eq(v15,v16)
  jump b2(v4,v5,v6,v17)
block b2(v8:readbuf,v9:u64,v10:u64,v11:bool)
  branch v11 b3(v8,v9) b4(v8,v9,v10)
block b3(v18:readbuf,v19:u64)
  ret(v19)
block b4(v21:readbuf,v22:u64,v23:u64)
  v24:u64 = const() {"value":1}
  v25:u64 = int.add.wrap(v22,v24)
  jump b5(v21,v22,v23,v25)
block b5(v26:readbuf,v27:u64,v28:u64,v29:u64)
  v30:bool = compare.lt(v29,v28)
  branch v30 b6(v26,v27,v28,v29) b7(v26,v29)
block b6(v31:readbuf,v32:u64,v33:u64,v34:u64)
  v39:usize = int.cast(v34) {"mode":"wrap"}
  v40:u8 = buffer.load(v31,v39)
  v41:u64 = int.cast(v40) {"mode":"wrap"}
  v42:u64 = call(v41) {"function":"modulep0_f25"}
  v43:u64 = const() {"value":0}
  v44:bool = compare.eq(v42,v43)
  v45:u64 = const() {"value":48}
  v46:bool = compare.lt(v41,v45)
  v47:u64 = const() {"value":57}
  v48:bool = compare.gt(v41,v47)
  v49:bool = bool.or(v46,v48)
  v50:bool = bool.and(v44,v49)
  v51:u64 = const() {"value":46}
  v52:bool = compare.ne(v41,v51)
  v53:bool = bool.and(v50,v52)
  branch v53 b8(v31,v34) b9(v31,v32,v33,v34)
block b7(v35:readbuf,v38:u64)
  ret(v38)
block b8(v54:readbuf,v57:u64)
  ret(v57)
block b9(v59:readbuf,v60:u64,v61:u64,v62:u64)
  v64:u64 = const() {"value":1}
  v65:u64 = int.add.wrap(v62,v64)
  v66:u64 = int.sub.wrap(v65,v60)
  v67:u64 = const() {"value":128}
  v68:bool = compare.gt(v66,v67)
  branch v68 b10(v59,v60) b5(v59,v60,v61,v65)
block b10(v69:readbuf,v70:u64)
  ret(v70)
end
fn modulep0_f15(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  jump b1(v0,v1,v2)
block b1(v3:readbuf,v4:u64,v5:u64)
  v6:bool = compare.lt(v4,v5)
  branch v6 b2(v3,v4,v5) b3(v3,v4,v5,v6)
block b2(v7:readbuf,v8:u64,v9:u64)
  v15:usize = int.cast(v8) {"mode":"wrap"}
  v16:u8 = buffer.load(v7,v15)
  v17:u64 = int.cast(v16) {"mode":"wrap"}
  v18:u64 = const() {"value":32}
  v19:bool = compare.eq(v17,v18)
  branch v19 b3(v7,v8,v9,v19) b4(v7,v8,v9)
block b3(v11:readbuf,v12:u64,v13:u64,v14:bool)
  branch v14 b6(v11,v12,v13) b7(v11,v12)
block b4(v20:readbuf,v21:u64,v22:u64)
  v30:usize = int.cast(v21) {"mode":"wrap"}
  v31:u8 = buffer.load(v20,v30)
  v32:u64 = int.cast(v31) {"mode":"wrap"}
  v33:u64 = const() {"value":9}
  v34:bool = compare.eq(v32,v33)
  jump b3(v20,v21,v22,v34)
block b6(v35:readbuf,v36:u64,v37:u64)
  v41:u64 = const() {"value":1}
  v42:u64 = int.add.wrap(v36,v41)
  jump b1(v35,v42,v37)
block b7(v38:readbuf,v39:u64)
  ret(v39)
end
fn modulep0_f16(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  jump b1(v0,v1,v2)
block b1(v3:readbuf,v4:u64,v5:u64)
  v6:bool = compare.gt(v5,v4)
  branch v6 b2(v3,v4,v5) b3(v3,v4,v5,v6)
block b2(v7:readbuf,v8:u64,v9:u64)
  v15:u64 = const() {"value":1}
  v16:u64 = int.sub.wrap(v9,v15)
  v17:usize = int.cast(v16) {"mode":"wrap"}
  v18:u8 = buffer.load(v7,v17)
  v19:u64 = int.cast(v18) {"mode":"wrap"}
  v20:u64 = const() {"value":32}
  v21:bool = compare.eq(v19,v20)
  branch v21 b3(v7,v8,v9,v21) b4(v7,v8,v9)
block b3(v11:readbuf,v12:u64,v13:u64,v14:bool)
  branch v14 b6(v11,v12,v13) b7(v11,v13)
block b4(v22:readbuf,v23:u64,v24:u64)
  v32:u64 = const() {"value":1}
  v33:u64 = int.sub.wrap(v24,v32)
  v34:usize = int.cast(v33) {"mode":"wrap"}
  v35:u8 = buffer.load(v22,v34)
  v36:u64 = int.cast(v35) {"mode":"wrap"}
  v37:u64 = const() {"value":9}
  v38:bool = compare.eq(v36,v37)
  jump b3(v22,v23,v24,v38)
block b6(v39:readbuf,v40:u64,v41:u64)
  v45:u64 = const() {"value":1}
  v46:u64 = int.sub.wrap(v41,v45)
  jump b1(v39,v40,v46)
block b7(v42:readbuf,v44:u64)
  ret(v44)
end
fn modulep0_f17(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:bool = const() {"value":true}
  jump b1(v0,v1,v2,v3)
block b1(v4:readbuf,v5:u64,v6:u64,v7:bool)
  v8:bool = compare.lt(v5,v6)
  v9:bool = bool.and(v7,v8)
  branch v9 b2(v4,v5,v6,v7) b3(v4,v5)
block b2(v10:readbuf,v11:u64,v12:u64,v13:bool)
  v18:u64 = call(v10,v11,v12) {"function":"modulep0_f18"}
  v19:u64 = const() {"value":0}
  v20:bool = compare.eq(v18,v19)
  branch v20 b4(v10,v11,v12) b5(v10,v11,v12,v13,v18)
block b3(v14:readbuf,v15:u64)
  ret(v15)
block b4(v21:readbuf,v22:u64,v23:u64)
  v31:bool = const() {"value":false}
  jump b1(v21,v22,v23,v31)
block b5(v26:readbuf,v27:u64,v28:u64,v29:bool,v30:u64)
  v32:u64 = int.add.wrap(v27,v30)
  jump b1(v26,v32,v28,v29)
end
fn modulep0_f18(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:bool = compare.ge(v1,v2)
  branch v3 b1(v0) b2(v0,v1,v2)
block b1(v4:readbuf)
  v10:u64 = const() {"value":0}
  ret(v10)
block b2(v7:readbuf,v8:u64,v9:u64)
  v11:usize = int.cast(v8) {"mode":"wrap"}
  v12:u8 = buffer.load(v7,v11)
  v13:u64 = int.cast(v12) {"mode":"wrap"}
  v14:u64 = const() {"value":32}
  v15:bool = compare.eq(v13,v14)
  v16:u64 = const() {"value":9}
  v17:bool = compare.eq(v13,v16)
  v18:bool = bool.or(v15,v17)
  branch v18 b3(v7) b4(v7,v8,v9,v13)
block b3(v19:readbuf)
  v27:u64 = const() {"value":1}
  ret(v27)
block b4(v23:readbuf,v24:u64,v25:u64,v26:u64)
  v28:u64 = int.sub.wrap(v25,v24)
  v29:u64 = const() {"value":2}
  v30:bool = compare.ge(v28,v29)
  v31:u64 = const() {"value":194}
  v32:bool = compare.eq(v26,v31)
  v33:bool = bool.and(v30,v32)
  branch v33 b5(v23,v24,v25,v26) b9(v23,v24,v25,v26)
block b5(v34:readbuf,v35:u64,v36:u64,v37:u64)
  v42:u64 = const() {"value":1}
  v43:u64 = int.add.wrap(v35,v42)
  v44:usize = int.cast(v43) {"mode":"wrap"}
  v45:u8 = buffer.load(v34,v44)
  v46:u64 = int.cast(v45) {"mode":"wrap"}
  v47:u64 = const() {"value":133}
  v48:bool = compare.eq(v46,v47)
  v49:u64 = const() {"value":160}
  v50:bool = compare.eq(v46,v49)
  v51:bool = bool.or(v48,v50)
  branch v51 b7(v34) b9(v34,v35,v36,v37)
block b7(v52:readbuf)
  v62:u64 = const() {"value":2}
  ret(v62)
block b9(v63:readbuf,v64:u64,v65:u64,v66:u64)
  v67:u64 = int.sub.wrap(v65,v64)
  v68:u64 = const() {"value":3}
  v69:bool = compare.ge(v67,v68)
  branch v69 b10(v63,v64,v66) b31(v63)
block b10(v70:readbuf,v71:u64,v73:u64)
  v78:u64 = const() {"value":225}
  v79:bool = compare.eq(v73,v78)
  branch v79 b12(v70,v71,v73) b13(v70,v71,v73,v79)
block b12(v80:readbuf,v81:u64,v83:u64)
  v90:u64 = const() {"value":1}
  v91:u64 = int.add.wrap(v81,v90)
  v92:usize = int.cast(v91) {"mode":"wrap"}
  v93:u8 = buffer.load(v80,v92)
  v94:u64 = int.cast(v93) {"mode":"wrap"}
  v95:u64 = const() {"value":154}
  v96:bool = compare.eq(v94,v95)
  jump b13(v80,v81,v83,v96)
block b13(v85:readbuf,v86:u64,v88:u64,v89:bool)
  branch v89 b14(v85,v86,v88) b15(v85,v86,v88,v89)
block b14(v97:readbuf,v98:u64,v100:u64)
  v107:u64 = const() {"value":2}
  v108:u64 = int.add.wrap(v98,v107)
  v109:usize = int.cast(v108) {"mode":"wrap"}
  v110:u8 = buffer.load(v97,v109)
  v111:u64 = int.cast(v110) {"mode":"wrap"}
  v112:u64 = const() {"value":128}
  v113:bool = compare.eq(v111,v112)
  jump b15(v97,v98,v100,v113)
block b15(v102:readbuf,v103:u64,v105:u64,v106:bool)
  branch v106 b16(v102) b17(v102,v103,v105)
block b16(v114:readbuf)
  v122:u64 = const() {"value":3}
  ret(v122)
block b17(v118:readbuf,v119:u64,v121:u64)
  v123:u64 = const() {"value":226}
  v124:bool = compare.eq(v121,v123)
  branch v124 b18(v118,v119,v121) b24(v118,v119,v121)
block b18(v125:readbuf,v126:u64,v128:u64)
  v133:u64 = const() {"value":1}
  v134:u64 = int.add.wrap(v126,v133)
  v135:usize = int.cast(v134) {"mode":"wrap"}
  v136:u8 = buffer.load(v125,v135)
  v137:u64 = int.cast(v136) {"mode":"wrap"}
  v138:u64 = const() {"value":2}
  v139:u64 = int.add.wrap(v126,v138)
  v140:usize = int.cast(v139) {"mode":"wrap"}
  v141:u8 = buffer.load(v125,v140)
  v142:u64 = int.cast(v141) {"mode":"wrap"}
  v143:u64 = const() {"value":128}
  v144:bool = compare.eq(v137,v143)
  v145:bool = compare.ge(v142,v143)
  v146:u64 = const() {"value":138}
  v147:bool = compare.le(v142,v146)
  v148:bool = bool.and(v145,v147)
  v149:u64 = const() {"value":168}
  v150:bool = compare.eq(v142,v149)
  v151:bool = bool.or(v148,v150)
  v152:u64 = const() {"value":169}
  v153:bool = compare.eq(v142,v152)
  v154:bool = bool.or(v151,v153)
  v155:u64 = const() {"value":175}
  v156:bool = compare.eq(v142,v155)
  v157:bool = bool.or(v154,v156)
  v158:bool = bool.and(v144,v157)
  branch v158 b20(v125) b21(v125,v126,v128,v137,v142)
block b20(v159:readbuf)
  v171:u64 = const() {"value":3}
  ret(v171)
block b21(v165:readbuf,v166:u64,v168:u64,v169:u64,v170:u64)
  v172:u64 = const() {"value":129}
  v173:bool = compare.eq(v169,v172)
  v174:u64 = const() {"value":159}
  v175:bool = compare.eq(v170,v174)
  v176:bool = bool.and(v173,v175)
  branch v176 b22(v165) b24(v165,v166,v168)
block b22(v177:readbuf)
  v189:u64 = const() {"value":3}
  ret(v189)
block b24(v190:readbuf,v191:u64,v193:u64)
  v194:u64 = const() {"value":227}
  v195:bool = compare.eq(v193,v194)
  branch v195 b25(v190,v191) b26(v190,v191,v195)
block b25(v196:readbuf,v197:u64)
  v206:u64 = const() {"value":1}
  v207:u64 = int.add.wrap(v197,v206)
  v208:usize = int.cast(v207) {"mode":"wrap"}
  v209:u8 = buffer.load(v196,v208)
  v210:u64 = int.cast(v209) {"mode":"wrap"}
  v211:u64 = const() {"value":128}
  v212:bool = compare.eq(v210,v211)
  jump b26(v196,v197,v212)
block b26(v201:readbuf,v202:u64,v205:bool)
  branch v205 b27(v201,v202) b28(v201,v205)
block b27(v213:readbuf,v214:u64)
  v223:u64 = const() {"value":2}
  v224:u64 = int.add.wrap(v214,v223)
  v225:usize = int.cast(v224) {"mode":"wrap"}
  v226:u8 = buffer.load(v213,v225)
  v227:u64 = int.cast(v226) {"mode":"wrap"}
  v228:u64 = const() {"value":128}
  v229:bool = compare.eq(v227,v228)
  jump b28(v213,v229)
block b28(v218:readbuf,v222:bool)
  branch v222 b29(v218) b31(v218)
block b29(v230:readbuf)
  v238:u64 = const() {"value":3}
  ret(v238)
block b31(v239:readbuf)
  v243:u64 = const() {"value":0}
  ret(v243)
end
fn modulep0_f19(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64)
  jump b1(v0,v1,v2,v3,v4)
block b1(v5:readbuf,v6:mutbuf,v7:mutbuf,v8:u64,v9:u64)
  v10:bool = compare.lt(v8,v9)
  branch v10 b2(v5,v6,v7,v8,v9) b3(v5,v6,v7)
block b2(v11:readbuf,v12:mutbuf,v13:mutbuf,v14:u64,v15:u64)
  v21:usize = int.cast(v14) {"mode":"wrap"}
  v22:u8 = buffer.load(v11,v21)
  v23:u64 = int.cast(v22) {"mode":"wrap"}
  v24:u64 = call(v12,v13,v23) {"function":"modulep0_f20"}
  v25:u64 = const() {"value":1}
  v26:u64 = int.add.wrap(v14,v25)
  jump b1(v11,v12,v13,v26,v15)
block b3(v16:readbuf,v17:mutbuf,v18:mutbuf)
  v27:u64 = const() {"value":0}
  ret(v27)
end
fn modulep0_f20(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":0}
  v4:usize = int.cast(v3) {"mode":"wrap"}
  v5:u64 = buffer.load.u64.le(v1,v4)
  v6:usize = buffer.len(v0)
  v7:u64 = int.cast(v6) {"mode":"wrap"}
  v8:bool = compare.ge(v5,v7)
  branch v8 b2(v0,v1,v2,v5,v8) b1(v0,v1,v2,v5)
block b1(v9:mutbuf,v10:mutbuf,v11:u64,v12:u64)
  v19:u64 = const() {"value":8388608}
  v20:bool = compare.ge(v12,v19)
  jump b2(v9,v10,v11,v12,v20)
block b2(v14:mutbuf,v15:mutbuf,v16:u64,v17:u64,v18:bool)
  branch v18 b3(v14,v15) b4(v14,v15,v16,v17)
block b3(v21:mutbuf,v22:mutbuf)
  v29:u64 = const() {"value":8}
  v30:u64 = const() {"value":4294967294}
  v31:usize = int.cast(v29) {"mode":"wrap"}
  _ = buffer.store.u64.le(v22,v31,v30)
  jump b5(v21,v22)
block b4(v25:mutbuf,v26:mutbuf,v27:u64,v28:u64)
  v32:usize = int.cast(v28) {"mode":"wrap"}
  v33:u8 = int.cast(v27) {"mode":"wrap"}
  _ = buffer.store(v25,v32,v33)
  v34:u64 = const() {"value":0}
  v35:u64 = const() {"value":1}
  v36:u64 = int.add.wrap(v28,v35)
  v37:usize = int.cast(v34) {"mode":"wrap"}
  _ = buffer.store.u64.le(v26,v37,v36)
  jump b5(v25,v26)
block b5(v38:mutbuf,v39:mutbuf)
  v42:u64 = const() {"value":0}
  ret(v42)
end
fn modulep0_f21(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64,v8:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64,v8:u64)
  v9:u64 = const() {"value":136}
  v10:usize = int.cast(v9) {"mode":"wrap"}
  v11:u64 = buffer.load.u64.le(v0,v10)
  v12:u64 = const() {"value":1}
  v13:bool = compare.ne(v11,v12)
  branch v13 b1(v0) b2(v0,v1,v2,v3,v4,v5,v6,v7,v8)
block b1(v14:mutbuf)
  v32:u64 = const() {"value":0}
  ret(v32)
block b2(v23:mutbuf,v24:u64,v25:u64,v26:u64,v27:u64,v28:u64,v29:u64,v30:u64,v31:u64)
  v33:u64 = const() {"value":144}
  v34:usize = int.cast(v33) {"mode":"wrap"}
  v35:u64 = buffer.load.u64.le(v23,v34)
  v36:u64 = const() {"value":65536}
  v37:u64 = const() {"value":128}
  v38:u64 = int.mul.wrap(v35,v37)
  v39:u64 = int.add.wrap(v36,v38)
  v40:u64 = int.add.wrap(v39,v37)
  v41:usize = buffer.len(v23)
  v42:u64 = int.cast(v41) {"mode":"wrap"}
  v43:bool = compare.gt(v40,v42)
  branch v43 b3(v23) b4(v23,v24,v25,v26,v27,v28,v29,v30,v31,v35,v39)
block b3(v44:mutbuf)
  v66:u64 = const() {"value":8}
  v67:u64 = const() {"value":4294967294}
  v68:usize = int.cast(v66) {"mode":"wrap"}
  _ = buffer.store.u64.le(v44,v68,v67)
  v69:u64 = const() {"value":0}
  ret(v69)
block b4(v55:mutbuf,v56:u64,v57:u64,v58:u64,v59:u64,v60:u64,v61:u64,v62:u64,v63:u64,v64:u64,v65:u64)
  v70:u64 = const() {"value":128}
  v71:u64 = const() {"value":255}
  v72:usize = int.cast(v65) {"mode":"wrap"}
  v73:usize = int.cast(v70) {"mode":"wrap"}
  v74:u8 = int.cast(v71) {"mode":"wrap"}
  _ = buffer.fill_range(v55,v72,v73,v74)
  _ = buffer.store.u64.le(v55,v72,v56)
  v75:u64 = const() {"value":8}
  v76:u64 = int.add.wrap(v65,v75)
  v77:usize = int.cast(v76) {"mode":"wrap"}
  _ = buffer.store.u64.le(v55,v77,v57)
  v78:u64 = const() {"value":40}
  v79:u64 = int.add.wrap(v65,v78)
  v80:usize = int.cast(v79) {"mode":"wrap"}
  _ = buffer.store.u64.le(v55,v80,v58)
  v81:u64 = const() {"value":48}
  v82:u64 = int.add.wrap(v65,v81)
  v83:usize = int.cast(v82) {"mode":"wrap"}
  _ = buffer.store.u64.le(v55,v83,v59)
  v84:u64 = const() {"value":56}
  v85:u64 = int.add.wrap(v65,v84)
  v86:usize = int.cast(v85) {"mode":"wrap"}
  _ = buffer.store.u64.le(v55,v86,v60)
  v87:u64 = const() {"value":64}
  v88:u64 = int.add.wrap(v65,v87)
  v89:usize = int.cast(v88) {"mode":"wrap"}
  _ = buffer.store.u64.le(v55,v89,v61)
  v90:u64 = const() {"value":72}
  v91:u64 = int.add.wrap(v65,v90)
  v92:usize = int.cast(v91) {"mode":"wrap"}
  _ = buffer.store.u64.le(v55,v92,v62)
  v93:u64 = const() {"value":80}
  v94:u64 = int.add.wrap(v65,v93)
  v95:u64 = const() {"value":112}
  v96:usize = int.cast(v95) {"mode":"wrap"}
  v97:u64 = buffer.load.u64.le(v55,v96)
  v98:usize = int.cast(v94) {"mode":"wrap"}
  _ = buffer.store.u64.le(v55,v98,v97)
  v99:u64 = const() {"value":88}
  v100:u64 = int.add.wrap(v65,v99)
  v101:usize = int.cast(v100) {"mode":"wrap"}
  _ = buffer.store.u64.le(v55,v101,v63)
  v102:u64 = const() {"value":2}
  v103:bool = compare.gt(v57,v102)
  branch v103 b5(v55,v57,v64,v65) b10(v55,v57,v64,v65)
block b5(v104:mutbuf,v106:u64,v113:u64,v114:u64)
  v126:u64 = const() {"value":16}
  v127:u64 = int.add.wrap(v114,v126)
  v128:u64 = const() {"value":24}
  v129:usize = int.cast(v128) {"mode":"wrap"}
  v130:u64 = buffer.load.u64.le(v104,v129)
  v131:u64 = const() {"value":1}
  v132:u64 = int.sub.wrap(v130,v131)
  v133:usize = int.cast(v127) {"mode":"wrap"}
  _ = buffer.store.u64.le(v104,v133,v132)
  v134:u64 = const() {"value":96}
  v135:u64 = int.add.wrap(v114,v134)
  v136:u64 = const() {"value":160}
  v137:usize = int.cast(v136) {"mode":"wrap"}
  v138:u64 = buffer.load.u64.le(v104,v137)
  v139:usize = int.cast(v135) {"mode":"wrap"}
  _ = buffer.store.u64.le(v104,v139,v138)
  v140:u64 = const() {"value":104}
  v141:u64 = int.add.wrap(v114,v140)
  v142:u64 = const() {"value":168}
  v143:usize = int.cast(v142) {"mode":"wrap"}
  v144:u64 = buffer.load.u64.le(v104,v143)
  v145:usize = int.cast(v141) {"mode":"wrap"}
  _ = buffer.store.u64.le(v104,v145,v144)
  v146:u64 = const() {"value":3}
  v147:bool = compare.ne(v106,v146)
  v148:u64 = const() {"value":11}
  v149:bool = compare.ne(v106,v148)
  v150:bool = bool.and(v147,v149)
  v151:bool = compare.ne(v106,v128)
  v152:bool = bool.and(v150,v151)
  branch v152 b7(v104,v106,v113,v114) b10(v104,v106,v113,v114)
block b7(v153:mutbuf,v155:u64,v162:u64,v163:u64)
  v175:u64 = const() {"value":24}
  v176:u64 = int.add.wrap(v163,v175)
  v177:u64 = const() {"value":96}
  v178:usize = int.cast(v177) {"mode":"wrap"}
  v179:u64 = buffer.load.u64.le(v153,v178)
  v180:u64 = const() {"value":1}
  v181:u64 = int.sub.wrap(v179,v180)
  v182:usize = int.cast(v176) {"mode":"wrap"}
  _ = buffer.store.u64.le(v153,v182,v181)
  v183:u64 = const() {"value":112}
  v184:u64 = int.add.wrap(v163,v183)
  v185:u64 = const() {"value":176}
  v186:usize = int.cast(v185) {"mode":"wrap"}
  v187:u64 = buffer.load.u64.le(v153,v186)
  v188:usize = int.cast(v184) {"mode":"wrap"}
  _ = buffer.store.u64.le(v153,v188,v187)
  v189:u64 = const() {"value":120}
  v190:u64 = int.add.wrap(v163,v189)
  v191:u64 = const() {"value":184}
  v192:usize = int.cast(v191) {"mode":"wrap"}
  v193:u64 = buffer.load.u64.le(v153,v192)
  v194:usize = int.cast(v190) {"mode":"wrap"}
  _ = buffer.store.u64.le(v153,v194,v193)
  jump b10(v153,v155,v162,v163)
block b10(v206:mutbuf,v208:u64,v215:u64,v216:u64)
  v217:u64 = const() {"value":5}
  v218:bool = compare.eq(v208,v217)
  v219:u64 = const() {"value":13}
  v220:bool = compare.eq(v208,v219)
  v221:bool = bool.or(v218,v220)
  v222:u64 = const() {"value":14}
  v223:bool = compare.eq(v208,v222)
  v224:bool = bool.or(v221,v223)
  v225:u64 = const() {"value":20}
  v226:bool = compare.eq(v208,v225)
  v227:bool = bool.or(v224,v226)
  v228:u64 = const() {"value":25}
  v229:bool = compare.eq(v208,v228)
  v230:bool = bool.or(v227,v229)
  v231:u64 = const() {"value":27}
  v232:bool = compare.eq(v208,v231)
  v233:bool = bool.or(v230,v232)
  branch v233 b11(v206,v215,v216) b13(v206,v215)
block b11(v234:mutbuf,v243:u64,v244:u64)
  v256:u64 = const() {"value":32}
  v257:u64 = int.add.wrap(v244,v256)
  v258:u64 = const() {"value":104}
  v259:usize = int.cast(v258) {"mode":"wrap"}
  v260:u64 = buffer.load.u64.le(v234,v259)
  v261:usize = int.cast(v257) {"mode":"wrap"}
  _ = buffer.store.u64.le(v234,v261,v260)
  jump b13(v234,v243)
block b13(v262:mutbuf,v271:u64)
  v273:u64 = const() {"value":144}
  v274:u64 = const() {"value":1}
  v275:u64 = int.add.wrap(v271,v274)
  v276:usize = int.cast(v273) {"mode":"wrap"}
  _ = buffer.store.u64.le(v262,v276,v275)
  v277:u64 = const() {"value":0}
  ret(v277)
end
fn modulep0_f22(v0:readbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf)
  v1:u64 = const() {"value":0}
  v2:u64 = const() {"value":1}
  jump b1(v0,v1,v2,v1)
block b1(v3:readbuf,v4:u64,v5:u64,v6:u64)
  v7:usize = buffer.len(v3)
  v8:u64 = int.cast(v7) {"mode":"wrap"}
  v9:bool = compare.lt(v4,v8)
  branch v9 b2(v3,v4,v5,v6) b3(v3)
block b2(v10:readbuf,v11:u64,v12:u64,v13:u64)
  v18:usize = int.cast(v11) {"mode":"wrap"}
  v19:u8 = buffer.load(v10,v18)
  v20:u64 = int.cast(v19) {"mode":"wrap"}
  v21:u64 = const() {"value":10}
  v22:bool = compare.eq(v20,v21)
  branch v22 b4(v10,v11,v12,v20) b5(v10,v11,v12,v13,v20)
block b3(v14:readbuf)
  v507:u64 = const() {"value":0}
  ret(v507)
block b4(v23:readbuf,v24:u64,v25:u64,v27:u64)
  v33:u64 = const() {"value":1}
  v34:u64 = int.add.wrap(v25,v33)
  v35:u64 = const() {"value":0}
  v36:u64 = const() {"value":90000}
  v37:bool = compare.gt(v34,v36)
  branch v37 b6(v23) b10(v23,v24,v34,v35,v27)
block b5(v28:readbuf,v29:u64,v30:u64,v31:u64,v32:u64)
  v49:u64 = const() {"value":1}
  v50:u64 = int.add.wrap(v31,v49)
  v51:u64 = const() {"value":16384}
  v52:bool = compare.gt(v50,v51)
  branch v52 b8(v28) b10(v28,v29,v30,v50,v32)
block b6(v38:readbuf)
  v48:u64 = const() {"value":4294967294}
  ret(v48)
block b8(v53:readbuf)
  v63:u64 = const() {"value":4294967294}
  ret(v63)
block b10(v64:readbuf,v65:u64,v66:u64,v67:u64,v68:u64)
  v69:u64 = const() {"value":32}
  v70:bool = compare.lt(v68,v69)
  v71:u64 = const() {"value":9}
  v72:bool = compare.ne(v68,v71)
  v73:bool = bool.and(v70,v72)
  v74:u64 = const() {"value":10}
  v75:bool = compare.ne(v68,v74)
  v76:bool = bool.and(v73,v75)
  v77:u64 = const() {"value":13}
  v78:bool = compare.ne(v68,v77)
  v79:bool = bool.and(v76,v78)
  branch v79 b11(v64) b12(v64,v65,v66,v67,v68)
block b11(v80:readbuf)
  v90:u64 = const() {"value":4294967295}
  ret(v90)
block b12(v85:readbuf,v86:u64,v87:u64,v88:u64,v89:u64)
  v91:u64 = const() {"value":13}
  v92:bool = compare.eq(v89,v91)
  branch v92 b13(v85,v86,v87,v88,v89) b14(v85,v86,v87,v88,v89,v92)
block b13(v93:readbuf,v94:u64,v95:u64,v96:u64,v97:u64)
  v105:u64 = const() {"value":1}
  v106:u64 = int.add.wrap(v94,v105)
  v107:usize = buffer.len(v93)
  v108:u64 = int.cast(v107) {"mode":"wrap"}
  v109:bool = compare.lt(v106,v108)
  jump b14(v93,v94,v95,v96,v97,v109)
block b14(v99:readbuf,v100:u64,v101:u64,v102:u64,v103:u64,v104:bool)
  branch v104 b15(v99,v100,v101,v102,v103) b16(v99,v100,v101,v102,v103,v104)
block b15(v110:readbuf,v111:u64,v112:u64,v113:u64,v114:u64)
  v122:u64 = const() {"value":1}
  v123:u64 = int.add.wrap(v111,v122)
  v124:usize = int.cast(v123) {"mode":"wrap"}
  v125:u8 = buffer.load(v110,v124)
  v126:u64 = int.cast(v125) {"mode":"wrap"}
  v127:u64 = const() {"value":10}
  v128:bool = compare.ne(v126,v127)
  jump b16(v110,v111,v112,v113,v114,v128)
block b16(v116:readbuf,v117:u64,v118:u64,v119:u64,v120:u64,v121:bool)
  branch v121 b17(v116) b18(v116,v117,v118,v119,v120)
block b17(v129:readbuf)
  v139:u64 = const() {"value":4294967295}
  ret(v139)
block b18(v134:readbuf,v135:u64,v136:u64,v137:u64,v138:u64)
  v140:u64 = const() {"value":128}
  v141:bool = compare.ge(v138,v140)
  branch v141 b19(v134,v135,v136,v137,v138) b50(v134,v135,v136,v137)
block b19(v142:readbuf,v143:u64,v144:u64,v145:u64,v146:u64)
  v152:u64 = const() {"value":0}
  v153:u64 = const() {"value":128}
  v154:u64 = const() {"value":191}
  v155:u64 = const() {"value":194}
  v156:bool = compare.ge(v146,v155)
  v157:u64 = const() {"value":223}
  v158:bool = compare.le(v146,v157)
  v159:bool = bool.and(v156,v158)
  v160:u64 = const() {"value":1}
  v161:u64 = select(v159,v160,v152)
  v162:u64 = const() {"value":224}
  v163:bool = compare.ge(v146,v162)
  v164:u64 = const() {"value":239}
  v165:bool = compare.le(v146,v164)
  v166:bool = bool.and(v163,v165)
  branch v166 b21(v142,v143,v144,v145,v146,v153,v154) b23(v142,v143,v144,v145,v146,v161,v153,v154)
block b21(v167:readbuf,v168:u64,v169:u64,v170:u64,v171:u64,v173:u64,v174:u64)
  v183:u64 = const() {"value":2}
  v184:u64 = const() {"value":224}
  v185:bool = compare.eq(v171,v184)
  v186:u64 = const() {"value":160}
  v187:u64 = select(v185,v186,v173)
  v188:u64 = const() {"value":237}
  v189:bool = compare.eq(v171,v188)
  v190:u64 = const() {"value":159}
  v191:u64 = select(v189,v190,v174)
  jump b23(v167,v168,v169,v170,v171,v183,v187,v191)
block b23(v192:readbuf,v193:u64,v194:u64,v195:u64,v196:u64,v197:u64,v198:u64,v199:u64)
  v200:u64 = const() {"value":240}
  v201:bool = compare.ge(v196,v200)
  v202:u64 = const() {"value":244}
  v203:bool = compare.le(v196,v202)
  v204:bool = bool.and(v201,v203)
  branch v204 b24(v192,v193,v194,v195,v196,v198,v199) b26(v192,v193,v194,v195,v196,v197,v198,v199)
block b24(v205:readbuf,v206:u64,v207:u64,v208:u64,v209:u64,v211:u64,v212:u64)
  v221:u64 = const() {"value":3}
  v222:u64 = const() {"value":240}
  v223:bool = compare.eq(v209,v222)
  v224:u64 = const() {"value":144}
  v225:u64 = select(v223,v224,v211)
  v226:u64 = const() {"value":244}
  v227:bool = compare.eq(v209,v226)
  v228:u64 = const() {"value":143}
  v229:u64 = select(v227,v228,v212)
  jump b26(v205,v206,v207,v208,v209,v221,v225,v229)
block b26(v230:readbuf,v231:u64,v232:u64,v233:u64,v234:u64,v235:u64,v236:u64,v237:u64)
  v238:u64 = const() {"value":0}
  v239:bool = compare.eq(v235,v238)
  branch v239 b28(v230,v231,v232,v233,v234,v235,v236,v237,v239) b27(v230,v231,v232,v233,v234,v235,v236,v237)
block b27(v240:readbuf,v241:u64,v242:u64,v243:u64,v244:u64,v245:u64,v246:u64,v247:u64)
  v258:u64 = int.add.wrap(v241,v245)
  v259:usize = buffer.len(v240)
  v260:u64 = int.cast(v259) {"mode":"wrap"}
  v261:bool = compare.ge(v258,v260)
  jump b28(v240,v241,v242,v243,v244,v245,v246,v247,v261)
block b28(v249:readbuf,v250:u64,v251:u64,v252:u64,v253:u64,v254:u64,v255:u64,v256:u64,v257:bool)
  branch v257 b29(v249) b30(v249,v250,v251,v252,v253,v254,v255,v256)
block b29(v262:readbuf)
  v278:u64 = const() {"value":4294967295}
  ret(v278)
block b30(v270:readbuf,v271:u64,v272:u64,v273:u64,v274:u64,v275:u64,v276:u64,v277:u64)
  v279:u64 = const() {"value":1}
  v280:u64 = int.add.wrap(v271,v279)
  v281:usize = int.cast(v280) {"mode":"wrap"}
  v282:u8 = buffer.load(v270,v281)
  v283:u64 = int.cast(v282) {"mode":"wrap"}
  v284:bool = compare.lt(v283,v276)
  branch v284 b32(v270,v271,v272,v273,v274,v275,v284) b31(v270,v271,v272,v273,v274,v275,v277)
block b31(v285:readbuf,v286:u64,v287:u64,v288:u64,v289:u64,v290:u64,v292:u64)
  v303:u64 = const() {"value":1}
  v304:u64 = int.add.wrap(v286,v303)
  v305:usize = int.cast(v304) {"mode":"wrap"}
  v306:u8 = buffer.load(v285,v305)
  v307:u64 = int.cast(v306) {"mode":"wrap"}
  v308:bool = compare.gt(v307,v292)
  jump b32(v285,v286,v287,v288,v289,v290,v308)
block b32(v294:readbuf,v295:u64,v296:u64,v297:u64,v298:u64,v299:u64,v302:bool)
  branch v302 b33(v294) b34(v294,v295,v296,v297,v298,v299)
block b33(v309:readbuf)
  v325:u64 = const() {"value":4294967295}
  ret(v325)
block b34(v317:readbuf,v318:u64,v319:u64,v320:u64,v321:u64,v322:u64)
  v326:u64 = const() {"value":239}
  v327:bool = compare.eq(v321,v326)
  branch v327 b35(v317,v318,v319,v320,v322) b36(v317,v318,v319,v320,v322,v327)
block b35(v328:readbuf,v329:u64,v330:u64,v331:u64,v333:u64)
  v346:u64 = const() {"value":1}
  v347:u64 = int.add.wrap(v329,v346)
  v348:usize = int.cast(v347) {"mode":"wrap"}
  v349:u8 = buffer.load(v328,v348)
  v350:u64 = int.cast(v349) {"mode":"wrap"}
  v351:u64 = const() {"value":187}
  v352:bool = compare.eq(v350,v351)
  jump b36(v328,v329,v330,v331,v333,v352)
block b36(v337:readbuf,v338:u64,v339:u64,v340:u64,v342:u64,v345:bool)
  branch v345 b37(v337,v338,v339,v340,v342) b38(v337,v338,v339,v340,v342,v345)
block b37(v353:readbuf,v354:u64,v355:u64,v356:u64,v358:u64)
  v371:u64 = const() {"value":2}
  v372:u64 = int.add.wrap(v354,v371)
  v373:usize = int.cast(v372) {"mode":"wrap"}
  v374:u8 = buffer.load(v353,v373)
  v375:u64 = int.cast(v374) {"mode":"wrap"}
  v376:u64 = const() {"value":191}
  v377:bool = compare.eq(v375,v376)
  jump b38(v353,v354,v355,v356,v358,v377)
block b38(v362:readbuf,v363:u64,v364:u64,v365:u64,v367:u64,v370:bool)
  branch v370 b39(v362) b40(v362,v363,v364,v365,v367)
block b39(v378:readbuf)
  v394:u64 = const() {"value":4294967295}
  ret(v394)
block b40(v386:readbuf,v387:u64,v388:u64,v389:u64,v391:u64)
  v395:u64 = const() {"value":2}
  jump b41(v386,v387,v388,v389,v391,v395)
block b41(v396:readbuf,v397:u64,v398:u64,v399:u64,v401:u64,v404:u64)
  v405:bool = compare.le(v404,v401)
  branch v405 b42(v396,v397,v398,v399,v401,v404) b43(v396,v397,v398,v399,v401)
block b42(v406:readbuf,v407:u64,v408:u64,v409:u64,v411:u64,v414:u64)
  v424:u64 = int.add.wrap(v407,v414)
  v425:usize = int.cast(v424) {"mode":"wrap"}
  v426:u8 = buffer.load(v406,v425)
  v427:u64 = int.cast(v426) {"mode":"wrap"}
  v428:u64 = const() {"value":128}
  v429:bool = compare.lt(v427,v428)
  branch v429 b45(v406,v407,v408,v409,v411,v414,v429) b44(v406,v407,v408,v409,v411,v414)
block b43(v415:readbuf,v416:u64,v417:u64,v418:u64,v420:u64)
  v477:u64 = int.add.wrap(v418,v420)
  v478:u64 = const() {"value":16384}
  v479:bool = compare.gt(v477,v478)
  branch v479 b48(v415) b49(v415,v416,v417,v477,v420)
block b44(v430:readbuf,v431:u64,v432:u64,v433:u64,v435:u64,v438:u64)
  v450:u64 = int.add.wrap(v431,v438)
  v451:usize = int.cast(v450) {"mode":"wrap"}
  v452:u8 = buffer.load(v430,v451)
  v453:u64 = int.cast(v452) {"mode":"wrap"}
  v454:u64 = const() {"value":191}
  v455:bool = compare.gt(v453,v454)
  jump b45(v430,v431,v432,v433,v435,v438,v455)
block b45(v440:readbuf,v441:u64,v442:u64,v443:u64,v445:u64,v448:u64,v449:bool)
  branch v449 b46(v440) b47(v440,v441,v442,v443,v445,v448)
block b46(v456:readbuf)
  v474:u64 = const() {"value":4294967295}
  ret(v474)
block b47(v465:readbuf,v466:u64,v467:u64,v468:u64,v470:u64,v473:u64)
  v475:u64 = const() {"value":1}
  v476:u64 = int.add.wrap(v473,v475)
  jump b41(v465,v466,v467,v468,v470,v476)
block b48(v480:readbuf)
  v498:u64 = const() {"value":4294967294}
  ret(v498)
block b49(v489:readbuf,v490:u64,v491:u64,v492:u64,v494:u64)
  v499:u64 = int.add.wrap(v490,v494)
  jump b50(v489,v499,v491,v492)
block b50(v500:readbuf,v501:u64,v502:u64,v503:u64)
  v505:u64 = const() {"value":1}
  v506:u64 = int.add.wrap(v501,v505)
  jump b1(v500,v506,v502,v503)
end
fn modulep0_f23(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:u64 = int.sub.wrap(v2,v1)
  v4:u64 = const() {"value":4}
  v5:bool = compare.eq(v3,v4)
  branch v5 b1(v0,v1,v2) b2(v0,v1,v2,v5)
block b1(v6:readbuf,v7:u64,v8:u64)
  v14:u64 = const() {"value":4}
  v15:u64 = const() {"value":1702195828}
  v16:u64 = const() {"value":0}
  v17:u64 = call(v6,v7,v8,v14,v15,v16,v16) {"function":"modulep0_f28"}
  v18:u64 = const() {"value":1}
  v19:bool = compare.eq(v17,v18)
  jump b2(v6,v7,v8,v19)
block b2(v10:readbuf,v11:u64,v12:u64,v13:bool)
  branch v13 b3(v10) b4(v10,v11,v12)
block b3(v20:readbuf)
  v26:u64 = const() {"value":1}
  ret(v26)
block b4(v23:readbuf,v24:u64,v25:u64)
  v27:u64 = int.sub.wrap(v25,v24)
  v28:u64 = const() {"value":5}
  v29:bool = compare.eq(v27,v28)
  branch v29 b5(v23,v24,v25) b6(v23,v24,v25,v29)
block b5(v30:readbuf,v31:u64,v32:u64)
  v38:u64 = const() {"value":5}
  v39:u64 = const() {"value":435728179558}
  v40:u64 = const() {"value":0}
  v41:u64 = call(v30,v31,v32,v38,v39,v40,v40) {"function":"modulep0_f28"}
  v42:u64 = const() {"value":1}
  v43:bool = compare.eq(v41,v42)
  jump b6(v30,v31,v32,v43)
block b6(v34:readbuf,v35:u64,v36:u64,v37:bool)
  branch v37 b7(v34) b8(v34,v35,v36)
block b7(v44:readbuf)
  v50:u64 = const() {"value":1}
  ret(v50)
block b8(v47:readbuf,v48:u64,v49:u64)
  v51:u64 = int.sub.wrap(v49,v48)
  v52:u64 = const() {"value":4}
  v53:bool = compare.eq(v51,v52)
  branch v53 b9(v47,v48,v49) b10(v47,v48,v49,v53)
block b9(v54:readbuf,v55:u64,v56:u64)
  v62:u64 = const() {"value":4}
  v63:u64 = const() {"value":1819047278}
  v64:u64 = const() {"value":0}
  v65:u64 = call(v54,v55,v56,v62,v63,v64,v64) {"function":"modulep0_f28"}
  v66:u64 = const() {"value":1}
  v67:bool = compare.eq(v65,v66)
  jump b10(v54,v55,v56,v67)
block b10(v58:readbuf,v59:u64,v60:u64,v61:bool)
  branch v61 b11(v58) b12(v58,v59,v60)
block b11(v68:readbuf)
  v74:u64 = const() {"value":1}
  ret(v74)
block b12(v71:readbuf,v72:u64,v73:u64)
  v75:bool = compare.lt(v72,v73)
  branch v75 b13(v71,v73,v72) b14(v71,v73,v72,v75)
block b13(v76:readbuf,v78:u64,v79:u64)
  v86:usize = int.cast(v79) {"mode":"wrap"}
  v87:u8 = buffer.load(v76,v86)
  v88:u64 = int.cast(v87) {"mode":"wrap"}
  v89:u64 = const() {"value":45}
  v90:bool = compare.eq(v88,v89)
  jump b14(v76,v78,v79,v90)
block b14(v81:readbuf,v83:u64,v84:u64,v85:bool)
  v91:u64 = const() {"value":1}
  v92:u64 = int.add.wrap(v84,v91)
  v93:u64 = select(v85,v92,v84)
  v94:bool = compare.eq(v93,v83)
  branch v94 b15(v81) b16(v81,v83,v93)
block b15(v95:readbuf)
  v103:u64 = const() {"value":0}
  ret(v103)
block b16(v99:readbuf,v101:u64,v102:u64)
  v104:usize = int.cast(v102) {"mode":"wrap"}
  v105:u8 = buffer.load(v99,v104)
  v106:u64 = int.cast(v105) {"mode":"wrap"}
  v107:u64 = const() {"value":48}
  v108:bool = compare.eq(v106,v107)
  branch v108 b17(v99,v101,v102) b18(v99,v101,v102,v108)
block b17(v109:readbuf,v111:u64,v112:u64)
  v119:u64 = const() {"value":1}
  v120:u64 = int.add.wrap(v112,v119)
  v121:bool = compare.ne(v120,v111)
  jump b18(v109,v111,v112,v121)
block b18(v114:readbuf,v116:u64,v117:u64,v118:bool)
  branch v118 b19(v114) b21(v114,v116,v117)
block b19(v122:readbuf)
  v130:u64 = const() {"value":0}
  ret(v130)
block b21(v131:readbuf,v133:u64,v134:u64)
  v135:bool = compare.lt(v134,v133)
  branch v135 b22(v131,v133,v134) b23(v131)
block b22(v136:readbuf,v138:u64,v139:u64)
  v144:usize = int.cast(v139) {"mode":"wrap"}
  v145:u8 = buffer.load(v136,v144)
  v146:u64 = int.cast(v145) {"mode":"wrap"}
  v147:u64 = const() {"value":48}
  v148:bool = compare.lt(v146,v147)
  branch v148 b25(v136,v138,v139,v148) b24(v136,v138,v139)
block b23(v140:readbuf)
  v175:u64 = const() {"value":1}
  ret(v175)
block b24(v149:readbuf,v151:u64,v152:u64)
  v159:usize = int.cast(v152) {"mode":"wrap"}
  v160:u8 = buffer.load(v149,v159)
  v161:u64 = int.cast(v160) {"mode":"wrap"}
  v162:u64 = const() {"value":57}
  v163:bool = compare.gt(v161,v162)
  jump b25(v149,v151,v152,v163)
block b25(v154:readbuf,v156:u64,v157:u64,v158:bool)
  branch v158 b26(v154) b27(v154,v156,v157)
block b26(v164:readbuf)
  v172:u64 = const() {"value":0}
  ret(v172)
block b27(v168:readbuf,v170:u64,v171:u64)
  v173:u64 = const() {"value":1}
  v174:u64 = int.add.wrap(v171,v173)
  jump b21(v168,v170,v174)
end
fn modulep0_f24(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:bool = compare.ge(v1,v2)
  branch v3 b2(v0,v1,v2,v3) b1(v0,v1,v2)
block b1(v4:readbuf,v5:u64,v6:u64)
  v12:usize = int.cast(v5) {"mode":"wrap"}
  v13:u8 = buffer.load(v4,v12)
  v14:u64 = int.cast(v13) {"mode":"wrap"}
  v15:u64 = call(v14) {"function":"modulep0_f25"}
  v16:u64 = const() {"value":0}
  v17:bool = compare.eq(v15,v16)
  jump b2(v4,v5,v6,v17)
block b2(v8:readbuf,v9:u64,v10:u64,v11:bool)
  branch v11 b3(v8,v9) b4(v8,v9,v10)
block b3(v18:readbuf,v19:u64)
  ret(v19)
block b4(v21:readbuf,v22:u64,v23:u64)
  v24:u64 = const() {"value":1}
  v25:u64 = int.add.wrap(v22,v24)
  jump b5(v21,v22,v23,v25)
block b5(v26:readbuf,v27:u64,v28:u64,v29:u64)
  v30:bool = compare.lt(v29,v28)
  branch v30 b6(v26,v27,v28,v29) b7(v26,v29)
block b6(v31:readbuf,v32:u64,v33:u64,v34:u64)
  v39:usize = int.cast(v34) {"mode":"wrap"}
  v40:u8 = buffer.load(v31,v39)
  v41:u64 = int.cast(v40) {"mode":"wrap"}
  v42:u64 = call(v41) {"function":"modulep0_f25"}
  v43:u64 = const() {"value":0}
  v44:bool = compare.eq(v42,v43)
  v45:u64 = const() {"value":48}
  v46:bool = compare.lt(v41,v45)
  v47:u64 = const() {"value":57}
  v48:bool = compare.gt(v41,v47)
  v49:bool = bool.or(v46,v48)
  v50:bool = bool.and(v44,v49)
  branch v50 b8(v31,v34) b9(v31,v32,v33,v34)
block b7(v35:readbuf,v38:u64)
  ret(v38)
block b8(v51:readbuf,v54:u64)
  ret(v54)
block b9(v56:readbuf,v57:u64,v58:u64,v59:u64)
  v61:u64 = const() {"value":1}
  v62:u64 = int.add.wrap(v59,v61)
  v63:u64 = int.sub.wrap(v62,v57)
  v64:u64 = const() {"value":128}
  v65:bool = compare.gt(v63,v64)
  branch v65 b10(v56,v57) b5(v56,v57,v58,v62)
block b10(v66:readbuf,v67:u64)
  ret(v67)
end
fn modulep0_f25(v0:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  v1:u64 = const() {"value":95}
  v2:bool = compare.eq(v0,v1)
  v3:u64 = const() {"value":65}
  v4:bool = compare.ge(v0,v3)
  v5:u64 = const() {"value":90}
  v6:bool = compare.le(v0,v5)
  v7:bool = bool.and(v4,v6)
  v8:bool = bool.or(v2,v7)
  v9:u64 = const() {"value":97}
  v10:bool = compare.ge(v0,v9)
  v11:u64 = const() {"value":122}
  v12:bool = compare.le(v0,v11)
  v13:bool = bool.and(v10,v12)
  v14:bool = bool.or(v8,v13)
  v15:u64 = const() {"value":1}
  v16:u64 = const() {"value":0}
  v17:u64 = select(v14,v15,v16)
  ret(v17)
end
fn modulep0_f26(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v3)
block b1(v4:readbuf,v5:u64,v6:u64,v7:u64,v8:u64)
  v9:bool = compare.lt(v5,v6)
  branch v9 b2(v4,v5,v6,v7,v8) b3(v4,v6)
block b2(v10:readbuf,v11:u64,v12:u64,v13:u64,v14:u64)
  v20:usize = int.cast(v11) {"mode":"wrap"}
  v21:u8 = buffer.load(v10,v20)
  v22:u64 = int.cast(v21) {"mode":"wrap"}
  v23:u64 = const() {"value":1}
  v24:bool = compare.eq(v13,v23)
  branch v24 b4(v10,v11,v12,v13,v14,v22) b5(v10,v11,v12,v13,v14,v22)
block b3(v15:readbuf,v17:u64)
  ret(v17)
block b4(v25:readbuf,v26:u64,v27:u64,v28:u64,v29:u64,v30:u64)
  v37:u64 = const() {"value":1}
  v38:bool = compare.eq(v29,v37)
  branch v38 b6(v25,v26,v27,v28) b7(v25,v26,v27,v28,v29,v30)
block b5(v31:readbuf,v32:u64,v33:u64,v34:u64,v35:u64,v36:u64)
  v83:u64 = const() {"value":35}
  v84:bool = compare.eq(v36,v83)
  branch v84 b12(v31,v32) b13(v31,v32,v33,v34,v35,v36)
block b6(v39:readbuf,v40:u64,v41:u64,v42:u64)
  v51:u64 = const() {"value":0}
  jump b14(v39,v40,v41,v42,v51)
block b7(v45:readbuf,v46:u64,v47:u64,v48:u64,v49:u64,v50:u64)
  v52:u64 = const() {"value":92}
  v53:bool = compare.eq(v50,v52)
  branch v53 b8(v45,v46,v47,v48) b9(v45,v46,v47,v48,v49,v50)
block b8(v54:readbuf,v55:u64,v56:u64,v57:u64)
  v66:u64 = const() {"value":1}
  jump b14(v54,v55,v56,v57,v66)
block b9(v60:readbuf,v61:u64,v62:u64,v63:u64,v64:u64,v65:u64)
  v67:u64 = const() {"value":34}
  v68:bool = compare.eq(v65,v67)
  v69:u64 = const() {"value":0}
  v70:u64 = select(v68,v69,v63)
  jump b14(v60,v61,v62,v70,v64)
block b12(v85:readbuf,v86:u64)
  ret(v86)
block b13(v91:readbuf,v92:u64,v93:u64,v94:u64,v95:u64,v96:u64)
  v97:u64 = const() {"value":34}
  v98:bool = compare.eq(v96,v97)
  v99:u64 = const() {"value":1}
  v100:u64 = select(v98,v99,v94)
  jump b14(v91,v92,v93,v100,v95)
block b14(v101:readbuf,v102:u64,v103:u64,v104:u64,v105:u64)
  v107:u64 = const() {"value":1}
  v108:u64 = int.add.wrap(v102,v107)
  jump b1(v101,v108,v103,v104,v105)
end
fn modulep0_f27(v0:readbuf,v1:u64,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64,v3:u64,v4:u64)
  v5:u64 = int.sub.wrap(v2,v1)
  v6:u64 = int.sub.wrap(v4,v3)
  v7:bool = compare.ne(v5,v6)
  branch v7 b1(v0) b3(v0,v1,v2,v3)
block b1(v8:readbuf)
  v18:u64 = const() {"value":0}
  ret(v18)
block b3(v19:readbuf,v20:u64,v21:u64,v22:u64)
  v24:bool = compare.lt(v20,v21)
  branch v24 b4(v19,v20,v21,v22) b5(v19)
block b4(v25:readbuf,v26:u64,v27:u64,v28:u64)
  v35:usize = int.cast(v26) {"mode":"wrap"}
  v36:u8 = buffer.load(v25,v35)
  v37:u64 = int.cast(v36) {"mode":"wrap"}
  v38:usize = int.cast(v28) {"mode":"wrap"}
  v39:u8 = buffer.load(v25,v38)
  v40:u64 = int.cast(v39) {"mode":"wrap"}
  v41:bool = compare.ne(v37,v40)
  branch v41 b6(v25) b7(v25,v26,v27,v28)
block b5(v30:readbuf)
  v56:u64 = const() {"value":1}
  ret(v56)
block b6(v42:readbuf)
  v52:u64 = const() {"value":0}
  ret(v52)
block b7(v47:readbuf,v48:u64,v49:u64,v50:u64)
  v53:u64 = const() {"value":1}
  v54:u64 = int.add.wrap(v48,v53)
  v55:u64 = int.add.wrap(v50,v53)
  jump b3(v47,v54,v49,v55)
end
fn modulep0_f28(v0:readbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64)
  v7:bool = compare.gt(v1,v2)
  v8:u64 = int.sub.wrap(v2,v1)
  v9:bool = compare.lt(v8,v3)
  v10:bool = bool.or(v7,v9)
  branch v10 b1(v0) b2(v0,v1,v3,v4,v5,v6)
block b1(v11:readbuf)
  v25:u64 = const() {"value":0}
  ret(v25)
block b2(v18:readbuf,v19:u64,v21:u64,v22:u64,v23:u64,v24:u64)
  v26:u64 = const() {"value":0}
  jump b3(v18,v19,v21,v22,v23,v24,v26)
block b3(v27:readbuf,v28:u64,v30:u64,v31:u64,v32:u64,v33:u64,v34:u64)
  v35:bool = compare.lt(v34,v30)
  branch v35 b4(v27,v28,v30,v31,v32,v33,v34) b5(v27)
block b4(v36:readbuf,v37:u64,v39:u64,v40:u64,v41:u64,v42:u64,v43:u64)
  v52:u64 = const() {"value":8}
  v53:u64 = int.mul.wrap(v43,v52)
  v54:bool = compare.ge(v43,v52)
  branch v54 b6(v36,v37,v39,v40,v41,v42,v43) b8(v36,v37,v39,v40,v41,v42,v43,v40,v53)
block b5(v44:readbuf)
  v155:u64 = const() {"value":1}
  ret(v155)
block b6(v55:readbuf,v56:u64,v58:u64,v59:u64,v60:u64,v61:u64,v62:u64)
  v75:u64 = const() {"value":8}
  v76:u64 = int.sub.wrap(v62,v75)
  v77:u64 = int.mul.wrap(v76,v75)
  jump b8(v55,v56,v58,v59,v60,v61,v62,v60,v77)
block b8(v78:readbuf,v79:u64,v81:u64,v82:u64,v83:u64,v84:u64,v85:u64,v86:u64,v87:u64)
  v88:u64 = const() {"value":16}
  v89:bool = compare.ge(v85,v88)
  branch v89 b9(v78,v79,v81,v82,v83,v84,v85) b11(v78,v79,v81,v82,v83,v84,v85,v86,v87)
block b9(v90:readbuf,v91:u64,v93:u64,v94:u64,v95:u64,v96:u64,v97:u64)
  v110:u64 = const() {"value":16}
  v111:u64 = int.sub.wrap(v97,v110)
  v112:u64 = const() {"value":8}
  v113:u64 = int.mul.wrap(v111,v112)
  jump b11(v90,v91,v93,v94,v95,v96,v97,v96,v113)
block b11(v114:readbuf,v115:u64,v117:u64,v118:u64,v119:u64,v120:u64,v121:u64,v122:u64,v123:u64)
  v124:u64 = int.add.wrap(v115,v121)
  v125:usize = int.cast(v124) {"mode":"wrap"}
  v126:u8 = buffer.load(v114,v125)
  v127:u64 = int.cast(v126) {"mode":"wrap"}
  v128:u64 = int.shr.checked(v122,v123)
  v129:u64 = const() {"value":255}
  v130:u64 = bit.and(v128,v129)
  v131:bool = compare.ne(v127,v130)
  branch v131 b12(v114) b13(v114,v115,v117,v118,v119,v120,v121)
block b12(v132:readbuf)
  v152:u64 = const() {"value":0}
  ret(v152)
block b13(v142:readbuf,v143:u64,v145:u64,v146:u64,v147:u64,v148:u64,v149:u64)
  v153:u64 = const() {"value":1}
  v154:u64 = int.add.wrap(v149,v153)
  jump b3(v142,v143,v145,v146,v147,v148,v154)
end
fn modulep0_f29(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64,v8:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64,v8:u64)
  v9:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4,v5,v6,v7,v8,v9)
block b1(v10:mutbuf,v11:mutbuf,v12:u64,v13:u64,v14:u64,v15:u64,v16:u64,v17:u64,v18:u64,v19:u64)
  v20:bool = compare.lt(v19,v12)
  branch v20 b2(v10,v11,v12,v13,v14,v15,v16,v17,v18,v19) b3(v10,v11)
block b2(v21:mutbuf,v22:mutbuf,v23:u64,v24:u64,v25:u64,v26:u64,v27:u64,v28:u64,v29:u64,v30:u64)
  v41:u64 = const() {"value":8}
  v42:u64 = int.mul.wrap(v30,v41)
  v43:bool = compare.ge(v30,v41)
  branch v43 b4(v21,v22,v23,v24,v25,v26,v27,v28,v29,v30) b6(v21,v22,v23,v24,v25,v26,v27,v28,v29,v30,v24,v42)
block b3(v31:mutbuf,v32:mutbuf)
  v257:u64 = const() {"value":0}
  ret(v257)
block b4(v44:mutbuf,v45:mutbuf,v46:u64,v47:u64,v48:u64,v49:u64,v50:u64,v51:u64,v52:u64,v53:u64)
  v68:u64 = const() {"value":8}
  v69:u64 = int.sub.wrap(v53,v68)
  v70:u64 = int.mul.wrap(v69,v68)
  jump b6(v44,v45,v46,v47,v48,v49,v50,v51,v52,v53,v48,v70)
block b6(v71:mutbuf,v72:mutbuf,v73:u64,v74:u64,v75:u64,v76:u64,v77:u64,v78:u64,v79:u64,v80:u64,v81:u64,v82:u64)
  v83:u64 = const() {"value":16}
  v84:bool = compare.ge(v80,v83)
  branch v84 b7(v71,v72,v73,v74,v75,v76,v77,v78,v79,v80) b9(v71,v72,v73,v74,v75,v76,v77,v78,v79,v80,v81,v82)
block b7(v85:mutbuf,v86:mutbuf,v87:u64,v88:u64,v89:u64,v90:u64,v91:u64,v92:u64,v93:u64,v94:u64)
  v109:u64 = const() {"value":16}
  v110:u64 = int.sub.wrap(v94,v109)
  v111:u64 = const() {"value":8}
  v112:u64 = int.mul.wrap(v110,v111)
  jump b9(v85,v86,v87,v88,v89,v90,v91,v92,v93,v94,v90,v112)
block b9(v113:mutbuf,v114:mutbuf,v115:u64,v116:u64,v117:u64,v118:u64,v119:u64,v120:u64,v121:u64,v122:u64,v123:u64,v124:u64)
  v125:u64 = const() {"value":24}
  v126:bool = compare.ge(v122,v125)
  branch v126 b10(v113,v114,v115,v116,v117,v118,v119,v120,v121,v122) b12(v113,v114,v115,v116,v117,v118,v119,v120,v121,v122,v123,v124)
block b10(v127:mutbuf,v128:mutbuf,v129:u64,v130:u64,v131:u64,v132:u64,v133:u64,v134:u64,v135:u64,v136:u64)
  v151:u64 = const() {"value":24}
  v152:u64 = int.sub.wrap(v136,v151)
  v153:u64 = const() {"value":8}
  v154:u64 = int.mul.wrap(v152,v153)
  jump b12(v127,v128,v129,v130,v131,v132,v133,v134,v135,v136,v133,v154)
block b12(v155:mutbuf,v156:mutbuf,v157:u64,v158:u64,v159:u64,v160:u64,v161:u64,v162:u64,v163:u64,v164:u64,v165:u64,v166:u64)
  v167:u64 = const() {"value":32}
  v168:bool = compare.ge(v164,v167)
  branch v168 b13(v155,v156,v157,v158,v159,v160,v161,v162,v163,v164) b15(v155,v156,v157,v158,v159,v160,v161,v162,v163,v164,v165,v166)
block b13(v169:mutbuf,v170:mutbuf,v171:u64,v172:u64,v173:u64,v174:u64,v175:u64,v176:u64,v177:u64,v178:u64)
  v193:u64 = const() {"value":32}
  v194:u64 = int.sub.wrap(v178,v193)
  v195:u64 = const() {"value":8}
  v196:u64 = int.mul.wrap(v194,v195)
  jump b15(v169,v170,v171,v172,v173,v174,v175,v176,v177,v178,v176,v196)
block b15(v197:mutbuf,v198:mutbuf,v199:u64,v200:u64,v201:u64,v202:u64,v203:u64,v204:u64,v205:u64,v206:u64,v207:u64,v208:u64)
  v209:u64 = const() {"value":40}
  v210:bool = compare.ge(v206,v209)
  branch v210 b16(v197,v198,v199,v200,v201,v202,v203,v204,v205,v206) b18(v197,v198,v199,v200,v201,v202,v203,v204,v205,v206,v207,v208)
block b16(v211:mutbuf,v212:mutbuf,v213:u64,v214:u64,v215:u64,v216:u64,v217:u64,v218:u64,v219:u64,v220:u64)
  v235:u64 = const() {"value":40}
  v236:u64 = int.sub.wrap(v220,v235)
  v237:u64 = const() {"value":8}
  v238:u64 = int.mul.wrap(v236,v237)
  jump b18(v211,v212,v213,v214,v215,v216,v217,v218,v219,v220,v219,v238)
block b18(v239:mutbuf,v240:mutbuf,v241:u64,v242:u64,v243:u64,v244:u64,v245:u64,v246:u64,v247:u64,v248:u64,v249:u64,v250:u64)
  v251:u64 = int.shr.checked(v249,v250)
  v252:u64 = const() {"value":255}
  v253:u64 = bit.and(v251,v252)
  v254:u64 = call(v239,v240,v253) {"function":"modulep0_f20"}
  v255:u64 = const() {"value":1}
  v256:u64 = int.add.wrap(v248,v255)
  jump b1(v239,v240,v241,v242,v243,v244,v245,v246,v247,v256)
end
fn modulep0_f30(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":8388608}
  v7:bool = compare.gt(v3,v6)
  branch v7 b2(v0,v1,v2,v3,v4,v5,v7) b1(v0,v1,v2,v3,v4,v5)
block b1(v8:readbuf,v9:mutbuf,v10:u64,v11:u64,v12:u64,v13:u64)
  v22:usize = buffer.len(v9)
  v23:u64 = int.cast(v22) {"mode":"wrap"}
  v24:u64 = const() {"value":4096}
  v25:u64 = int.sub.wrap(v23,v24)
  v26:u64 = const() {"value":128}
  v27:bool = compare.lt(v25,v26)
  jump b2(v8,v9,v10,v11,v12,v13,v27)
block b2(v15:readbuf,v16:mutbuf,v17:u64,v18:u64,v19:u64,v20:u64,v21:bool)
  branch v21 b3(v15,v16) b4(v15,v16,v17,v18,v19,v20)
block b3(v28:readbuf,v29:mutbuf)
  v40:u64 = const() {"value":3}
  ret(v40)
block b4(v34:readbuf,v35:mutbuf,v36:u64,v37:u64,v38:u64,v39:u64)
  v41:u64 = const() {"value":32}
  v42:u64 = const() {"value":4096}
  v43:u64 = int.add.wrap(v41,v42)
  v44:u64 = const() {"value":0}
  v45:usize = int.cast(v43) {"mode":"wrap"}
  _ = buffer.store.u64.le(v35,v45,v44)
  v46:u64 = const() {"value":1}
  v47:bool = compare.lt(v38,v46)
  v48:u64 = const() {"value":1048576}
  v49:bool = compare.gt(v38,v48)
  v50:bool = bool.or(v47,v49)
  v51:u64 = const() {"value":128}
  v52:bool = compare.gt(v39,v51)
  v53:bool = bool.or(v50,v52)
  branch v53 b5(v34,v35) b6(v34,v35,v36,v37,v38,v39)
block b5(v54:readbuf,v55:mutbuf)
  v66:u64 = const() {"value":3}
  ret(v66)
block b6(v60:readbuf,v61:mutbuf,v62:u64,v63:u64,v64:u64,v65:u64)
  v67:usize = buffer.len(v61)
  v68:u64 = int.cast(v67) {"mode":"wrap"}
  v69:u64 = const() {"value":4096}
  v70:u64 = int.sub.wrap(v68,v69)
  v71:u64 = const() {"value":128}
  v72:u64 = const() {"value":1}
  v73:u64 = int.add.wrap(v65,v72)
  v74:u64 = const() {"value":32}
  v75:u64 = int.mul.wrap(v73,v74)
  v76:u64 = int.add.wrap(v71,v75)
  v77:bool = compare.lt(v70,v76)
  branch v77 b7(v60,v61) b8(v60,v61,v62,v63,v64,v65)
block b7(v78:readbuf,v79:mutbuf)
  v90:u64 = const() {"value":3}
  ret(v90)
block b8(v84:readbuf,v85:mutbuf,v86:u64,v87:u64,v88:u64,v89:u64)
  v91:u64 = int.sub.wrap(v87,v86)
  v92:u64 = const() {"value":2}
  v93:u64 = int.shr.checked(v91,v92)
  v94:u64 = const() {"value":1}
  v95:u64 = int.add.wrap(v93,v94)
  v96:bool = compare.lt(v88,v95)
  v97:u64 = int.shr.checked(v91,v92)
  v98:u64 = int.add.wrap(v97,v94)
  v99:u64 = select(v96,v88,v98)
  jump b9(v84,v85,v86,v87,v88,v89,v99,v92)
block b9(v100:readbuf,v101:mutbuf,v102:u64,v103:u64,v104:u64,v105:u64,v106:u64,v107:u64)
  v108:u64 = const() {"value":2}
  v109:u64 = int.mul.wrap(v106,v108)
  v110:bool = compare.lt(v107,v109)
  branch v110 b10(v100,v101,v102,v103,v104,v105,v106,v107) b11(v100,v101,v102,v103,v104,v105,v107)
block b10(v111:readbuf,v112:mutbuf,v113:u64,v114:u64,v115:u64,v116:u64,v117:u64,v118:u64)
  v127:u64 = const() {"value":2}
  v128:u64 = int.mul.wrap(v118,v127)
  jump b9(v111,v112,v113,v114,v115,v116,v117,v128)
block b11(v119:readbuf,v120:mutbuf,v121:u64,v122:u64,v123:u64,v124:u64,v126:u64)
  v129:usize = buffer.len(v120)
  v130:u64 = int.cast(v129) {"mode":"wrap"}
  v131:u64 = const() {"value":8192}
  v132:u64 = int.sub.wrap(v130,v131)
  v133:u64 = const() {"value":8}
  v134:u64 = int.mul.wrap(v126,v133)
  v135:bool = compare.lt(v132,v134)
  branch v135 b12(v119,v120) b13(v119,v120,v121,v122,v123,v124,v126)
block b12(v136:readbuf,v137:mutbuf)
  v152:u64 = const() {"value":3}
  ret(v152)
block b13(v144:readbuf,v145:mutbuf,v146:u64,v147:u64,v148:u64,v149:u64,v151:u64)
  v153:u64 = const() {"value":0}
  jump b14(v144,v145,v146,v147,v148,v149,v151,v153)
block b14(v154:readbuf,v155:mutbuf,v156:u64,v157:u64,v158:u64,v159:u64,v161:u64,v162:u64)
  v163:u64 = const() {"value":8}
  v164:u64 = int.mul.wrap(v161,v163)
  v165:bool = compare.lt(v162,v164)
  branch v165 b15(v154,v155,v156,v157,v158,v159,v161,v162) b16(v154,v155,v156,v157,v158,v159,v161)
block b15(v166:readbuf,v167:mutbuf,v168:u64,v169:u64,v170:u64,v171:u64,v173:u64,v174:u64)
  v184:u64 = const() {"value":8192}
  v185:u64 = int.add.wrap(v174,v184)
  v186:u64 = const() {"value":0}
  v187:usize = int.cast(v185) {"mode":"wrap"}
  _ = buffer.store.u64.le(v167,v187,v186)
  v188:u64 = const() {"value":8}
  v189:u64 = int.add.wrap(v174,v188)
  jump b14(v166,v167,v168,v169,v170,v171,v173,v189)
block b16(v175:readbuf,v176:mutbuf,v177:u64,v178:u64,v179:u64,v180:u64,v182:u64)
  v190:u64 = const() {"value":0}
  v191:u64 = const() {"value":4096}
  v192:u64 = int.add.wrap(v190,v191)
  v193:usize = int.cast(v192) {"mode":"wrap"}
  _ = buffer.store.u64.le(v176,v193,v177)
  v194:bool = const() {"value":true}
  v195:bool = const() {"value":false}
  jump b17(v175,v176,v178,v179,v180,v182,v190,v190,v194,v195)
block b17(v196:readbuf,v197:mutbuf,v199:u64,v200:u64,v201:u64,v203:u64,v205:u64,v206:u64,v207:bool,v208:bool)
  v209:bool = const() {"value":true}
  branch v209 b18(v196,v197,v199,v200,v201,v203,v205,v206,v207,v208) b19(v196,v197)
block b18(v210:readbuf,v211:mutbuf,v213:u64,v214:u64,v215:u64,v217:u64,v219:u64,v220:u64,v221:bool,v222:bool)
  v236:u64 = const() {"value":0}
  v237:u64 = const() {"value":4096}
  v238:u64 = int.add.wrap(v236,v237)
  v239:usize = int.cast(v238) {"mode":"wrap"}
  v240:u64 = buffer.load.u64.le(v211,v239)
  v241:u64 = call(v210,v240,v213) {"function":"modulep0_f31"}
  _ = buffer.store.u64.le(v211,v239,v241)
  branch v222 b20(v210,v211,v213,v241) b21(v210,v211,v213,v214,v215,v217,v219,v220,v221,v222,v241)
block b19(v223:readbuf,v224:mutbuf)
  v1904:u64 = const() {"value":32}
  v1905:u64 = const() {"value":4096}
  v1906:u64 = int.add.wrap(v1904,v1905)
  v1907:u64 = const() {"value":13}
  v1908:usize = int.cast(v1906) {"mode":"wrap"}
  _ = buffer.store.u64.le(v224,v1908,v1907)
  v1909:u64 = const() {"value":1}
  ret(v1909)
block b20(v242:readbuf,v243:mutbuf,v245:u64,v255:u64)
  v270:bool = compare.eq(v255,v245)
  branch v270 b22(v242,v243) b23(v242,v243)
block b21(v256:readbuf,v257:mutbuf,v259:u64,v260:u64,v261:u64,v263:u64,v265:u64,v266:u64,v267:bool,v268:bool,v269:u64)
  branch v267 b24(v256,v257,v259,v260,v261,v263,v265,v266,v268,v269) b25(v256,v257,v259,v260,v261,v263,v265,v266,v267,v268,v269)
block b22(v271:readbuf,v272:mutbuf)
  v299:u64 = const() {"value":0}
  ret(v299)
block b23(v285:readbuf,v286:mutbuf)
  v300:u64 = const() {"value":32}
  v301:u64 = const() {"value":4096}
  v302:u64 = int.add.wrap(v300,v301)
  v303:u64 = const() {"value":12}
  v304:usize = int.cast(v302) {"mode":"wrap"}
  _ = buffer.store.u64.le(v286,v304,v303)
  v305:u64 = const() {"value":1}
  ret(v305)
block b24(v306:readbuf,v307:mutbuf,v309:u64,v310:u64,v311:u64,v313:u64,v315:u64,v316:u64,v318:bool,v319:u64)
  v334:bool = compare.ge(v319,v309)
  branch v334 b26(v306,v307) b27(v306,v307,v309,v310,v311,v313,v315,v316,v318,v319)
block b25(v320:readbuf,v321:mutbuf,v323:u64,v324:u64,v325:u64,v327:u64,v329:u64,v330:u64,v331:bool,v332:bool,v333:u64)
  v674:u64 = const() {"value":0}
  v675:bool = compare.eq(v330,v674)
  branch v675 b43(v320,v321) b44(v320,v321,v323,v324,v325,v327,v329,v330,v331,v332,v333)
block b26(v335:readbuf,v336:mutbuf)
  v363:u64 = const() {"value":32}
  v364:u64 = const() {"value":4096}
  v365:u64 = int.add.wrap(v363,v364)
  v366:u64 = const() {"value":9}
  v367:usize = int.cast(v365) {"mode":"wrap"}
  _ = buffer.store.u64.le(v336,v367,v366)
  v368:u64 = const() {"value":1}
  ret(v368)
block b27(v349:readbuf,v350:mutbuf,v352:u64,v353:u64,v354:u64,v356:u64,v358:u64,v359:u64,v361:bool,v362:u64)
  v369:u64 = const() {"value":1}
  v370:u64 = int.add.wrap(v358,v369)
  v371:bool = compare.gt(v370,v353)
  v372:bool = compare.gt(v359,v354)
  v373:bool = bool.or(v371,v372)
  branch v373 b28(v349,v350) b29(v349,v350,v352,v353,v354,v356,v370,v359,v361,v362)
block b28(v374:readbuf,v375:mutbuf)
  v402:u64 = const() {"value":2}
  ret(v402)
block b29(v388:readbuf,v389:mutbuf,v391:u64,v392:u64,v393:u64,v395:u64,v397:u64,v398:u64,v400:bool,v401:u64)
  v403:usize = int.cast(v401) {"mode":"wrap"}
  v404:u8 = buffer.load(v388,v403)
  v405:u64 = int.cast(v404) {"mode":"wrap"}
  v406:u64 = const() {"value":91}
  v407:bool = compare.eq(v405,v406)
  v408:u64 = const() {"value":123}
  v409:bool = compare.eq(v405,v408)
  v410:bool = bool.or(v407,v409)
  branch v410 b30(v388,v389,v391,v392,v393,v395,v397,v398,v400,v401,v405) b31(v388,v389,v391,v392,v393,v395,v397,v398,v400,v401,v405)
block b30(v411:readbuf,v412:mutbuf,v414:u64,v415:u64,v416:u64,v418:u64,v420:u64,v421:u64,v423:bool,v424:u64,v425:u64)
  v441:u64 = const() {"value":128}
  v442:u64 = const() {"value":32}
  v443:u64 = int.mul.wrap(v421,v442)
  v444:u64 = int.add.wrap(v441,v443)
  v445:u64 = const() {"value":4096}
  v446:u64 = int.add.wrap(v444,v445)
  v447:u64 = const() {"value":91}
  v448:bool = compare.eq(v425,v447)
  v449:u64 = const() {"value":1}
  v450:u64 = const() {"value":2}
  v451:u64 = select(v448,v449,v450)
  v452:usize = int.cast(v446) {"mode":"wrap"}
  _ = buffer.store.u64.le(v412,v452,v451)
  v453:u64 = const() {"value":8}
  v454:u64 = int.add.wrap(v444,v453)
  v455:u64 = int.add.wrap(v454,v445)
  v456:u64 = const() {"value":0}
  v457:usize = int.cast(v455) {"mode":"wrap"}
  _ = buffer.store.u64.le(v412,v457,v456)
  v458:u64 = const() {"value":16}
  v459:u64 = int.add.wrap(v444,v458)
  v460:u64 = int.add.wrap(v459,v445)
  v461:u64 = int.add.wrap(v424,v449)
  v462:usize = int.cast(v460) {"mode":"wrap"}
  _ = buffer.store.u64.le(v412,v462,v461)
  v463:u64 = int.add.wrap(v421,v449)
  v464:u64 = int.add.wrap(v456,v445)
  v465:usize = int.cast(v464) {"mode":"wrap"}
  _ = buffer.store.u64.le(v412,v465,v461)
  jump b42(v411,v412,v414,v415,v416,v418,v420,v463,v423)
block b31(v426:readbuf,v427:mutbuf,v429:u64,v430:u64,v431:u64,v433:u64,v435:u64,v436:u64,v438:bool,v439:u64,v440:u64)
  v466:u64 = const() {"value":34}
  v467:bool = compare.eq(v440,v466)
  branch v467 b32(v426,v427,v429,v430,v431,v433,v435,v436,v438) b33(v426,v427,v429,v430,v431,v433,v435,v436,v438,v439)
block b32(v468:readbuf,v469:mutbuf,v471:u64,v472:u64,v473:u64,v475:u64,v477:u64,v478:u64,v480:bool)
  v498:u64 = call(v468,v469,v471) {"function":"modulep0_f33"}
  v499:u64 = const() {"value":0}
  v500:bool = compare.ne(v498,v499)
  branch v500 b34(v468,v469) b38(v468,v469,v471,v472,v473,v475,v477,v478,v480)
block b33(v483:readbuf,v484:mutbuf,v486:u64,v487:u64,v488:u64,v490:u64,v492:u64,v493:u64,v495:bool,v496:u64)
  v534:u64 = call(v483,v496,v486) {"function":"modulep0_f32"}
  v535:u64 = const() {"value":4294967295}
  v536:bool = compare.eq(v534,v535)
  branch v536 b36(v483,v484) b37(v483,v484,v486,v487,v488,v490,v492,v493,v495,v534)
block b34(v501:readbuf,v502:mutbuf)
  v533:u64 = const() {"value":1}
  ret(v533)
block b36(v537:readbuf,v538:mutbuf)
  v569:u64 = const() {"value":32}
  v570:u64 = const() {"value":4096}
  v571:u64 = int.add.wrap(v569,v570)
  v572:u64 = const() {"value":10}
  v573:usize = int.cast(v571) {"mode":"wrap"}
  _ = buffer.store.u64.le(v538,v573,v572)
  v574:u64 = const() {"value":1}
  ret(v574)
block b37(v553:readbuf,v554:mutbuf,v556:u64,v557:u64,v558:u64,v560:u64,v562:u64,v563:u64,v565:bool,v568:u64)
  v575:u64 = const() {"value":0}
  v576:u64 = const() {"value":4096}
  v577:u64 = int.add.wrap(v575,v576)
  v578:usize = int.cast(v577) {"mode":"wrap"}
  _ = buffer.store.u64.le(v554,v578,v568)
  jump b38(v553,v554,v556,v557,v558,v560,v562,v563,v565)
block b38(v579:readbuf,v580:mutbuf,v582:u64,v583:u64,v584:u64,v586:u64,v588:u64,v589:u64,v591:bool)
  v595:u64 = const() {"value":0}
  v596:bool = compare.eq(v589,v595)
  branch v596 b39(v579,v580,v582,v583,v584,v586,v588,v589) b40(v579,v580,v582,v583,v584,v586,v588,v589,v591)
block b39(v597:readbuf,v598:mutbuf,v600:u64,v601:u64,v602:u64,v604:u64,v606:u64,v607:u64)
  v629:bool = const() {"value":true}
  jump b42(v597,v598,v600,v601,v602,v604,v606,v607,v629)
block b40(v613:readbuf,v614:mutbuf,v616:u64,v617:u64,v618:u64,v620:u64,v622:u64,v623:u64,v625:bool)
  v630:u64 = const() {"value":128}
  v631:u64 = const() {"value":1}
  v632:u64 = int.sub.wrap(v623,v631)
  v633:u64 = const() {"value":32}
  v634:u64 = int.mul.wrap(v632,v633)
  v635:u64 = int.add.wrap(v630,v634)
  v636:u64 = const() {"value":8}
  v637:u64 = int.add.wrap(v635,v636)
  v638:u64 = const() {"value":4096}
  v639:u64 = int.add.wrap(v637,v638)
  v640:u64 = const() {"value":5}
  v641:usize = int.cast(v639) {"mode":"wrap"}
  _ = buffer.store.u64.le(v614,v641,v640)
  jump b42(v613,v614,v616,v617,v618,v620,v622,v623,v625)
block b42(v658:readbuf,v659:mutbuf,v661:u64,v662:u64,v663:u64,v665:u64,v667:u64,v668:u64,v670:bool)
  v673:bool = const() {"value":false}
  jump b17(v658,v659,v661,v662,v663,v665,v667,v668,v673,v670)
block b43(v676:readbuf,v677:mutbuf)
  v704:u64 = const() {"value":32}
  v705:u64 = const() {"value":4096}
  v706:u64 = int.add.wrap(v704,v705)
  v707:u64 = const() {"value":13}
  v708:usize = int.cast(v706) {"mode":"wrap"}
  _ = buffer.store.u64.le(v677,v708,v707)
  v709:u64 = const() {"value":1}
  ret(v709)
block b44(v690:readbuf,v691:mutbuf,v693:u64,v694:u64,v695:u64,v697:u64,v699:u64,v700:u64,v701:bool,v702:bool,v703:u64)
  v710:u64 = const() {"value":128}
  v711:u64 = const() {"value":1}
  v712:u64 = int.sub.wrap(v700,v711)
  v713:u64 = const() {"value":32}
  v714:u64 = int.mul.wrap(v712,v713)
  v715:u64 = int.add.wrap(v710,v714)
  v716:u64 = const() {"value":4096}
  v717:u64 = int.add.wrap(v715,v716)
  v718:usize = int.cast(v717) {"mode":"wrap"}
  v719:u64 = buffer.load.u64.le(v691,v718)
  v720:u64 = const() {"value":8}
  v721:u64 = int.add.wrap(v715,v720)
  v722:u64 = int.add.wrap(v721,v716)
  v723:usize = int.cast(v722) {"mode":"wrap"}
  v724:u64 = buffer.load.u64.le(v691,v723)
  v725:u64 = const() {"value":256}
  v726:bool = compare.lt(v703,v693)
  branch v726 b45(v690,v691,v693,v694,v695,v697,v699,v700,v701,v702,v703,v715,v719,v724) b47(v690,v691,v693,v694,v695,v697,v699,v700,v701,v702,v703,v715,v719,v724,v725)
block b45(v727:readbuf,v728:mutbuf,v730:u64,v731:u64,v732:u64,v734:u64,v736:u64,v737:u64,v738:bool,v739:bool,v740:u64,v741:u64,v742:u64,v743:u64)
  v763:usize = int.cast(v740) {"mode":"wrap"}
  v764:u8 = buffer.load(v727,v763)
  v765:u64 = int.cast(v764) {"mode":"wrap"}
  jump b47(v727,v728,v730,v731,v732,v734,v736,v737,v738,v739,v740,v741,v742,v743,v765)
block b47(v766:readbuf,v767:mutbuf,v769:u64,v770:u64,v771:u64,v773:u64,v775:u64,v776:u64,v777:bool,v778:bool,v779:u64,v780:u64,v781:u64,v782:u64,v783:u64)
  v784:bool = const() {"value":false}
  v785:u64 = const() {"value":1}
  v786:bool = compare.eq(v781,v785)
  branch v786 b48(v766,v767,v769,v770,v771,v773,v775,v776,v777,v778,v779,v780,v782,v783,v784) b49(v766,v767,v769,v770,v771,v773,v775,v776,v777,v778,v779,v780,v782,v783,v784)
block b48(v787:readbuf,v788:mutbuf,v790:u64,v791:u64,v792:u64,v794:u64,v796:u64,v797:u64,v798:bool,v799:bool,v800:u64,v801:u64,v803:u64,v804:u64,v805:bool)
  v825:u64 = const() {"value":0}
  v826:bool = compare.eq(v803,v825)
  v827:u64 = const() {"value":1}
  v828:bool = compare.eq(v803,v827)
  v829:bool = bool.or(v826,v828)
  branch v829 b50(v787,v788,v790,v791,v792,v794,v796,v797,v798,v799,v800,v801,v803,v804,v805) b51(v787,v788,v790,v791,v792,v794,v796,v797,v798,v799,v800,v801,v803,v804,v805)
block b49(v806:readbuf,v807:mutbuf,v809:u64,v810:u64,v811:u64,v813:u64,v815:u64,v816:u64,v817:bool,v818:bool,v819:u64,v820:u64,v822:u64,v823:u64,v824:bool)
  v1119:u64 = const() {"value":0}
  v1120:bool = compare.eq(v822,v1119)
  v1121:u64 = const() {"value":1}
  v1122:bool = compare.eq(v822,v1121)
  v1123:bool = bool.or(v1120,v1122)
  branch v1123 b63(v806,v807,v809,v810,v811,v813,v815,v816,v817,v818,v819,v820,v822,v823,v824) b64(v806,v807,v809,v810,v811,v813,v815,v816,v817,v818,v819,v820,v822,v823,v824)
block b50(v830:readbuf,v831:mutbuf,v833:u64,v834:u64,v835:u64,v837:u64,v839:u64,v840:u64,v841:bool,v842:bool,v843:u64,v844:u64,v846:u64,v847:u64,v848:bool)
  v868:u64 = const() {"value":0}
  v869:bool = compare.eq(v846,v868)
  v870:u64 = const() {"value":93}
  v871:bool = compare.eq(v847,v870)
  v872:bool = bool.and(v869,v871)
  branch v872 b52(v830,v831,v833,v834,v835,v837,v839,v840,v841,v842,v843) b53(v830,v831,v833,v834,v835,v837,v839,v840,v842,v843,v844,v848)
block b51(v849:readbuf,v850:mutbuf,v852:u64,v853:u64,v854:u64,v856:u64,v858:u64,v859:u64,v860:bool,v861:bool,v862:u64,v863:u64,v865:u64,v866:u64,v867:bool)
  v938:u64 = const() {"value":5}
  v939:bool = compare.ne(v865,v938)
  branch v939 b55(v849,v850) b56(v849,v850,v852,v853,v854,v856,v858,v859,v860,v861,v862,v863,v866,v867)
block b52(v873:readbuf,v874:mutbuf,v876:u64,v877:u64,v878:u64,v880:u64,v882:u64,v883:u64,v884:bool,v885:bool,v886:u64)
  v911:bool = const() {"value":true}
  jump b90(v873,v874,v876,v877,v878,v880,v882,v883,v884,v885,v886,v911)
block b53(v892:readbuf,v893:mutbuf,v895:u64,v896:u64,v897:u64,v899:u64,v901:u64,v902:u64,v904:bool,v905:u64,v906:u64,v910:bool)
  v912:u64 = const() {"value":8}
  v913:u64 = int.add.wrap(v906,v912)
  v914:u64 = const() {"value":4096}
  v915:u64 = int.add.wrap(v913,v914)
  v916:u64 = const() {"value":4}
  v917:usize = int.cast(v915) {"mode":"wrap"}
  _ = buffer.store.u64.le(v893,v917,v916)
  v918:bool = const() {"value":true}
  jump b90(v892,v893,v895,v896,v897,v899,v901,v902,v918,v904,v905,v910)
block b55(v940:readbuf,v941:mutbuf)
  v978:u64 = const() {"value":32}
  v979:u64 = const() {"value":4096}
  v980:u64 = int.add.wrap(v978,v979)
  v981:u64 = const() {"value":15}
  v982:usize = int.cast(v980) {"mode":"wrap"}
  _ = buffer.store.u64.le(v941,v982,v981)
  v983:u64 = const() {"value":1}
  ret(v983)
block b56(v959:readbuf,v960:mutbuf,v962:u64,v963:u64,v964:u64,v966:u64,v968:u64,v969:u64,v970:bool,v971:bool,v972:u64,v973:u64,v976:u64,v977:bool)
  v984:u64 = const() {"value":44}
  v985:bool = compare.eq(v976,v984)
  branch v985 b57(v959,v960,v962,v963,v964,v966,v968,v969,v970,v971,v972,v973,v977) b58(v959,v960,v962,v963,v964,v966,v968,v969,v970,v971,v972,v976)
block b57(v986:readbuf,v987:mutbuf,v989:u64,v990:u64,v991:u64,v993:u64,v995:u64,v996:u64,v997:bool,v998:bool,v999:u64,v1000:u64,v1004:bool)
  v1024:u64 = const() {"value":0}
  v1025:u64 = const() {"value":4096}
  v1026:u64 = int.add.wrap(v1024,v1025)
  v1027:u64 = const() {"value":1}
  v1028:u64 = int.add.wrap(v999,v1027)
  v1029:usize = int.cast(v1026) {"mode":"wrap"}
  _ = buffer.store.u64.le(v987,v1029,v1028)
  v1030:u64 = const() {"value":8}
  v1031:u64 = int.add.wrap(v1000,v1030)
  v1032:u64 = int.add.wrap(v1031,v1025)
  v1033:usize = int.cast(v1032) {"mode":"wrap"}
  _ = buffer.store.u64.le(v987,v1033,v1027)
  jump b90(v986,v987,v989,v990,v991,v993,v995,v996,v997,v998,v999,v1004)
block b58(v1005:readbuf,v1006:mutbuf,v1008:u64,v1009:u64,v1010:u64,v1012:u64,v1014:u64,v1015:u64,v1016:bool,v1017:bool,v1018:u64,v1022:u64)
  v1034:u64 = const() {"value":93}
  v1035:bool = compare.eq(v1022,v1034)
  branch v1035 b59(v1005,v1006,v1008,v1009,v1010,v1012,v1014,v1015,v1016,v1017,v1018) b60(v1005,v1006)
block b59(v1036:readbuf,v1037:mutbuf,v1039:u64,v1040:u64,v1041:u64,v1043:u64,v1045:u64,v1046:u64,v1047:bool,v1048:bool,v1049:u64)
  v1074:bool = const() {"value":true}
  jump b90(v1036,v1037,v1039,v1040,v1041,v1043,v1045,v1046,v1047,v1048,v1049,v1074)
block b60(v1055:readbuf,v1056:mutbuf)
  v1075:u64 = const() {"value":32}
  v1076:u64 = const() {"value":4096}
  v1077:u64 = int.add.wrap(v1075,v1076)
  v1078:u64 = const() {"value":14}
  v1079:usize = int.cast(v1077) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1056,v1079,v1078)
  v1080:u64 = const() {"value":1}
  ret(v1080)
block b63(v1124:readbuf,v1125:mutbuf,v1127:u64,v1128:u64,v1129:u64,v1131:u64,v1133:u64,v1134:u64,v1135:bool,v1136:bool,v1137:u64,v1138:u64,v1140:u64,v1141:u64,v1142:bool)
  v1162:u64 = const() {"value":0}
  v1163:bool = compare.eq(v1140,v1162)
  v1164:u64 = const() {"value":125}
  v1165:bool = compare.eq(v1141,v1164)
  v1166:bool = bool.and(v1163,v1165)
  branch v1166 b65(v1124,v1125,v1127,v1128,v1129,v1131,v1133,v1134,v1135,v1136,v1137) b66(v1124,v1125,v1127,v1128,v1129,v1131,v1133,v1134,v1135,v1136,v1137,v1138,v1141,v1142)
block b64(v1143:readbuf,v1144:mutbuf,v1146:u64,v1147:u64,v1148:u64,v1150:u64,v1152:u64,v1153:u64,v1154:bool,v1155:bool,v1156:u64,v1157:u64,v1159:u64,v1160:u64,v1161:bool)
  v1372:u64 = const() {"value":2}
  v1373:bool = compare.eq(v1159,v1372)
  branch v1373 b74(v1143,v1144,v1146,v1147,v1148,v1150,v1152,v1153,v1154,v1155,v1156,v1157,v1160,v1161) b75(v1143,v1144,v1146,v1147,v1148,v1150,v1152,v1153,v1154,v1155,v1156,v1157,v1159,v1160,v1161)
block b65(v1167:readbuf,v1168:mutbuf,v1170:u64,v1171:u64,v1172:u64,v1174:u64,v1176:u64,v1177:u64,v1178:bool,v1179:bool,v1180:u64)
  v1205:bool = const() {"value":true}
  jump b90(v1167,v1168,v1170,v1171,v1172,v1174,v1176,v1177,v1178,v1179,v1180,v1205)
block b66(v1186:readbuf,v1187:mutbuf,v1189:u64,v1190:u64,v1191:u64,v1193:u64,v1195:u64,v1196:u64,v1197:bool,v1198:bool,v1199:u64,v1200:u64,v1203:u64,v1204:bool)
  v1206:u64 = const() {"value":34}
  v1207:bool = compare.ne(v1203,v1206)
  branch v1207 b67(v1186,v1187) b68(v1186,v1187,v1189,v1190,v1191,v1193,v1195,v1196,v1197,v1198,v1199,v1200,v1204)
block b67(v1208:readbuf,v1209:mutbuf)
  v1246:u64 = const() {"value":32}
  v1247:u64 = const() {"value":4096}
  v1248:u64 = int.add.wrap(v1246,v1247)
  v1249:u64 = const() {"value":16}
  v1250:usize = int.cast(v1248) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1209,v1250,v1249)
  v1251:u64 = const() {"value":1}
  ret(v1251)
block b68(v1227:readbuf,v1228:mutbuf,v1230:u64,v1231:u64,v1232:u64,v1234:u64,v1236:u64,v1237:u64,v1238:bool,v1239:bool,v1240:u64,v1241:u64,v1245:bool)
  v1252:u64 = call(v1227,v1228,v1230) {"function":"modulep0_f33"}
  v1253:u64 = const() {"value":0}
  v1254:bool = compare.ne(v1252,v1253)
  branch v1254 b69(v1227,v1228) b70(v1227,v1228,v1230,v1231,v1232,v1234,v1236,v1237,v1238,v1239,v1240,v1241,v1245)
block b69(v1255:readbuf,v1256:mutbuf)
  v1295:u64 = const() {"value":1}
  ret(v1295)
block b70(v1275:readbuf,v1276:mutbuf,v1278:u64,v1279:u64,v1280:u64,v1282:u64,v1284:u64,v1285:u64,v1286:bool,v1287:bool,v1288:u64,v1289:u64,v1293:bool)
  v1296:u64 = const() {"value":16}
  v1297:u64 = int.add.wrap(v1289,v1296)
  v1298:u64 = const() {"value":4096}
  v1299:u64 = int.add.wrap(v1297,v1298)
  v1300:usize = int.cast(v1299) {"mode":"wrap"}
  v1301:u64 = buffer.load.u64.le(v1276,v1300)
  v1302:u64 = const() {"value":1}
  v1303:u64 = int.add.wrap(v1288,v1302)
  v1304:u64 = call(v1275,v1276,v1282,v1301,v1303,v1278) {"function":"modulep0_f34"}
  v1305:u64 = const() {"value":0}
  v1306:bool = compare.ne(v1304,v1305)
  branch v1306 b71(v1275,v1276,v1304) b72(v1275,v1276,v1278,v1279,v1280,v1282,v1284,v1285,v1286,v1287,v1288,v1289,v1293)
block b71(v1307:readbuf,v1308:mutbuf,v1326:u64)
  ret(v1326)
block b72(v1327:readbuf,v1328:mutbuf,v1330:u64,v1331:u64,v1332:u64,v1334:u64,v1336:u64,v1337:u64,v1338:bool,v1339:bool,v1340:u64,v1341:u64,v1345:bool)
  v1347:u64 = const() {"value":8}
  v1348:u64 = int.add.wrap(v1341,v1347)
  v1349:u64 = const() {"value":4096}
  v1350:u64 = int.add.wrap(v1348,v1349)
  v1351:u64 = const() {"value":2}
  v1352:usize = int.cast(v1350) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1328,v1352,v1351)
  jump b90(v1327,v1328,v1330,v1331,v1332,v1334,v1336,v1337,v1338,v1339,v1340,v1345)
block b74(v1374:readbuf,v1375:mutbuf,v1377:u64,v1378:u64,v1379:u64,v1381:u64,v1383:u64,v1384:u64,v1385:bool,v1386:bool,v1387:u64,v1388:u64,v1391:u64,v1392:bool)
  v1412:u64 = const() {"value":58}
  v1413:bool = compare.ne(v1391,v1412)
  branch v1413 b76(v1374,v1375) b77(v1374,v1375,v1377,v1378,v1379,v1381,v1383,v1384,v1385,v1386,v1387,v1388,v1392)
block b75(v1393:readbuf,v1394:mutbuf,v1396:u64,v1397:u64,v1398:u64,v1400:u64,v1402:u64,v1403:u64,v1404:bool,v1405:bool,v1406:u64,v1407:u64,v1409:u64,v1410:u64,v1411:bool)
  v1469:u64 = const() {"value":3}
  v1470:bool = compare.eq(v1409,v1469)
  branch v1470 b78(v1393,v1394,v1396,v1397,v1398,v1400,v1402,v1403,v1405,v1406,v1407,v1411) b79(v1393,v1394,v1396,v1397,v1398,v1400,v1402,v1403,v1404,v1405,v1406,v1407,v1409,v1410,v1411)
block b76(v1414:readbuf,v1415:mutbuf)
  v1452:u64 = const() {"value":32}
  v1453:u64 = const() {"value":4096}
  v1454:u64 = int.add.wrap(v1452,v1453)
  v1455:u64 = const() {"value":17}
  v1456:usize = int.cast(v1454) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1415,v1456,v1455)
  v1457:u64 = const() {"value":1}
  ret(v1457)
block b77(v1433:readbuf,v1434:mutbuf,v1436:u64,v1437:u64,v1438:u64,v1440:u64,v1442:u64,v1443:u64,v1444:bool,v1445:bool,v1446:u64,v1447:u64,v1451:bool)
  v1458:u64 = const() {"value":0}
  v1459:u64 = const() {"value":4096}
  v1460:u64 = int.add.wrap(v1458,v1459)
  v1461:u64 = const() {"value":1}
  v1462:u64 = int.add.wrap(v1446,v1461)
  v1463:usize = int.cast(v1460) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1434,v1463,v1462)
  v1464:u64 = const() {"value":8}
  v1465:u64 = int.add.wrap(v1447,v1464)
  v1466:u64 = int.add.wrap(v1465,v1459)
  v1467:u64 = const() {"value":3}
  v1468:usize = int.cast(v1466) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1434,v1468,v1467)
  jump b90(v1433,v1434,v1436,v1437,v1438,v1440,v1442,v1443,v1444,v1445,v1446,v1451)
block b78(v1471:readbuf,v1472:mutbuf,v1474:u64,v1475:u64,v1476:u64,v1478:u64,v1480:u64,v1481:u64,v1483:bool,v1484:u64,v1485:u64,v1489:bool)
  v1509:u64 = const() {"value":8}
  v1510:u64 = int.add.wrap(v1485,v1509)
  v1511:u64 = const() {"value":4096}
  v1512:u64 = int.add.wrap(v1510,v1511)
  v1513:u64 = const() {"value":4}
  v1514:usize = int.cast(v1512) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1472,v1514,v1513)
  v1515:bool = const() {"value":true}
  jump b90(v1471,v1472,v1474,v1475,v1476,v1478,v1480,v1481,v1515,v1483,v1484,v1489)
block b79(v1490:readbuf,v1491:mutbuf,v1493:u64,v1494:u64,v1495:u64,v1497:u64,v1499:u64,v1500:u64,v1501:bool,v1502:bool,v1503:u64,v1504:u64,v1506:u64,v1507:u64,v1508:bool)
  v1516:u64 = const() {"value":5}
  v1517:bool = compare.ne(v1506,v1516)
  branch v1517 b80(v1490,v1491) b81(v1490,v1491,v1493,v1494,v1495,v1497,v1499,v1500,v1501,v1502,v1503,v1504,v1507,v1508)
block b80(v1518:readbuf,v1519:mutbuf)
  v1556:u64 = const() {"value":32}
  v1557:u64 = const() {"value":4096}
  v1558:u64 = int.add.wrap(v1556,v1557)
  v1559:u64 = const() {"value":19}
  v1560:usize = int.cast(v1558) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1519,v1560,v1559)
  v1561:u64 = const() {"value":1}
  ret(v1561)
block b81(v1537:readbuf,v1538:mutbuf,v1540:u64,v1541:u64,v1542:u64,v1544:u64,v1546:u64,v1547:u64,v1548:bool,v1549:bool,v1550:u64,v1551:u64,v1554:u64,v1555:bool)
  v1562:u64 = const() {"value":44}
  v1563:bool = compare.eq(v1554,v1562)
  branch v1563 b82(v1537,v1538,v1540,v1541,v1542,v1544,v1546,v1547,v1548,v1549,v1550,v1551,v1555) b83(v1537,v1538,v1540,v1541,v1542,v1544,v1546,v1547,v1548,v1549,v1550,v1554)
block b82(v1564:readbuf,v1565:mutbuf,v1567:u64,v1568:u64,v1569:u64,v1571:u64,v1573:u64,v1574:u64,v1575:bool,v1576:bool,v1577:u64,v1578:u64,v1582:bool)
  v1602:u64 = const() {"value":0}
  v1603:u64 = const() {"value":4096}
  v1604:u64 = int.add.wrap(v1602,v1603)
  v1605:u64 = const() {"value":1}
  v1606:u64 = int.add.wrap(v1577,v1605)
  v1607:usize = int.cast(v1604) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1565,v1607,v1606)
  v1608:u64 = const() {"value":8}
  v1609:u64 = int.add.wrap(v1578,v1608)
  v1610:u64 = int.add.wrap(v1609,v1603)
  v1611:usize = int.cast(v1610) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1565,v1611,v1605)
  jump b90(v1564,v1565,v1567,v1568,v1569,v1571,v1573,v1574,v1575,v1576,v1577,v1582)
block b83(v1583:readbuf,v1584:mutbuf,v1586:u64,v1587:u64,v1588:u64,v1590:u64,v1592:u64,v1593:u64,v1594:bool,v1595:bool,v1596:u64,v1600:u64)
  v1612:u64 = const() {"value":125}
  v1613:bool = compare.eq(v1600,v1612)
  branch v1613 b84(v1583,v1584,v1586,v1587,v1588,v1590,v1592,v1593,v1594,v1595,v1596) b85(v1583,v1584)
block b84(v1614:readbuf,v1615:mutbuf,v1617:u64,v1618:u64,v1619:u64,v1621:u64,v1623:u64,v1624:u64,v1625:bool,v1626:bool,v1627:u64)
  v1652:bool = const() {"value":true}
  jump b90(v1614,v1615,v1617,v1618,v1619,v1621,v1623,v1624,v1625,v1626,v1627,v1652)
block b85(v1633:readbuf,v1634:mutbuf)
  v1653:u64 = const() {"value":32}
  v1654:u64 = const() {"value":4096}
  v1655:u64 = int.add.wrap(v1653,v1654)
  v1656:u64 = const() {"value":18}
  v1657:usize = int.cast(v1655) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1634,v1657,v1656)
  v1658:u64 = const() {"value":1}
  ret(v1658)
block b90(v1735:readbuf,v1736:mutbuf,v1738:u64,v1739:u64,v1740:u64,v1742:u64,v1744:u64,v1745:u64,v1746:bool,v1747:bool,v1748:u64,v1753:bool)
  branch v1753 b91(v1735,v1736,v1738,v1739,v1740,v1742,v1744,v1745,v1746,v1747,v1748) b17(v1735,v1736,v1738,v1739,v1740,v1742,v1744,v1745,v1746,v1747)
block b91(v1754:readbuf,v1755:mutbuf,v1757:u64,v1758:u64,v1759:u64,v1761:u64,v1763:u64,v1764:u64,v1765:bool,v1766:bool,v1767:u64)
  v1792:u64 = const() {"value":0}
  v1793:u64 = const() {"value":4096}
  v1794:u64 = int.add.wrap(v1792,v1793)
  v1795:u64 = const() {"value":1}
  v1796:u64 = int.add.wrap(v1767,v1795)
  v1797:usize = int.cast(v1794) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1755,v1797,v1796)
  v1798:u64 = int.sub.wrap(v1764,v1795)
  v1799:bool = compare.eq(v1798,v1792)
  branch v1799 b93(v1754,v1755,v1757,v1758,v1759,v1761,v1763,v1798,v1765) b94(v1754,v1755,v1757,v1758,v1759,v1761,v1763,v1798,v1765,v1766)
block b93(v1800:readbuf,v1801:mutbuf,v1803:u64,v1804:u64,v1805:u64,v1807:u64,v1809:u64,v1810:u64,v1811:bool)
  v1838:bool = const() {"value":true}
  jump b17(v1800,v1801,v1803,v1804,v1805,v1807,v1809,v1810,v1811,v1838)
block b94(v1819:readbuf,v1820:mutbuf,v1822:u64,v1823:u64,v1824:u64,v1826:u64,v1828:u64,v1829:u64,v1830:bool,v1831:bool)
  v1839:u64 = const() {"value":128}
  v1840:u64 = const() {"value":1}
  v1841:u64 = int.sub.wrap(v1829,v1840)
  v1842:u64 = const() {"value":32}
  v1843:u64 = int.mul.wrap(v1841,v1842)
  v1844:u64 = int.add.wrap(v1839,v1843)
  v1845:u64 = const() {"value":8}
  v1846:u64 = int.add.wrap(v1844,v1845)
  v1847:u64 = const() {"value":4096}
  v1848:u64 = int.add.wrap(v1846,v1847)
  v1849:u64 = const() {"value":5}
  v1850:usize = int.cast(v1848) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1820,v1850,v1849)
  jump b17(v1819,v1820,v1822,v1823,v1824,v1826,v1828,v1829,v1830,v1831)
end
fn modulep0_f31(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:bool = const() {"value":true}
  jump b1(v0,v1,v2,v3)
block b1(v4:readbuf,v5:u64,v6:u64,v7:bool)
  v8:bool = compare.lt(v5,v6)
  v9:bool = bool.and(v7,v8)
  branch v9 b2(v4,v5,v6,v7) b3(v4,v5)
block b2(v10:readbuf,v11:u64,v12:u64,v13:bool)
  v18:usize = int.cast(v11) {"mode":"wrap"}
  v19:u8 = buffer.load(v10,v18)
  v20:u64 = int.cast(v19) {"mode":"wrap"}
  v21:u64 = const() {"value":32}
  v22:bool = compare.eq(v20,v21)
  v23:u64 = const() {"value":9}
  v24:bool = compare.eq(v20,v23)
  v25:bool = bool.or(v22,v24)
  v26:u64 = const() {"value":10}
  v27:bool = compare.eq(v20,v26)
  v28:bool = bool.or(v25,v27)
  v29:u64 = const() {"value":13}
  v30:bool = compare.eq(v20,v29)
  v31:bool = bool.or(v28,v30)
  branch v31 b4(v10,v11,v12,v13) b5(v10,v11,v12)
block b3(v14:readbuf,v15:u64)
  ret(v15)
block b4(v32:readbuf,v33:u64,v34:u64,v35:bool)
  v42:u64 = const() {"value":1}
  v43:u64 = int.add.wrap(v33,v42)
  jump b1(v32,v43,v34,v35)
block b5(v37:readbuf,v38:u64,v39:u64)
  v44:bool = const() {"value":false}
  jump b1(v37,v38,v39,v44)
end
fn modulep0_f32(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:u64 = int.sub.wrap(v2,v1)
  v4:u64 = const() {"value":4}
  v5:bool = compare.ge(v3,v4)
  branch v5 b1(v0,v1,v2) b19(v0,v1,v2)
block b1(v6:readbuf,v7:u64,v9:u64)
  v14:usize = int.cast(v7) {"mode":"wrap"}
  v15:u8 = buffer.load(v6,v14)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":116}
  v18:bool = compare.eq(v16,v17)
  branch v18 b3(v6,v7,v9) b4(v6,v7,v9,v18)
block b3(v19:readbuf,v20:u64,v22:u64)
  v29:u64 = const() {"value":1}
  v30:u64 = int.add.wrap(v20,v29)
  v31:usize = int.cast(v30) {"mode":"wrap"}
  v32:u8 = buffer.load(v19,v31)
  v33:u64 = int.cast(v32) {"mode":"wrap"}
  v34:u64 = const() {"value":114}
  v35:bool = compare.eq(v33,v34)
  jump b4(v19,v20,v22,v35)
block b4(v24:readbuf,v25:u64,v27:u64,v28:bool)
  branch v28 b5(v24,v25,v27) b6(v24,v25,v27,v28)
block b5(v36:readbuf,v37:u64,v39:u64)
  v46:u64 = const() {"value":2}
  v47:u64 = int.add.wrap(v37,v46)
  v48:usize = int.cast(v47) {"mode":"wrap"}
  v49:u8 = buffer.load(v36,v48)
  v50:u64 = int.cast(v49) {"mode":"wrap"}
  v51:u64 = const() {"value":117}
  v52:bool = compare.eq(v50,v51)
  jump b6(v36,v37,v39,v52)
block b6(v41:readbuf,v42:u64,v44:u64,v45:bool)
  branch v45 b7(v41,v42,v44) b8(v41,v42,v44,v45)
block b7(v53:readbuf,v54:u64,v56:u64)
  v63:u64 = const() {"value":3}
  v64:u64 = int.add.wrap(v54,v63)
  v65:usize = int.cast(v64) {"mode":"wrap"}
  v66:u8 = buffer.load(v53,v65)
  v67:u64 = int.cast(v66) {"mode":"wrap"}
  v68:u64 = const() {"value":101}
  v69:bool = compare.eq(v67,v68)
  jump b8(v53,v54,v56,v69)
block b8(v58:readbuf,v59:u64,v61:u64,v62:bool)
  branch v62 b9(v58,v59) b10(v58,v59,v61)
block b9(v70:readbuf,v71:u64)
  v78:u64 = const() {"value":4}
  v79:u64 = int.add.wrap(v71,v78)
  ret(v79)
block b10(v74:readbuf,v75:u64,v77:u64)
  v80:usize = int.cast(v75) {"mode":"wrap"}
  v81:u8 = buffer.load(v74,v80)
  v82:u64 = int.cast(v81) {"mode":"wrap"}
  v83:u64 = const() {"value":110}
  v84:bool = compare.eq(v82,v83)
  branch v84 b11(v74,v75,v77) b12(v74,v75,v77,v84)
block b11(v85:readbuf,v86:u64,v88:u64)
  v95:u64 = const() {"value":1}
  v96:u64 = int.add.wrap(v86,v95)
  v97:usize = int.cast(v96) {"mode":"wrap"}
  v98:u8 = buffer.load(v85,v97)
  v99:u64 = int.cast(v98) {"mode":"wrap"}
  v100:u64 = const() {"value":117}
  v101:bool = compare.eq(v99,v100)
  jump b12(v85,v86,v88,v101)
block b12(v90:readbuf,v91:u64,v93:u64,v94:bool)
  branch v94 b13(v90,v91,v93) b14(v90,v91,v93,v94)
block b13(v102:readbuf,v103:u64,v105:u64)
  v112:u64 = const() {"value":2}
  v113:u64 = int.add.wrap(v103,v112)
  v114:usize = int.cast(v113) {"mode":"wrap"}
  v115:u8 = buffer.load(v102,v114)
  v116:u64 = int.cast(v115) {"mode":"wrap"}
  v117:u64 = const() {"value":108}
  v118:bool = compare.eq(v116,v117)
  jump b14(v102,v103,v105,v118)
block b14(v107:readbuf,v108:u64,v110:u64,v111:bool)
  branch v111 b15(v107,v108,v110) b16(v107,v108,v110,v111)
block b15(v119:readbuf,v120:u64,v122:u64)
  v129:u64 = const() {"value":3}
  v130:u64 = int.add.wrap(v120,v129)
  v131:usize = int.cast(v130) {"mode":"wrap"}
  v132:u8 = buffer.load(v119,v131)
  v133:u64 = int.cast(v132) {"mode":"wrap"}
  v134:u64 = const() {"value":108}
  v135:bool = compare.eq(v133,v134)
  jump b16(v119,v120,v122,v135)
block b16(v124:readbuf,v125:u64,v127:u64,v128:bool)
  branch v128 b17(v124,v125) b19(v124,v125,v127)
block b17(v136:readbuf,v137:u64)
  v144:u64 = const() {"value":4}
  v145:u64 = int.add.wrap(v137,v144)
  ret(v145)
block b19(v146:readbuf,v147:u64,v149:u64)
  v150:u64 = int.sub.wrap(v149,v147)
  v151:u64 = const() {"value":5}
  v152:bool = compare.ge(v150,v151)
  branch v152 b20(v146,v147,v149) b32(v146,v147,v149)
block b20(v153:readbuf,v154:u64,v156:u64)
  v161:usize = int.cast(v154) {"mode":"wrap"}
  v162:u8 = buffer.load(v153,v161)
  v163:u64 = int.cast(v162) {"mode":"wrap"}
  v164:u64 = const() {"value":102}
  v165:bool = compare.eq(v163,v164)
  branch v165 b22(v153,v154,v156) b23(v153,v154,v156,v165)
block b22(v166:readbuf,v167:u64,v169:u64)
  v176:u64 = const() {"value":1}
  v177:u64 = int.add.wrap(v167,v176)
  v178:usize = int.cast(v177) {"mode":"wrap"}
  v179:u8 = buffer.load(v166,v178)
  v180:u64 = int.cast(v179) {"mode":"wrap"}
  v181:u64 = const() {"value":97}
  v182:bool = compare.eq(v180,v181)
  jump b23(v166,v167,v169,v182)
block b23(v171:readbuf,v172:u64,v174:u64,v175:bool)
  branch v175 b24(v171,v172,v174) b25(v171,v172,v174,v175)
block b24(v183:readbuf,v184:u64,v186:u64)
  v193:u64 = const() {"value":2}
  v194:u64 = int.add.wrap(v184,v193)
  v195:usize = int.cast(v194) {"mode":"wrap"}
  v196:u8 = buffer.load(v183,v195)
  v197:u64 = int.cast(v196) {"mode":"wrap"}
  v198:u64 = const() {"value":108}
  v199:bool = compare.eq(v197,v198)
  jump b25(v183,v184,v186,v199)
block b25(v188:readbuf,v189:u64,v191:u64,v192:bool)
  branch v192 b26(v188,v189,v191) b27(v188,v189,v191,v192)
block b26(v200:readbuf,v201:u64,v203:u64)
  v210:u64 = const() {"value":3}
  v211:u64 = int.add.wrap(v201,v210)
  v212:usize = int.cast(v211) {"mode":"wrap"}
  v213:u8 = buffer.load(v200,v212)
  v214:u64 = int.cast(v213) {"mode":"wrap"}
  v215:u64 = const() {"value":115}
  v216:bool = compare.eq(v214,v215)
  jump b27(v200,v201,v203,v216)
block b27(v205:readbuf,v206:u64,v208:u64,v209:bool)
  branch v209 b28(v205,v206,v208) b29(v205,v206,v208,v209)
block b28(v217:readbuf,v218:u64,v220:u64)
  v227:u64 = const() {"value":4}
  v228:u64 = int.add.wrap(v218,v227)
  v229:usize = int.cast(v228) {"mode":"wrap"}
  v230:u8 = buffer.load(v217,v229)
  v231:u64 = int.cast(v230) {"mode":"wrap"}
  v232:u64 = const() {"value":101}
  v233:bool = compare.eq(v231,v232)
  jump b29(v217,v218,v220,v233)
block b29(v222:readbuf,v223:u64,v225:u64,v226:bool)
  branch v226 b30(v222,v223) b32(v222,v223,v225)
block b30(v234:readbuf,v235:u64)
  v242:u64 = const() {"value":5}
  v243:u64 = int.add.wrap(v235,v242)
  ret(v243)
block b32(v244:readbuf,v245:u64,v247:u64)
  v248:usize = int.cast(v245) {"mode":"wrap"}
  v249:u8 = buffer.load(v244,v248)
  v250:u64 = int.cast(v249) {"mode":"wrap"}
  v251:u64 = const() {"value":45}
  v252:bool = compare.eq(v250,v251)
  v253:u64 = const() {"value":1}
  v254:u64 = int.add.wrap(v245,v253)
  v255:u64 = select(v252,v254,v245)
  v256:bool = compare.ge(v255,v247)
  branch v256 b33(v244) b34(v244,v255,v247)
block b33(v257:readbuf)
  v265:u64 = const() {"value":4294967295}
  ret(v265)
block b34(v261:readbuf,v262:u64,v264:u64)
  v266:usize = int.cast(v262) {"mode":"wrap"}
  v267:u8 = buffer.load(v261,v266)
  v268:u64 = int.cast(v267) {"mode":"wrap"}
  v269:u64 = const() {"value":48}
  v270:bool = compare.lt(v268,v269)
  v271:u64 = const() {"value":57}
  v272:bool = compare.gt(v268,v271)
  v273:bool = bool.or(v270,v272)
  branch v273 b35(v261) b36(v261,v262,v264,v268)
block b35(v274:readbuf)
  v284:u64 = const() {"value":4294967295}
  ret(v284)
block b36(v279:readbuf,v280:u64,v282:u64,v283:u64)
  v285:u64 = const() {"value":48}
  v286:bool = compare.eq(v283,v285)
  branch v286 b37(v279,v280) b38(v279,v280,v282)
block b37(v287:readbuf,v288:u64)
  v297:u64 = const() {"value":1}
  v298:u64 = int.add.wrap(v288,v297)
  ret(v298)
block b38(v292:readbuf,v293:u64,v295:u64)
  v299:bool = const() {"value":true}
  jump b39(v292,v293,v295,v299)
block b39(v300:readbuf,v301:u64,v303:u64,v305:bool)
  v306:bool = compare.lt(v301,v303)
  v307:bool = bool.and(v305,v306)
  branch v307 b40(v300,v301,v303,v305) b41(v300,v301)
block b40(v308:readbuf,v309:u64,v311:u64,v313:bool)
  v320:usize = int.cast(v309) {"mode":"wrap"}
  v321:u8 = buffer.load(v308,v320)
  v322:u64 = int.cast(v321) {"mode":"wrap"}
  v323:u64 = const() {"value":48}
  v324:bool = compare.ge(v322,v323)
  v325:u64 = const() {"value":57}
  v326:bool = compare.le(v322,v325)
  v327:bool = bool.and(v324,v326)
  branch v327 b42(v308,v309,v311,v313) b43(v308,v309,v311)
block b41(v314:readbuf,v315:u64)
  ret(v315)
block b42(v328:readbuf,v329:u64,v331:u64,v333:bool)
  v340:u64 = const() {"value":1}
  v341:u64 = int.add.wrap(v329,v340)
  jump b39(v328,v341,v331,v333)
block b43(v334:readbuf,v335:u64,v337:u64)
  v342:bool = const() {"value":false}
  jump b39(v334,v335,v337,v342)
end
fn modulep0_f33(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":0}
  v4:u64 = const() {"value":4096}
  v5:u64 = int.add.wrap(v3,v4)
  v6:usize = int.cast(v5) {"mode":"wrap"}
  v7:u64 = buffer.load.u64.le(v1,v6)
  v8:u64 = const() {"value":1}
  v9:u64 = int.add.wrap(v7,v8)
  v10:u64 = const() {"value":14695981039346656037}
  v11:bool = const() {"value":true}
  jump b1(v0,v1,v2,v9,v10,v11)
block b1(v12:readbuf,v13:mutbuf,v14:u64,v15:u64,v16:u64,v17:bool)
  branch v17 b2(v12,v13,v14,v15,v16,v17) b3(v12,v13,v15,v16)
block b2(v18:readbuf,v19:mutbuf,v20:u64,v21:u64,v22:u64,v23:bool)
  v30:u64 = call(v18,v21,v20) {"function":"modulep0_f37"}
  v31:u64 = const() {"value":4294967295}
  v32:u64 = bit.and(v30,v31)
  v33:u64 = const() {"value":1114113}
  v34:bool = compare.eq(v32,v33)
  branch v34 b4(v18,v19,v30) b5(v18,v19,v20,v22,v23,v30,v32)
block b3(v24:readbuf,v25:mutbuf,v27:u64,v28:u64)
  v89:u64 = const() {"value":0}
  v90:u64 = const() {"value":4096}
  v91:u64 = int.add.wrap(v89,v90)
  v92:usize = int.cast(v91) {"mode":"wrap"}
  _ = buffer.store.u64.le(v25,v92,v27)
  v93:u64 = const() {"value":40}
  v94:u64 = int.add.wrap(v93,v90)
  v95:usize = int.cast(v94) {"mode":"wrap"}
  _ = buffer.store.u64.le(v25,v95,v28)
  ret(v89)
block b4(v35:readbuf,v36:mutbuf,v41:u64)
  v51:u64 = const() {"value":32}
  v52:u64 = const() {"value":4096}
  v53:u64 = int.add.wrap(v51,v52)
  v54:u64 = int.shr.checked(v41,v51)
  v55:usize = int.cast(v53) {"mode":"wrap"}
  _ = buffer.store.u64.le(v36,v55,v54)
  v56:u64 = const() {"value":1}
  ret(v56)
block b5(v43:readbuf,v44:mutbuf,v45:u64,v47:u64,v48:bool,v49:u64,v50:u64)
  v57:u64 = const() {"value":32}
  v58:u64 = int.shr.checked(v49,v57)
  v59:u64 = const() {"value":1114112}
  v60:bool = compare.eq(v50,v59)
  branch v60 b6(v43,v44,v45,v58,v47) b7(v43,v44,v45,v58,v47,v48,v50)
block b6(v61:readbuf,v62:mutbuf,v63:u64,v64:u64,v65:u64)
  v77:bool = const() {"value":false}
  jump b1(v61,v62,v63,v64,v65,v77)
block b7(v69:readbuf,v70:mutbuf,v71:u64,v72:u64,v73:u64,v74:bool,v76:u64)
  v78:u64 = bit.xor(v73,v76)
  v79:u64 = const() {"value":1099511628211}
  v80:u64 = int.mul.wrap(v78,v79)
  jump b1(v69,v70,v71,v72,v80,v74)
end
fn modulep0_f34(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":40}
  v7:u64 = const() {"value":4096}
  v8:u64 = int.add.wrap(v6,v7)
  v9:usize = int.cast(v8) {"mode":"wrap"}
  v10:u64 = buffer.load.u64.le(v1,v9)
  v11:u64 = const() {"value":1099511628211}
  v12:u64 = int.mul.wrap(v3,v11)
  v13:u64 = bit.xor(v10,v12)
  v14:u64 = const() {"value":1}
  v15:u64 = int.sub.wrap(v2,v14)
  v16:u64 = bit.and(v13,v15)
  v17:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4,v5,v16,v17)
block b1(v18:readbuf,v19:mutbuf,v20:u64,v21:u64,v22:u64,v23:u64,v24:u64,v25:u64)
  v26:bool = compare.lt(v25,v20)
  branch v26 b2(v18,v19,v20,v21,v22,v23,v24,v25) b3(v18,v19)
block b2(v27:readbuf,v28:mutbuf,v29:u64,v30:u64,v31:u64,v32:u64,v33:u64,v34:u64)
  v43:u64 = const() {"value":8}
  v44:u64 = int.mul.wrap(v33,v43)
  v45:u64 = const() {"value":8192}
  v46:u64 = int.add.wrap(v44,v45)
  v47:usize = int.cast(v46) {"mode":"wrap"}
  v48:u64 = buffer.load.u64.le(v28,v47)
  v49:u64 = const() {"value":0}
  v50:bool = compare.eq(v48,v49)
  branch v50 b4(v27,v28,v30,v31,v33) b5(v27,v28,v29,v30,v31,v32,v33,v34,v48)
block b3(v35:readbuf,v36:mutbuf)
  v137:u64 = const() {"value":3}
  ret(v137)
block b4(v51:readbuf,v52:mutbuf,v54:u64,v55:u64,v57:u64)
  v69:u64 = const() {"value":8}
  v70:u64 = int.mul.wrap(v57,v69)
  v71:u64 = const() {"value":8192}
  v72:u64 = int.add.wrap(v70,v71)
  v73:u64 = const() {"value":32}
  v74:u64 = int.shl.checked(v54,v73)
  v75:u64 = bit.or(v74,v55)
  v76:usize = int.cast(v72) {"mode":"wrap"}
  _ = buffer.store.u64.le(v52,v76,v75)
  v77:u64 = const() {"value":0}
  ret(v77)
block b5(v60:readbuf,v61:mutbuf,v62:u64,v63:u64,v64:u64,v65:u64,v66:u64,v67:u64,v68:u64)
  v78:u64 = const() {"value":32}
  v79:u64 = int.shr.checked(v68,v78)
  v80:bool = compare.eq(v79,v63)
  branch v80 b6(v60,v61,v62,v63,v64,v65,v66,v67,v68) b10(v60,v61,v62,v63,v64,v65,v66,v67)
block b6(v81:readbuf,v82:mutbuf,v83:u64,v84:u64,v85:u64,v86:u64,v87:u64,v88:u64,v89:u64)
  v99:u64 = const() {"value":4294967295}
  v100:u64 = bit.and(v89,v99)
  v101:u64 = call(v81,v100,v85,v86) {"function":"modulep0_f35"}
  v102:u64 = const() {"value":1}
  v103:bool = compare.eq(v101,v102)
  branch v103 b8(v81,v82) b10(v81,v82,v83,v84,v85,v86,v87,v88)
block b8(v104:readbuf,v105:mutbuf)
  v122:u64 = const() {"value":4}
  ret(v122)
block b10(v123:readbuf,v124:mutbuf,v125:u64,v126:u64,v127:u64,v128:u64,v129:u64,v130:u64)
  v132:u64 = const() {"value":1}
  v133:u64 = int.add.wrap(v129,v132)
  v134:u64 = int.sub.wrap(v125,v132)
  v135:u64 = bit.and(v133,v134)
  v136:u64 = int.add.wrap(v130,v132)
  jump b1(v123,v124,v125,v126,v127,v128,v135,v136)
end
fn modulep0_f35(v0:readbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64,v3:u64)
  v4:bool = const() {"value":true}
  jump b1(v0,v1,v2,v3,v4)
block b1(v5:readbuf,v6:u64,v7:u64,v8:u64,v9:bool)
  branch v9 b2(v5,v6,v7,v8,v9) b3(v5)
block b2(v10:readbuf,v11:u64,v12:u64,v13:u64,v14:bool)
  v20:u64 = call(v10,v11,v13) {"function":"modulep0_f37"}
  v21:u64 = call(v10,v12,v13) {"function":"modulep0_f37"}
  v22:u64 = const() {"value":4294967295}
  v23:u64 = bit.and(v20,v22)
  v24:u64 = bit.and(v21,v22)
  v25:bool = compare.ne(v23,v24)
  branch v25 b4(v10) b5(v10,v13,v14,v20,v21,v23)
block b3(v15:readbuf)
  v84:u64 = const() {"value":0}
  ret(v84)
block b4(v26:readbuf)
  v42:u64 = const() {"value":0}
  ret(v42)
block b5(v34:readbuf,v37:u64,v38:bool,v39:u64,v40:u64,v41:u64)
  v43:u64 = const() {"value":1114112}
  v44:bool = compare.eq(v41,v43)
  branch v44 b6(v34) b7(v34,v37,v38,v39,v40,v41)
block b6(v45:readbuf)
  v61:u64 = const() {"value":1}
  ret(v61)
block b7(v53:readbuf,v56:u64,v57:bool,v58:u64,v59:u64,v60:u64)
  v62:u64 = const() {"value":1114113}
  v63:bool = compare.eq(v60,v62)
  branch v63 b8(v53) b9(v53,v56,v57,v58,v59)
block b8(v64:readbuf)
  v80:u64 = const() {"value":0}
  ret(v80)
block b9(v72:readbuf,v75:u64,v76:bool,v77:u64,v78:u64)
  v81:u64 = const() {"value":32}
  v82:u64 = int.shr.checked(v77,v81)
  v83:u64 = int.shr.checked(v78,v81)
  jump b1(v72,v82,v83,v75,v76)
end
fn modulep0_f36(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":4}
  v4:u64 = int.add.wrap(v1,v3)
  v5:bool = compare.gt(v4,v2)
  branch v5 b1(v0) b2(v0,v1)
block b1(v6:readbuf)
  v12:u64 = const() {"value":4294967295}
  ret(v12)
block b2(v9:readbuf,v10:u64)
  v13:u64 = const() {"value":0}
  jump b3(v9,v10,v13,v13)
block b3(v14:readbuf,v15:u64,v17:u64,v18:u64)
  v19:u64 = const() {"value":4}
  v20:bool = compare.lt(v17,v19)
  branch v20 b4(v14,v15,v17,v18) b5(v14,v18)
block b4(v21:readbuf,v22:u64,v24:u64,v25:u64)
  v31:u64 = int.add.wrap(v22,v24)
  v32:usize = int.cast(v31) {"mode":"wrap"}
  v33:u8 = buffer.load(v21,v32)
  v34:u64 = int.cast(v33) {"mode":"wrap"}
  v35:u64 = const() {"value":16}
  v36:u64 = const() {"value":48}
  v37:bool = compare.ge(v34,v36)
  v38:u64 = const() {"value":57}
  v39:bool = compare.le(v34,v38)
  v40:bool = bool.and(v37,v39)
  v41:u64 = int.sub.wrap(v34,v36)
  v42:u64 = select(v40,v41,v35)
  v43:u64 = const() {"value":65}
  v44:bool = compare.ge(v34,v43)
  v45:u64 = const() {"value":70}
  v46:bool = compare.le(v34,v45)
  v47:bool = bool.and(v44,v46)
  v48:u64 = const() {"value":55}
  v49:u64 = int.sub.wrap(v34,v48)
  v50:u64 = select(v47,v49,v42)
  v51:u64 = const() {"value":97}
  v52:bool = compare.ge(v34,v51)
  v53:u64 = const() {"value":102}
  v54:bool = compare.le(v34,v53)
  v55:bool = bool.and(v52,v54)
  v56:u64 = const() {"value":87}
  v57:u64 = int.sub.wrap(v34,v56)
  v58:u64 = select(v55,v57,v50)
  v59:bool = compare.eq(v58,v35)
  branch v59 b6(v21) b7(v21,v22,v24,v25,v58)
block b5(v26:readbuf,v30:u64)
  ret(v30)
block b6(v60:readbuf)
  v74:u64 = const() {"value":4294967295}
  ret(v74)
block b7(v67:readbuf,v68:u64,v70:u64,v71:u64,v73:u64)
  v75:u64 = const() {"value":16}
  v76:u64 = int.mul.wrap(v71,v75)
  v77:u64 = int.add.wrap(v76,v73)
  v78:u64 = const() {"value":1}
  v79:u64 = int.add.wrap(v70,v78)
  jump b3(v67,v68,v79,v77)
end
fn modulep0_f37(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:bool = compare.ge(v1,v2)
  branch v3 b1(v0) b2(v0,v1,v2,v2)
block b1(v4:readbuf)
  v12:u64 = const() {"value":8}
  v13:u64 = const() {"value":32}
  v14:u64 = int.shl.checked(v12,v13)
  v15:u64 = const() {"value":1114113}
  v16:u64 = bit.or(v14,v15)
  ret(v16)
block b2(v8:readbuf,v9:u64,v10:u64,v11:u64)
  v17:usize = int.cast(v9) {"mode":"wrap"}
  v18:u8 = buffer.load(v8,v17)
  v19:u64 = int.cast(v18) {"mode":"wrap"}
  v20:u64 = const() {"value":1}
  v21:u64 = int.add.wrap(v9,v20)
  v22:u64 = const() {"value":34}
  v23:bool = compare.eq(v19,v22)
  branch v23 b3(v8,v21) b4(v8,v21,v10,v11,v19)
block b3(v24:readbuf,v25:u64)
  v34:u64 = const() {"value":32}
  v35:u64 = int.shl.checked(v25,v34)
  v36:u64 = const() {"value":1114112}
  v37:u64 = bit.or(v35,v36)
  ret(v37)
block b4(v29:readbuf,v30:u64,v31:u64,v32:u64,v33:u64)
  v38:u64 = const() {"value":32}
  v39:bool = compare.lt(v33,v38)
  branch v39 b5(v29) b6(v29,v30,v31,v32,v33)
block b5(v40:readbuf)
  v50:u64 = const() {"value":2}
  v51:u64 = const() {"value":32}
  v52:u64 = int.shl.checked(v50,v51)
  v53:u64 = const() {"value":1114113}
  v54:u64 = bit.or(v52,v53)
  ret(v54)
block b6(v45:readbuf,v46:u64,v47:u64,v48:u64,v49:u64)
  v55:u64 = const() {"value":92}
  v56:bool = compare.eq(v49,v55)
  branch v56 b7(v45,v46,v47,v48) b8(v45,v46,v48,v49)
block b7(v57:readbuf,v58:u64,v59:u64,v60:u64)
  v67:bool = compare.ge(v58,v60)
  branch v67 b9(v57) b10(v57,v58,v59,v60)
block b8(v62:readbuf,v63:u64,v65:u64,v66:u64)
  v504:u64 = const() {"value":128}
  v505:bool = compare.lt(v66,v504)
  branch v505 b45(v62,v63,v66) b46(v62,v63,v65,v66)
block b9(v68:readbuf)
  v78:u64 = const() {"value":3}
  v79:u64 = const() {"value":32}
  v80:u64 = int.shl.checked(v78,v79)
  v81:u64 = const() {"value":1114113}
  v82:u64 = bit.or(v80,v81)
  ret(v82)
block b10(v73:readbuf,v74:u64,v75:u64,v76:u64)
  v83:usize = int.cast(v74) {"mode":"wrap"}
  v84:u8 = buffer.load(v73,v83)
  v85:u64 = int.cast(v84) {"mode":"wrap"}
  v86:u64 = const() {"value":1}
  v87:u64 = int.add.wrap(v74,v86)
  v88:u64 = const() {"value":34}
  v89:bool = compare.eq(v85,v88)
  v90:u64 = const() {"value":92}
  v91:bool = compare.eq(v85,v90)
  v92:bool = bool.or(v89,v91)
  v93:u64 = const() {"value":47}
  v94:bool = compare.eq(v85,v93)
  v95:bool = bool.or(v92,v94)
  branch v95 b11(v73,v87,v85) b12(v73,v87,v75,v76,v85)
block b11(v96:readbuf,v97:u64,v101:u64)
  v108:u64 = const() {"value":32}
  v109:u64 = int.shl.checked(v97,v108)
  v110:u64 = bit.or(v109,v101)
  ret(v110)
block b12(v102:readbuf,v103:u64,v104:u64,v105:u64,v107:u64)
  v111:u64 = const() {"value":98}
  v112:bool = compare.eq(v107,v111)
  branch v112 b13(v102,v103) b14(v102,v103,v104,v105,v107)
block b13(v113:readbuf,v114:u64)
  v125:u64 = const() {"value":32}
  v126:u64 = int.shl.checked(v114,v125)
  v127:u64 = const() {"value":8}
  v128:u64 = bit.or(v126,v127)
  ret(v128)
block b14(v119:readbuf,v120:u64,v121:u64,v122:u64,v124:u64)
  v129:u64 = const() {"value":102}
  v130:bool = compare.eq(v124,v129)
  branch v130 b15(v119,v120) b16(v119,v120,v121,v122,v124)
block b15(v131:readbuf,v132:u64)
  v143:u64 = const() {"value":32}
  v144:u64 = int.shl.checked(v132,v143)
  v145:u64 = const() {"value":12}
  v146:u64 = bit.or(v144,v145)
  ret(v146)
block b16(v137:readbuf,v138:u64,v139:u64,v140:u64,v142:u64)
  v147:u64 = const() {"value":110}
  v148:bool = compare.eq(v142,v147)
  branch v148 b17(v137,v138) b18(v137,v138,v139,v140,v142)
block b17(v149:readbuf,v150:u64)
  v161:u64 = const() {"value":32}
  v162:u64 = int.shl.checked(v150,v161)
  v163:u64 = const() {"value":10}
  v164:u64 = bit.or(v162,v163)
  ret(v164)
block b18(v155:readbuf,v156:u64,v157:u64,v158:u64,v160:u64)
  v165:u64 = const() {"value":114}
  v166:bool = compare.eq(v160,v165)
  branch v166 b19(v155,v156) b20(v155,v156,v157,v158,v160)
block b19(v167:readbuf,v168:u64)
  v179:u64 = const() {"value":32}
  v180:u64 = int.shl.checked(v168,v179)
  v181:u64 = const() {"value":13}
  v182:u64 = bit.or(v180,v181)
  ret(v182)
block b20(v173:readbuf,v174:u64,v175:u64,v176:u64,v178:u64)
  v183:u64 = const() {"value":116}
  v184:bool = compare.eq(v178,v183)
  branch v184 b21(v173,v174) b22(v173,v174,v175,v176,v178)
block b21(v185:readbuf,v186:u64)
  v197:u64 = const() {"value":32}
  v198:u64 = int.shl.checked(v186,v197)
  v199:u64 = const() {"value":9}
  v200:u64 = bit.or(v198,v199)
  ret(v200)
block b22(v191:readbuf,v192:u64,v193:u64,v194:u64,v196:u64)
  v201:u64 = const() {"value":117}
  v202:bool = compare.ne(v196,v201)
  v203:u64 = const() {"value":4}
  v204:u64 = int.add.wrap(v192,v203)
  v205:bool = compare.gt(v204,v194)
  v206:bool = bool.or(v202,v205)
  branch v206 b23(v191) b24(v191,v192,v193,v194)
block b23(v207:readbuf)
  v219:u64 = const() {"value":4}
  v220:u64 = const() {"value":32}
  v221:u64 = int.shl.checked(v219,v220)
  v222:u64 = const() {"value":1114113}
  v223:u64 = bit.or(v221,v222)
  ret(v223)
block b24(v213:readbuf,v214:u64,v215:u64,v216:u64)
  v224:u64 = const() {"value":0}
  jump b25(v213,v214,v215,v216,v214,v224)
block b25(v225:readbuf,v226:u64,v227:u64,v228:u64,v231:u64,v232:u64)
  v233:bool = compare.lt(v231,v228)
  v234:u64 = const() {"value":4}
  v235:bool = compare.lt(v232,v234)
  v236:bool = bool.and(v233,v235)
  branch v236 b26(v225,v226,v227,v228,v231,v232) b27(v225,v226,v227,v228,v232)
block b26(v237:readbuf,v238:u64,v239:u64,v240:u64,v243:u64,v244:u64)
  v253:usize = int.cast(v243) {"mode":"wrap"}
  v254:u8 = buffer.load(v237,v253)
  v255:u64 = int.cast(v254) {"mode":"wrap"}
  v256:u64 = const() {"value":128}
  v257:bool = compare.lt(v255,v256)
  v258:u64 = const() {"value":192}
  v259:bool = compare.ge(v255,v258)
  v260:bool = bool.or(v257,v259)
  v261:u64 = const() {"value":1}
  v262:u64 = int.add.wrap(v244,v261)
  v263:u64 = select(v260,v262,v244)
  v264:u64 = int.add.wrap(v243,v261)
  jump b25(v237,v238,v239,v240,v264,v263)
block b27(v245:readbuf,v246:u64,v247:u64,v248:u64,v252:u64)
  v265:u64 = const() {"value":4}
  v266:bool = compare.lt(v252,v265)
  branch v266 b28(v245) b29(v245,v246,v247,v248)
block b28(v267:readbuf)
  v283:u64 = const() {"value":4}
  v284:u64 = const() {"value":32}
  v285:u64 = int.shl.checked(v283,v284)
  v286:u64 = const() {"value":1114113}
  v287:u64 = bit.or(v285,v286)
  ret(v287)
block b29(v275:readbuf,v276:u64,v277:u64,v278:u64)
  v288:u64 = call(v275,v276,v277) {"function":"modulep0_f36"}
  v289:u64 = const() {"value":4294967295}
  v290:bool = compare.eq(v288,v289)
  branch v290 b30(v275) b31(v275,v276,v277,v278,v288)
block b30(v291:readbuf)
  v309:u64 = const() {"value":5}
  v310:u64 = const() {"value":32}
  v311:u64 = int.shl.checked(v309,v310)
  v312:u64 = const() {"value":1114113}
  v313:u64 = bit.or(v311,v312)
  ret(v313)
block b31(v300:readbuf,v301:u64,v302:u64,v303:u64,v308:u64)
  v314:u64 = const() {"value":4}
  v315:u64 = int.add.wrap(v301,v314)
  v316:u64 = const() {"value":55296}
  v317:bool = compare.ge(v308,v316)
  v318:u64 = const() {"value":56319}
  v319:bool = compare.le(v308,v318)
  v320:bool = bool.and(v317,v319)
  branch v320 b32(v300,v315,v302,v303,v308) b33(v300,v315,v308)
block b32(v321:readbuf,v322:u64,v323:u64,v324:u64,v329:u64)
  v339:u64 = const() {"value":6}
  v340:u64 = int.add.wrap(v322,v339)
  v341:bool = compare.gt(v340,v324)
  branch v341 b34(v321) b35(v321,v322,v323,v329)
block b33(v330:readbuf,v331:u64,v338:u64)
  v464:u64 = const() {"value":56320}
  v465:bool = compare.ge(v338,v464)
  v466:u64 = const() {"value":57343}
  v467:bool = compare.le(v338,v466)
  v468:bool = bool.and(v465,v467)
  branch v468 b42(v330) b44(v330,v331,v338)
block b34(v342:readbuf)
  v360:u64 = const() {"value":6}
  v361:u64 = const() {"value":32}
  v362:u64 = int.shl.checked(v360,v361)
  v363:u64 = const() {"value":1114113}
  v364:u64 = bit.or(v362,v363)
  ret(v364)
block b35(v351:readbuf,v352:u64,v353:u64,v359:u64)
  v365:usize = int.cast(v352) {"mode":"wrap"}
  v366:u8 = buffer.load(v351,v365)
  v367:u64 = int.cast(v366) {"mode":"wrap"}
  v368:u64 = const() {"value":92}
  v369:bool = compare.ne(v367,v368)
  branch v369 b37(v351,v352,v353,v359,v369) b36(v351,v352,v353,v359)
block b36(v370:readbuf,v371:u64,v372:u64,v378:u64)
  v390:u64 = const() {"value":1}
  v391:u64 = int.add.wrap(v371,v390)
  v392:usize = int.cast(v391) {"mode":"wrap"}
  v393:u8 = buffer.load(v370,v392)
  v394:u64 = int.cast(v393) {"mode":"wrap"}
  v395:u64 = const() {"value":117}
  v396:bool = compare.ne(v394,v395)
  jump b37(v370,v371,v372,v378,v396)
block b37(v380:readbuf,v381:u64,v382:u64,v388:u64,v389:bool)
  branch v389 b38(v380) b39(v380,v381,v382,v388)
block b38(v397:readbuf)
  v415:u64 = const() {"value":6}
  v416:u64 = const() {"value":32}
  v417:u64 = int.shl.checked(v415,v416)
  v418:u64 = const() {"value":1114113}
  v419:u64 = bit.or(v417,v418)
  ret(v419)
block b39(v406:readbuf,v407:u64,v408:u64,v414:u64)
  v420:u64 = const() {"value":2}
  v421:u64 = int.add.wrap(v407,v420)
  v422:u64 = call(v406,v421,v408) {"function":"modulep0_f36"}
  v423:u64 = const() {"value":56320}
  v424:bool = compare.lt(v422,v423)
  v425:u64 = const() {"value":57343}
  v426:bool = compare.gt(v422,v425)
  v427:bool = bool.or(v424,v426)
  branch v427 b40(v406) b41(v406,v407,v414,v422)
block b40(v428:readbuf)
  v448:u64 = const() {"value":6}
  v449:u64 = const() {"value":32}
  v450:u64 = int.shl.checked(v448,v449)
  v451:u64 = const() {"value":1114113}
  v452:u64 = bit.or(v450,v451)
  ret(v452)
block b41(v438:readbuf,v439:u64,v446:u64,v447:u64)
  v453:u64 = const() {"value":65536}
  v454:u64 = const() {"value":55296}
  v455:u64 = int.sub.wrap(v446,v454)
  v456:u64 = const() {"value":1024}
  v457:u64 = int.mul.wrap(v455,v456)
  v458:u64 = int.add.wrap(v453,v457)
  v459:u64 = int.add.wrap(v458,v447)
  v460:u64 = const() {"value":56320}
  v461:u64 = int.sub.wrap(v459,v460)
  v462:u64 = const() {"value":6}
  v463:u64 = int.add.wrap(v439,v462)
  jump b44(v438,v463,v461)
block b42(v469:readbuf)
  v487:u64 = const() {"value":7}
  v488:u64 = const() {"value":32}
  v489:u64 = int.shl.checked(v487,v488)
  v490:u64 = const() {"value":1114113}
  v491:u64 = bit.or(v489,v490)
  ret(v491)
block b44(v492:readbuf,v493:u64,v500:u64)
  v501:u64 = const() {"value":32}
  v502:u64 = int.shl.checked(v493,v501)
  v503:u64 = bit.or(v502,v500)
  ret(v503)
block b45(v506:readbuf,v507:u64,v510:u64)
  v516:u64 = const() {"value":32}
  v517:u64 = int.shl.checked(v507,v516)
  v518:u64 = bit.or(v517,v510)
  ret(v518)
block b46(v511:readbuf,v512:u64,v514:u64,v515:u64)
  v519:u64 = const() {"value":0}
  v520:u64 = const() {"value":194}
  v521:bool = compare.ge(v515,v520)
  v522:u64 = const() {"value":223}
  v523:bool = compare.le(v515,v522)
  v524:bool = bool.and(v521,v523)
  branch v524 b47(v511,v512,v514,v515) b49(v511,v512,v514,v515,v519,v519,v519)
block b47(v525:readbuf,v526:u64,v528:u64,v529:u64)
  v541:u64 = const() {"value":1}
  v542:u64 = const() {"value":128}
  v543:u64 = const() {"value":31}
  v544:u64 = bit.and(v529,v543)
  jump b49(v525,v526,v528,v529,v541,v542,v544)
block b49(v545:readbuf,v546:u64,v548:u64,v549:u64,v550:u64,v551:u64,v552:u64)
  v553:u64 = const() {"value":224}
  v554:bool = compare.ge(v549,v553)
  v555:u64 = const() {"value":239}
  v556:bool = compare.le(v549,v555)
  v557:bool = bool.and(v554,v556)
  branch v557 b50(v545,v546,v548,v549) b52(v545,v546,v548,v549,v550,v551,v552)
block b50(v558:readbuf,v559:u64,v561:u64,v562:u64)
  v574:u64 = const() {"value":2}
  v575:u64 = const() {"value":2048}
  v576:u64 = const() {"value":15}
  v577:u64 = bit.and(v562,v576)
  jump b52(v558,v559,v561,v562,v574,v575,v577)
block b52(v578:readbuf,v579:u64,v581:u64,v582:u64,v583:u64,v584:u64,v585:u64)
  v586:u64 = const() {"value":240}
  v587:bool = compare.ge(v582,v586)
  v588:u64 = const() {"value":244}
  v589:bool = compare.le(v582,v588)
  v590:bool = bool.and(v587,v589)
  branch v590 b53(v578,v579,v581,v582) b55(v578,v579,v581,v583,v584,v585)
block b53(v591:readbuf,v592:u64,v594:u64,v595:u64)
  v607:u64 = const() {"value":3}
  v608:u64 = const() {"value":65536}
  v609:u64 = const() {"value":7}
  v610:u64 = bit.and(v595,v609)
  jump b55(v591,v592,v594,v607,v608,v610)
block b55(v611:readbuf,v612:u64,v614:u64,v616:u64,v617:u64,v618:u64)
  v619:u64 = const() {"value":0}
  v620:bool = compare.eq(v616,v619)
  v621:u64 = int.add.wrap(v612,v616)
  v622:bool = compare.gt(v621,v614)
  v623:bool = bool.or(v620,v622)
  branch v623 b56(v611) b57(v611,v612,v616,v617,v618)
block b56(v624:readbuf)
  v640:u64 = const() {"value":20}
  v641:u64 = const() {"value":32}
  v642:u64 = int.shl.checked(v640,v641)
  v643:u64 = const() {"value":1114113}
  v644:u64 = bit.or(v642,v643)
  ret(v644)
block b57(v632:readbuf,v633:u64,v637:u64,v638:u64,v639:u64)
  v645:u64 = const() {"value":0}
  jump b58(v632,v633,v637,v638,v639,v645)
block b58(v646:readbuf,v647:u64,v651:u64,v652:u64,v653:u64,v654:u64)
  v655:bool = compare.lt(v654,v651)
  branch v655 b59(v646,v647,v651,v652,v653,v654) b60(v646,v647,v652,v653)
block b59(v656:readbuf,v657:u64,v661:u64,v662:u64,v663:u64,v664:u64)
  v674:usize = int.cast(v657) {"mode":"wrap"}
  v675:u8 = buffer.load(v656,v674)
  v676:u64 = int.cast(v675) {"mode":"wrap"}
  v677:u64 = const() {"value":128}
  v678:bool = compare.lt(v676,v677)
  v679:u64 = const() {"value":191}
  v680:bool = compare.gt(v676,v679)
  v681:bool = bool.or(v678,v680)
  branch v681 b61(v656) b62(v656,v657,v676,v661,v662,v663,v664)
block b60(v665:readbuf,v666:u64,v671:u64,v672:u64)
  v713:bool = compare.lt(v672,v671)
  v714:u64 = const() {"value":1114111}
  v715:bool = compare.gt(v672,v714)
  v716:bool = bool.or(v713,v715)
  branch v716 b63(v665) b64(v665,v666,v672)
block b61(v682:readbuf)
  v700:u64 = const() {"value":20}
  v701:u64 = const() {"value":32}
  v702:u64 = int.shl.checked(v700,v701)
  v703:u64 = const() {"value":1114113}
  v704:u64 = bit.or(v702,v703)
  ret(v704)
block b62(v691:readbuf,v692:u64,v695:u64,v696:u64,v697:u64,v698:u64,v699:u64)
  v705:u64 = const() {"value":64}
  v706:u64 = int.mul.wrap(v698,v705)
  v707:u64 = const() {"value":63}
  v708:u64 = bit.and(v695,v707)
  v709:u64 = int.add.wrap(v706,v708)
  v710:u64 = const() {"value":1}
  v711:u64 = int.add.wrap(v692,v710)
  v712:u64 = int.add.wrap(v699,v710)
  jump b58(v691,v711,v696,v697,v709,v712)
block b63(v717:readbuf)
  v735:u64 = const() {"value":20}
  v736:u64 = const() {"value":32}
  v737:u64 = int.shl.checked(v735,v736)
  v738:u64 = const() {"value":1114113}
  v739:u64 = bit.or(v737,v738)
  ret(v739)
block b64(v726:readbuf,v727:u64,v733:u64)
  v740:u64 = const() {"value":55296}
  v741:bool = compare.ge(v733,v740)
  v742:u64 = const() {"value":57343}
  v743:bool = compare.le(v733,v742)
  v744:bool = bool.and(v741,v743)
  branch v744 b65(v726) b66(v726,v727,v733)
block b65(v745:readbuf)
  v763:u64 = const() {"value":20}
  v764:u64 = const() {"value":32}
  v765:u64 = int.shl.checked(v763,v764)
  v766:u64 = const() {"value":1114113}
  v767:u64 = bit.or(v765,v766)
  ret(v767)
block b66(v754:readbuf,v755:u64,v761:u64)
  v768:u64 = const() {"value":32}
  v769:u64 = int.shl.checked(v755,v768)
  v770:u64 = bit.or(v769,v761)
  ret(v770)
end
