hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":1048576}
  v6:bool = compare.gt(v4,v5)
  branch v6 b2(v0,v1,v2,v6) b1(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v15:usize = buffer.len(v8)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":8388608}
  v18:bool = compare.lt(v16,v17)
  jump b2(v7,v8,v9,v18)
block b2(v11:readbuf,v12:mutbuf,v13:mutbuf,v14:bool)
  branch v14 b3(v11,v12,v13) b4(v11,v12,v13)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf)
  v25:u64 = const() {"value":4294967295}
  v26:u32 = int.cast(v25) {"mode":"wrap"}
  ret(v26)
block b4(v22:readbuf,v23:mutbuf,v24:mutbuf)
  v27:u32 = call(v22,v23,v24) {"function":"f76"}
  v28:u64 = int.cast(v27) {"mode":"wrap"}
  v29:u64 = call(v28) {"function":"f28"}
  v30:u64 = const() {"value":0}
  v31:bool = compare.ne(v29,v30)
  branch v31 b5(v22,v23,v24) b6(v22,v23,v24)
block b5(v32:readbuf,v33:mutbuf,v34:mutbuf)
  v38:u64 = const() {"value":4294967295}
  v39:u32 = int.cast(v38) {"mode":"wrap"}
  ret(v39)
block b6(v35:readbuf,v36:mutbuf,v37:mutbuf)
  v40:u64 = const() {"value":48}
  v41:u64 = call(v36,v40) {"function":"f40"}
  v42:u64 = const() {"value":8}
  v43:u64 = call(v37,v42) {"function":"f40"}
  v44:u64 = int.mul.wrap(v43,v42)
  v45:u64 = int.add.wrap(v41,v44)
  v46:u64 = const() {"value":7340032}
  v47:bool = compare.gt(v45,v46)
  branch v47 b7(v35,v36,v37) b8(v35,v36,v37)
block b7(v48:readbuf,v49:mutbuf,v50:mutbuf)
  v54:u64 = const() {"value":4294967295}
  v55:u32 = int.cast(v54) {"mode":"wrap"}
  ret(v55)
block b8(v51:readbuf,v52:mutbuf,v53:mutbuf)
  v56:u64 = const() {"value":0}
  v57:u64 = const() {"value":1}
  v58:u64 = call(v53,v56,v57) {"function":"f17"}
  v59:u64 = call(v53,v58) {"function":"f42"}
  v60:u64 = const() {"value":8}
  v61:bool = compare.ne(v59,v60)
  branch v61 b9(v51,v52,v53) b10(v51,v52,v53)
block b9(v62:readbuf,v63:mutbuf,v64:mutbuf)
  v68:u64 = const() {"value":4294967295}
  v69:u32 = int.cast(v68) {"mode":"wrap"}
  ret(v69)
block b10(v65:readbuf,v66:mutbuf,v67:mutbuf)
  v70:u64 = const() {"value":0}
  v71:u64 = const() {"value":4}
  v72:u64 = call(v67,v70,v71) {"function":"f17"}
  v73:u64 = const() {"value":8}
  v74:u64 = call(v67,v70,v73) {"function":"f17"}
  v75:u64 = call(v67,v72) {"function":"f15"}
  v76:u64 = const() {"value":1}
  v77:bool = compare.lt(v75,v76)
  branch v77 b12(v65,v66,v67,v72,v74,v77) b11(v65,v66,v67,v72,v74)
block b11(v78:readbuf,v79:mutbuf,v80:mutbuf,v81:u64,v82:u64)
  v90:u64 = call(v80,v81) {"function":"f15"}
  v91:u64 = const() {"value":2}
  v92:bool = compare.gt(v90,v91)
  jump b12(v78,v79,v80,v81,v82,v92)
block b12(v84:readbuf,v85:mutbuf,v86:mutbuf,v87:u64,v88:u64,v89:bool)
  branch v89 b14(v84,v85,v86,v87,v88,v89) b13(v84,v85,v86,v87,v88)
block b13(v93:readbuf,v94:mutbuf,v95:mutbuf,v96:u64,v97:u64)
  v105:u64 = const() {"value":18446744073709551615}
  v106:bool = compare.eq(v97,v105)
  jump b14(v93,v94,v95,v96,v97,v106)
block b14(v99:readbuf,v100:mutbuf,v101:mutbuf,v102:u64,v103:u64,v104:bool)
  branch v104 b15(v99,v100,v101) b16(v99,v100,v101,v102,v103)
block b15(v107:readbuf,v108:mutbuf,v109:mutbuf)
  v117:u64 = const() {"value":4294967295}
  v118:u32 = int.cast(v117) {"mode":"wrap"}
  ret(v118)
block b16(v112:readbuf,v113:mutbuf,v114:mutbuf,v115:u64,v116:u64)
  v119:u64 = call(v114,v116) {"function":"f15"}
  v120:u64 = call(v114,v115) {"function":"f15"}
  v121:bool = compare.ne(v119,v120)
  branch v121 b17(v112,v113,v114) b18(v112,v113,v114,v115,v116)
block b17(v122:readbuf,v123:mutbuf,v124:mutbuf)
  v132:u64 = const() {"value":4294967295}
  v133:u32 = int.cast(v132) {"mode":"wrap"}
  ret(v133)
block b18(v127:readbuf,v128:mutbuf,v129:mutbuf,v130:u64,v131:u64)
  v134:u64 = const() {"value":7340032}
  v135:u64 = const() {"value":7341056}
  v136:u64 = call(v128,v134,v135) {"function":"f41"}
  v137:u64 = const() {"value":7340040}
  v138:u64 = const() {"value":0}
  v139:u64 = call(v128,v137,v138) {"function":"f41"}
  v140:u64 = call(v129,v130) {"function":"f16"}
  jump b19(v127,v128,v129,v131,v140,v138)
block b19(v141:readbuf,v142:mutbuf,v143:mutbuf,v145:u64,v146:u64,v147:u64)
  v148:u64 = const() {"value":18446744073709551615}
  v149:bool = compare.ne(v146,v148)
  branch v149 b20(v141,v142,v143,v145,v146,v147) b21(v141,v142,v143,v145,v147)
block b20(v150:readbuf,v151:mutbuf,v152:mutbuf,v154:u64,v155:u64,v156:u64)
  v164:u64 = const() {"value":96}
  v165:u64 = const() {"value":1}
  v166:u64 = int.add.wrap(v156,v165)
  v167:u64 = const() {"value":32}
  v168:u64 = int.shl.checked(v166,v167)
  v169:u64 = call(v151,v164,v168) {"function":"f41"}
  v170:u64 = const() {"value":16}
  v171:u64 = call(v152,v155,v170) {"function":"f17"}
  v172:u64 = call(v152,v154,v156) {"function":"f56"}
  v173:u64 = call(v152,v171,v172) {"function":"f12"}
  v174:u64 = const() {"value":0}
  v175:bool = compare.eq(v173,v174)
  branch v175 b22(v150,v151,v152) b23(v150,v151,v152,v154,v155,v156,v171)
block b21(v157:readbuf,v158:mutbuf,v159:mutbuf,v161:u64,v163:u64)
  v325:u64 = const() {"value":7340032}
  v326:u64 = call(v158,v325) {"function":"f40"}
  v327:u64 = const() {"value":7341056}
  v328:u64 = int.sub.wrap(v326,v327)
  v329:u64 = const() {"value":7340048}
  v330:u64 = const() {"value":8}
  v331:u64 = int.mul.wrap(v163,v330)
  v332:u64 = int.add.wrap(v329,v331)
  v333:u64 = call(v158,v332,v328) {"function":"f41"}
  v334:u64 = const() {"value":0}
  v335:bool = compare.eq(v328,v334)
  v336:u64 = const() {"value":131072}
  v337:bool = compare.gt(v328,v336)
  v338:bool = bool.or(v335,v337)
  branch v338 b34(v157,v158,v159) b35(v157,v158,v159,v161,v328)
block b22(v176:readbuf,v177:mutbuf,v178:mutbuf)
  v192:u64 = const() {"value":4294967295}
  v193:u32 = int.cast(v192) {"mode":"wrap"}
  ret(v193)
block b23(v184:readbuf,v185:mutbuf,v186:mutbuf,v188:u64,v189:u64,v190:u64,v191:u64)
  v194:u64 = const() {"value":64}
  v195:u64 = const() {"value":56}
  v196:u64 = int.mul.wrap(v191,v195)
  v197:u64 = int.add.wrap(v194,v196)
  v198:u64 = const() {"value":24}
  v199:u64 = int.add.wrap(v197,v198)
  v200:u64 = call(v186,v199) {"function":"f40"}
  v201:usize = int.cast(v200) {"mode":"wrap"}
  v202:u8 = buffer.load(v186,v201)
  v203:u64 = int.cast(v202) {"mode":"wrap"}
  v204:u64 = const() {"value":95}
  v205:bool = compare.eq(v203,v204)
  branch v205 b24(v184,v185,v186) b25(v184,v185,v186,v188,v189,v190,v191)
block b24(v206:readbuf,v207:mutbuf,v208:mutbuf)
  v222:u64 = const() {"value":4294967295}
  v223:u32 = int.cast(v222) {"mode":"wrap"}
  ret(v223)
block b25(v214:readbuf,v215:mutbuf,v216:mutbuf,v218:u64,v219:u64,v220:u64,v221:u64)
  v224:u64 = const() {"value":4}
  v225:u64 = const() {"value":1852399981}
  v226:u64 = const() {"value":0}
  v227:u64 = call(v216,v221,v224,v225,v226,v226) {"function":"f20"}
  v228:bool = compare.ne(v227,v226)
  branch v228 b27(v214,v215,v216,v218,v219,v220,v228) b26(v214,v215,v216,v218,v219,v220,v221)
block b26(v229:readbuf,v230:mutbuf,v231:mutbuf,v233:u64,v234:u64,v235:u64,v236:u64)
  v247:u64 = const() {"value":5}
  v248:u64 = const() {"value":500135195763}
  v249:u64 = const() {"value":0}
  v250:u64 = call(v231,v236,v247,v248,v249,v249) {"function":"f20"}
  v251:bool = compare.ne(v250,v249)
  jump b27(v229,v230,v231,v233,v234,v235,v251)
block b27(v238:readbuf,v239:mutbuf,v240:mutbuf,v242:u64,v243:u64,v244:u64,v246:bool)
  branch v246 b28(v238,v239,v240) b29(v238,v239,v240,v242,v243,v244)
block b28(v252:readbuf,v253:mutbuf,v254:mutbuf)
  v268:u64 = const() {"value":4294967295}
  v269:u32 = int.cast(v268) {"mode":"wrap"}
  ret(v269)
block b29(v260:readbuf,v261:mutbuf,v262:mutbuf,v264:u64,v265:u64,v266:u64)
  v270:u64 = const() {"value":7340048}
  v271:u64 = const() {"value":8}
  v272:u64 = int.mul.wrap(v266,v271)
  v273:u64 = int.add.wrap(v270,v272)
  v274:u64 = const() {"value":7340032}
  v275:u64 = call(v261,v274) {"function":"f40"}
  v276:u64 = const() {"value":7341056}
  v277:u64 = int.sub.wrap(v275,v276)
  v278:u64 = call(v261,v273,v277) {"function":"f41"}
  v279:u64 = call(v260,v261,v262,v265) {"function":"f77"}
  v280:u64 = const() {"value":0}
  v281:bool = compare.eq(v279,v280)
  branch v281 b31(v260,v261,v262,v264,v265,v266,v281) b30(v260,v261,v262,v264,v265,v266)
block b30(v282:readbuf,v283:mutbuf,v284:mutbuf,v286:u64,v287:u64,v288:u64)
  v300:u64 = const() {"value":7340040}
  v301:u64 = call(v283,v300) {"function":"f40"}
  v302:u64 = const() {"value":0}
  v303:bool = compare.ne(v301,v302)
  jump b31(v282,v283,v284,v286,v287,v288,v303)
block b31(v291:readbuf,v292:mutbuf,v293:mutbuf,v295:u64,v296:u64,v297:u64,v299:bool)
  branch v299 b32(v291,v292,v293) b33(v291,v292,v293,v295,v296,v297)
block b32(v304:readbuf,v305:mutbuf,v306:mutbuf)
  v320:u64 = const() {"value":4294967295}
  v321:u32 = int.cast(v320) {"mode":"wrap"}
  ret(v321)
block b33(v312:readbuf,v313:mutbuf,v314:mutbuf,v316:u64,v317:u64,v318:u64)
  v322:u64 = call(v314,v317) {"function":"f26"}
  v323:u64 = const() {"value":1}
  v324:u64 = int.add.wrap(v318,v323)
  jump b19(v312,v313,v314,v316,v322,v324)
block b34(v339:readbuf,v340:mutbuf,v341:mutbuf)
  v355:u64 = const() {"value":4294967295}
  v356:u32 = int.cast(v355) {"mode":"wrap"}
  ret(v356)
block b35(v347:readbuf,v348:mutbuf,v349:mutbuf,v351:u64,v354:u64)
  v357:u64 = const() {"value":0}
  v358:u64 = const() {"value":135168}
  v359:usize = int.cast(v357) {"mode":"wrap"}
  v360:usize = int.cast(v358) {"mode":"wrap"}
  v361:u8 = int.cast(v357) {"mode":"wrap"}
  _ = buffer.fill_range(v348,v359,v360,v361)
  jump b36(v347,v348,v349,v351,v357,v354)
block b36(v362:readbuf,v363:mutbuf,v364:mutbuf,v366:u64,v368:u64,v369:u64)
  v370:bool = compare.lt(v368,v369)
  branch v370 b37(v362,v363,v364,v366,v368,v369) b38(v362,v363,v364,v366,v369)
block b37(v371:readbuf,v372:mutbuf,v373:mutbuf,v375:u64,v377:u64,v378:u64)
  v387:u64 = const() {"value":64}
  v388:u64 = int.add.wrap(v387,v377)
  v389:u64 = const() {"value":7341056}
  v390:u64 = int.add.wrap(v389,v377)
  v391:usize = int.cast(v390) {"mode":"wrap"}
  v392:u8 = buffer.load(v372,v391)
  v393:u64 = int.cast(v392) {"mode":"wrap"}
  v394:usize = int.cast(v388) {"mode":"wrap"}
  v395:u8 = int.cast(v393) {"mode":"wrap"}
  _ = buffer.store(v372,v394,v395)
  v396:u64 = const() {"value":1}
  v397:u64 = int.add.wrap(v377,v396)
  jump b36(v371,v372,v373,v375,v397,v378)
block b38(v379:readbuf,v380:mutbuf,v381:mutbuf,v383:u64,v386:u64)
  v398:u32 = call(v380,v381,v383,v386) {"function":"f85"}
  ret(v398)
end
fn f77(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":128}
  v5:u64 = call(v2,v3,v4) {"function":"f17"}
  v6:u64 = call(v2,v5) {"function":"f15"}
  v7:u64 = const() {"value":0}
  v8:bool = compare.ne(v6,v7)
  branch v8 b2(v0,v1,v2,v3,v8) b1(v0,v1,v2,v3)
block b1(v9:readbuf,v10:mutbuf,v11:mutbuf,v12:u64)
  v19:u64 = const() {"value":1024}
  v20:u64 = call(v11,v12,v19) {"function":"f17"}
  v21:u64 = const() {"value":18446744073709551615}
  v22:bool = compare.ne(v20,v21)
  jump b2(v9,v10,v11,v12,v22)
block b2(v14:readbuf,v15:mutbuf,v16:mutbuf,v17:u64,v18:bool)
  branch v18 b3(v14,v15,v16) b4(v14,v15,v16,v17)
block b3(v23:readbuf,v24:mutbuf,v25:mutbuf)
  v31:u64 = const() {"value":0}
  ret(v31)
block b4(v27:readbuf,v28:mutbuf,v29:mutbuf,v30:u64)
  v32:u64 = const() {"value":64}
  v33:u64 = call(v29,v30,v32) {"function":"f17"}
  v34:u64 = call(v29,v33) {"function":"f15"}
  v35:u64 = const() {"value":1}
  v36:bool = compare.ne(v34,v35)
  branch v36 b6(v27,v28,v29,v30,v36) b5(v27,v28,v29,v30,v33)
block b5(v37:readbuf,v38:mutbuf,v39:mutbuf,v40:u64,v41:u64)
  v49:u64 = call(v39,v41) {"function":"f16"}
  v50:u64 = call(v39,v49) {"function":"f22"}
  v51:u64 = const() {"value":7}
  v52:bool = compare.ne(v50,v51)
  jump b6(v37,v38,v39,v40,v52)
block b6(v43:readbuf,v44:mutbuf,v45:mutbuf,v46:u64,v48:bool)
  branch v48 b7(v43,v44,v45) b8(v43,v44,v45,v46)
block b7(v53:readbuf,v54:mutbuf,v55:mutbuf)
  v63:u64 = const() {"value":0}
  ret(v63)
block b8(v58:readbuf,v59:mutbuf,v60:mutbuf,v61:u64)
  v64:u64 = const() {"value":512}
  v65:u64 = call(v60,v61,v64) {"function":"f17"}
  v66:u64 = call(v60,v65) {"function":"f15"}
  v67:u64 = const() {"value":1}
  v68:bool = compare.ne(v66,v67)
  branch v68 b9(v58,v59,v60) b10(v58,v59,v60,v61,v65)
block b9(v69:readbuf,v70:mutbuf,v71:mutbuf)
  v81:u64 = const() {"value":0}
  ret(v81)
block b10(v75:readbuf,v76:mutbuf,v77:mutbuf,v78:u64,v80:u64)
  v82:u64 = call(v77,v80) {"function":"f16"}
  v83:u64 = const() {"value":32}
  v84:u64 = call(v77,v82,v83) {"function":"f17"}
  v85:u64 = call(v77,v84) {"function":"f15"}
  v86:u64 = const() {"value":0}
  v87:bool = compare.eq(v85,v86)
  branch v87 b12(v75,v76,v77,v78,v82,v84,v87) b11(v75,v76,v77,v78,v82,v84)
block b11(v88:readbuf,v89:mutbuf,v90:mutbuf,v91:u64,v94:u64,v95:u64)
  v106:u64 = call(v90,v95) {"function":"f15"}
  v107:u64 = const() {"value":128}
  v108:bool = compare.gt(v106,v107)
  jump b12(v88,v89,v90,v91,v94,v95,v108)
block b12(v97:readbuf,v98:mutbuf,v99:mutbuf,v100:u64,v103:u64,v104:u64,v105:bool)
  branch v105 b13(v97,v98,v99) b14(v97,v98,v99,v100,v103,v104)
block b13(v109:readbuf,v110:mutbuf,v111:mutbuf)
  v125:u64 = const() {"value":0}
  ret(v125)
block b14(v117:readbuf,v118:mutbuf,v119:mutbuf,v120:u64,v123:u64,v124:u64)
  v126:u64 = const() {"value":32}
  v127:u64 = call(v119,v120,v126) {"function":"f17"}
  v128:u64 = call(v119,v127,v124) {"function":"f10"}
  v129:u64 = const() {"value":0}
  v130:bool = compare.eq(v128,v129)
  branch v130 b15(v117,v118,v119) b16(v117,v118,v119,v123,v124)
block b15(v131:readbuf,v132:mutbuf,v133:mutbuf)
  v147:u64 = const() {"value":0}
  ret(v147)
block b16(v139:readbuf,v140:mutbuf,v141:mutbuf,v145:u64,v146:u64)
  v148:u64 = const() {"value":4096}
  v149:u64 = call(v141,v145,v148) {"function":"f17"}
  v150:u64 = call(v141,v149) {"function":"f15"}
  v151:u64 = call(v141,v146) {"function":"f15"}
  v152:u64 = int.add.wrap(v150,v151)
  v153:u64 = const() {"value":768}
  v154:bool = compare.gt(v152,v153)
  branch v154 b17(v139,v140,v141) b18(v139,v140,v141,v145,v146,v149)
block b17(v155:readbuf,v156:mutbuf,v157:mutbuf)
  v173:u64 = const() {"value":0}
  ret(v173)
block b18(v164:readbuf,v165:mutbuf,v166:mutbuf,v170:u64,v171:u64,v172:u64)
  v174:u64 = const() {"value":7}
  v175:u64 = const() {"value":68734976328}
  v176:u64 = call(v165,v174,v175) {"function":"f80"}
  v177:u64 = const() {"value":4}
  v178:u64 = const() {"value":2360518}
  v179:u64 = call(v165,v177,v178) {"function":"f80"}
  v180:u64 = const() {"value":34375237960}
  v181:u64 = call(v165,v174,v180) {"function":"f80"}
  v182:u64 = call(v165,v177,v178) {"function":"f80"}
  v183:u64 = call(v166,v171) {"function":"f16"}
  v184:u64 = const() {"value":0}
  jump b19(v164,v165,v166,v170,v172,v183,v184)
block b19(v185:readbuf,v186:mutbuf,v187:mutbuf,v191:u64,v193:u64,v194:u64,v195:u64)
  v196:u64 = const() {"value":18446744073709551615}
  v197:bool = compare.ne(v194,v196)
  branch v197 b20(v185,v186,v187,v191,v193,v194,v195) b21(v185,v186,v187,v191,v193,v195)
block b20(v198:readbuf,v199:mutbuf,v200:mutbuf,v204:u64,v206:u64,v207:u64,v208:u64)
  v220:u64 = call(v200,v207) {"function":"f46"}
  v221:u64 = const() {"value":7}
  v222:bool = compare.ne(v220,v221)
  branch v222 b22(v198,v199,v200) b23(v198,v199,v200,v204,v206,v207,v208)
block b21(v209:readbuf,v210:mutbuf,v211:mutbuf,v215:u64,v217:u64,v219:u64)
  v489:u64 = call(v211,v217) {"function":"f16"}
  jump b42(v209,v210,v211,v215,v219,v489)
block b22(v223:readbuf,v224:mutbuf,v225:mutbuf)
  v245:u64 = const() {"value":0}
  ret(v245)
block b23(v234:readbuf,v235:mutbuf,v236:mutbuf,v240:u64,v242:u64,v243:u64,v244:u64)
  v246:u64 = const() {"value":0}
  v247:bool = compare.eq(v244,v246)
  branch v247 b24(v234,v235,v236,v240,v242,v243,v244) b25(v234,v235,v236,v240,v242,v243,v244)
block b24(v248:readbuf,v249:mutbuf,v250:mutbuf,v254:u64,v256:u64,v257:u64,v258:u64)
  v270:u64 = const() {"value":2}
  v271:u64 = const() {"value":63625}
  v272:u64 = call(v249,v270,v271) {"function":"f80"}
  jump b41(v248,v249,v250,v254,v256,v257,v258)
block b25(v259:readbuf,v260:mutbuf,v261:mutbuf,v265:u64,v267:u64,v268:u64,v269:u64)
  v273:u64 = const() {"value":1}
  v274:bool = compare.eq(v269,v273)
  branch v274 b26(v259,v260,v261,v265,v267,v268,v269) b27(v259,v260,v261,v265,v267,v268,v269)
block b26(v275:readbuf,v276:mutbuf,v277:mutbuf,v281:u64,v283:u64,v284:u64,v285:u64)
  v297:u64 = const() {"value":2}
  v298:u64 = const() {"value":61577}
  v299:u64 = call(v276,v297,v298) {"function":"f80"}
  jump b41(v275,v276,v277,v281,v283,v284,v285)
block b27(v286:readbuf,v287:mutbuf,v288:mutbuf,v292:u64,v294:u64,v295:u64,v296:u64)
  v300:u64 = const() {"value":2}
  v301:bool = compare.eq(v296,v300)
  branch v301 b28(v286,v287,v288,v292,v294,v295,v296) b29(v286,v287,v288,v292,v294,v295,v296)
block b28(v302:readbuf,v303:mutbuf,v304:mutbuf,v308:u64,v310:u64,v311:u64,v312:u64)
  v324:u64 = const() {"value":2}
  v325:u64 = const() {"value":53385}
  v326:u64 = call(v303,v324,v325) {"function":"f80"}
  jump b41(v302,v303,v304,v308,v310,v311,v312)
block b29(v313:readbuf,v314:mutbuf,v315:mutbuf,v319:u64,v321:u64,v322:u64,v323:u64)
  v327:u64 = const() {"value":3}
  v328:bool = compare.eq(v323,v327)
  branch v328 b30(v313,v314,v315,v319,v321,v322,v323) b31(v313,v314,v315,v319,v321,v322,v323)
block b30(v329:readbuf,v330:mutbuf,v331:mutbuf,v335:u64,v337:u64,v338:u64,v339:u64)
  v351:u64 = const() {"value":2}
  v352:u64 = const() {"value":51337}
  v353:u64 = call(v330,v351,v352) {"function":"f80"}
  jump b41(v329,v330,v331,v335,v337,v338,v339)
block b31(v340:readbuf,v341:mutbuf,v342:mutbuf,v346:u64,v348:u64,v349:u64,v350:u64)
  v354:u64 = const() {"value":4}
  v355:bool = compare.eq(v350,v354)
  branch v355 b32(v340,v341,v342,v346,v348,v349,v350) b33(v340,v341,v342,v346,v348,v349,v350)
block b32(v356:readbuf,v357:mutbuf,v358:mutbuf,v362:u64,v364:u64,v365:u64,v366:u64)
  v378:u64 = const() {"value":3}
  v379:u64 = const() {"value":12618052}
  v380:u64 = call(v357,v378,v379) {"function":"f80"}
  jump b41(v356,v357,v358,v362,v364,v365,v366)
block b33(v367:readbuf,v368:mutbuf,v369:mutbuf,v373:u64,v375:u64,v376:u64,v377:u64)
  v381:u64 = const() {"value":5}
  v382:bool = compare.eq(v377,v381)
  branch v382 b34(v367,v368,v369,v373,v375,v376,v377) b35(v367,v368,v369,v373,v375,v376,v377)
block b34(v383:readbuf,v384:mutbuf,v385:mutbuf,v389:u64,v391:u64,v392:u64,v393:u64)
  v405:u64 = const() {"value":3}
  v406:u64 = const() {"value":13142340}
  v407:u64 = call(v384,v405,v406) {"function":"f80"}
  jump b41(v383,v384,v385,v389,v391,v392,v393)
block b35(v394:readbuf,v395:mutbuf,v396:mutbuf,v400:u64,v402:u64,v403:u64,v404:u64)
  v408:u64 = const() {"value":3}
  v409:u64 = const() {"value":2393227}
  v410:u64 = call(v395,v408,v409) {"function":"f80"}
  v411:u64 = const() {"value":4}
  v412:u64 = const() {"value":6152}
  v413:u64 = const() {"value":6}
  v414:u64 = int.sub.wrap(v404,v413)
  v415:u64 = const() {"value":8}
  v416:u64 = int.mul.wrap(v414,v415)
  v417:u64 = int.add.wrap(v412,v416)
  v418:u64 = call(v395,v411,v417) {"function":"f80"}
  jump b41(v394,v395,v396,v400,v402,v403,v404)
block b41(v474:readbuf,v475:mutbuf,v476:mutbuf,v480:u64,v482:u64,v483:u64,v484:u64)
  v485:u64 = call(v475,v483,v484) {"function":"f78"}
  v486:u64 = const() {"value":1}
  v487:u64 = int.add.wrap(v484,v486)
  v488:u64 = call(v476,v483) {"function":"f26"}
  jump b19(v474,v475,v476,v480,v482,v488,v487)
block b42(v490:readbuf,v491:mutbuf,v492:mutbuf,v496:u64,v500:u64,v501:u64)
  v502:u64 = const() {"value":18446744073709551615}
  v503:bool = compare.ne(v501,v502)
  branch v503 b43(v490,v491,v492,v496,v500,v501) b44(v490,v491,v492,v496,v500)
block b43(v504:readbuf,v505:mutbuf,v506:mutbuf,v510:u64,v514:u64,v515:u64)
  v528:u64 = call(v504,v506,v505,v515,v514) {"function":"f81"}
  v529:u64 = const() {"value":0}
  v530:bool = compare.eq(v528,v529)
  branch v530 b45(v504,v505,v506) b46(v504,v505,v506,v510,v514,v515)
block b44(v516:readbuf,v517:mutbuf,v518:mutbuf,v522:u64,v526:u64)
  v559:u64 = const() {"value":8192}
  v560:u64 = call(v518,v522,v559) {"function":"f17"}
  v561:u64 = const() {"value":16384}
  v562:u64 = call(v518,v560,v561) {"function":"f17"}
  v563:u64 = const() {"value":3}
  v564:u64 = const() {"value":7628146}
  v565:u64 = const() {"value":0}
  v566:u64 = call(v518,v562,v563,v564,v565,v565) {"function":"f20"}
  v567:bool = compare.eq(v566,v565)
  branch v567 b47(v516,v517,v518) b48(v516,v517,v518,v526,v560)
block b45(v531:readbuf,v532:mutbuf,v533:mutbuf)
  v555:u64 = const() {"value":0}
  ret(v555)
block b46(v543:readbuf,v544:mutbuf,v545:mutbuf,v549:u64,v553:u64,v554:u64)
  v556:u64 = const() {"value":1}
  v557:u64 = int.add.wrap(v553,v556)
  v558:u64 = call(v545,v554) {"function":"f26"}
  jump b42(v543,v544,v545,v549,v557,v558)
block b47(v568:readbuf,v569:mutbuf,v570:mutbuf)
  v594:u64 = const() {"value":0}
  ret(v594)
block b48(v581:readbuf,v582:mutbuf,v583:mutbuf,v591:u64,v593:u64)
  v595:u64 = const() {"value":262144}
  v596:u64 = call(v583,v593,v595) {"function":"f17"}
  v597:u64 = call(v583,v596) {"function":"f16"}
  v598:u64 = call(v583,v582,v597) {"function":"f44"}
  v599:u64 = const() {"value":0}
  v600:u64 = call(v582,v598,v591,v599) {"function":"f79"}
  v601:u64 = const() {"value":7}
  v602:u64 = const() {"value":103092093256}
  v603:u64 = call(v582,v601,v602) {"function":"f80"}
  v604:u64 = const() {"value":1}
  v605:u64 = const() {"value":195}
  v606:u64 = call(v582,v604,v605) {"function":"f80"}
  ret(v604)
end
fn f78(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0,v1) {"function":"f43"}
  v4:u64 = const() {"value":96}
  v5:u64 = int.add.wrap(v3,v4)
  v6:u64 = const() {"value":1}
  v7:u64 = int.add.wrap(v2,v6)
  v8:u64 = call(v0,v5,v7) {"function":"f41"}
  v9:u64 = const() {"value":4}
  v10:u64 = const() {"value":612665672}
  v11:u64 = call(v0,v9,v10) {"function":"f80"}
  v12:u64 = const() {"value":8}
  v13:u64 = int.mul.wrap(v2,v12)
  v14:u64 = call(v0,v9,v13) {"function":"f80"}
  ret(v14)
end
fn f79(v0:mutbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = const() {"value":18446744073709551615}
  v5:bool = compare.eq(v1,v4)
  branch v5 b1(v0) b2(v0,v1,v2,v3)
block b1(v6:mutbuf)
  v14:u64 = const() {"value":7340040}
  v15:u64 = const() {"value":1}
  v16:u64 = call(v6,v14,v15) {"function":"f41"}
  v17:u64 = const() {"value":0}
  ret(v17)
block b2(v10:mutbuf,v11:u64,v12:u64,v13:u64)
  v18:u64 = call(v10,v11) {"function":"f43"}
  v19:u64 = const() {"value":96}
  v20:u64 = int.add.wrap(v18,v19)
  v21:u64 = call(v10,v20) {"function":"f40"}
  v22:u64 = const() {"value":0}
  v23:bool = compare.eq(v21,v22)
  v24:bool = compare.gt(v21,v12)
  v25:bool = bool.or(v23,v24)
  branch v25 b3(v10) b4(v10,v13,v21)
block b3(v26:mutbuf)
  v36:u64 = const() {"value":7340040}
  v37:u64 = const() {"value":1}
  v38:u64 = call(v26,v36,v37) {"function":"f41"}
  v39:u64 = const() {"value":0}
  ret(v39)
block b4(v31:mutbuf,v34:u64,v35:u64)
  v40:u64 = const() {"value":4}
  v41:u64 = const() {"value":612666184}
  v42:u64 = const() {"value":19}
  v43:u64 = int.shl.checked(v34,v42)
  v44:u64 = bit.or(v41,v43)
  v45:u64 = call(v31,v40,v44) {"function":"f80"}
  v46:u64 = const() {"value":1}
  v47:u64 = int.sub.wrap(v35,v46)
  v48:u64 = const() {"value":8}
  v49:u64 = int.mul.wrap(v47,v48)
  v50:u64 = call(v31,v40,v49) {"function":"f80"}
  ret(v50)
end
fn f80(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":7340032}
  v4:u64 = call(v0,v3) {"function":"f40"}
  v5:u64 = const() {"value":7341056}
  v6:bool = compare.lt(v4,v5)
  v7:u64 = int.add.wrap(v4,v1)
  v8:u64 = const() {"value":131072}
  v9:u64 = int.add.wrap(v5,v8)
  v10:bool = compare.gt(v7,v9)
  v11:bool = bool.or(v6,v10)
  branch v11 b1(v0) b2(v0,v1,v2,v4)
block b1(v12:mutbuf)
  v20:u64 = const() {"value":7340040}
  v21:u64 = const() {"value":1}
  v22:u64 = call(v12,v20,v21) {"function":"f41"}
  v23:u64 = const() {"value":0}
  ret(v23)
block b2(v16:mutbuf,v17:u64,v18:u64,v19:u64)
  v24:u64 = const() {"value":0}
  jump b3(v16,v17,v18,v19,v24)
block b3(v25:mutbuf,v26:u64,v27:u64,v28:u64,v29:u64)
  v30:bool = compare.lt(v29,v26)
  branch v30 b4(v25,v26,v27,v28,v29) b5(v25,v26,v28)
block b4(v31:mutbuf,v32:u64,v33:u64,v34:u64,v35:u64)
  v41:u64 = int.add.wrap(v34,v35)
  v42:u64 = const() {"value":8}
  v43:u64 = int.mul.wrap(v42,v35)
  v44:u64 = int.shr.checked(v33,v43)
  v45:u64 = const() {"value":255}
  v46:u64 = bit.and(v44,v45)
  v47:usize = int.cast(v41) {"mode":"wrap"}
  v48:u8 = int.cast(v46) {"mode":"wrap"}
  _ = buffer.store(v31,v47,v48)
  v49:u64 = const() {"value":1}
  v50:u64 = int.add.wrap(v35,v49)
  jump b3(v31,v32,v33,v34,v50)
block b5(v36:mutbuf,v37:u64,v39:u64)
  v51:u64 = const() {"value":7340032}
  v52:u64 = int.add.wrap(v39,v37)
  v53:u64 = call(v36,v51,v52) {"function":"f41"}
  v54:u64 = const() {"value":0}
  ret(v54)
end
fn f81(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64)
  v5:u64 = const() {"value":16384}
  v6:u64 = call(v1,v3,v5) {"function":"f17"}
  v7:u64 = call(v1,v6) {"function":"f82"}
  v8:u64 = const() {"value":65536}
  v9:u64 = call(v1,v3,v8) {"function":"f17"}
  v10:u64 = const() {"value":0}
  v11:bool = compare.eq(v7,v10)
  branch v11 b2(v0,v1,v2,v3,v4,v7,v9,v11) b1(v0,v1,v2,v3,v4,v7,v9)
block b1(v12:readbuf,v13:mutbuf,v14:mutbuf,v15:u64,v16:u64,v17:u64,v18:u64)
  v28:u64 = call(v13,v18) {"function":"f15"}
  v29:u64 = const() {"value":1}
  v30:bool = compare.ne(v28,v29)
  jump b2(v12,v13,v14,v15,v16,v17,v18,v30)
block b2(v20:readbuf,v21:mutbuf,v22:mutbuf,v23:u64,v24:u64,v25:u64,v26:u64,v27:bool)
  branch v27 b3(v20,v21,v22) b4(v20,v21,v22,v23,v24,v25,v26)
block b3(v31:readbuf,v32:mutbuf,v33:mutbuf)
  v45:u64 = const() {"value":0}
  ret(v45)
block b4(v38:readbuf,v39:mutbuf,v40:mutbuf,v41:u64,v42:u64,v43:u64,v44:u64)
  v46:u64 = call(v39,v44) {"function":"f16"}
  v47:u64 = call(v39,v46) {"function":"f46"}
  v48:u64 = const() {"value":7}
  v49:bool = compare.ne(v47,v48)
  v50:u64 = const() {"value":8}
  v51:bool = compare.ne(v47,v50)
  v52:bool = bool.and(v49,v51)
  v53:u64 = const() {"value":11}
  v54:bool = compare.ne(v47,v53)
  v55:bool = bool.and(v52,v54)
  branch v55 b5(v38,v39,v40) b6(v38,v39,v40,v41,v42,v43,v46,v47)
block b5(v56:readbuf,v57:mutbuf,v58:mutbuf)
  v74:u64 = const() {"value":0}
  ret(v74)
block b6(v65:readbuf,v66:mutbuf,v67:mutbuf,v68:u64,v69:u64,v70:u64,v72:u64,v73:u64)
  v75:u64 = const() {"value":131072}
  v76:u64 = call(v66,v68,v75) {"function":"f17"}
  v77:u64 = const() {"value":1}
  v78:bool = compare.eq(v70,v77)
  branch v78 b7(v65,v66,v67,v69,v72,v73,v76) b8(v65,v66,v67,v68,v69,v70,v72,v73,v76)
block b7(v79:readbuf,v80:mutbuf,v81:mutbuf,v83:u64,v86:u64,v87:u64,v88:u64)
  v99:u64 = call(v80,v88) {"function":"f16"}
  v100:u64 = const() {"value":11}
  v101:bool = compare.eq(v87,v100)
  branch v101 b10(v79,v80,v81,v83,v86,v87,v99,v101) b9(v79,v80,v81,v83,v86,v87,v99)
block b8(v89:readbuf,v90:mutbuf,v91:mutbuf,v92:u64,v93:u64,v94:u64,v96:u64,v97:u64,v98:u64)
  v253:u64 = const() {"value":32768}
  v254:u64 = call(v90,v92,v253) {"function":"f17"}
  v255:u64 = call(v90,v254) {"function":"f15"}
  v256:u64 = const() {"value":0}
  v257:bool = compare.eq(v255,v256)
  v258:u64 = const() {"value":3}
  v259:bool = compare.gt(v255,v258)
  v260:bool = bool.or(v257,v259)
  branch v260 b18(v89,v90,v91) b19(v89,v90,v91,v92,v93,v94,v96,v97,v98,v255)
block b9(v102:readbuf,v103:mutbuf,v104:mutbuf,v106:u64,v109:u64,v110:u64,v112:u64)
  v126:u64 = call(v103,v112) {"function":"f14"}
  v127:u64 = const() {"value":3}
  v128:bool = compare.ne(v126,v127)
  jump b10(v102,v103,v104,v106,v109,v110,v112,v128)
block b10(v114:readbuf,v115:mutbuf,v116:mutbuf,v118:u64,v121:u64,v122:u64,v124:u64,v125:bool)
  branch v125 b11(v114,v115,v116) b12(v114,v115,v116,v118,v121,v122,v124)
block b11(v129:readbuf,v130:mutbuf,v131:mutbuf)
  v151:u64 = const() {"value":0}
  ret(v151)
block b12(v140:readbuf,v141:mutbuf,v142:mutbuf,v144:u64,v147:u64,v148:u64,v150:u64)
  v152:u64 = const() {"value":64}
  v153:u64 = const() {"value":56}
  v154:u64 = int.mul.wrap(v150,v153)
  v155:u64 = int.add.wrap(v152,v154)
  v156:u64 = const() {"value":24}
  v157:u64 = int.add.wrap(v155,v156)
  v158:u64 = call(v141,v157) {"function":"f40"}
  v159:u64 = call(v141,v150) {"function":"f15"}
  v160:u64 = int.add.wrap(v158,v159)
  v161:u64 = const() {"value":0}
  jump b13(v140,v141,v142,v144,v147,v148,v158,v160,v161)
block b13(v162:readbuf,v163:mutbuf,v164:mutbuf,v166:u64,v169:u64,v170:u64,v173:u64,v174:u64,v175:u64)
  v176:bool = compare.lt(v173,v174)
  branch v176 b14(v162,v163,v164,v166,v169,v170,v173,v174,v175) b15(v162,v163,v164,v166,v169,v170,v175)
block b14(v177:readbuf,v178:mutbuf,v179:mutbuf,v181:u64,v184:u64,v185:u64,v188:u64,v189:u64,v190:u64)
  v205:usize = int.cast(v188) {"mode":"wrap"}
  v206:u8 = buffer.load(v177,v205)
  v207:u64 = int.cast(v206) {"mode":"wrap"}
  v208:u64 = const() {"value":48}
  v209:u64 = int.sub.wrap(v207,v208)
  v210:u64 = const() {"value":9}
  v211:bool = compare.gt(v209,v210)
  branch v211 b16(v177,v178,v179) b17(v177,v178,v179,v181,v184,v185,v188,v189,v190,v209)
block b15(v191:readbuf,v192:mutbuf,v193:mutbuf,v195:u64,v198:u64,v199:u64,v204:u64)
  v248:u64 = const() {"value":2}
  v249:u64 = const() {"value":47176}
  v250:u64 = call(v193,v248,v249) {"function":"f80"}
  v251:u64 = const() {"value":8}
  v252:u64 = call(v193,v251,v204) {"function":"f80"}
  jump b31(v191,v192,v193,v195,v198,v199)
block b16(v212:readbuf,v213:mutbuf,v214:mutbuf)
  v242:u64 = const() {"value":0}
  ret(v242)
block b17(v227:readbuf,v228:mutbuf,v229:mutbuf,v231:u64,v234:u64,v235:u64,v238:u64,v239:u64,v240:u64,v241:u64)
  v243:u64 = const() {"value":10}
  v244:u64 = int.mul.wrap(v240,v243)
  v245:u64 = int.add.wrap(v244,v241)
  v246:u64 = const() {"value":1}
  v247:u64 = int.add.wrap(v238,v246)
  jump b13(v227,v228,v229,v231,v234,v235,v247,v239,v245)
block b18(v261:readbuf,v262:mutbuf,v263:mutbuf)
  v283:u64 = const() {"value":0}
  ret(v283)
block b19(v272:readbuf,v273:mutbuf,v274:mutbuf,v275:u64,v276:u64,v277:u64,v279:u64,v280:u64,v281:u64,v282:u64)
  v284:u64 = const() {"value":0}
  v285:u64 = call(v273,v274,v275,v284) {"function":"f58"}
  v286:u64 = call(v274,v285,v276,v284) {"function":"f79"}
  v287:u64 = const() {"value":2}
  v288:bool = compare.ge(v282,v287)
  branch v288 b20(v272,v273,v274,v275,v276,v277,v279,v280,v281,v282) b22(v272,v273,v274,v275,v276,v277,v279,v280,v281,v282)
block b20(v289:readbuf,v290:mutbuf,v291:mutbuf,v292:u64,v293:u64,v294:u64,v296:u64,v297:u64,v298:u64,v299:u64)
  v311:u64 = const() {"value":1}
  v312:u64 = call(v290,v291,v292,v311) {"function":"f58"}
  v313:u64 = call(v291,v312,v293,v311) {"function":"f79"}
  jump b22(v289,v290,v291,v292,v293,v294,v296,v297,v298,v299)
block b22(v314:readbuf,v315:mutbuf,v316:mutbuf,v317:u64,v318:u64,v319:u64,v321:u64,v322:u64,v323:u64,v324:u64)
  v325:u64 = const() {"value":3}
  v326:bool = compare.eq(v324,v325)
  branch v326 b23(v314,v315,v316,v317,v318,v319,v321,v322,v323) b25(v314,v315,v316,v318,v319,v321,v322,v323)
block b23(v327:readbuf,v328:mutbuf,v329:mutbuf,v330:u64,v331:u64,v332:u64,v334:u64,v335:u64,v336:u64)
  v349:u64 = const() {"value":2}
  v350:u64 = call(v328,v329,v330,v349) {"function":"f58"}
  v351:u64 = call(v329,v350,v331,v349) {"function":"f79"}
  jump b25(v327,v328,v329,v331,v332,v334,v335,v336)
block b25(v352:readbuf,v353:mutbuf,v354:mutbuf,v356:u64,v357:u64,v359:u64,v360:u64,v361:u64)
  v363:u64 = const() {"value":19}
  v364:bool = compare.eq(v357,v363)
  branch v364 b26(v352,v353,v354,v356,v359,v360,v361) b27(v352,v353,v354,v356,v357,v359,v360)
block b26(v365:readbuf,v366:mutbuf,v367:mutbuf,v369:u64,v372:u64,v373:u64,v374:u64)
  v387:u64 = call(v366,v374) {"function":"f16"}
  v388:u64 = call(v366,v387) {"function":"f73"}
  v389:u64 = const() {"value":2}
  v390:bool = compare.ne(v388,v389)
  branch v390 b28(v365,v366,v367) b31(v365,v366,v367,v369,v372,v373)
block b27(v376:readbuf,v377:mutbuf,v378:mutbuf,v380:u64,v381:u64,v383:u64,v384:u64)
  v414:u64 = call(v378,v381) {"function":"f83"}
  jump b31(v376,v377,v378,v380,v383,v384)
block b28(v391:readbuf,v392:mutbuf,v393:mutbuf)
  v413:u64 = const() {"value":0}
  ret(v413)
block b31(v426:readbuf,v427:mutbuf,v428:mutbuf,v430:u64,v433:u64,v434:u64)
  v436:u64 = const() {"value":7}
  v437:bool = compare.eq(v434,v436)
  branch v437 b32(v426,v427,v428,v430,v433) b34(v426,v427,v428,v430,v433)
block b32(v438:readbuf,v439:mutbuf,v440:mutbuf,v442:u64,v445:u64)
  v458:u64 = const() {"value":2}
  v459:u64 = const() {"value":49289}
  v460:u64 = call(v440,v458,v459) {"function":"f80"}
  jump b34(v438,v439,v440,v442,v445)
block b34(v461:readbuf,v462:mutbuf,v463:mutbuf,v465:u64,v468:u64)
  v471:u64 = call(v463,v468,v465) {"function":"f78"}
  v472:u64 = const() {"value":1}
  ret(v472)
end
fn f82(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":5}
  v3:u64 = const() {"value":500152823651}
  v4:u64 = const() {"value":0}
  v5:u64 = call(v0,v1,v2,v3,v4,v4) {"function":"f20"}
  v6:bool = compare.ne(v5,v4)
  branch v6 b1(v0) b2(v0,v1)
block b1(v7:mutbuf)
  v11:u64 = const() {"value":1}
  ret(v11)
block b2(v9:mutbuf,v10:u64)
  v12:u64 = const() {"value":12}
  v13:u64 = const() {"value":3342907191969738345}
  v14:u64 = const() {"value":1885434487}
  v15:u64 = const() {"value":0}
  v16:u64 = call(v9,v10,v12,v13,v14,v15) {"function":"f20"}
  v17:bool = compare.ne(v16,v15)
  branch v17 b3(v9) b4(v9,v10)
block b3(v18:mutbuf)
  v22:u64 = const() {"value":2}
  ret(v22)
block b4(v20:mutbuf,v21:u64)
  v23:u64 = const() {"value":12}
  v24:u64 = const() {"value":3342363011023400553}
  v25:u64 = const() {"value":1885434487}
  v26:u64 = const() {"value":0}
  v27:u64 = call(v20,v21,v23,v24,v25,v26) {"function":"f20"}
  v28:bool = compare.ne(v27,v26)
  branch v28 b5(v20) b6(v20,v21)
block b5(v29:mutbuf)
  v33:u64 = const() {"value":3}
  ret(v33)
block b6(v31:mutbuf,v32:u64)
  v34:u64 = const() {"value":12}
  v35:u64 = const() {"value":3345177735020703337}
  v36:u64 = const() {"value":1885434487}
  v37:u64 = const() {"value":0}
  v38:u64 = call(v31,v32,v34,v35,v36,v37) {"function":"f20"}
  v39:bool = compare.ne(v38,v37)
  branch v39 b7(v31) b8(v31,v32)
block b7(v40:mutbuf)
  v44:u64 = const() {"value":4}
  ret(v44)
block b8(v42:mutbuf,v43:u64)
  v45:u64 = const() {"value":7}
  v46:u64 = const() {"value":28268861341329762}
  v47:u64 = const() {"value":0}
  v48:u64 = call(v42,v43,v45,v46,v47,v47) {"function":"f20"}
  v49:bool = compare.ne(v48,v47)
  branch v49 b9(v42) b10(v42,v43)
block b9(v50:mutbuf)
  v54:u64 = const() {"value":5}
  ret(v54)
block b10(v52:mutbuf,v53:u64)
  v55:u64 = const() {"value":6}
  v56:u64 = const() {"value":125821846317410}
  v57:u64 = const() {"value":0}
  v58:u64 = call(v52,v53,v55,v56,v57,v57) {"function":"f20"}
  v59:bool = compare.ne(v58,v57)
  branch v59 b11(v52) b12(v52,v53)
block b11(v60:mutbuf)
  v64:u64 = const() {"value":6}
  ret(v64)
block b12(v62:mutbuf,v63:u64)
  v65:u64 = const() {"value":7}
  v66:u64 = const() {"value":32210709311154530}
  v67:u64 = const() {"value":0}
  v68:u64 = call(v62,v63,v65,v66,v67,v67) {"function":"f20"}
  v69:bool = compare.ne(v68,v67)
  branch v69 b13(v62) b14(v62,v63)
block b13(v70:mutbuf)
  v74:u64 = const() {"value":7}
  ret(v74)
block b14(v72:mutbuf,v73:u64)
  v75:u64 = const() {"value":7}
  v76:u64 = const() {"value":32773616314902882}
  v77:u64 = const() {"value":0}
  v78:u64 = call(v72,v73,v75,v76,v77,v77) {"function":"f20"}
  v79:bool = compare.ne(v78,v77)
  branch v79 b15(v72) b16(v72,v73)
block b15(v80:mutbuf)
  v84:u64 = const() {"value":8}
  ret(v84)
block b16(v82:mutbuf,v83:u64)
  v85:u64 = const() {"value":8}
  v86:u64 = const() {"value":7236828503246597986}
  v87:u64 = const() {"value":0}
  v88:u64 = call(v82,v83,v85,v86,v87,v87) {"function":"f20"}
  v89:bool = compare.ne(v88,v87)
  branch v89 b17(v82) b18(v82,v83)
block b17(v90:mutbuf)
  v94:u64 = const() {"value":9}
  ret(v94)
block b18(v92:mutbuf,v93:u64)
  v95:u64 = const() {"value":7}
  v96:u64 = const() {"value":32210392523435874}
  v97:u64 = const() {"value":0}
  v98:u64 = call(v92,v93,v95,v96,v97,v97) {"function":"f20"}
  v99:bool = compare.ne(v98,v97)
  branch v99 b19(v92) b20(v92,v93)
block b19(v100:mutbuf)
  v104:u64 = const() {"value":10}
  ret(v104)
block b20(v102:mutbuf,v103:u64)
  v105:u64 = const() {"value":8}
  v106:u64 = const() {"value":8390045776481316706}
  v107:u64 = const() {"value":0}
  v108:u64 = call(v102,v103,v105,v106,v107,v107) {"function":"f20"}
  v109:bool = compare.ne(v108,v107)
  branch v109 b21(v102) b22(v102,v103)
block b21(v110:mutbuf)
  v114:u64 = const() {"value":11}
  ret(v114)
block b22(v112:mutbuf,v113:u64)
  v115:u64 = const() {"value":10}
  v116:u64 = const() {"value":3343204061216075619}
  v117:u64 = const() {"value":29029}
  v118:u64 = const() {"value":0}
  v119:u64 = call(v112,v113,v115,v116,v117,v118) {"function":"f20"}
  v120:bool = compare.ne(v119,v118)
  branch v120 b23(v112) b24(v112,v113)
block b23(v121:mutbuf)
  v125:u64 = const() {"value":12}
  ret(v125)
block b24(v123:mutbuf,v124:u64)
  v126:u64 = const() {"value":10}
  v127:u64 = const() {"value":3343204061216075619}
  v128:u64 = const() {"value":25966}
  v129:u64 = const() {"value":0}
  v130:u64 = call(v123,v124,v126,v127,v128,v129) {"function":"f20"}
  v131:bool = compare.ne(v130,v129)
  branch v131 b25(v123) b26(v123,v124)
block b25(v132:mutbuf)
  v136:u64 = const() {"value":13}
  ret(v136)
block b26(v134:mutbuf,v135:u64)
  v137:u64 = const() {"value":10}
  v138:u64 = const() {"value":3343204061216075619}
  v139:u64 = const() {"value":29804}
  v140:u64 = const() {"value":0}
  v141:u64 = call(v134,v135,v137,v138,v139,v140) {"function":"f20"}
  v142:bool = compare.ne(v141,v140)
  branch v142 b27(v134) b28(v134,v135)
block b27(v143:mutbuf)
  v147:u64 = const() {"value":14}
  ret(v147)
block b28(v145:mutbuf,v146:u64)
  v148:u64 = const() {"value":10}
  v149:u64 = const() {"value":3343204061216075619}
  v150:u64 = const() {"value":25964}
  v151:u64 = const() {"value":0}
  v152:u64 = call(v145,v146,v148,v149,v150,v151) {"function":"f20"}
  v153:bool = compare.ne(v152,v151)
  branch v153 b29(v145) b30(v145,v146)
block b29(v154:mutbuf)
  v158:u64 = const() {"value":15}
  ret(v158)
block b30(v156:mutbuf,v157:u64)
  v159:u64 = const() {"value":10}
  v160:u64 = const() {"value":3343204061216075619}
  v161:u64 = const() {"value":29799}
  v162:u64 = const() {"value":0}
  v163:u64 = call(v156,v157,v159,v160,v161,v162) {"function":"f20"}
  v164:bool = compare.ne(v163,v162)
  branch v164 b31(v156) b32(v156,v157)
block b31(v165:mutbuf)
  v169:u64 = const() {"value":16}
  ret(v169)
block b32(v167:mutbuf,v168:u64)
  v170:u64 = const() {"value":10}
  v171:u64 = const() {"value":3343204061216075619}
  v172:u64 = const() {"value":25959}
  v173:u64 = const() {"value":0}
  v174:u64 = call(v167,v168,v170,v171,v172,v173) {"function":"f20"}
  v175:bool = compare.ne(v174,v173)
  branch v175 b33(v167) b34(v167,v168)
block b33(v176:mutbuf)
  v180:u64 = const() {"value":17}
  ret(v180)
block b34(v178:mutbuf,v179:u64)
  v181:u64 = const() {"value":6}
  v182:u64 = const() {"value":127970252186995}
  v183:u64 = const() {"value":0}
  v184:u64 = call(v178,v179,v181,v182,v183,v183) {"function":"f20"}
  v185:bool = compare.ne(v184,v183)
  branch v185 b35(v178) b36(v178,v179)
block b35(v186:mutbuf)
  v190:u64 = const() {"value":18}
  ret(v190)
block b36(v188:mutbuf,v189:u64)
  v191:u64 = const() {"value":8}
  v192:u64 = const() {"value":8391157609330404969}
  v193:u64 = const() {"value":0}
  v194:u64 = call(v188,v189,v191,v192,v193,v193) {"function":"f20"}
  v195:bool = compare.ne(v194,v193)
  v196:u64 = const() {"value":19}
  v197:u64 = select(v195,v196,v193)
  ret(v197)
end
fn f83(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":2}
  v3:bool = compare.eq(v1,v2)
  branch v3 b1(v0) b2(v0,v1)
block b1(v4:mutbuf)
  v8:u64 = const() {"value":3}
  v9:u64 = const() {"value":13107528}
  v10:u64 = call(v4,v8,v9) {"function":"f80"}
  v11:u64 = const() {"value":0}
  ret(v11)
block b2(v6:mutbuf,v7:u64)
  v12:u64 = const() {"value":3}
  v13:bool = compare.eq(v7,v12)
  branch v13 b3(v6) b4(v6,v7)
block b3(v14:mutbuf)
  v18:u64 = const() {"value":3}
  v19:u64 = const() {"value":13117768}
  v20:u64 = call(v14,v18,v19) {"function":"f80"}
  v21:u64 = const() {"value":0}
  ret(v21)
block b4(v16:mutbuf,v17:u64)
  v22:u64 = const() {"value":4}
  v23:bool = compare.eq(v17,v22)
  branch v23 b5(v16) b6(v16,v17)
block b5(v24:mutbuf)
  v28:u64 = const() {"value":4}
  v29:u64 = const() {"value":3249475400}
  v30:u64 = call(v24,v28,v29) {"function":"f80"}
  v31:u64 = const() {"value":0}
  ret(v31)
block b6(v26:mutbuf,v27:u64)
  v32:u64 = const() {"value":5}
  v33:bool = compare.eq(v27,v32)
  branch v33 b7(v26) b8(v26,v27)
block b7(v34:mutbuf)
  v38:u64 = const() {"value":3}
  v39:u64 = const() {"value":13115720}
  v40:u64 = call(v34,v38,v39) {"function":"f80"}
  v41:u64 = const() {"value":0}
  ret(v41)
block b8(v36:mutbuf,v37:u64)
  v42:u64 = const() {"value":6}
  v43:bool = compare.eq(v37,v42)
  branch v43 b9(v36) b10(v36,v37)
block b9(v44:mutbuf)
  v48:u64 = const() {"value":3}
  v49:u64 = const() {"value":13109576}
  v50:u64 = call(v44,v48,v49) {"function":"f80"}
  v51:u64 = const() {"value":0}
  ret(v51)
block b10(v46:mutbuf,v47:u64)
  v52:u64 = const() {"value":7}
  v53:bool = compare.eq(v47,v52)
  branch v53 b11(v46) b12(v46,v47)
block b11(v54:mutbuf)
  v58:u64 = const() {"value":3}
  v59:u64 = const() {"value":13119816}
  v60:u64 = call(v54,v58,v59) {"function":"f80"}
  v61:u64 = const() {"value":0}
  ret(v61)
block b12(v56:mutbuf,v57:u64)
  v62:u64 = const() {"value":8}
  v63:bool = compare.eq(v57,v62)
  branch v63 b13(v56) b14(v56,v57)
block b13(v64:mutbuf)
  v68:u64 = const() {"value":3}
  v69:u64 = const() {"value":13694792}
  v70:u64 = call(v64,v68,v69) {"function":"f80"}
  v71:u64 = const() {"value":0}
  ret(v71)
block b14(v66:mutbuf,v67:u64)
  v72:u64 = const() {"value":9}
  v73:bool = compare.eq(v67,v72)
  branch v73 b15(v66) b16(v66,v67)
block b15(v74:mutbuf)
  v78:u64 = const() {"value":3}
  v79:u64 = const() {"value":13115720}
  v80:u64 = call(v74,v78,v79) {"function":"f80"}
  v81:u64 = const() {"value":0}
  ret(v81)
block b16(v76:mutbuf,v77:u64)
  v82:u64 = const() {"value":10}
  v83:bool = compare.eq(v77,v82)
  branch v83 b17(v76) b18(v76,v77)
block b17(v84:mutbuf)
  v88:u64 = const() {"value":3}
  v89:u64 = const() {"value":13109576}
  v90:u64 = call(v84,v88,v89) {"function":"f80"}
  v91:u64 = const() {"value":0}
  ret(v91)
block b18(v86:mutbuf,v87:u64)
  v92:u64 = const() {"value":11}
  v93:bool = compare.eq(v87,v92)
  branch v93 b19(v86) b20(v86,v87)
block b19(v94:mutbuf)
  v98:u64 = const() {"value":3}
  v99:u64 = const() {"value":127107}
  v100:u64 = call(v94,v98,v99) {"function":"f80"}
  v101:u64 = const() {"value":0}
  ret(v101)
block b20(v96:mutbuf,v97:u64)
  v102:u64 = const() {"value":12}
  v103:bool = compare.eq(v97,v102)
  branch v103 b21(v96) b22(v96,v97)
block b21(v104:mutbuf)
  v108:u64 = const() {"value":8}
  v109:u64 = const() {"value":13118915981706017096}
  v110:u64 = call(v104,v108,v109) {"function":"f80"}
  v111:u64 = const() {"value":1}
  v112:u64 = const() {"value":192}
  v113:u64 = call(v104,v111,v112) {"function":"f80"}
  v114:u64 = const() {"value":0}
  ret(v114)
block b22(v106:mutbuf,v107:u64)
  v115:u64 = const() {"value":13}
  v116:bool = compare.eq(v107,v115)
  branch v116 b23(v106) b24(v106,v107)
block b23(v117:mutbuf)
  v121:u64 = const() {"value":8}
  v122:u64 = const() {"value":13118915986000984392}
  v123:u64 = call(v117,v121,v122) {"function":"f80"}
  v124:u64 = const() {"value":1}
  v125:u64 = const() {"value":192}
  v126:u64 = call(v117,v124,v125) {"function":"f80"}
  v127:u64 = const() {"value":0}
  ret(v127)
block b24(v119:mutbuf,v120:u64)
  v128:u64 = const() {"value":14}
  v129:bool = compare.eq(v120,v128)
  branch v129 b25(v119) b26(v119,v120)
block b25(v130:mutbuf)
  v134:u64 = const() {"value":8}
  v135:u64 = const() {"value":13118915973116082504}
  v136:u64 = call(v130,v134,v135) {"function":"f80"}
  v137:u64 = const() {"value":1}
  v138:u64 = const() {"value":192}
  v139:u64 = call(v130,v137,v138) {"function":"f80"}
  v140:u64 = const() {"value":0}
  ret(v140)
block b26(v132:mutbuf,v133:u64)
  v141:u64 = const() {"value":15}
  v142:bool = compare.eq(v133,v141)
  branch v142 b27(v132) b28(v132,v133)
block b27(v143:mutbuf)
  v147:u64 = const() {"value":8}
  v148:u64 = const() {"value":13118915990295951688}
  v149:u64 = call(v143,v147,v148) {"function":"f80"}
  v150:u64 = const() {"value":1}
  v151:u64 = const() {"value":192}
  v152:u64 = call(v143,v150,v151) {"function":"f80"}
  v153:u64 = const() {"value":0}
  ret(v153)
block b28(v145:mutbuf,v146:u64)
  v154:u64 = const() {"value":16}
  v155:bool = compare.eq(v146,v154)
  branch v155 b29(v145) b30(v145,v146)
block b29(v156:mutbuf)
  v160:u64 = const() {"value":8}
  v161:u64 = const() {"value":13118915994590918984}
  v162:u64 = call(v156,v160,v161) {"function":"f80"}
  v163:u64 = const() {"value":1}
  v164:u64 = const() {"value":192}
  v165:u64 = call(v156,v163,v164) {"function":"f80"}
  v166:u64 = const() {"value":0}
  ret(v166)
block b30(v158:mutbuf,v159:u64)
  v167:u64 = const() {"value":17}
  v168:bool = compare.eq(v159,v167)
  branch v168 b31(v158) b32(v158,v159)
block b31(v169:mutbuf)
  v173:u64 = const() {"value":8}
  v174:u64 = const() {"value":13118915977411049800}
  v175:u64 = call(v169,v173,v174) {"function":"f80"}
  v176:u64 = const() {"value":1}
  v177:u64 = const() {"value":192}
  v178:u64 = call(v169,v176,v177) {"function":"f80"}
  v179:u64 = const() {"value":0}
  ret(v179)
block b32(v171:mutbuf,v172:u64)
  v180:u64 = const() {"value":18}
  v181:bool = compare.eq(v172,v180)
  branch v181 b33(v171) b34(v171)
block b33(v182:mutbuf)
  v186:u64 = const() {"value":8}
  v187:u64 = const() {"value":5247050972810741064}
  v188:u64 = call(v182,v186,v187) {"function":"f80"}
  v189:u64 = const() {"value":2}
  v190:u64 = const() {"value":53385}
  v191:u64 = call(v182,v189,v190) {"function":"f80"}
  v192:u64 = const() {"value":0}
  ret(v192)
block b34(v184:mutbuf)
  v193:u64 = const() {"value":7340040}
  v194:u64 = const() {"value":1}
  v195:u64 = call(v184,v193,v194) {"function":"f41"}
  v196:u64 = const() {"value":0}
  ret(v196)
end
fn f84(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":0}
  v5:u64 = const() {"value":64}
  v6:u64 = const() {"value":56}
  v7:u64 = int.mul.wrap(v2,v6)
  v8:u64 = int.add.wrap(v5,v7)
  v9:u64 = const() {"value":24}
  v10:u64 = int.add.wrap(v8,v9)
  v11:u64 = call(v1,v10) {"function":"f40"}
  jump b1(v0,v1,v2,v3,v4,v11)
block b1(v12:mutbuf,v13:mutbuf,v14:u64,v15:u64,v16:u64,v17:u64)
  v18:u64 = call(v13,v14) {"function":"f15"}
  v19:bool = compare.lt(v16,v18)
  branch v19 b2(v12,v13,v14,v15,v16,v17) b3(v12,v13)
block b2(v20:mutbuf,v21:mutbuf,v22:u64,v23:u64,v24:u64,v25:u64)
  v32:u64 = int.add.wrap(v23,v24)
  v33:u64 = int.add.wrap(v25,v24)
  v34:usize = int.cast(v33) {"mode":"wrap"}
  v35:u8 = buffer.load(v21,v34)
  v36:u64 = int.cast(v35) {"mode":"wrap"}
  v37:usize = int.cast(v32) {"mode":"wrap"}
  v38:u8 = int.cast(v36) {"mode":"wrap"}
  _ = buffer.store(v20,v37,v38)
  v39:u64 = const() {"value":1}
  v40:u64 = int.add.wrap(v24,v39)
  jump b1(v20,v21,v22,v23,v40,v25)
block b3(v26:mutbuf,v27:mutbuf)
  v41:u64 = const() {"value":0}
  ret(v41)
end
fn f85(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":64}
  v5:u64 = int.add.wrap(v4,v3)
  v6:u64 = const() {"value":7}
  v7:u64 = int.add.wrap(v5,v6)
  v8:u64 = const() {"value":18446744073709551608}
  v9:u64 = bit.and(v7,v8)
  v10:u64 = const() {"value":24}
  v11:u64 = const() {"value":1}
  v12:u64 = call(v1,v2) {"function":"f15"}
  v13:u64 = int.add.wrap(v11,v12)
  v14:u64 = int.mul.wrap(v10,v13)
  v15:u64 = int.add.wrap(v9,v14)
  v16:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v9,v14,v15,v11,v16)
block b1(v17:mutbuf,v18:mutbuf,v19:u64,v20:u64,v21:u64,v22:u64,v23:u64,v24:u64,v25:u64)
  v26:u64 = call(v18,v19) {"function":"f15"}
  v27:bool = compare.lt(v25,v26)
  branch v27 b2(v17,v18,v19,v20,v21,v22,v23,v24,v25) b3(v17,v18,v20,v21,v22,v23,v24)
block b2(v28:mutbuf,v29:mutbuf,v30:u64,v31:u64,v32:u64,v33:u64,v34:u64,v35:u64,v36:u64)
  v46:u64 = call(v29,v30,v36) {"function":"f56"}
  v47:u64 = const() {"value":24}
  v48:u64 = const() {"value":1}
  v49:u64 = int.add.wrap(v36,v48)
  v50:u64 = int.mul.wrap(v47,v49)
  v51:u64 = int.add.wrap(v32,v50)
  v52:u64 = const() {"value":7340048}
  v53:u64 = const() {"value":8}
  v54:u64 = int.mul.wrap(v36,v53)
  v55:u64 = int.add.wrap(v52,v54)
  v56:u64 = call(v28,v55) {"function":"f40"}
  v57:u64 = int.add.wrap(v55,v53)
  v58:u64 = call(v28,v57) {"function":"f40"}
  v59:u64 = const() {"value":18}
  v60:u64 = const() {"value":32}
  v61:u64 = int.shl.checked(v59,v60)
  v62:u64 = bit.or(v35,v61)
  v63:u64 = const() {"value":48}
  v64:u64 = int.shl.checked(v48,v63)
  v65:u64 = bit.or(v62,v64)
  v66:usize = int.cast(v51) {"mode":"wrap"}
  _ = buffer.store.u64.le(v28,v66,v65)
  v67:u64 = int.add.wrap(v51,v53)
  v68:usize = int.cast(v67) {"mode":"wrap"}
  _ = buffer.store.u64.le(v28,v68,v56)
  v69:u64 = const() {"value":16}
  v70:u64 = int.add.wrap(v51,v69)
  v71:u64 = int.sub.wrap(v58,v56)
  v72:usize = int.cast(v70) {"mode":"wrap"}
  _ = buffer.store.u64.le(v28,v72,v71)
  v73:u64 = int.add.wrap(v34,v35)
  v74:u64 = call(v28,v29,v46,v73) {"function":"f84"}
  v75:u64 = call(v29,v46) {"function":"f15"}
  v76:u64 = int.add.wrap(v35,v75)
  v77:u64 = int.add.wrap(v76,v48)
  jump b1(v28,v29,v30,v31,v32,v33,v34,v77,v49)
block b3(v37:mutbuf,v38:mutbuf,v40:u64,v41:u64,v42:u64,v43:u64,v44:u64)
  v78:u64 = int.add.wrap(v43,v44)
  v79:u64 = call(v37,v78) {"function":"f87"}
  v80:u64 = const() {"value":60}
  v81:u64 = int.add.wrap(v78,v80)
  v82:u64 = const() {"value":7}
  v83:u64 = int.add.wrap(v81,v82)
  v84:u64 = const() {"value":18446744073709551608}
  v85:u64 = bit.and(v83,v84)
  v86:u64 = const() {"value":0}
  v87:u64 = const() {"value":282584257676671}
  v88:usize = int.cast(v86) {"mode":"wrap"}
  _ = buffer.store.u64.le(v37,v88,v87)
  v89:u64 = const() {"value":16}
  v90:u64 = const() {"value":1}
  v91:u64 = const() {"value":62}
  v92:u64 = int.shl.checked(v91,v89)
  v93:u64 = bit.or(v90,v92)
  v94:u64 = const() {"value":32}
  v95:u64 = int.shl.checked(v90,v94)
  v96:u64 = bit.or(v93,v95)
  v97:usize = int.cast(v89) {"mode":"wrap"}
  _ = buffer.store.u64.le(v37,v97,v96)
  v98:u64 = const() {"value":40}
  v99:usize = int.cast(v98) {"mode":"wrap"}
  _ = buffer.store.u64.le(v37,v99,v85)
  v100:u64 = const() {"value":48}
  v101:u64 = const() {"value":64}
  v102:u64 = int.shl.checked(v101,v94)
  v103:usize = int.cast(v100) {"mode":"wrap"}
  _ = buffer.store.u64.le(v37,v103,v102)
  v104:u64 = const() {"value":56}
  v105:u64 = int.shl.checked(v101,v89)
  v106:u64 = int.shl.checked(v82,v94)
  v107:u64 = bit.or(v105,v106)
  v108:u64 = const() {"value":5}
  v109:u64 = int.shl.checked(v108,v100)
  v110:u64 = bit.or(v107,v109)
  v111:usize = int.cast(v104) {"mode":"wrap"}
  _ = buffer.store.u64.le(v37,v111,v110)
  v112:u64 = const() {"value":6}
  v113:u64 = call(v37,v85,v90,v90,v90,v112,v101,v40,v86,v89,v86) {"function":"f86"}
  v114:u64 = const() {"value":2}
  v115:u64 = const() {"value":4}
  v116:u64 = const() {"value":3}
  v117:u64 = int.shl.checked(v90,v94)
  v118:u64 = bit.or(v116,v117)
  v119:u64 = const() {"value":8}
  v120:u64 = const() {"value":24}
  v121:u64 = call(v37,v85,v114,v82,v115,v86,v41,v86,v118,v119,v120) {"function":"f86"}
  v122:u64 = const() {"value":18}
  v123:u64 = int.shl.checked(v90,v94)
  v124:u64 = bit.or(v115,v123)
  v125:u64 = call(v37,v85,v116,v122,v114,v86,v41,v42,v124,v119,v120) {"function":"f86"}
  v126:u64 = const() {"value":26}
  v127:u64 = call(v37,v85,v115,v126,v116,v86,v43,v44,v86,v90,v86) {"function":"f86"}
  v128:u64 = const() {"value":34}
  v129:u64 = call(v37,v85,v108,v128,v116,v86,v78,v80,v86,v90,v86) {"function":"f86"}
  v130:u64 = const() {"value":44}
  v131:u64 = call(v37,v85,v112,v130,v90,v86,v81,v86,v86,v90,v86) {"function":"f86"}
  v132:u64 = const() {"value":448}
  v133:u64 = int.add.wrap(v85,v132)
  v134:u32 = int.cast(v133) {"mode":"wrap"}
  ret(v134)
end
fn f86(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64,v8:u64,v9:u64,v10:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64,v8:u64,v9:u64,v10:u64)
  v11:u64 = const() {"value":64}
  v12:u64 = int.mul.wrap(v2,v11)
  v13:u64 = int.add.wrap(v1,v12)
  v14:u64 = const() {"value":32}
  v15:u64 = int.shl.checked(v4,v14)
  v16:u64 = bit.or(v3,v15)
  v17:usize = int.cast(v13) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v17,v16)
  v18:u64 = const() {"value":8}
  v19:u64 = int.add.wrap(v13,v18)
  v20:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v20,v5)
  v21:u64 = const() {"value":24}
  v22:u64 = int.add.wrap(v13,v21)
  v23:usize = int.cast(v22) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v23,v6)
  v24:u64 = int.add.wrap(v13,v14)
  v25:usize = int.cast(v24) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v25,v7)
  v26:u64 = const() {"value":40}
  v27:u64 = int.add.wrap(v13,v26)
  v28:usize = int.cast(v27) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v28,v8)
  v29:u64 = const() {"value":48}
  v30:u64 = int.add.wrap(v13,v29)
  v31:usize = int.cast(v30) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v31,v9)
  v32:u64 = const() {"value":56}
  v33:u64 = int.add.wrap(v13,v32)
  v34:usize = int.cast(v33) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v34,v10)
  v35:u64 = const() {"value":0}
  ret(v35)
end
fn f87(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = const() {"value":3314777386191695360}
  v5:usize = int.cast(v3) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v5,v4)
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v1,v6)
  v8:u64 = const() {"value":8675467999750940018}
  v9:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v9,v8)
  v10:u64 = const() {"value":16}
  v11:u64 = int.add.wrap(v1,v10)
  v12:u64 = const() {"value":7022358087368310900}
  v13:usize = int.cast(v11) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v13,v12)
  v14:u64 = const() {"value":24}
  v15:u64 = int.add.wrap(v1,v14)
  v16:u64 = const() {"value":7022363563451613282}
  v17:usize = int.cast(v15) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v17,v16)
  v18:u64 = const() {"value":32}
  v19:u64 = int.add.wrap(v1,v18)
  v20:u64 = const() {"value":8247343710068408418}
  v21:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v21,v20)
  v22:u64 = const() {"value":40}
  v23:u64 = int.add.wrap(v1,v22)
  v24:u64 = const() {"value":8390045774668521844}
  v25:usize = int.cast(v23) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v25,v24)
  v26:u64 = const() {"value":48}
  v27:u64 = int.add.wrap(v1,v26)
  v28:u64 = const() {"value":8391100375130123877}
  v29:usize = int.cast(v27) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v29,v28)
  v30:u64 = const() {"value":56}
  v31:u64 = int.add.wrap(v1,v30)
  v32:u64 = const() {"value":7037793}
  v33:usize = int.cast(v31) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v33,v32)
  ret(v2)
end
