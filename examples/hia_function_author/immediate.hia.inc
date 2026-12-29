hia-asm.v1 hepta.hia.program.v8 scalar_leaf_immediates_native
fn f3(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  v3:u64 = call(v0,v2) {"function":"f18"}
  v4:u64 = const() {"value":3616485360705554760}
  v5:bool = compare.ne(v3,v4)
  branch v5 b2(v0,v1,v5) b1(v0,v1)
block b1(v6:readbuf,v7:mutbuf)
  v12:u64 = const() {"value":8}
  v13:u64 = call(v6,v12) {"function":"f18"}
  v14:u64 = const() {"value":2}
  v15:bool = compare.ne(v13,v14)
  jump b2(v6,v7,v15)
block b2(v9:readbuf,v10:mutbuf,v11:bool)
  branch v11 b3(v9,v10) b4(v9,v10)
block b3(v16:readbuf,v17:mutbuf)
  v20:u64 = const() {"value":4294967295}
  ret(v20)
block b4(v18:readbuf,v19:mutbuf)
  v21:u64 = const() {"value":16}
  v22:u64 = call(v18,v21) {"function":"f18"}
  v23:u64 = const() {"value":24}
  v24:u64 = call(v18,v23) {"function":"f18"}
  v25:u64 = const() {"value":32}
  v26:u64 = call(v18,v25) {"function":"f18"}
  v27:u64 = const() {"value":40}
  v28:u64 = call(v18,v27) {"function":"f18"}
  v29:u64 = const() {"value":64}
  v30:bool = compare.gt(v22,v29)
  v31:bool = compare.gt(v24,v22)
  v32:bool = bool.or(v30,v31)
  v33:u64 = const() {"value":0}
  v34:bool = compare.eq(v26,v33)
  v35:bool = bool.or(v32,v34)
  v36:u64 = const() {"value":192}
  v37:bool = compare.gt(v26,v36)
  v38:bool = bool.or(v35,v37)
  branch v38 b5(v18,v19) b6(v18,v19,v22,v24,v26,v28)
block b5(v39:readbuf,v40:mutbuf)
  v51:u64 = const() {"value":4294967295}
  ret(v51)
block b6(v45:readbuf,v46:mutbuf,v47:u64,v48:u64,v49:u64,v50:u64)
  v52:u64 = call(v50) {"function":"f1"}
  v53:u64 = const() {"value":0}
  v54:bool = compare.eq(v52,v53)
  branch v54 b8(v45,v46,v47,v48,v49,v50,v54) b7(v45,v46,v47,v48,v49,v50)
block b7(v55:readbuf,v56:mutbuf,v57:u64,v58:u64,v59:u64,v60:u64)
  v69:u64 = const() {"value":48}
  v70:u64 = call(v55,v69) {"function":"f18"}
  v71:u64 = const() {"value":0}
  v72:bool = compare.ne(v70,v71)
  jump b8(v55,v56,v57,v58,v59,v60,v72)
block b8(v62:readbuf,v63:mutbuf,v64:u64,v65:u64,v66:u64,v67:u64,v68:bool)
  branch v68 b10(v62,v63,v64,v65,v66,v67,v68) b9(v62,v63,v64,v65,v66,v67)
block b9(v73:readbuf,v74:mutbuf,v75:u64,v76:u64,v77:u64,v78:u64)
  v87:u64 = const() {"value":56}
  v88:u64 = call(v73,v87) {"function":"f18"}
  v89:u64 = const() {"value":0}
  v90:bool = compare.ne(v88,v89)
  jump b10(v73,v74,v75,v76,v77,v78,v90)
block b10(v80:readbuf,v81:mutbuf,v82:u64,v83:u64,v84:u64,v85:u64,v86:bool)
  branch v86 b11(v80,v81) b12(v80,v81,v82,v83,v84,v85)
block b11(v91:readbuf,v92:mutbuf)
  v103:u64 = const() {"value":4294967295}
  ret(v103)
block b12(v97:readbuf,v98:mutbuf,v99:u64,v100:u64,v101:u64,v102:u64)
  v104:u64 = const() {"value":64}
  v105:u64 = int.mul.wrap(v99,v104)
  v106:u64 = int.add.wrap(v104,v105)
  v107:usize = buffer.len(v97)
  v108:u64 = int.cast(v107) {"mode":"wrap"}
  v109:u64 = int.add.wrap(v106,v101)
  v110:bool = compare.ne(v108,v109)
  branch v110 b13(v97,v98) b14(v97,v98,v99,v100,v101,v102,v106)
block b13(v111:readbuf,v112:mutbuf)
  v125:u64 = const() {"value":4294967295}
  ret(v125)
block b14(v118:readbuf,v119:mutbuf,v120:u64,v121:u64,v122:u64,v123:u64,v124:u64)
  v126:u64 = const() {"value":0}
  jump b15(v118,v119,v120,v121,v122,v123,v124,v126)
block b15(v127:readbuf,v128:mutbuf,v129:u64,v130:u64,v131:u64,v132:u64,v133:u64,v134:u64)
  v135:bool = compare.lt(v134,v131)
  branch v135 b16(v127,v128,v129,v130,v131,v132,v133,v134) b17(v127,v128,v129,v130,v131,v132,v133)
block b16(v136:readbuf,v137:mutbuf,v138:u64,v139:u64,v140:u64,v141:u64,v142:u64,v143:u64)
  v152:u64 = int.add.wrap(v142,v143)
  v153:usize = int.cast(v152) {"mode":"wrap"}
  v154:u8 = buffer.load(v136,v153)
  v155:u64 = int.cast(v154) {"mode":"wrap"}
  v156:u64 = const() {"value":0}
  v157:bool = compare.eq(v143,v156)
  v158:u64 = const() {"value":1}
  v159:u64 = select(v157,v158,v156)
  v160:u64 = call(v155,v159) {"function":"f2"}
  v161:bool = compare.eq(v160,v156)
  branch v161 b18(v136,v137) b19(v136,v137,v138,v139,v140,v141,v142,v143)
block b17(v144:readbuf,v145:mutbuf,v146:u64,v147:u64,v148:u64,v149:u64,v150:u64)
  v181:u64 = call(v144,v150,v148) {"function":"f12"}
  v182:u64 = const() {"value":0}
  v183:bool = compare.ne(v181,v182)
  branch v183 b20(v144,v145) b21(v144,v145,v146,v147,v149)
block b18(v162:readbuf,v163:mutbuf)
  v178:u64 = const() {"value":4294967295}
  ret(v178)
block b19(v170:readbuf,v171:mutbuf,v172:u64,v173:u64,v174:u64,v175:u64,v176:u64,v177:u64)
  v179:u64 = const() {"value":1}
  v180:u64 = int.add.wrap(v177,v179)
  jump b15(v170,v171,v172,v173,v174,v175,v176,v180)
block b20(v184:readbuf,v185:mutbuf)
  v200:u64 = const() {"value":4294967295}
  ret(v200)
block b21(v192:readbuf,v193:mutbuf,v194:u64,v195:u64,v197:u64)
  v201:u64 = const() {"value":64}
  v202:u64 = call(v193,v201,v197) {"function":"f19"}
  v203:u64 = const() {"value":72}
  v204:u64 = const() {"value":0}
  v205:u64 = call(v193,v203,v204) {"function":"f19"}
  v206:u64 = const() {"value":80}
  v207:u64 = call(v193,v206,v204) {"function":"f19"}
  v208:u64 = const() {"value":88}
  v209:u64 = call(v193,v208,v204) {"function":"f19"}
  v210:u64 = const() {"value":1}
  jump b22(v192,v193,v194,v195,v210)
block b22(v211:readbuf,v212:mutbuf,v213:u64,v214:u64,v218:u64)
  v219:bool = compare.le(v218,v213)
  branch v219 b23(v211,v212,v213,v214,v218) b24(v211,v212,v213,v214)
block b23(v220:readbuf,v221:mutbuf,v222:u64,v223:u64,v227:u64)
  v236:u64 = call(v220,v221,v227) {"function":"f4"}
  v237:u64 = const() {"value":0}
  v238:bool = compare.ne(v236,v237)
  branch v238 b25(v220,v221) b26(v220,v221,v222,v223,v227)
block b24(v228:readbuf,v229:mutbuf,v230:u64,v231:u64)
  v258:u64 = call(v228,v229,v231) {"function":"f21"}
  v259:u64 = const() {"value":0}
  v260:bool = compare.ne(v258,v259)
  branch v260 b27(v228,v229) b28(v228,v229,v230,v231)
block b25(v239:readbuf,v240:mutbuf)
  v255:u64 = const() {"value":4294967295}
  ret(v255)
block b26(v247:readbuf,v248:mutbuf,v249:u64,v250:u64,v254:u64)
  v256:u64 = const() {"value":1}
  v257:u64 = int.add.wrap(v254,v256)
  jump b22(v247,v248,v249,v250,v257)
block b27(v261:readbuf,v262:mutbuf)
  v277:u64 = const() {"value":4294967295}
  ret(v277)
block b28(v269:readbuf,v270:mutbuf,v271:u64,v272:u64)
  v278:u64 = const() {"value":64}
  v279:u64 = const() {"value":32}
  v280:u64 = int.mul.wrap(v272,v279)
  v281:u64 = int.add.wrap(v278,v280)
  v282:u64 = const() {"value":24}
  v283:u64 = int.add.wrap(v281,v282)
  v284:u64 = const() {"value":1}
  v285:u64 = int.add.wrap(v271,v284)
  v286:u64 = call(v270,v283,v285) {"function":"f19"}
  v287:u64 = const() {"value":0}
  jump b29(v269,v270,v271,v287)
block b29(v288:readbuf,v289:mutbuf,v290:u64,v296:u64)
  v297:bool = compare.le(v296,v290)
  branch v297 b30(v288,v289,v290,v296) b31(v288,v289)
block b30(v298:readbuf,v299:mutbuf,v300:u64,v306:u64)
  v316:u64 = const() {"value":1}
  v317:u64 = int.add.wrap(v306,v316)
  jump b32(v298,v299,v300,v306,v317)
block b31(v307:readbuf,v308:mutbuf)
  v421:u64 = const() {"value":0}
  ret(v421)
block b32(v318:readbuf,v319:mutbuf,v320:u64,v326:u64,v327:u64)
  v328:bool = compare.le(v327,v320)
  branch v328 b33(v318,v319,v320,v326,v327) b34(v318,v319,v320,v326)
block b33(v329:readbuf,v330:mutbuf,v331:u64,v337:u64,v338:u64)
  v349:u64 = const() {"value":64}
  v350:u64 = const() {"value":32}
  v351:u64 = int.mul.wrap(v337,v350)
  v352:u64 = int.add.wrap(v349,v351)
  v353:u64 = call(v330,v352) {"function":"f20"}
  v354:u64 = int.mul.wrap(v338,v350)
  v355:u64 = int.add.wrap(v349,v354)
  v356:u64 = call(v330,v355) {"function":"f20"}
  v357:bool = compare.eq(v353,v356)
  branch v357 b35(v329,v330,v331,v337,v338) b39(v329,v330,v331,v337,v338)
block b34(v339:readbuf,v340:mutbuf,v341:u64,v347:u64)
  v419:u64 = const() {"value":1}
  v420:u64 = int.add.wrap(v347,v419)
  jump b29(v339,v340,v341,v420)
block b35(v358:readbuf,v359:mutbuf,v360:u64,v366:u64,v367:u64)
  v378:u64 = const() {"value":64}
  v379:u64 = const() {"value":32}
  v380:u64 = int.mul.wrap(v366,v379)
  v381:u64 = int.add.wrap(v378,v380)
  v382:u64 = const() {"value":24}
  v383:u64 = int.add.wrap(v381,v382)
  v384:u64 = call(v359,v383) {"function":"f20"}
  v385:bool = compare.ge(v384,v367)
  branch v385 b37(v358,v359) b39(v358,v359,v360,v366,v367)
block b37(v386:readbuf,v387:mutbuf)
  v406:u64 = const() {"value":4294967295}
  ret(v406)
block b39(v407:readbuf,v408:mutbuf,v409:u64,v415:u64,v416:u64)
  v417:u64 = const() {"value":1}
  v418:u64 = int.add.wrap(v416,v417)
  jump b32(v407,v408,v409,v415,v418)
end
fn f4(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":64}
  v4:u64 = const() {"value":1}
  v5:u64 = int.sub.wrap(v2,v4)
  v6:u64 = int.mul.wrap(v5,v3)
  v7:u64 = int.add.wrap(v3,v6)
  v8:u64 = call(v0,v7) {"function":"f18"}
  v9:u64 = const() {"value":8}
  v10:u64 = int.add.wrap(v7,v9)
  v11:u64 = call(v0,v10) {"function":"f18"}
  v12:u64 = const() {"value":16}
  v13:u64 = int.add.wrap(v7,v12)
  v14:u64 = call(v0,v13) {"function":"f18"}
  v15:u64 = const() {"value":24}
  v16:u64 = int.add.wrap(v7,v15)
  v17:u64 = call(v0,v16) {"function":"f18"}
  v18:u64 = const() {"value":32}
  v19:u64 = int.add.wrap(v7,v18)
  v20:u64 = call(v0,v19) {"function":"f18"}
  v21:u64 = const() {"value":40}
  v22:u64 = int.add.wrap(v7,v21)
  v23:u64 = call(v0,v22) {"function":"f18"}
  v24:u64 = const() {"value":0}
  v25:bool = compare.eq(v8,v24)
  branch v25 b2(v0,v1,v2,v7,v8,v11,v14,v17,v20,v23,v25) b1(v0,v1,v2,v7,v8,v11,v14,v17,v20,v23)
block b1(v26:readbuf,v27:mutbuf,v28:u64,v29:u64,v30:u64,v31:u64,v32:u64,v33:u64,v34:u64,v35:u64)
  v48:u64 = const() {"value":8}
  v49:bool = compare.gt(v30,v48)
  jump b2(v26,v27,v28,v29,v30,v31,v32,v33,v34,v35,v49)
block b2(v37:readbuf,v38:mutbuf,v39:u64,v40:u64,v41:u64,v42:u64,v43:u64,v44:u64,v45:u64,v46:u64,v47:bool)
  branch v47 b4(v37,v38,v39,v40,v41,v42,v43,v44,v45,v46,v47) b3(v37,v38,v39,v40,v41,v42,v43,v44,v45,v46)
block b3(v50:readbuf,v51:mutbuf,v52:u64,v53:u64,v54:u64,v55:u64,v56:u64,v57:u64,v58:u64,v59:u64)
  v72:u64 = call(v55) {"function":"f1"}
  v73:u64 = const() {"value":0}
  v74:bool = compare.eq(v72,v73)
  jump b4(v50,v51,v52,v53,v54,v55,v56,v57,v58,v59,v74)
block b4(v61:readbuf,v62:mutbuf,v63:u64,v64:u64,v65:u64,v66:u64,v67:u64,v68:u64,v69:u64,v70:u64,v71:bool)
  branch v71 b5(v61,v62) b6(v61,v62,v63,v64,v65,v66,v67,v68,v69,v70)
block b5(v75:readbuf,v76:mutbuf)
  v95:u64 = const() {"value":4294967295}
  ret(v95)
block b6(v85:readbuf,v86:mutbuf,v87:u64,v88:u64,v89:u64,v90:u64,v91:u64,v92:u64,v93:u64,v94:u64)
  v96:u64 = const() {"value":48}
  v97:u64 = int.add.wrap(v88,v96)
  v98:u64 = call(v85,v97) {"function":"f18"}
  v99:u64 = const() {"value":0}
  v100:bool = compare.ne(v98,v99)
  branch v100 b8(v85,v86,v87,v89,v90,v91,v92,v93,v94,v100) b7(v85,v86,v87,v88,v89,v90,v91,v92,v93,v94)
block b7(v101:readbuf,v102:mutbuf,v103:u64,v104:u64,v105:u64,v106:u64,v107:u64,v108:u64,v109:u64,v110:u64)
  v123:u64 = const() {"value":56}
  v124:u64 = int.add.wrap(v104,v123)
  v125:u64 = call(v101,v124) {"function":"f18"}
  v126:u64 = const() {"value":0}
  v127:bool = compare.ne(v125,v126)
  jump b8(v101,v102,v103,v105,v106,v107,v108,v109,v110,v127)
block b8(v112:readbuf,v113:mutbuf,v114:u64,v116:u64,v117:u64,v118:u64,v119:u64,v120:u64,v121:u64,v122:bool)
  branch v122 b9(v112,v113) b10(v112,v113,v114,v116,v117,v118,v119,v120,v121)
block b9(v128:readbuf,v129:mutbuf)
  v148:u64 = const() {"value":4294967295}
  ret(v148)
block b10(v138:readbuf,v139:mutbuf,v140:u64,v142:u64,v143:u64,v144:u64,v145:u64,v146:u64,v147:u64)
  v149:u64 = const() {"value":1}
  v150:bool = compare.eq(v142,v149)
  branch v150 b11(v138,v139,v140,v142,v143,v144,v145,v146,v147) b12(v138,v139,v140,v142,v143,v144,v145,v146,v147)
block b11(v151:readbuf,v152:mutbuf,v153:u64,v155:u64,v156:u64,v157:u64,v158:u64,v159:u64,v160:u64)
  v171:u64 = const() {"value":0}
  v172:bool = compare.ne(v157,v171)
  v173:bool = compare.ne(v158,v171)
  v174:bool = bool.or(v172,v173)
  v175:u64 = const() {"value":255}
  v176:bool = compare.gt(v159,v175)
  v177:bool = bool.or(v174,v176)
  v178:u64 = const() {"value":1}
  v179:bool = compare.gt(v160,v178)
  v180:bool = bool.or(v177,v179)
  branch v180 b13(v151,v152) b39(v151,v152,v153,v155,v156,v159)
block b12(v161:readbuf,v162:mutbuf,v163:u64,v165:u64,v166:u64,v167:u64,v168:u64,v169:u64,v170:u64)
  v202:u64 = const() {"value":0}
  v203:bool = compare.ne(v169,v202)
  v204:bool = compare.ge(v167,v163)
  v205:bool = bool.or(v203,v204)
  v206:u64 = const() {"value":2}
  v207:bool = compare.gt(v170,v206)
  v208:bool = bool.or(v205,v207)
  branch v208 b15(v161,v162) b16(v161,v162,v163,v165,v166,v167,v168,v169,v170)
block b13(v181:readbuf,v182:mutbuf)
  v201:u64 = const() {"value":4294967295}
  ret(v201)
block b15(v209:readbuf,v210:mutbuf)
  v229:u64 = const() {"value":4294967295}
  ret(v229)
block b16(v219:readbuf,v220:mutbuf,v221:u64,v223:u64,v224:u64,v225:u64,v226:u64,v227:u64,v228:u64)
  v230:u64 = call(v219,v220,v225) {"function":"f21"}
  v231:u64 = const() {"value":0}
  v232:bool = compare.ne(v230,v231)
  branch v232 b17(v219,v220) b18(v219,v220,v221,v223,v224,v225,v226,v227,v228)
block b17(v233:readbuf,v234:mutbuf)
  v253:u64 = const() {"value":4294967295}
  ret(v253)
block b18(v243:readbuf,v244:mutbuf,v245:u64,v247:u64,v248:u64,v249:u64,v250:u64,v251:u64,v252:u64)
  v254:u64 = const() {"value":64}
  v255:u64 = const() {"value":32}
  v256:u64 = int.mul.wrap(v249,v255)
  v257:u64 = int.add.wrap(v254,v256)
  v258:u64 = const() {"value":24}
  v259:u64 = int.add.wrap(v257,v258)
  v260:u64 = call(v244,v259,v245) {"function":"f19"}
  v261:u64 = const() {"value":8}
  v262:bool = compare.eq(v247,v261)
  branch v262 b19(v243,v244,v245,v247,v248,v250,v251,v252) b20(v243,v244,v245,v247,v248,v250,v251,v252)
block b19(v263:readbuf,v264:mutbuf,v265:u64,v267:u64,v268:u64,v270:u64,v271:u64,v272:u64)
  v283:u64 = const() {"value":0}
  v284:bool = compare.ne(v270,v283)
  v285:bool = compare.ne(v272,v283)
  v286:bool = bool.or(v284,v285)
  branch v286 b21(v263,v264) b39(v263,v264,v265,v267,v268,v271)
block b20(v273:readbuf,v274:mutbuf,v275:u64,v277:u64,v278:u64,v280:u64,v281:u64,v282:u64)
  v308:bool = compare.ge(v280,v275)
  branch v308 b23(v273,v274) b24(v273,v274,v275,v277,v278,v280,v281,v282)
block b21(v287:readbuf,v288:mutbuf)
  v307:u64 = const() {"value":4294967295}
  ret(v307)
block b23(v309:readbuf,v310:mutbuf)
  v329:u64 = const() {"value":4294967295}
  ret(v329)
block b24(v319:readbuf,v320:mutbuf,v321:u64,v323:u64,v324:u64,v326:u64,v327:u64,v328:u64)
  v330:u64 = const() {"value":0}
  v331:bool = compare.eq(v328,v330)
  branch v331 b25(v319,v320,v321,v323,v324,v326,v327) b26(v319,v320,v321,v323,v324,v326,v327,v328)
block b25(v332:readbuf,v333:mutbuf,v334:u64,v336:u64,v337:u64,v339:u64,v340:u64)
  v352:u64 = call(v332,v333,v339) {"function":"f21"}
  v353:u64 = const() {"value":0}
  v354:bool = compare.ne(v352,v353)
  branch v354 b27(v332,v333) b37(v332,v333,v334,v336,v337,v339,v340)
block b26(v342:readbuf,v343:mutbuf,v344:u64,v346:u64,v347:u64,v349:u64,v350:u64,v351:u64)
  v376:u64 = const() {"value":4}
  v377:bool = compare.eq(v346,v376)
  v378:u64 = const() {"value":0}
  v379:bool = compare.eq(v349,v378)
  v380:bool = bool.or(v377,v379)
  branch v380 b29(v342,v343) b30(v342,v343,v344,v346,v347,v349,v350,v351)
block b27(v355:readbuf,v356:mutbuf)
  v375:u64 = const() {"value":4294967295}
  ret(v375)
block b29(v381:readbuf,v382:mutbuf)
  v401:u64 = const() {"value":4294967295}
  ret(v401)
block b30(v391:readbuf,v392:mutbuf,v393:u64,v395:u64,v396:u64,v398:u64,v399:u64,v400:u64)
  v402:u64 = const() {"value":64}
  v403:u64 = const() {"value":32}
  v404:u64 = int.mul.wrap(v398,v403)
  v405:u64 = int.add.wrap(v402,v404)
  v406:u64 = const() {"value":8}
  v407:u64 = int.add.wrap(v405,v406)
  v408:u64 = call(v392,v407) {"function":"f20"}
  v409:u64 = const() {"value":1}
  v410:bool = compare.ne(v408,v409)
  branch v410 b31(v391,v392) b32(v391,v392,v393,v395,v396,v398,v399,v400)
block b31(v411:readbuf,v412:mutbuf)
  v431:u64 = const() {"value":4294967295}
  ret(v431)
block b32(v421:readbuf,v422:mutbuf,v423:u64,v425:u64,v426:u64,v428:u64,v429:u64,v430:u64)
  v432:u64 = const() {"value":1}
  v433:bool = compare.eq(v430,v432)
  branch v433 b33(v421,v422,v423,v425,v426,v428,v429) b34(v421,v422,v423,v425,v426,v428,v429,v433)
block b33(v434:readbuf,v435:mutbuf,v436:u64,v438:u64,v439:u64,v441:u64,v442:u64)
  v456:u64 = const() {"value":64}
  v457:u64 = const() {"value":32}
  v458:u64 = int.mul.wrap(v441,v457)
  v459:u64 = int.add.wrap(v456,v458)
  v460:u64 = const() {"value":16}
  v461:u64 = int.add.wrap(v459,v460)
  v462:u64 = call(v435,v461) {"function":"f20"}
  v463:u64 = const() {"value":127}
  v464:bool = compare.gt(v462,v463)
  jump b34(v434,v435,v436,v438,v439,v441,v442,v464)
block b34(v445:readbuf,v446:mutbuf,v447:u64,v449:u64,v450:u64,v452:u64,v453:u64,v455:bool)
  branch v455 b35(v445,v446) b37(v445,v446,v447,v449,v450,v452,v453)
block b35(v465:readbuf,v466:mutbuf)
  v485:u64 = const() {"value":4294967295}
  ret(v485)
block b37(v486:readbuf,v487:mutbuf,v488:u64,v490:u64,v491:u64,v493:u64,v494:u64)
  v496:u64 = const() {"value":64}
  v497:u64 = const() {"value":32}
  v498:u64 = int.mul.wrap(v493,v497)
  v499:u64 = int.add.wrap(v496,v498)
  v500:u64 = const() {"value":24}
  v501:u64 = int.add.wrap(v499,v500)
  v502:u64 = call(v487,v501,v488) {"function":"f19"}
  jump b39(v486,v487,v488,v490,v491,v494)
block b39(v513:readbuf,v514:mutbuf,v515:u64,v517:u64,v518:u64,v521:u64)
  v523:u64 = const() {"value":64}
  v524:u64 = const() {"value":32}
  v525:u64 = int.mul.wrap(v515,v524)
  v526:u64 = int.add.wrap(v523,v525)
  v527:u64 = call(v514,v526,v518) {"function":"f19"}
  v528:u64 = const() {"value":8}
  v529:u64 = int.add.wrap(v526,v528)
  v530:u64 = call(v514,v529,v517) {"function":"f19"}
  v531:u64 = const() {"value":16}
  v532:u64 = int.add.wrap(v526,v531)
  v533:u64 = call(v514,v532,v521) {"function":"f19"}
  v534:u64 = const() {"value":24}
  v535:u64 = int.add.wrap(v526,v534)
  v536:u64 = call(v514,v535,v515) {"function":"f19"}
  v537:u64 = const() {"value":0}
  ret(v537)
end
fn f7(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":64}
  v5:u64 = const() {"value":1}
  v6:u64 = int.sub.wrap(v3,v5)
  v7:u64 = int.mul.wrap(v6,v4)
  v8:u64 = int.add.wrap(v4,v7)
  v9:u64 = call(v0,v8) {"function":"f18"}
  v10:u64 = const() {"value":8}
  v11:u64 = int.add.wrap(v8,v10)
  v12:u64 = call(v0,v11) {"function":"f18"}
  v13:u64 = const() {"value":16}
  v14:u64 = int.add.wrap(v8,v13)
  v15:u64 = call(v0,v14) {"function":"f18"}
  v16:u64 = const() {"value":24}
  v17:u64 = int.add.wrap(v8,v16)
  v18:u64 = call(v0,v17) {"function":"f18"}
  v19:u64 = const() {"value":32}
  v20:u64 = int.add.wrap(v8,v19)
  v21:u64 = call(v0,v20) {"function":"f18"}
  v22:u64 = const() {"value":40}
  v23:u64 = int.add.wrap(v8,v22)
  v24:u64 = call(v0,v23) {"function":"f18"}
  v25:bool = compare.eq(v9,v5)
  branch v25 b1(v0,v1,v2,v12,v21,v24) b2(v0,v1,v2,v9,v12,v15,v18,v24)
block b1(v26:readbuf,v27:mutbuf,v28:mutbuf,v32:u64,v35:u64,v36:u64)
  v48:u64 = const() {"value":0}
  v49:bool = compare.eq(v36,v48)
  branch v49 b3(v26,v27,v28,v32,v35) b5(v26,v27,v28)
block b2(v37:readbuf,v38:mutbuf,v39:mutbuf,v42:u64,v43:u64,v44:u64,v45:u64,v47:u64)
  v96:u64 = const() {"value":64}
  v97:u64 = const() {"value":32}
  v98:u64 = int.mul.wrap(v44,v97)
  v99:u64 = int.add.wrap(v96,v98)
  v100:u64 = call(v39,v99) {"function":"f20"}
  v101:u64 = call(v38,v39,v43,v100) {"function":"f5"}
  v102:u64 = const() {"value":0}
  v103:bool = compare.ne(v47,v102)
  branch v103 b6(v37,v38,v39,v42,v43,v45,v47) b7(v37,v38,v39,v42,v43,v45)
block b3(v50:readbuf,v51:mutbuf,v52:mutbuf,v56:u64,v59:u64)
  v72:u64 = const() {"value":72}
  v73:u64 = const() {"value":3}
  v74:u64 = int.shr.checked(v56,v73)
  v75:u64 = bit.or(v72,v74)
  v76:u64 = call(v51,v52,v75) {"function":"f15"}
  v77:u64 = const() {"value":184}
  v78:u64 = const() {"value":7}
  v79:u64 = bit.and(v56,v78)
  v80:u64 = int.add.wrap(v77,v79)
  v81:u64 = call(v51,v52,v80) {"function":"f15"}
  v82:u64 = const() {"value":8}
  v83:u64 = call(v51,v52,v59,v82) {"function":"f16"}
  jump b5(v50,v51,v52)
block b5(v84:readbuf,v85:mutbuf,v86:mutbuf)
  v95:u64 = const() {"value":0}
  ret(v95)
block b6(v104:readbuf,v105:mutbuf,v106:mutbuf,v109:u64,v110:u64,v112:u64,v114:u64)
  v126:u64 = const() {"value":0}
  v127:u64 = const() {"value":3}
  v128:bool = compare.eq(v109,v127)
  branch v128 b8(v104,v105,v106,v110,v112,v114) b9(v104,v105,v106,v109,v110,v112,v114,v126)
block b7(v115:readbuf,v116:mutbuf,v117:mutbuf,v120:u64,v121:u64,v123:u64)
  v277:u64 = const() {"value":8}
  v278:bool = compare.eq(v120,v277)
  branch v278 b17(v115,v116,v117,v121) b18(v115,v116,v117,v120,v121,v123)
block b8(v129:readbuf,v130:mutbuf,v131:mutbuf,v135:u64,v137:u64,v139:u64)
  v153:u64 = const() {"value":5}
  jump b16(v129,v130,v131,v135,v137,v139,v153)
block b9(v141:readbuf,v142:mutbuf,v143:mutbuf,v146:u64,v147:u64,v149:u64,v151:u64,v152:u64)
  v154:u64 = const() {"value":5}
  v155:bool = compare.eq(v146,v154)
  branch v155 b10(v141,v142,v143,v147,v149,v151) b11(v141,v142,v143,v146,v147,v149,v151,v152)
block b10(v156:readbuf,v157:mutbuf,v158:mutbuf,v162:u64,v164:u64,v166:u64)
  v180:u64 = const() {"value":4}
  jump b16(v156,v157,v158,v162,v164,v166,v180)
block b11(v168:readbuf,v169:mutbuf,v170:mutbuf,v173:u64,v174:u64,v176:u64,v178:u64,v179:u64)
  v181:u64 = const() {"value":6}
  v182:bool = compare.eq(v173,v181)
  branch v182 b12(v168,v169,v170,v174,v176,v178) b13(v168,v169,v170,v173,v174,v176,v178,v179)
block b12(v183:readbuf,v184:mutbuf,v185:mutbuf,v189:u64,v191:u64,v193:u64)
  v207:u64 = const() {"value":1}
  jump b16(v183,v184,v185,v189,v191,v193,v207)
block b13(v195:readbuf,v196:mutbuf,v197:mutbuf,v200:u64,v201:u64,v203:u64,v205:u64,v206:u64)
  v208:u64 = const() {"value":7}
  v209:bool = compare.eq(v200,v208)
  v210:u64 = const() {"value":6}
  v211:u64 = select(v209,v210,v206)
  jump b16(v195,v196,v197,v201,v203,v205,v211)
block b16(v236:readbuf,v237:mutbuf,v238:mutbuf,v242:u64,v244:u64,v246:u64,v247:u64)
  v248:u64 = const() {"value":72}
  v249:u64 = const() {"value":3}
  v250:u64 = int.shr.checked(v242,v249)
  v251:u64 = bit.or(v248,v250)
  v252:u64 = call(v237,v238,v251) {"function":"f15"}
  v253:u64 = const() {"value":1}
  v254:bool = compare.eq(v246,v253)
  v255:u64 = const() {"value":131}
  v256:u64 = const() {"value":129}
  v257:u64 = select(v254,v255,v256)
  v258:u64 = call(v237,v238,v257) {"function":"f15"}
  v259:u64 = const() {"value":192}
  v260:u64 = int.shl.checked(v247,v249)
  v261:u64 = bit.or(v259,v260)
  v262:u64 = const() {"value":7}
  v263:u64 = bit.and(v242,v262)
  v264:u64 = bit.or(v261,v263)
  v265:u64 = call(v237,v238,v264) {"function":"f15"}
  v266:u64 = const() {"value":64}
  v267:u64 = const() {"value":32}
  v268:u64 = int.mul.wrap(v244,v267)
  v269:u64 = int.add.wrap(v266,v268)
  v270:u64 = const() {"value":16}
  v271:u64 = int.add.wrap(v269,v270)
  v272:u64 = call(v238,v271) {"function":"f20"}
  v273:u64 = const() {"value":4}
  v274:u64 = select(v254,v253,v273)
  v275:u64 = call(v237,v238,v272,v274) {"function":"f16"}
  v276:u64 = const() {"value":0}
  ret(v276)
block b17(v279:readbuf,v280:mutbuf,v281:mutbuf,v285:u64)
  v301:u64 = const() {"value":72}
  v302:u64 = const() {"value":3}
  v303:u64 = int.shr.checked(v285,v302)
  v304:u64 = bit.or(v301,v303)
  v305:u64 = call(v280,v281,v304) {"function":"f15"}
  v306:u64 = const() {"value":247}
  v307:u64 = call(v280,v281,v306) {"function":"f15"}
  v308:u64 = const() {"value":208}
  v309:u64 = const() {"value":7}
  v310:u64 = bit.and(v285,v309)
  v311:u64 = bit.or(v308,v310)
  v312:u64 = call(v280,v281,v311) {"function":"f15"}
  v313:u64 = const() {"value":0}
  ret(v313)
block b18(v290:readbuf,v291:mutbuf,v292:mutbuf,v295:u64,v296:u64,v298:u64)
  v314:u64 = const() {"value":64}
  v315:u64 = const() {"value":32}
  v316:u64 = int.mul.wrap(v298,v315)
  v317:u64 = int.add.wrap(v314,v316)
  v318:u64 = call(v292,v317) {"function":"f20"}
  v319:u64 = const() {"value":4}
  v320:bool = compare.eq(v295,v319)
  branch v320 b19(v290,v291,v292,v296,v318) b20(v290,v291,v292,v295,v296,v318)
block b19(v321:readbuf,v322:mutbuf,v323:mutbuf,v327:u64,v332:u64)
  v345:u64 = const() {"value":15}
  v346:u64 = const() {"value":175}
  v347:u64 = call(v322,v323,v345,v346,v327,v332) {"function":"f14"}
  v348:u64 = const() {"value":0}
  ret(v348)
block b20(v333:readbuf,v334:mutbuf,v335:mutbuf,v338:u64,v339:u64,v344:u64)
  v349:u64 = const() {"value":1}
  v350:u64 = const() {"value":3}
  v351:bool = compare.eq(v338,v350)
  branch v351 b21(v333,v334,v335,v339,v344) b22(v333,v334,v335,v338,v339,v344,v349)
block b21(v352:readbuf,v353:mutbuf,v354:mutbuf,v358:u64,v363:u64)
  v378:u64 = const() {"value":41}
  jump b29(v352,v353,v354,v358,v363,v378)
block b22(v365:readbuf,v366:mutbuf,v367:mutbuf,v370:u64,v371:u64,v376:u64,v377:u64)
  v379:u64 = const() {"value":5}
  v380:bool = compare.eq(v370,v379)
  branch v380 b23(v365,v366,v367,v371,v376) b24(v365,v366,v367,v370,v371,v376,v377)
block b23(v381:readbuf,v382:mutbuf,v383:mutbuf,v387:u64,v392:u64)
  v407:u64 = const() {"value":33}
  jump b29(v381,v382,v383,v387,v392,v407)
block b24(v394:readbuf,v395:mutbuf,v396:mutbuf,v399:u64,v400:u64,v405:u64,v406:u64)
  v408:u64 = const() {"value":6}
  v409:bool = compare.eq(v399,v408)
  branch v409 b25(v394,v395,v396,v400,v405) b26(v394,v395,v396,v399,v400,v405,v406)
block b25(v410:readbuf,v411:mutbuf,v412:mutbuf,v416:u64,v421:u64)
  v436:u64 = const() {"value":9}
  jump b29(v410,v411,v412,v416,v421,v436)
block b26(v423:readbuf,v424:mutbuf,v425:mutbuf,v428:u64,v429:u64,v434:u64,v435:u64)
  v437:u64 = const() {"value":7}
  v438:bool = compare.eq(v428,v437)
  v439:u64 = const() {"value":49}
  v440:u64 = select(v438,v439,v435)
  jump b29(v423,v424,v425,v429,v434,v440)
block b29(v467:readbuf,v468:mutbuf,v469:mutbuf,v473:u64,v478:u64,v479:u64)
  v480:u64 = const() {"value":0}
  v481:u64 = call(v468,v469,v479,v480,v478,v473) {"function":"f14"}
  ret(v480)
end
fn f21(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":0}
  v4:bool = compare.eq(v2,v3)
  branch v4 b1(v0,v1) b2(v0,v1,v2)
block b1(v5:readbuf,v6:mutbuf)
  v11:u64 = const() {"value":0}
  ret(v11)
block b2(v8:readbuf,v9:mutbuf,v10:u64)
  v12:u64 = const() {"value":64}
  v13:u64 = const() {"value":32}
  v14:u64 = int.mul.wrap(v10,v13)
  v15:u64 = int.add.wrap(v12,v14)
  v16:u64 = const() {"value":8}
  v17:u64 = int.add.wrap(v15,v16)
  v18:u64 = call(v9,v17) {"function":"f20"}
  v19:u64 = const() {"value":1}
  v20:bool = compare.ne(v18,v19)
  branch v20 b3(v8,v9) b4(v8,v9,v10)
block b3(v21:readbuf,v22:mutbuf)
  v27:u64 = const() {"value":0}
  ret(v27)
block b4(v24:readbuf,v25:mutbuf,v26:u64)
  v28:u64 = const() {"value":64}
  v29:u64 = const() {"value":1}
  v30:u64 = int.sub.wrap(v26,v29)
  v31:u64 = int.mul.wrap(v30,v28)
  v32:u64 = int.add.wrap(v28,v31)
  v33:u64 = const() {"value":40}
  v34:u64 = int.add.wrap(v32,v33)
  v35:u64 = call(v24,v34) {"function":"f18"}
  v36:bool = compare.eq(v35,v29)
  v37:u64 = const() {"value":0}
  v38:u64 = select(v36,v29,v37)
  ret(v38)
end
