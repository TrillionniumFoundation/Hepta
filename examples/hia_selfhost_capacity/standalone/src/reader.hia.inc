fn r0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v2)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":128}
  v6:bool = compare.lt(v4,v5)
  branch v6 b2(v0,v1,v2,v6) b1(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v15:usize = buffer.len(v8)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":128}
  v18:bool = compare.lt(v16,v17)
  jump b2(v7,v8,v9,v18)
block b2(v11:readbuf,v12:mutbuf,v13:mutbuf,v14:bool)
  branch v14 b3(v11,v12,v13) b4(v11,v12,v13)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf)
  v25:u64 = const() {"value":4294967293}
  v26:u32 = int.cast(v25) {"mode":"wrap"}
  ret(v26)
block b4(v22:readbuf,v23:mutbuf,v24:mutbuf)
  v27:u64 = const() {"value":40}
  v28:u64 = call(v24,v27) {"function":"qmodulef0_f20"}
  v29:u64 = const() {"value":0}
  v30:bool = compare.ne(v28,v29)
  branch v30 b5(v22,v23,v24) b6(v22,v23,v24)
block b5(v31:readbuf,v32:mutbuf,v33:mutbuf)
  v37:u64 = const() {"value":4294967291}
  v38:u32 = int.cast(v37) {"mode":"wrap"}
  ret(v38)
block b6(v34:readbuf,v35:mutbuf,v36:mutbuf)
  v39:u64 = const() {"value":48}
  v40:u64 = call(v36,v39) {"function":"qmodulef0_f20"}
  v41:u64 = call(v35,v39,v40) {"function":"qmodulef0_f21"}
  v42:u64 = const() {"value":56}
  v43:u64 = call(v36,v42) {"function":"qmodulef0_f20"}
  v44:u64 = call(v35,v42,v43) {"function":"qmodulef0_f21"}
  v45:u32 = call(v34,v36,v35) {"function":"qmodulef0_f7"}
  v46:u64 = int.cast(v45) {"mode":"wrap"}
  v47:u64 = call(v46) {"function":"qmodulef0_f8"}
  v48:u64 = const() {"value":4294967292}
  v49:bool = compare.ge(v47,v48)
  branch v49 b7(v34,v35,v36,v47) b8(v34,v35,v36)
block b7(v50:readbuf,v51:mutbuf,v52:mutbuf,v53:u64)
  v58:u32 = int.cast(v53) {"mode":"wrap"}
  ret(v58)
block b8(v54:readbuf,v55:mutbuf,v56:mutbuf)
  v59:u64 = const() {"value":48}
  v60:u64 = const() {"value":0}
  v61:u64 = call(v56,v59,v60) {"function":"qmodulef0_f21"}
  v62:u64 = const() {"value":56}
  v63:u64 = call(v56,v62,v60) {"function":"qmodulef0_f21"}
  v64:u64 = const() {"value":1}
  v65:u64 = const() {"value":2}
  v66:u64 = bit.or(v64,v65)
  v67:u64 = const() {"value":4}
  v68:u64 = bit.or(v66,v67)
  v69:u64 = const() {"value":8}
  v70:u64 = call(v56,v60,v69) {"function":"moduler0_f12"}
  v71:u64 = const() {"value":18446744073709551615}
  v72:bool = compare.ne(v70,v71)
  branch v72 b9(v54,v55,v56,v68,v70) b15(v54,v55,v56,v68,v70)
block b9(v73:readbuf,v74:mutbuf,v75:mutbuf,v77:u64,v78:u64)
  v85:u64 = const() {"value":8}
  v86:u64 = bit.or(v77,v85)
  v87:u64 = call(v75,v78) {"function":"modulea0_f14"}
  v88:u64 = const() {"value":5}
  v89:bool = compare.ne(v87,v88)
  branch v89 b12(v73,v74,v75,v86,v78,v89) b11(v73,v74,v75,v86,v78)
block b11(v90:readbuf,v91:mutbuf,v92:mutbuf,v94:u64,v95:u64)
  v104:u64 = call(v92,v95) {"function":"modulea0_f15"}
  v105:u64 = const() {"value":256}
  v106:bool = compare.gt(v104,v105)
  jump b12(v90,v91,v92,v94,v95,v106)
block b12(v97:readbuf,v98:mutbuf,v99:mutbuf,v101:u64,v102:u64,v103:bool)
  branch v103 b13(v97,v98,v99) b15(v97,v98,v99,v101,v102)
block b13(v107:readbuf,v108:mutbuf,v109:mutbuf)
  v119:u64 = const() {"value":4294967291}
  v120:u32 = int.cast(v119) {"mode":"wrap"}
  ret(v120)
block b15(v121:readbuf,v122:mutbuf,v123:mutbuf,v125:u64,v126:u64)
  v127:u64 = const() {"value":0}
  v128:u64 = call(v123,v127,v125) {"function":"moduler0_f13"}
  v129:bool = compare.eq(v128,v127)
  branch v129 b16(v121,v122,v123) b17(v121,v122,v123,v126)
block b16(v130:readbuf,v131:mutbuf,v132:mutbuf)
  v142:u64 = const() {"value":4294967291}
  v143:u32 = int.cast(v142) {"mode":"wrap"}
  ret(v143)
block b17(v136:readbuf,v137:mutbuf,v138:mutbuf,v141:u64)
  v144:u64 = const() {"value":0}
  v145:u64 = const() {"value":1}
  v146:u64 = call(v138,v144,v145) {"function":"moduler0_f12"}
  v147:u64 = const() {"value":20}
  v148:u64 = const() {"value":7595371767660569960}
  v149:u64 = const() {"value":7021788497383009889}
  v150:u64 = const() {"value":913714797}
  v151:u64 = call(v138,v146,v147,v148,v149,v150) {"function":"modulea0_f20"}
  v152:bool = compare.eq(v151,v144)
  branch v152 b18(v136,v137,v138,v141,v146) b28(v136,v137,v138,v141,v146)
block b18(v153:readbuf,v154:mutbuf,v155:mutbuf,v158:u64,v159:u64)
  v167:u64 = const() {"value":20}
  v168:u64 = const() {"value":7595371767660569960}
  v169:u64 = const() {"value":7021788497383009889}
  v170:u64 = const() {"value":930492013}
  v171:u64 = call(v155,v159,v167,v168,v169,v170) {"function":"modulea0_f20"}
  v172:u64 = const() {"value":0}
  v173:bool = compare.eq(v171,v172)
  branch v173 b20(v153,v154,v155,v158,v159) b28(v153,v154,v155,v158,v159)
block b20(v174:readbuf,v175:mutbuf,v176:mutbuf,v179:u64,v180:u64)
  v188:u64 = const() {"value":20}
  v189:u64 = const() {"value":7595371767660569960}
  v190:u64 = const() {"value":7021788497383009889}
  v191:u64 = const() {"value":947269229}
  v192:u64 = call(v176,v180,v188,v189,v190,v191) {"function":"modulea0_f20"}
  v193:u64 = const() {"value":0}
  v194:bool = compare.eq(v192,v193)
  branch v194 b22(v174,v175,v176,v179,v180) b28(v174,v175,v176,v179,v180)
block b22(v195:readbuf,v196:mutbuf,v197:mutbuf,v200:u64,v201:u64)
  v209:u64 = const() {"value":20}
  v210:u64 = const() {"value":7595371767660569960}
  v211:u64 = const() {"value":7021788497383009889}
  v212:u64 = const() {"value":964046445}
  v213:u64 = call(v197,v201,v209,v210,v211,v212) {"function":"modulea0_f20"}
  v214:u64 = const() {"value":0}
  v215:bool = compare.eq(v213,v214)
  branch v215 b24(v195,v196,v197) b28(v195,v196,v197,v200,v201)
block b24(v216:readbuf,v217:mutbuf,v218:mutbuf)
  v230:u64 = const() {"value":4294967291}
  v231:u32 = int.cast(v230) {"mode":"wrap"}
  ret(v231)
block b28(v246:readbuf,v247:mutbuf,v248:mutbuf,v251:u64,v252:u64)
  v253:u64 = const() {"value":0}
  v254:u64 = const() {"value":2}
  v255:u64 = call(v248,v253,v254) {"function":"moduler0_f12"}
  v256:u64 = const() {"value":11}
  v257:u64 = const() {"value":3345456959416527208}
  v258:u64 = const() {"value":2109814}
  v259:u64 = call(v247,v248,v256,v257,v258,v253) {"function":"moduler0_f16"}
  v260:u64 = const() {"value":1}
  v261:u64 = call(v247,v248,v252,v260) {"function":"moduler0_f7"}
  v262:u64 = const() {"value":32}
  v263:u64 = call(v247,v248,v260,v262,v253,v253) {"function":"moduler0_f16"}
  v264:u64 = call(v247,v248,v255,v253) {"function":"moduler0_f7"}
  v265:u64 = const() {"value":10}
  v266:u64 = call(v247,v248,v260,v265,v253,v253) {"function":"moduler0_f16"}
  v267:u64 = const() {"value":18446744073709551615}
  v268:bool = compare.ne(v251,v267)
  branch v268 b29(v246,v247,v248,v251) b31(v246,v247,v248)
block b29(v269:readbuf,v270:mutbuf,v271:mutbuf,v274:u64)
  v285:u64 = const() {"value":8}
  v286:u64 = const() {"value":2914801418683578469}
  v287:u64 = const() {"value":0}
  v288:u64 = call(v270,v271,v285,v286,v287,v287) {"function":"moduler0_f16"}
  v289:u64 = call(v270,v271,v274,v287) {"function":"moduler0_f6"}
  v290:u64 = const() {"value":2}
  v291:u64 = const() {"value":2601}
  v292:u64 = call(v270,v271,v290,v291,v287,v287) {"function":"moduler0_f16"}
  jump b31(v269,v270,v271)
block b31(v293:readbuf,v294:mutbuf,v295:mutbuf)
  v301:u64 = const() {"value":0}
  v302:u64 = const() {"value":4}
  v303:u64 = call(v295,v301,v302) {"function":"moduler0_f12"}
  v304:u64 = call(v295,v303) {"function":"modulea0_f14"}
  v305:u64 = const() {"value":5}
  v306:bool = compare.ne(v304,v305)
  branch v306 b33(v293,v294,v295,v303,v306) b32(v293,v294,v295,v303)
block b32(v307:readbuf,v308:mutbuf,v309:mutbuf,v315:u64)
  v327:u64 = call(v309,v315) {"function":"modulea0_f15"}
  v328:u64 = const() {"value":0}
  v329:bool = compare.eq(v327,v328)
  jump b33(v307,v308,v309,v315,v329)
block b33(v317:readbuf,v318:mutbuf,v319:mutbuf,v325:u64,v326:bool)
  branch v326 b34(v317,v318,v319) b35(v317,v318,v319,v325)
block b34(v330:readbuf,v331:mutbuf,v332:mutbuf)
  v348:u64 = const() {"value":4294967291}
  v349:u32 = int.cast(v348) {"mode":"wrap"}
  ret(v349)
block b35(v339:readbuf,v340:mutbuf,v341:mutbuf,v347:u64)
  v350:u64 = call(v341,v347) {"function":"modulea0_f16"}
  jump b36(v339,v340,v341,v350)
block b36(v351:readbuf,v352:mutbuf,v353:mutbuf,v360:u64)
  v361:u64 = const() {"value":18446744073709551615}
  v362:bool = compare.ne(v360,v361)
  branch v362 b37(v351,v352,v353,v360) b38(v351,v352,v353)
block b37(v363:readbuf,v364:mutbuf,v365:mutbuf,v372:u64)
  v383:u64 = call(v363,v364,v365,v372) {"function":"moduler0_f1"}
  v384:u64 = call(v365,v372) {"function":"modulea0_f26"}
  jump b36(v363,v364,v365,v384)
block b38(v373:readbuf,v374:mutbuf,v375:mutbuf)
  v385:u64 = const() {"value":48}
  v386:u64 = call(v375,v385) {"function":"qmodulef0_f20"}
  v387:u64 = const() {"value":0}
  v388:bool = compare.ne(v386,v387)
  branch v388 b39(v373,v374,v375) b40(v373,v374,v375)
block b39(v389:readbuf,v390:mutbuf,v391:mutbuf)
  v409:u64 = const() {"value":48}
  v410:u64 = call(v391,v409) {"function":"qmodulef0_f20"}
  v411:u32 = int.cast(v410) {"mode":"wrap"}
  ret(v411)
block b40(v399:readbuf,v400:mutbuf,v401:mutbuf)
  v412:u64 = const() {"value":56}
  v413:u64 = call(v401,v412) {"function":"qmodulef0_f20"}
  v414:u32 = int.cast(v413) {"mode":"wrap"}
  ret(v414)
end
fn moduler0_f1(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":16}
  v5:u64 = const() {"value":32}
  v6:u64 = bit.or(v4,v5)
  v7:u64 = const() {"value":64}
  v8:u64 = bit.or(v6,v7)
  v9:u64 = const() {"value":128}
  v10:u64 = bit.or(v8,v9)
  v11:u64 = const() {"value":256}
  v12:u64 = bit.or(v10,v11)
  v13:u64 = const() {"value":512}
  v14:u64 = bit.or(v12,v13)
  v15:u64 = const() {"value":1024}
  v16:u64 = call(v2,v3,v15) {"function":"moduler0_f12"}
  v17:u64 = const() {"value":18446744073709551615}
  v18:bool = compare.ne(v16,v17)
  v19:u64 = bit.or(v14,v15)
  v20:u64 = select(v18,v19,v14)
  v21:u64 = call(v2,v3,v20) {"function":"moduler0_f13"}
  v22:u64 = const() {"value":0}
  v23:bool = compare.eq(v21,v22)
  branch v23 b1(v0,v1,v2) b2(v0,v1,v2,v3,v16)
block b1(v24:readbuf,v25:mutbuf,v26:mutbuf)
  v36:u64 = call(v26) {"function":"moduler0_f8"}
  ret(v36)
block b2(v30:readbuf,v31:mutbuf,v32:mutbuf,v33:u64,v35:u64)
  v37:u64 = const() {"value":3}
  v38:u64 = const() {"value":2125414}
  v39:u64 = const() {"value":0}
  v40:u64 = call(v31,v32,v37,v38,v39,v39) {"function":"moduler0_f16"}
  v41:u64 = const() {"value":16}
  v42:u64 = call(v32,v33,v41) {"function":"moduler0_f12"}
  v43:u64 = call(v31,v32,v42,v39) {"function":"moduler0_f7"}
  v44:u64 = const() {"value":1}
  v45:u64 = const() {"value":40}
  v46:u64 = call(v31,v32,v44,v45,v39,v39) {"function":"moduler0_f16"}
  v47:u64 = const() {"value":32}
  v48:u64 = call(v32,v33,v47) {"function":"moduler0_f12"}
  v49:u64 = call(v31,v32,v48,v39) {"function":"moduler0_f5"}
  v50:u64 = const() {"value":6}
  v51:u64 = const() {"value":44118947209257}
  v52:u64 = call(v31,v32,v50,v51,v39,v39) {"function":"moduler0_f16"}
  v53:u64 = const() {"value":64}
  v54:u64 = call(v32,v33,v53) {"function":"moduler0_f12"}
  v55:u64 = call(v31,v32,v54,v39) {"function":"moduler0_f6"}
  v56:u64 = const() {"value":10}
  v57:u64 = const() {"value":8386658421572968489}
  v58:u64 = const() {"value":10355}
  v59:u64 = call(v31,v32,v56,v57,v58,v39) {"function":"moduler0_f16"}
  v60:u64 = const() {"value":128}
  v61:u64 = call(v32,v33,v60) {"function":"moduler0_f12"}
  v62:u64 = call(v31,v32,v61,v39) {"function":"moduler0_f6"}
  v63:u64 = const() {"value":8}
  v64:u64 = const() {"value":2916488078093000745}
  v65:u64 = call(v31,v32,v63,v64,v39,v39) {"function":"moduler0_f16"}
  v66:u64 = const() {"value":256}
  v67:u64 = call(v32,v33,v66) {"function":"moduler0_f12"}
  v68:u64 = call(v31,v32,v67,v39) {"function":"moduler0_f7"}
  v69:u64 = const() {"value":41}
  v70:u64 = call(v31,v32,v44,v69,v39,v39) {"function":"moduler0_f16"}
  v71:u64 = const() {"value":18446744073709551615}
  v72:bool = compare.ne(v35,v71)
  branch v72 b3(v30,v31,v32,v33,v35) b7(v30,v31,v32,v33)
block b3(v73:readbuf,v74:mutbuf,v75:mutbuf,v76:u64,v78:u64)
  v85:u64 = call(v75,v78) {"function":"modulea0_f14"}
  v86:u64 = const() {"value":5}
  v87:bool = compare.ne(v85,v86)
  branch v87 b5(v73,v74,v75) b6(v73,v74,v75,v76,v78)
block b5(v88:readbuf,v89:mutbuf,v90:mutbuf)
  v100:u64 = call(v90) {"function":"moduler0_f8"}
  ret(v100)
block b6(v94:readbuf,v95:mutbuf,v96:mutbuf,v97:u64,v99:u64)
  v101:u64 = const() {"value":14}
  v102:u64 = const() {"value":6876559529830871584}
  v103:u64 = const() {"value":44476238229356}
  v104:u64 = const() {"value":0}
  v105:u64 = call(v95,v96,v101,v102,v103,v104) {"function":"moduler0_f16"}
  v106:u64 = call(v94,v95,v96,v99) {"function":"moduler0_f17"}
  v107:u64 = const() {"value":1}
  v108:u64 = const() {"value":41}
  v109:u64 = call(v95,v96,v107,v108,v104,v104) {"function":"moduler0_f16"}
  jump b7(v94,v95,v96,v97)
block b7(v110:readbuf,v111:mutbuf,v112:mutbuf,v113:u64)
  v116:u64 = const() {"value":1}
  v117:u64 = const() {"value":10}
  v118:u64 = const() {"value":0}
  v119:u64 = call(v111,v112,v116,v117,v118,v118) {"function":"moduler0_f16"}
  v120:u64 = const() {"value":512}
  v121:u64 = call(v112,v113,v120) {"function":"moduler0_f12"}
  v122:u64 = call(v112,v121) {"function":"modulea0_f14"}
  v123:u64 = const() {"value":5}
  v124:bool = compare.ne(v122,v123)
  branch v124 b9(v110,v111,v112,v121,v124) b8(v110,v111,v112,v121)
block b8(v125:readbuf,v126:mutbuf,v127:mutbuf,v131:u64)
  v141:u64 = call(v127,v131) {"function":"modulea0_f15"}
  v142:u64 = const() {"value":0}
  v143:bool = compare.eq(v141,v142)
  jump b9(v125,v126,v127,v131,v143)
block b9(v133:readbuf,v134:mutbuf,v135:mutbuf,v139:u64,v140:bool)
  branch v140 b10(v133,v134,v135) b11(v133,v134,v135,v139)
block b10(v144:readbuf,v145:mutbuf,v146:mutbuf)
  v158:u64 = call(v146) {"function":"moduler0_f8"}
  ret(v158)
block b11(v151:readbuf,v152:mutbuf,v153:mutbuf,v157:u64)
  v159:u64 = call(v153,v157) {"function":"modulea0_f16"}
  jump b12(v151,v152,v153,v159)
block b12(v160:readbuf,v161:mutbuf,v162:mutbuf,v167:u64)
  v168:u64 = const() {"value":18446744073709551615}
  v169:bool = compare.ne(v167,v168)
  branch v169 b13(v160,v161,v162,v167) b14(v160,v161,v162)
block b13(v170:readbuf,v171:mutbuf,v172:mutbuf,v177:u64)
  v186:u64 = call(v170,v171,v172,v177) {"function":"moduler0_f2"}
  v187:u64 = call(v172,v177) {"function":"modulea0_f26"}
  jump b12(v170,v171,v172,v187)
block b14(v178:readbuf,v179:mutbuf,v180:mutbuf)
  v188:u64 = const() {"value":4}
  v189:u64 = const() {"value":174354021}
  v190:u64 = const() {"value":0}
  v191:u64 = call(v179,v180,v188,v189,v190,v190) {"function":"moduler0_f16"}
  ret(v190)
end
fn moduler0_f2(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":2048}
  v5:u64 = const() {"value":32}
  v6:u64 = bit.or(v4,v5)
  v7:u64 = const() {"value":4096}
  v8:u64 = bit.or(v6,v7)
  v9:u64 = const() {"value":8192}
  v10:u64 = bit.or(v8,v9)
  v11:u64 = call(v2,v3,v10) {"function":"moduler0_f13"}
  v12:u64 = const() {"value":0}
  v13:bool = compare.eq(v11,v12)
  branch v13 b1(v0,v1,v2) b2(v0,v1,v2,v3)
block b1(v14:readbuf,v15:mutbuf,v16:mutbuf)
  v22:u64 = call(v16) {"function":"moduler0_f8"}
  ret(v22)
block b2(v18:readbuf,v19:mutbuf,v20:mutbuf,v21:u64)
  v23:u64 = const() {"value":6}
  v24:u64 = const() {"value":35645601836130}
  v25:u64 = const() {"value":0}
  v26:u64 = call(v19,v20,v23,v24,v25,v25) {"function":"moduler0_f16"}
  v27:u64 = const() {"value":2048}
  v28:u64 = call(v20,v21,v27) {"function":"moduler0_f12"}
  v29:u64 = call(v19,v20,v28,v25) {"function":"moduler0_f7"}
  v30:u64 = const() {"value":1}
  v31:u64 = const() {"value":40}
  v32:u64 = call(v19,v20,v30,v31,v25,v25) {"function":"moduler0_f16"}
  v33:u64 = const() {"value":32}
  v34:u64 = call(v20,v21,v33) {"function":"moduler0_f12"}
  v35:u64 = call(v19,v20,v34,v25) {"function":"moduler0_f5"}
  v36:u64 = const() {"value":2}
  v37:u64 = const() {"value":2601}
  v38:u64 = call(v19,v20,v36,v37,v25,v25) {"function":"moduler0_f16"}
  v39:u64 = const() {"value":4096}
  v40:u64 = call(v20,v21,v39) {"function":"moduler0_f12"}
  v41:u64 = call(v20,v40) {"function":"modulea0_f14"}
  v42:u64 = const() {"value":5}
  v43:bool = compare.ne(v41,v42)
  branch v43 b3(v18,v19,v20) b4(v18,v19,v20,v21,v40)
block b3(v44:readbuf,v45:mutbuf,v46:mutbuf)
  v54:u64 = call(v46) {"function":"moduler0_f8"}
  ret(v54)
block b4(v49:readbuf,v50:mutbuf,v51:mutbuf,v52:u64,v53:u64)
  v55:u64 = call(v51,v53) {"function":"modulea0_f16"}
  jump b5(v49,v50,v51,v52,v55)
block b5(v56:readbuf,v57:mutbuf,v58:mutbuf,v59:u64,v61:u64)
  v62:u64 = const() {"value":18446744073709551615}
  v63:bool = compare.ne(v61,v62)
  branch v63 b6(v56,v57,v58,v59,v61) b7(v56,v57,v58,v59)
block b6(v64:readbuf,v65:mutbuf,v66:mutbuf,v67:u64,v69:u64)
  v76:u64 = call(v64,v65,v66,v69) {"function":"moduler0_f3"}
  v77:u64 = call(v66,v69) {"function":"modulea0_f26"}
  jump b5(v64,v65,v66,v67,v77)
block b7(v70:readbuf,v71:mutbuf,v72:mutbuf,v73:u64)
  v78:u64 = const() {"value":2}
  v79:u64 = const() {"value":8224}
  v80:u64 = const() {"value":0}
  v81:u64 = call(v71,v72,v78,v79,v80,v80) {"function":"moduler0_f16"}
  v82:u64 = const() {"value":8192}
  v83:u64 = call(v72,v73,v82) {"function":"moduler0_f12"}
  v84:u64 = const() {"value":16384}
  v85:u64 = call(v72,v83,v84) {"function":"moduler0_f12"}
  v86:u64 = const() {"value":3}
  v87:u64 = const() {"value":7628146}
  v88:u64 = call(v72,v85,v86,v87,v80,v80) {"function":"modulea0_f20"}
  v89:u64 = const() {"value":1}
  v90:bool = compare.eq(v88,v89)
  branch v90 b8(v70,v71,v72,v83) b9(v70,v71,v72,v83,v85)
block b8(v91:readbuf,v92:mutbuf,v93:mutbuf,v97:u64)
  v107:u64 = const() {"value":16384}
  v108:u64 = const() {"value":262144}
  v109:u64 = bit.or(v107,v108)
  v110:u64 = call(v93,v97,v109) {"function":"moduler0_f13"}
  v111:u64 = const() {"value":0}
  v112:bool = compare.eq(v110,v111)
  branch v112 b10(v91,v92,v93) b11(v91,v92,v93,v97)
block b9(v99:readbuf,v100:mutbuf,v101:mutbuf,v105:u64,v106:u64)
  v140:u64 = const() {"value":4}
  v141:u64 = const() {"value":1886221674}
  v142:u64 = const() {"value":0}
  v143:u64 = call(v101,v106,v140,v141,v142,v142) {"function":"modulea0_f20"}
  v144:u64 = const() {"value":1}
  v145:bool = compare.eq(v143,v144)
  branch v145 b12(v99,v100,v101,v105) b13(v99,v100,v101,v105,v106)
block b10(v113:readbuf,v114:mutbuf,v115:mutbuf)
  v129:u64 = call(v115) {"function":"moduler0_f8"}
  ret(v129)
block b11(v121:readbuf,v122:mutbuf,v123:mutbuf,v127:u64)
  v130:u64 = const() {"value":4}
  v131:u64 = const() {"value":678716786}
  v132:u64 = const() {"value":0}
  v133:u64 = call(v122,v123,v130,v131,v132,v132) {"function":"moduler0_f16"}
  v134:u64 = const() {"value":262144}
  v135:u64 = call(v123,v127,v134) {"function":"moduler0_f12"}
  v136:u64 = call(v122,v123,v135,v132) {"function":"moduler0_f6"}
  v137:u64 = const() {"value":1}
  v138:u64 = const() {"value":41}
  v139:u64 = call(v122,v123,v137,v138,v132,v132) {"function":"moduler0_f16"}
  jump b30(v121,v122,v123)
block b12(v146:readbuf,v147:mutbuf,v148:mutbuf,v152:u64)
  v162:u64 = const() {"value":16384}
  v163:u64 = const() {"value":524288}
  v164:u64 = bit.or(v162,v163)
  v165:u64 = const() {"value":32768}
  v166:u64 = bit.or(v164,v165)
  v167:u64 = call(v148,v152,v166) {"function":"moduler0_f13"}
  v168:u64 = const() {"value":0}
  v169:bool = compare.eq(v167,v168)
  branch v169 b14(v146,v147,v148) b15(v146,v147,v148,v152)
block b13(v154:readbuf,v155:mutbuf,v156:mutbuf,v160:u64,v161:u64)
  v192:u64 = const() {"value":6}
  v193:u64 = const() {"value":114776262931042}
  v194:u64 = const() {"value":0}
  v195:u64 = call(v156,v161,v192,v193,v194,v194) {"function":"modulea0_f20"}
  v196:u64 = const() {"value":1}
  v197:bool = compare.eq(v195,v196)
  branch v197 b16(v154,v155,v156,v160) b17(v154,v155,v156,v160,v161)
block b14(v170:readbuf,v171:mutbuf,v172:mutbuf)
  v186:u64 = call(v172) {"function":"moduler0_f8"}
  ret(v186)
block b15(v178:readbuf,v179:mutbuf,v180:mutbuf,v184:u64)
  v187:u64 = const() {"value":5}
  v188:u64 = const() {"value":139325175146}
  v189:u64 = const() {"value":0}
  v190:u64 = call(v179,v180,v187,v188,v189,v189) {"function":"moduler0_f16"}
  v191:u64 = call(v179,v180,v184) {"function":"moduler0_f4"}
  jump b30(v178,v179,v180)
block b16(v198:readbuf,v199:mutbuf,v200:mutbuf,v204:u64)
  v214:u64 = const() {"value":16384}
  v215:u64 = const() {"value":1048576}
  v216:u64 = bit.or(v214,v215)
  v217:u64 = const() {"value":2097152}
  v218:u64 = bit.or(v216,v217)
  v219:u64 = const() {"value":4194304}
  v220:u64 = bit.or(v218,v219)
  v221:u64 = call(v200,v204,v220) {"function":"moduler0_f13"}
  v222:u64 = const() {"value":0}
  v223:bool = compare.eq(v221,v222)
  branch v223 b18(v198,v199,v200) b19(v198,v199,v200,v204)
block b17(v206:readbuf,v207:mutbuf,v208:mutbuf,v212:u64,v213:u64)
  v315:u64 = const() {"value":4}
  v316:u64 = const() {"value":1885434484}
  v317:u64 = const() {"value":0}
  v318:u64 = call(v208,v213,v315,v316,v317,v317) {"function":"modulea0_f20"}
  v319:u64 = const() {"value":1}
  v320:bool = compare.eq(v318,v319)
  branch v320 b24(v206,v207,v208,v212) b25(v206,v207,v208)
block b18(v224:readbuf,v225:mutbuf,v226:mutbuf)
  v240:u64 = call(v226) {"function":"moduler0_f8"}
  ret(v240)
block b19(v232:readbuf,v233:mutbuf,v234:mutbuf,v238:u64)
  v241:u64 = const() {"value":7}
  v242:u64 = const() {"value":9121975517672034}
  v243:u64 = const() {"value":0}
  v244:u64 = call(v233,v234,v241,v242,v243,v243) {"function":"moduler0_f16"}
  v245:u64 = const() {"value":1048576}
  v246:u64 = call(v234,v238,v245) {"function":"moduler0_f12"}
  v247:u64 = call(v233,v234,v246,v243) {"function":"moduler0_f7"}
  v248:u64 = const() {"value":1}
  v249:u64 = const() {"value":32}
  v250:u64 = call(v233,v234,v248,v249,v243,v243) {"function":"moduler0_f16"}
  v251:u64 = const() {"value":2097152}
  v252:u64 = call(v234,v238,v251) {"function":"moduler0_f12"}
  v253:u64 = const() {"value":4194304}
  v254:u64 = call(v234,v238,v253) {"function":"moduler0_f12"}
  v255:u64 = const() {"value":524288}
  v256:u64 = const() {"value":32768}
  v257:u64 = bit.or(v255,v256)
  v258:u64 = call(v234,v252,v257) {"function":"moduler0_f13"}
  v259:bool = compare.eq(v258,v243)
  branch v259 b21(v232,v233,v234,v252,v254,v259) b20(v232,v233,v234,v252,v254)
block b20(v260:readbuf,v261:mutbuf,v262:mutbuf,v268:u64,v269:u64)
  v282:u64 = const() {"value":524288}
  v283:u64 = const() {"value":32768}
  v284:u64 = bit.or(v282,v283)
  v285:u64 = call(v262,v269,v284) {"function":"moduler0_f13"}
  v286:u64 = const() {"value":0}
  v287:bool = compare.eq(v285,v286)
  jump b21(v260,v261,v262,v268,v269,v287)
block b21(v271:readbuf,v272:mutbuf,v273:mutbuf,v279:u64,v280:u64,v281:bool)
  branch v281 b22(v271,v272,v273) b23(v271,v272,v273,v279,v280)
block b22(v288:readbuf,v289:mutbuf,v290:mutbuf)
  v308:u64 = call(v290) {"function":"moduler0_f8"}
  ret(v308)
block b23(v298:readbuf,v299:mutbuf,v300:mutbuf,v306:u64,v307:u64)
  v309:u64 = call(v299,v300,v306) {"function":"moduler0_f4"}
  v310:u64 = const() {"value":1}
  v311:u64 = const() {"value":32}
  v312:u64 = const() {"value":0}
  v313:u64 = call(v299,v300,v310,v311,v312,v312) {"function":"moduler0_f16"}
  v314:u64 = call(v299,v300,v307) {"function":"moduler0_f4"}
  jump b30(v298,v299,v300)
block b24(v321:readbuf,v322:mutbuf,v323:mutbuf,v327:u64)
  v337:u64 = const() {"value":16384}
  v338:u64 = const() {"value":8388608}
  v339:u64 = bit.or(v337,v338)
  v340:u64 = call(v323,v327,v339) {"function":"moduler0_f13"}
  v341:u64 = const() {"value":0}
  v342:bool = compare.eq(v340,v341)
  branch v342 b26(v321,v322,v323) b27(v321,v322,v323,v327)
block b25(v329:readbuf,v330:mutbuf,v331:mutbuf)
  v367:u64 = call(v331) {"function":"moduler0_f8"}
  ret(v367)
block b26(v343:readbuf,v344:mutbuf,v345:mutbuf)
  v359:u64 = call(v345) {"function":"moduler0_f8"}
  ret(v359)
block b27(v351:readbuf,v352:mutbuf,v353:mutbuf,v357:u64)
  v360:u64 = const() {"value":5}
  v361:u64 = const() {"value":139324387956}
  v362:u64 = const() {"value":0}
  v363:u64 = call(v352,v353,v360,v361,v362,v362) {"function":"moduler0_f16"}
  v364:u64 = const() {"value":8388608}
  v365:u64 = call(v353,v357,v364) {"function":"moduler0_f12"}
  v366:u64 = call(v352,v353,v365,v362) {"function":"moduler0_f7"}
  jump b30(v351,v352,v353)
block b30(v384:readbuf,v385:mutbuf,v386:mutbuf)
  v392:u64 = const() {"value":1}
  v393:u64 = const() {"value":10}
  v394:u64 = const() {"value":0}
  v395:u64 = call(v385,v386,v392,v393,v394,v394) {"function":"moduler0_f16"}
  ret(v394)
end
fn moduler0_f3(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":16384}
  v5:u64 = const() {"value":32768}
  v6:u64 = bit.or(v4,v5)
  v7:u64 = const() {"value":65536}
  v8:u64 = bit.or(v6,v7)
  v9:u64 = const() {"value":131072}
  v10:u64 = bit.or(v8,v9)
  v11:u64 = call(v2,v3,v10) {"function":"moduler0_f13"}
  v12:u64 = const() {"value":0}
  v13:bool = compare.eq(v11,v12)
  branch v13 b1(v0,v1,v2) b2(v0,v1,v2,v3)
block b1(v14:readbuf,v15:mutbuf,v16:mutbuf)
  v22:u64 = call(v16) {"function":"moduler0_f8"}
  ret(v22)
block b2(v18:readbuf,v19:mutbuf,v20:mutbuf,v21:u64)
  v23:u64 = const() {"value":2}
  v24:u64 = const() {"value":8224}
  v25:u64 = const() {"value":0}
  v26:u64 = call(v19,v20,v23,v24,v25,v25) {"function":"moduler0_f16"}
  v27:u64 = const() {"value":65536}
  v28:u64 = call(v20,v21,v27) {"function":"moduler0_f12"}
  v29:u64 = const() {"value":1}
  v30:u64 = call(v19,v20,v28,v29) {"function":"moduler0_f5"}
  v31:u64 = const() {"value":3}
  v32:u64 = const() {"value":2112800}
  v33:u64 = call(v19,v20,v31,v32,v25,v25) {"function":"moduler0_f16"}
  v34:u64 = const() {"value":16384}
  v35:u64 = call(v20,v21,v34) {"function":"moduler0_f12"}
  v36:u64 = call(v19,v20,v35,v29) {"function":"moduler0_f7"}
  v37:u64 = const() {"value":40}
  v38:u64 = call(v19,v20,v29,v37,v25,v25) {"function":"moduler0_f16"}
  v39:u64 = const() {"value":32768}
  v40:u64 = call(v20,v21,v39) {"function":"moduler0_f12"}
  v41:u64 = call(v19,v20,v40,v25) {"function":"moduler0_f6"}
  v42:u64 = const() {"value":41}
  v43:u64 = call(v19,v20,v29,v42,v25,v25) {"function":"moduler0_f16"}
  v44:u64 = const() {"value":131072}
  v45:u64 = call(v20,v21,v44) {"function":"moduler0_f12"}
  v46:u64 = call(v20,v45) {"function":"modulea0_f14"}
  v47:u64 = const() {"value":6}
  v48:bool = compare.ne(v46,v47)
  branch v48 b3(v18,v19,v20) b4(v18,v19,v20,v45)
block b3(v49:readbuf,v50:mutbuf,v51:mutbuf)
  v59:u64 = call(v51) {"function":"moduler0_f8"}
  ret(v59)
block b4(v54:readbuf,v55:mutbuf,v56:mutbuf,v58:u64)
  v60:u64 = call(v56,v58) {"function":"modulea0_f15"}
  v61:u64 = const() {"value":0}
  v62:bool = compare.gt(v60,v61)
  branch v62 b5(v54,v55,v56,v58) b7(v54,v55,v56)
block b5(v63:readbuf,v64:mutbuf,v65:mutbuf,v67:u64)
  v73:u64 = const() {"value":1}
  v74:u64 = const() {"value":32}
  v75:u64 = const() {"value":0}
  v76:u64 = call(v64,v65,v73,v74,v75,v75) {"function":"moduler0_f16"}
  v77:u64 = call(v63,v64,v65,v67) {"function":"moduler0_f17"}
  jump b7(v63,v64,v65)
block b7(v78:readbuf,v79:mutbuf,v80:mutbuf)
  v83:u64 = const() {"value":1}
  v84:u64 = const() {"value":10}
  v85:u64 = const() {"value":0}
  v86:u64 = call(v79,v80,v83,v84,v85,v85) {"function":"moduler0_f16"}
  ret(v85)
end
fn moduler0_f4(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":524288}
  v4:u64 = call(v1,v2,v3) {"function":"moduler0_f12"}
  v5:u64 = const() {"value":0}
  v6:u64 = call(v0,v1,v4,v5) {"function":"moduler0_f7"}
  v7:u64 = const() {"value":1}
  v8:u64 = const() {"value":40}
  v9:u64 = call(v0,v1,v7,v8,v5,v5) {"function":"moduler0_f16"}
  v10:u64 = const() {"value":32768}
  v11:u64 = call(v1,v2,v10) {"function":"moduler0_f12"}
  v12:u64 = call(v0,v1,v11,v5) {"function":"moduler0_f6"}
  v13:u64 = const() {"value":41}
  v14:u64 = call(v0,v1,v7,v13,v5,v5) {"function":"moduler0_f16"}
  ret(v5)
end
fn moduler0_f5(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = call(v1,v2) {"function":"modulea0_f14"}
  v5:u64 = const() {"value":5}
  v6:bool = compare.ne(v4,v5)
  branch v6 b1(v0,v1) b2(v0,v1,v2,v3)
block b1(v7:mutbuf,v8:mutbuf)
  v15:u64 = call(v8) {"function":"moduler0_f8"}
  ret(v15)
block b2(v11:mutbuf,v12:mutbuf,v13:u64,v14:u64)
  v16:u64 = const() {"value":1}
  v17:bool = compare.eq(v14,v16)
  branch v17 b3(v11,v12,v13) b4(v11,v12,v13,v17)
block b3(v18:mutbuf,v19:mutbuf,v20:u64)
  v28:u64 = call(v19,v20) {"function":"modulea0_f15"}
  v29:u64 = const() {"value":0}
  v30:bool = compare.eq(v28,v29)
  jump b4(v18,v19,v20,v30)
block b4(v23:mutbuf,v24:mutbuf,v25:u64,v27:bool)
  branch v27 b5(v23,v24,v25) b7(v23,v24,v25)
block b5(v31:mutbuf,v32:mutbuf,v33:u64)
  v39:u64 = const() {"value":1}
  v40:u64 = const() {"value":95}
  v41:u64 = const() {"value":0}
  v42:u64 = call(v31,v32,v39,v40,v41,v41) {"function":"moduler0_f16"}
  jump b7(v31,v32,v33)
block b7(v43:mutbuf,v44:mutbuf,v45:u64)
  v47:u64 = call(v44,v45) {"function":"modulea0_f16"}
  jump b8(v43,v44,v47)
block b8(v48:mutbuf,v49:mutbuf,v52:u64)
  v53:u64 = const() {"value":18446744073709551615}
  v54:bool = compare.ne(v52,v53)
  branch v54 b9(v48,v49,v52) b10(v48,v49)
block b9(v55:mutbuf,v56:mutbuf,v59:u64)
  v65:u64 = const() {"value":16}
  v66:u64 = const() {"value":16777216}
  v67:u64 = bit.or(v65,v66)
  v68:u64 = call(v56,v59,v67) {"function":"moduler0_f13"}
  v69:u64 = const() {"value":0}
  v70:bool = compare.eq(v68,v69)
  branch v70 b11(v55,v56) b12(v55,v56,v59)
block b10(v60:mutbuf,v61:mutbuf)
  v114:u64 = const() {"value":0}
  ret(v114)
block b11(v71:mutbuf,v72:mutbuf)
  v81:u64 = call(v72) {"function":"moduler0_f8"}
  ret(v81)
block b12(v76:mutbuf,v77:mutbuf,v80:u64)
  v82:u64 = const() {"value":16}
  v83:u64 = call(v77,v80,v82) {"function":"moduler0_f12"}
  v84:u64 = const() {"value":0}
  v85:u64 = call(v76,v77,v83,v84) {"function":"moduler0_f7"}
  v86:u64 = const() {"value":1}
  v87:u64 = const() {"value":58}
  v88:u64 = call(v76,v77,v86,v87,v84,v84) {"function":"moduler0_f16"}
  v89:u64 = const() {"value":16777216}
  v90:u64 = call(v77,v80,v89) {"function":"moduler0_f12"}
  v91:u64 = call(v76,v77,v90,v84) {"function":"moduler0_f7"}
  v92:u64 = call(v77,v80) {"function":"modulea0_f26"}
  v93:u64 = const() {"value":18446744073709551615}
  v94:bool = compare.ne(v92,v93)
  branch v94 b13(v76,v77,v92) b8(v76,v77,v92)
block b13(v95:mutbuf,v96:mutbuf,v99:u64)
  v105:u64 = const() {"value":1}
  v106:u64 = const() {"value":44}
  v107:u64 = const() {"value":0}
  v108:u64 = call(v95,v96,v105,v106,v107,v107) {"function":"moduler0_f16"}
  jump b8(v95,v96,v99)
end
fn moduler0_f6(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = call(v1,v2) {"function":"modulea0_f14"}
  v5:u64 = const() {"value":5}
  v6:bool = compare.ne(v4,v5)
  branch v6 b1(v0,v1) b2(v0,v1,v2,v3)
block b1(v7:mutbuf,v8:mutbuf)
  v15:u64 = call(v8) {"function":"moduler0_f8"}
  ret(v15)
block b2(v11:mutbuf,v12:mutbuf,v13:u64,v14:u64)
  v16:u64 = call(v12,v13) {"function":"modulea0_f16"}
  jump b3(v11,v12,v14,v16)
block b3(v17:mutbuf,v18:mutbuf,v20:u64,v21:u64)
  v22:u64 = const() {"value":18446744073709551615}
  v23:bool = compare.ne(v21,v22)
  branch v23 b4(v17,v18,v20,v21) b5(v17,v18)
block b4(v24:mutbuf,v25:mutbuf,v27:u64,v28:u64)
  v34:u64 = call(v24,v25,v28,v27) {"function":"moduler0_f7"}
  v35:u64 = call(v25,v28) {"function":"modulea0_f26"}
  v36:u64 = const() {"value":18446744073709551615}
  v37:bool = compare.ne(v35,v36)
  branch v37 b6(v24,v25,v27,v35) b3(v24,v25,v27,v35)
block b5(v29:mutbuf,v30:mutbuf)
  v57:u64 = const() {"value":0}
  ret(v57)
block b6(v38:mutbuf,v39:mutbuf,v41:u64,v42:u64)
  v48:u64 = const() {"value":1}
  v49:u64 = const() {"value":44}
  v50:u64 = const() {"value":0}
  v51:u64 = call(v38,v39,v48,v49,v50,v50) {"function":"moduler0_f16"}
  jump b3(v38,v39,v41,v42)
end
fn moduler0_f7(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = call(v1,v2) {"function":"modulea0_f14"}
  v5:u64 = const() {"value":4}
  v6:bool = compare.ne(v4,v5)
  branch v6 b1(v0,v1) b2(v0,v1,v2,v3)
block b1(v7:mutbuf,v8:mutbuf)
  v15:u64 = call(v8) {"function":"moduler0_f8"}
  ret(v15)
block b2(v11:mutbuf,v12:mutbuf,v13:u64,v14:u64)
  v16:u64 = const() {"value":64}
  v17:u64 = const() {"value":56}
  v18:u64 = int.mul.wrap(v13,v17)
  v19:u64 = int.add.wrap(v16,v18)
  v20:u64 = const() {"value":24}
  v21:u64 = int.add.wrap(v19,v20)
  v22:u64 = call(v12,v21) {"function":"qmodulef0_f20"}
  v23:u64 = call(v12,v13) {"function":"modulea0_f15"}
  v24:u64 = const() {"value":0}
  v25:bool = compare.eq(v23,v24)
  v26:u64 = const() {"value":128}
  v27:bool = compare.gt(v23,v26)
  v28:bool = bool.or(v25,v27)
  branch v28 b3(v11,v12) b4(v11,v12,v14,v22,v23)
block b3(v29:mutbuf,v30:mutbuf)
  v41:u64 = call(v30) {"function":"moduler0_f8"}
  ret(v41)
block b4(v35:mutbuf,v36:mutbuf,v38:u64,v39:u64,v40:u64)
  v42:u64 = const() {"value":0}
  jump b5(v35,v36,v38,v39,v40,v42)
block b5(v43:mutbuf,v44:mutbuf,v46:u64,v47:u64,v48:u64,v49:u64)
  v50:bool = compare.lt(v49,v48)
  branch v50 b6(v43,v44,v46,v47,v48,v49) b7(v43,v44)
block b6(v51:mutbuf,v52:mutbuf,v54:u64,v55:u64,v56:u64,v57:u64)
  v65:u64 = int.add.wrap(v55,v57)
  v66:usize = int.cast(v65) {"mode":"wrap"}
  v67:u8 = buffer.load(v52,v66)
  v68:u64 = int.cast(v67) {"mode":"wrap"}
  v69:u64 = const() {"value":65}
  v70:bool = compare.ge(v68,v69)
  v71:u64 = const() {"value":90}
  v72:bool = compare.le(v68,v71)
  v73:bool = bool.and(v70,v72)
  v74:u64 = const() {"value":97}
  v75:bool = compare.ge(v68,v74)
  v76:u64 = const() {"value":122}
  v77:bool = compare.le(v68,v76)
  v78:bool = bool.and(v75,v77)
  v79:bool = bool.or(v73,v78)
  v80:u64 = const() {"value":95}
  v81:bool = compare.eq(v68,v80)
  v82:bool = bool.or(v79,v81)
  v83:u64 = const() {"value":0}
  v84:bool = compare.gt(v57,v83)
  v85:u64 = const() {"value":48}
  v86:bool = compare.ge(v68,v85)
  v87:u64 = const() {"value":57}
  v88:bool = compare.le(v68,v87)
  v89:bool = bool.and(v86,v88)
  v90:bool = bool.or(v82,v89)
  v91:u64 = const() {"value":1}
  v92:bool = compare.eq(v54,v91)
  v93:u64 = const() {"value":46}
  v94:bool = compare.eq(v68,v93)
  v95:bool = bool.and(v92,v94)
  v96:bool = bool.or(v90,v95)
  v97:bool = select(v84,v96,v82)
  branch v97 b8(v51,v52,v54,v55,v56,v57,v68) b9(v51,v52)
block b7(v58:mutbuf,v59:mutbuf)
  v120:u64 = const() {"value":0}
  ret(v120)
block b8(v98:mutbuf,v99:mutbuf,v101:u64,v102:u64,v103:u64,v104:u64,v105:u64)
  v116:u64 = call(v98,v99,v105) {"function":"moduler0_f19"}
  v118:u64 = const() {"value":1}
  v119:u64 = int.add.wrap(v104,v118)
  jump b5(v98,v99,v101,v102,v103,v119)
block b9(v107:mutbuf,v108:mutbuf)
  v117:u64 = call(v108) {"function":"moduler0_f8"}
  ret(v117)
end
fn moduler0_f8(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":48}
  v2:u64 = const() {"value":4294967291}
  v3:u64 = call(v0,v1,v2) {"function":"qmodulef0_f21"}
  v4:u64 = const() {"value":0}
  ret(v4)
end
fn moduler0_f12(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0,v1) {"function":"modulea0_f14"}
  v4:u64 = const() {"value":6}
  v5:bool = compare.ne(v3,v4)
  branch v5 b1(v0) b2(v0,v1,v2)
block b1(v6:mutbuf)
  v12:u64 = const() {"value":18446744073709551615}
  ret(v12)
block b2(v9:mutbuf,v10:u64,v11:u64)
  v13:u64 = call(v9,v10) {"function":"modulea0_f16"}
  jump b3(v9,v11,v13)
block b3(v14:mutbuf,v16:u64,v17:u64)
  v18:u64 = const() {"value":18446744073709551615}
  v19:bool = compare.ne(v17,v18)
  branch v19 b4(v14,v16,v17) b5(v14)
block b4(v20:mutbuf,v22:u64,v23:u64)
  v28:u64 = call(v20,v23) {"function":"moduler0_f18"}
  v29:bool = compare.eq(v28,v22)
  branch v29 b6(v20,v23) b7(v20,v22,v23)
block b5(v24:mutbuf)
  v39:u64 = const() {"value":18446744073709551615}
  ret(v39)
block b6(v30:mutbuf,v33:u64)
  ret(v33)
block b7(v34:mutbuf,v36:u64,v37:u64)
  v38:u64 = call(v34,v37) {"function":"modulea0_f26"}
  jump b3(v34,v36,v38)
end
fn moduler0_f13(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = call(v0,v1) {"function":"modulea0_f14"}
  v4:u64 = const() {"value":6}
  v5:bool = compare.ne(v3,v4)
  branch v5 b1(v0) b2(v0,v1,v2)
block b1(v6:mutbuf)
  v12:u64 = const() {"value":0}
  ret(v12)
block b2(v9:mutbuf,v10:u64,v11:u64)
  v13:u64 = const() {"value":0}
  v14:u64 = call(v9,v10) {"function":"modulea0_f16"}
  jump b3(v9,v11,v13,v14)
block b3(v15:mutbuf,v17:u64,v18:u64,v19:u64)
  v20:u64 = const() {"value":18446744073709551615}
  v21:bool = compare.ne(v19,v20)
  branch v21 b4(v15,v17,v18,v19) b5(v15,v17,v18)
block b4(v22:mutbuf,v24:u64,v25:u64,v26:u64)
  v32:u64 = call(v22,v26) {"function":"moduler0_f18"}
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
  v49:u64 = call(v41,v45) {"function":"modulea0_f26"}
  jump b3(v41,v43,v48,v49)
end
fn moduler0_f16(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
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
  v98:u64 = call(v86,v87,v97) {"function":"moduler0_f19"}
  v99:u64 = const() {"value":1}
  v100:u64 = int.add.wrap(v92,v99)
  jump b1(v86,v87,v88,v89,v90,v91,v100)
end
fn moduler0_f17(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:bool = const() {"value":true}
  jump b1(v0,v1,v2,v3,v3,v4)
block b1(v5:readbuf,v6:mutbuf,v7:mutbuf,v8:u64,v9:u64,v10:bool)
  branch v10 b2(v5,v6,v7,v8,v9,v10) b3(v5,v6,v7)
block b2(v11:readbuf,v12:mutbuf,v13:mutbuf,v14:u64,v15:u64,v16:bool)
  v23:u64 = const() {"value":64}
  v24:u64 = const() {"value":56}
  v25:u64 = int.mul.wrap(v15,v24)
  v26:u64 = int.add.wrap(v23,v25)
  v27:u64 = call(v13,v26) {"function":"qmodulef0_f20"}
  v28:u64 = const() {"value":8}
  v29:u64 = int.add.wrap(v26,v28)
  v30:u64 = call(v13,v29) {"function":"qmodulef0_f20"}
  v31:bool = compare.ne(v15,v14)
  branch v31 b4(v11,v12,v13,v14,v15,v16,v26,v27,v30) b9(v11,v12,v13,v14,v15,v16,v26,v27)
block b3(v17:readbuf,v18:mutbuf,v19:mutbuf)
  v613:u64 = const() {"value":56}
  v614:u64 = call(v19,v613) {"function":"qmodulef0_f20"}
  ret(v614)
block b4(v32:readbuf,v33:mutbuf,v34:mutbuf,v35:u64,v36:u64,v37:bool,v38:u64,v39:u64,v40:u64)
  v50:u64 = const() {"value":64}
  v51:u64 = const() {"value":56}
  v52:u64 = int.mul.wrap(v40,v51)
  v53:u64 = int.add.wrap(v50,v52)
  v54:u64 = call(v34,v53) {"function":"qmodulef0_f20"}
  v55:u64 = const() {"value":6}
  v56:bool = compare.eq(v54,v55)
  branch v56 b6(v32,v33,v34,v35,v36,v37,v38,v39) b9(v32,v33,v34,v35,v36,v37,v38,v39)
block b6(v57:readbuf,v58:mutbuf,v59:mutbuf,v60:u64,v61:u64,v62:bool,v63:u64,v64:u64)
  v75:u64 = const() {"value":40}
  v76:u64 = int.add.wrap(v63,v75)
  v77:u64 = call(v59,v76) {"function":"qmodulef0_f20"}
  v78:u64 = const() {"value":48}
  v79:u64 = int.add.wrap(v63,v78)
  v80:u64 = call(v59,v79) {"function":"qmodulef0_f20"}
  v81:u64 = call(v58,v59,v77,v80) {"function":"moduler0_f21"}
  v82:u64 = const() {"value":58}
  v83:u64 = call(v58,v59,v82) {"function":"moduler0_f19"}
  jump b9(v57,v58,v59,v60,v61,v62,v63,v64)
block b9(v93:readbuf,v94:mutbuf,v95:mutbuf,v96:u64,v97:u64,v98:bool,v99:u64,v100:u64)
  v102:bool = const() {"value":true}
  v103:u64 = const() {"value":5}
  v104:bool = compare.eq(v100,v103)
  v105:u64 = const() {"value":6}
  v106:bool = compare.eq(v100,v105)
  v107:bool = bool.or(v104,v106)
  branch v107 b10(v93,v94,v95,v96,v97,v98,v99,v100,v102) b11(v93,v94,v95,v96,v97,v98,v99,v100,v102)
block b10(v108:readbuf,v109:mutbuf,v110:mutbuf,v111:u64,v112:u64,v113:bool,v114:u64,v115:u64,v117:bool)
  v128:u64 = const() {"value":6}
  v129:bool = compare.eq(v115,v128)
  branch v129 b12(v108,v109,v110,v111,v112,v113,v114,v115,v117) b14(v108,v109,v110,v111,v112,v113,v114,v115,v117)
block b11(v118:readbuf,v119:mutbuf,v120:mutbuf,v121:u64,v122:u64,v123:bool,v124:u64,v125:u64,v127:bool)
  v212:u64 = const() {"value":24}
  v213:u64 = int.add.wrap(v124,v212)
  v214:u64 = call(v120,v213) {"function":"qmodulef0_f20"}
  v215:u64 = const() {"value":32}
  v216:u64 = int.add.wrap(v124,v215)
  v217:u64 = call(v120,v216) {"function":"qmodulef0_f20"}
  v218:u64 = const() {"value":4}
  v219:bool = compare.eq(v125,v218)
  branch v219 b18(v118,v119,v120,v121,v122,v123,v127,v214,v217) b19(v118,v119,v120,v121,v122,v123,v125,v127,v214,v217)
block b12(v130:readbuf,v131:mutbuf,v132:mutbuf,v133:u64,v134:u64,v135:bool,v136:u64,v137:u64,v139:bool)
  v150:u64 = call(v132,v134) {"function":"moduler0_f24"}
  jump b14(v130,v131,v132,v133,v134,v135,v136,v137,v139)
block b14(v151:readbuf,v152:mutbuf,v153:mutbuf,v154:u64,v155:u64,v156:bool,v157:u64,v158:u64,v160:bool)
  v161:u64 = const() {"value":5}
  v162:bool = compare.eq(v158,v161)
  v163:u64 = const() {"value":91}
  v164:u64 = const() {"value":123}
  v165:u64 = select(v162,v163,v164)
  v166:u64 = call(v152,v153,v165) {"function":"moduler0_f19"}
  v167:u64 = const() {"value":32}
  v168:u64 = int.add.wrap(v157,v167)
  v169:u64 = call(v153,v168) {"function":"qmodulef0_f20"}
  v170:u64 = const() {"value":0}
  v171:bool = compare.eq(v169,v170)
  branch v171 b15(v151,v152,v153,v154,v155,v156,v158,v160) b16(v151,v152,v153,v154,v156,v157)
block b15(v172:readbuf,v173:mutbuf,v174:mutbuf,v175:u64,v176:u64,v177:bool,v179:u64,v181:bool)
  v192:u64 = const() {"value":5}
  v193:bool = compare.eq(v179,v192)
  v194:u64 = const() {"value":93}
  v195:u64 = const() {"value":125}
  v196:u64 = select(v193,v194,v195)
  v197:u64 = call(v173,v174,v196) {"function":"moduler0_f19"}
  jump b33(v172,v173,v174,v175,v176,v177,v181)
block b16(v182:readbuf,v183:mutbuf,v184:mutbuf,v185:u64,v187:bool,v188:u64)
  v198:u64 = const() {"value":24}
  v199:u64 = int.add.wrap(v188,v198)
  v200:u64 = call(v184,v199) {"function":"qmodulef0_f20"}
  v201:bool = const() {"value":false}
  jump b33(v182,v183,v184,v185,v200,v187,v201)
block b18(v220:readbuf,v221:mutbuf,v222:mutbuf,v223:u64,v224:u64,v225:bool,v229:bool,v230:u64,v231:u64)
  v244:u64 = call(v221,v222,v230,v231) {"function":"moduler0_f21"}
  jump b33(v220,v221,v222,v223,v224,v225,v229)
block b19(v232:readbuf,v233:mutbuf,v234:mutbuf,v235:u64,v236:u64,v237:bool,v239:u64,v241:bool,v242:u64,v243:u64)
  v245:u64 = const() {"value":3}
  v246:bool = compare.eq(v239,v245)
  branch v246 b20(v232,v233,v234,v235,v236,v237,v241,v242,v243) b21(v232,v233,v234,v235,v236,v237,v241,v242,v243,v246)
block b20(v247:readbuf,v248:mutbuf,v249:mutbuf,v250:u64,v251:u64,v252:bool,v256:bool,v257:u64,v258:u64)
  v273:u64 = const() {"value":2}
  v274:bool = compare.eq(v258,v273)
  jump b21(v247,v248,v249,v250,v251,v252,v256,v257,v258,v274)
block b21(v260:readbuf,v261:mutbuf,v262:mutbuf,v263:u64,v264:u64,v265:bool,v269:bool,v270:u64,v271:u64,v272:bool)
  branch v272 b22(v260,v261,v262,v263,v264,v265,v269,v270,v271) b23(v260,v261,v262,v263,v264,v265,v269,v270,v271,v272)
block b22(v275:readbuf,v276:mutbuf,v277:mutbuf,v278:u64,v279:u64,v280:bool,v284:bool,v285:u64,v286:u64)
  v301:usize = int.cast(v285) {"mode":"wrap"}
  v302:u8 = buffer.load(v275,v301)
  v303:u64 = int.cast(v302) {"mode":"wrap"}
  v304:u64 = const() {"value":45}
  v305:bool = compare.eq(v303,v304)
  jump b23(v275,v276,v277,v278,v279,v280,v284,v285,v286,v305)
block b23(v288:readbuf,v289:mutbuf,v290:mutbuf,v291:u64,v292:u64,v293:bool,v297:bool,v298:u64,v299:u64,v300:bool)
  branch v300 b24(v288,v289,v290,v291,v292,v293,v297,v298,v299) b25(v288,v289,v290,v291,v292,v293,v297,v298,v299,v300)
block b24(v306:readbuf,v307:mutbuf,v308:mutbuf,v309:u64,v310:u64,v311:bool,v315:bool,v316:u64,v317:u64)
  v332:u64 = const() {"value":1}
  v333:u64 = int.add.wrap(v316,v332)
  v334:usize = int.cast(v333) {"mode":"wrap"}
  v335:u8 = buffer.load(v306,v334)
  v336:u64 = int.cast(v335) {"mode":"wrap"}
  v337:u64 = const() {"value":48}
  v338:bool = compare.eq(v336,v337)
  jump b25(v306,v307,v308,v309,v310,v311,v315,v316,v317,v338)
block b25(v319:readbuf,v320:mutbuf,v321:mutbuf,v322:u64,v323:u64,v324:bool,v328:bool,v329:u64,v330:u64,v331:bool)
  branch v331 b26(v319,v320,v321,v322,v323,v324,v328) b27(v319,v320,v321,v322,v323,v324,v328,v329,v330)
block b26(v339:readbuf,v340:mutbuf,v341:mutbuf,v342:u64,v343:u64,v344:bool,v348:bool)
  v363:u64 = const() {"value":48}
  v364:u64 = call(v340,v341,v363) {"function":"moduler0_f19"}
  jump b33(v339,v340,v341,v342,v343,v344,v348)
block b27(v351:readbuf,v352:mutbuf,v353:mutbuf,v354:u64,v355:u64,v356:bool,v360:bool,v361:u64,v362:u64)
  v365:u64 = const() {"value":0}
  jump b28(v351,v352,v353,v354,v355,v356,v360,v361,v362,v365)
block b28(v366:readbuf,v367:mutbuf,v368:mutbuf,v369:u64,v370:u64,v371:bool,v375:bool,v376:u64,v377:u64,v378:u64)
  v379:bool = compare.lt(v378,v377)
  branch v379 b29(v366,v367,v368,v369,v370,v371,v375,v376,v377,v378) b33(v366,v367,v368,v369,v370,v371,v375)
block b29(v380:readbuf,v381:mutbuf,v382:mutbuf,v383:u64,v384:u64,v385:bool,v389:bool,v390:u64,v391:u64,v392:u64)
  v406:u64 = int.add.wrap(v390,v392)
  v407:usize = int.cast(v406) {"mode":"wrap"}
  v408:u8 = buffer.load(v380,v407)
  v409:u64 = int.cast(v408) {"mode":"wrap"}
  v410:u64 = call(v381,v382,v409) {"function":"moduler0_f19"}
  v411:u64 = const() {"value":1}
  v412:u64 = int.add.wrap(v392,v411)
  jump b28(v380,v381,v382,v383,v384,v385,v389,v390,v391,v412)
block b33(v437:readbuf,v438:mutbuf,v439:mutbuf,v440:u64,v441:u64,v442:bool,v446:bool)
  branch v446 b34(v437,v438,v439,v440,v441,v442) b1(v437,v438,v439,v440,v441,v442)
block b34(v447:readbuf,v448:mutbuf,v449:mutbuf,v450:u64,v451:u64,v452:bool)
  v467:bool = const() {"value":true}
  jump b36(v447,v448,v449,v450,v451,v452,v467)
block b36(v468:readbuf,v469:mutbuf,v470:mutbuf,v471:u64,v472:u64,v473:bool,v478:bool)
  branch v478 b37(v468,v469,v470,v471,v472,v473,v478) b1(v468,v469,v470,v471,v472,v473)
block b37(v479:readbuf,v480:mutbuf,v481:mutbuf,v482:u64,v483:u64,v484:bool,v489:bool)
  v501:u64 = const() {"value":64}
  v502:u64 = const() {"value":56}
  v503:u64 = int.mul.wrap(v483,v502)
  v504:u64 = int.add.wrap(v501,v503)
  v505:bool = compare.eq(v483,v482)
  v506:u64 = const() {"value":18446744073709551615}
  v507:u64 = const() {"value":16}
  v508:u64 = int.add.wrap(v504,v507)
  v509:u64 = call(v481,v508) {"function":"qmodulef0_f20"}
  v510:u64 = select(v505,v506,v509)
  v511:bool = compare.ne(v510,v506)
  branch v511 b39(v479,v480,v481,v482,v484,v510) b40(v479,v480,v481,v482,v483,v484,v504,v489)
block b39(v512:readbuf,v513:mutbuf,v514:mutbuf,v515:u64,v517:bool,v523:u64)
  v536:u64 = const() {"value":44}
  v537:u64 = call(v513,v514,v536) {"function":"moduler0_f19"}
  v538:bool = const() {"value":false}
  jump b36(v512,v513,v514,v515,v523,v517,v538)
block b40(v524:readbuf,v525:mutbuf,v526:mutbuf,v527:u64,v528:u64,v529:bool,v530:u64,v534:bool)
  v539:u64 = const() {"value":8}
  v540:u64 = int.add.wrap(v530,v539)
  v541:u64 = call(v526,v540) {"function":"qmodulef0_f20"}
  v542:bool = compare.eq(v528,v527)
  branch v542 b41(v524,v525,v526,v527,v528) b42(v524,v525,v526,v527,v529,v541,v534)
block b41(v543:readbuf,v544:mutbuf,v545:mutbuf,v546:u64,v547:u64)
  v567:bool = const() {"value":false}
  jump b36(v543,v544,v545,v546,v547,v567,v567)
block b42(v555:readbuf,v556:mutbuf,v557:mutbuf,v558:u64,v560:bool,v563:u64,v565:bool)
  v568:u64 = const() {"value":64}
  v569:u64 = const() {"value":56}
  v570:u64 = int.mul.wrap(v563,v569)
  v571:u64 = int.add.wrap(v568,v570)
  v572:u64 = call(v557,v571) {"function":"qmodulef0_f20"}
  v573:u64 = const() {"value":5}
  v574:bool = compare.eq(v572,v573)
  v575:u64 = const() {"value":93}
  v576:u64 = const() {"value":125}
  v577:u64 = select(v574,v575,v576)
  v578:u64 = call(v556,v557,v577) {"function":"moduler0_f19"}
  jump b36(v555,v556,v557,v558,v563,v560,v565)
end
fn moduler0_f18(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":64}
  v3:u64 = const() {"value":56}
  v4:u64 = int.mul.wrap(v1,v3)
  v5:u64 = int.add.wrap(v2,v4)
  v6:u64 = const() {"value":40}
  v7:u64 = int.add.wrap(v5,v6)
  v8:u64 = call(v0,v7) {"function":"qmodulef0_f20"}
  v9:u64 = const() {"value":48}
  v10:u64 = int.add.wrap(v5,v9)
  v11:u64 = call(v0,v10) {"function":"qmodulef0_f20"}
  v12:u64 = const() {"value":6}
  v13:u64 = const() {"value":107122480669555}
  v14:u64 = const() {"value":0}
  v15:u64 = call(v0,v8,v11,v12,v13,v14,v14) {"function":"qmodulet0_f13"}
  v16:u64 = const() {"value":1}
  v17:bool = compare.eq(v15,v16)
  branch v17 b1(v0) b2(v0,v8,v11)
block b1(v18:mutbuf)
  v26:u64 = const() {"value":1}
  ret(v26)
block b2(v22:mutbuf,v24:u64,v25:u64)
  v27:u64 = const() {"value":6}
  v28:u64 = const() {"value":111516500389741}
  v29:u64 = const() {"value":0}
  v30:u64 = call(v22,v24,v25,v27,v28,v29,v29) {"function":"qmodulet0_f13"}
  v31:u64 = const() {"value":1}
  v32:bool = compare.eq(v30,v31)
  branch v32 b3(v22) b4(v22,v24,v25)
block b3(v33:mutbuf)
  v41:u64 = const() {"value":2}
  ret(v41)
block b4(v37:mutbuf,v39:u64,v40:u64)
  v42:u64 = const() {"value":9}
  v43:u64 = const() {"value":7957695015192261990}
  v44:u64 = const() {"value":115}
  v45:u64 = const() {"value":0}
  v46:u64 = call(v37,v39,v40,v42,v43,v44,v45) {"function":"qmodulet0_f13"}
  v47:u64 = const() {"value":1}
  v48:bool = compare.eq(v46,v47)
  branch v48 b5(v37) b6(v37,v39,v40)
block b5(v49:mutbuf)
  v57:u64 = const() {"value":4}
  ret(v57)
block b6(v53:mutbuf,v55:u64,v56:u64)
  v58:u64 = const() {"value":7}
  v59:u64 = const() {"value":32497657166461029}
  v60:u64 = const() {"value":0}
  v61:u64 = call(v53,v55,v56,v58,v59,v60,v60) {"function":"qmodulet0_f13"}
  v62:u64 = const() {"value":1}
  v63:bool = compare.eq(v61,v62)
  branch v63 b7(v53) b8(v53,v55,v56)
block b7(v64:mutbuf)
  v72:u64 = const() {"value":8}
  ret(v72)
block b8(v68:mutbuf,v70:u64,v71:u64)
  v73:u64 = const() {"value":4}
  v74:u64 = const() {"value":1701667182}
  v75:u64 = const() {"value":0}
  v76:u64 = call(v68,v70,v71,v73,v74,v75,v75) {"function":"qmodulet0_f13"}
  v77:u64 = const() {"value":1}
  v78:bool = compare.eq(v76,v77)
  branch v78 b9(v68) b10(v68,v70,v71)
block b9(v79:mutbuf)
  v87:u64 = const() {"value":16}
  ret(v87)
block b10(v83:mutbuf,v85:u64,v86:u64)
  v88:u64 = const() {"value":6}
  v89:u64 = const() {"value":126913623515504}
  v90:u64 = const() {"value":0}
  v91:u64 = call(v83,v85,v86,v88,v89,v90,v90) {"function":"qmodulet0_f13"}
  v92:u64 = const() {"value":1}
  v93:bool = compare.eq(v91,v92)
  branch v93 b11(v83) b12(v83,v85,v86)
block b11(v94:mutbuf)
  v102:u64 = const() {"value":32}
  ret(v102)
block b12(v98:mutbuf,v100:u64,v101:u64)
  v103:u64 = const() {"value":7}
  v104:u64 = const() {"value":32491060197614962}
  v105:u64 = const() {"value":0}
  v106:u64 = call(v98,v100,v101,v103,v104,v105,v105) {"function":"qmodulet0_f13"}
  v107:u64 = const() {"value":1}
  v108:bool = compare.eq(v106,v107)
  branch v108 b13(v98) b14(v98,v100,v101)
block b13(v109:mutbuf)
  v117:u64 = const() {"value":64}
  ret(v117)
block b14(v113:mutbuf,v115:u64,v116:u64)
  v118:u64 = const() {"value":7}
  v119:u64 = const() {"value":32497592573519461}
  v120:u64 = const() {"value":0}
  v121:u64 = call(v113,v115,v116,v118,v119,v120,v120) {"function":"qmodulet0_f13"}
  v122:u64 = const() {"value":1}
  v123:bool = compare.eq(v121,v122)
  branch v123 b15(v113) b16(v113,v115,v116)
block b15(v124:mutbuf)
  v132:u64 = const() {"value":128}
  ret(v132)
block b16(v128:mutbuf,v130:u64,v131:u64)
  v133:u64 = const() {"value":5}
  v134:u64 = const() {"value":521611275877}
  v135:u64 = const() {"value":0}
  v136:u64 = call(v128,v130,v131,v133,v134,v135,v135) {"function":"qmodulet0_f13"}
  v137:u64 = const() {"value":1}
  v138:bool = compare.eq(v136,v137)
  branch v138 b17(v128) b18(v128,v130,v131)
block b17(v139:mutbuf)
  v147:u64 = const() {"value":256}
  ret(v147)
block b18(v143:mutbuf,v145:u64,v146:u64)
  v148:u64 = const() {"value":6}
  v149:u64 = const() {"value":126905066941538}
  v150:u64 = const() {"value":0}
  v151:u64 = call(v143,v145,v146,v148,v149,v150,v150) {"function":"qmodulet0_f13"}
  v152:u64 = const() {"value":1}
  v153:bool = compare.eq(v151,v152)
  branch v153 b19(v143) b20(v143,v145,v146)
block b19(v154:mutbuf)
  v162:u64 = const() {"value":512}
  ret(v162)
block b20(v158:mutbuf,v160:u64,v161:u64)
  v163:u64 = const() {"value":12}
  v164:u64 = const() {"value":7809081716759618930}
  v165:u64 = const() {"value":1936613743}
  v166:u64 = const() {"value":0}
  v167:u64 = call(v158,v160,v161,v163,v164,v165,v166) {"function":"qmodulet0_f13"}
  v168:u64 = const() {"value":1}
  v169:bool = compare.eq(v167,v168)
  branch v169 b21(v158) b22(v158,v160,v161)
block b21(v170:mutbuf)
  v178:u64 = const() {"value":1024}
  ret(v178)
block b22(v174:mutbuf,v176:u64,v177:u64)
  v179:u64 = const() {"value":2}
  v180:u64 = const() {"value":25705}
  v181:u64 = const() {"value":0}
  v182:u64 = call(v174,v176,v177,v179,v180,v181,v181) {"function":"qmodulet0_f13"}
  v183:u64 = const() {"value":1}
  v184:bool = compare.eq(v182,v183)
  branch v184 b23(v174) b24(v174,v176,v177)
block b23(v185:mutbuf)
  v193:u64 = const() {"value":2048}
  ret(v193)
block b24(v189:mutbuf,v191:u64,v192:u64)
  v194:u64 = const() {"value":3}
  v195:u64 = const() {"value":7565423}
  v196:u64 = const() {"value":0}
  v197:u64 = call(v189,v191,v192,v194,v195,v196,v196) {"function":"qmodulet0_f13"}
  v198:u64 = const() {"value":1}
  v199:bool = compare.eq(v197,v198)
  branch v199 b25(v189) b26(v189,v191,v192)
block b25(v200:mutbuf)
  v208:u64 = const() {"value":4096}
  ret(v208)
block b26(v204:mutbuf,v206:u64,v207:u64)
  v209:u64 = const() {"value":4}
  v210:u64 = const() {"value":1836213620}
  v211:u64 = const() {"value":0}
  v212:u64 = call(v204,v206,v207,v209,v210,v211,v211) {"function":"qmodulet0_f13"}
  v213:u64 = const() {"value":1}
  v214:bool = compare.eq(v212,v213)
  branch v214 b27(v204) b28(v204,v206,v207)
block b27(v215:mutbuf)
  v223:u64 = const() {"value":8192}
  ret(v223)
block b28(v219:mutbuf,v221:u64,v222:u64)
  v224:u64 = const() {"value":2}
  v225:u64 = const() {"value":28783}
  v226:u64 = const() {"value":0}
  v227:u64 = call(v219,v221,v222,v224,v225,v226,v226) {"function":"qmodulet0_f13"}
  v228:u64 = const() {"value":1}
  v229:bool = compare.eq(v227,v228)
  branch v229 b29(v219) b30(v219,v221,v222)
block b29(v230:mutbuf)
  v238:u64 = const() {"value":16384}
  ret(v238)
block b30(v234:mutbuf,v236:u64,v237:u64)
  v239:u64 = const() {"value":4}
  v240:u64 = const() {"value":1936159329}
  v241:u64 = const() {"value":0}
  v242:u64 = call(v234,v236,v237,v239,v240,v241,v241) {"function":"qmodulet0_f13"}
  v243:u64 = const() {"value":1}
  v244:bool = compare.eq(v242,v243)
  branch v244 b31(v234) b32(v234,v236,v237)
block b31(v245:mutbuf)
  v253:u64 = const() {"value":32768}
  ret(v253)
block b32(v249:mutbuf,v251:u64,v252:u64)
  v254:u64 = const() {"value":3}
  v255:u64 = const() {"value":7632239}
  v256:u64 = const() {"value":0}
  v257:u64 = call(v249,v251,v252,v254,v255,v256,v256) {"function":"qmodulet0_f13"}
  v258:u64 = const() {"value":1}
  v259:bool = compare.eq(v257,v258)
  branch v259 b33(v249) b34(v249,v251,v252)
block b33(v260:mutbuf)
  v268:u64 = const() {"value":65536}
  ret(v268)
block b34(v264:mutbuf,v266:u64,v267:u64)
  v269:u64 = const() {"value":5}
  v270:u64 = const() {"value":495841473633}
  v271:u64 = const() {"value":0}
  v272:u64 = call(v264,v266,v267,v269,v270,v271,v271) {"function":"qmodulet0_f13"}
  v273:u64 = const() {"value":1}
  v274:bool = compare.eq(v272,v273)
  branch v274 b35(v264) b36(v264,v266,v267)
block b35(v275:mutbuf)
  v283:u64 = const() {"value":131072}
  ret(v283)
block b36(v279:mutbuf,v281:u64,v282:u64)
  v284:u64 = const() {"value":6}
  v285:u64 = const() {"value":126879598928246}
  v286:u64 = const() {"value":0}
  v287:u64 = call(v279,v281,v282,v284,v285,v286,v286) {"function":"qmodulet0_f13"}
  v288:u64 = const() {"value":1}
  v289:bool = compare.eq(v287,v288)
  branch v289 b37(v279) b38(v279,v281,v282)
block b37(v290:mutbuf)
  v298:u64 = const() {"value":262144}
  ret(v298)
block b38(v294:mutbuf,v296:u64,v297:u64)
  v299:u64 = const() {"value":6}
  v300:u64 = const() {"value":127978876068212}
  v301:u64 = const() {"value":0}
  v302:u64 = call(v294,v296,v297,v299,v300,v301,v301) {"function":"qmodulet0_f13"}
  v303:u64 = const() {"value":1}
  v304:bool = compare.eq(v302,v303)
  branch v304 b39(v294) b40(v294,v296,v297)
block b39(v305:mutbuf)
  v313:u64 = const() {"value":524288}
  ret(v313)
block b40(v309:mutbuf,v311:u64,v312:u64)
  v314:u64 = const() {"value":4}
  v315:u64 = const() {"value":1684959075}
  v316:u64 = const() {"value":0}
  v317:u64 = call(v309,v311,v312,v314,v315,v316,v316) {"function":"qmodulet0_f13"}
  v318:u64 = const() {"value":1}
  v319:bool = compare.eq(v317,v318)
  branch v319 b41(v309) b42(v309,v311,v312)
block b41(v320:mutbuf)
  v328:u64 = const() {"value":1048576}
  ret(v328)
block b42(v324:mutbuf,v326:u64,v327:u64)
  v329:u64 = const() {"value":4}
  v330:u64 = const() {"value":1852139636}
  v331:u64 = const() {"value":0}
  v332:u64 = call(v324,v326,v327,v329,v330,v331,v331) {"function":"qmodulet0_f13"}
  v333:u64 = const() {"value":1}
  v334:bool = compare.eq(v332,v333)
  branch v334 b43(v324) b44(v324,v326,v327)
block b43(v335:mutbuf)
  v343:u64 = const() {"value":2097152}
  ret(v343)
block b44(v339:mutbuf,v341:u64,v342:u64)
  v344:u64 = const() {"value":4}
  v345:u64 = const() {"value":1702063205}
  v346:u64 = const() {"value":0}
  v347:u64 = call(v339,v341,v342,v344,v345,v346,v346) {"function":"qmodulet0_f13"}
  v348:u64 = const() {"value":1}
  v349:bool = compare.eq(v347,v348)
  branch v349 b45(v339) b46(v339,v341,v342)
block b45(v350:mutbuf)
  v358:u64 = const() {"value":4194304}
  ret(v358)
block b46(v354:mutbuf,v356:u64,v357:u64)
  v359:u64 = const() {"value":4}
  v360:u64 = const() {"value":1701080931}
  v361:u64 = const() {"value":0}
  v362:u64 = call(v354,v356,v357,v359,v360,v361,v361) {"function":"qmodulet0_f13"}
  v363:u64 = const() {"value":1}
  v364:bool = compare.eq(v362,v363)
  branch v364 b47(v354) b48(v354,v356,v357)
block b47(v365:mutbuf)
  v373:u64 = const() {"value":8388608}
  ret(v373)
block b48(v369:mutbuf,v371:u64,v372:u64)
  v374:u64 = const() {"value":4}
  v375:u64 = const() {"value":1701869940}
  v376:u64 = const() {"value":0}
  v377:u64 = call(v369,v371,v372,v374,v375,v376,v376) {"function":"qmodulet0_f13"}
  v378:u64 = const() {"value":1}
  v379:bool = compare.eq(v377,v378)
  v380:u64 = const() {"value":16777216}
  v381:u64 = select(v379,v380,v376)
  ret(v381)
end
fn moduler0_f19(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":56}
  v4:u64 = call(v1,v3) {"function":"qmodulef0_f20"}
  v5:u64 = const() {"value":8388608}
  v6:bool = compare.ge(v4,v5)
  branch v6 b2(v0,v1,v2,v4,v6) b1(v0,v1,v2,v4)
block b1(v7:mutbuf,v8:mutbuf,v9:u64,v10:u64)
  v17:usize = buffer.len(v7)
  v18:u64 = int.cast(v17) {"mode":"wrap"}
  v19:bool = compare.ge(v10,v18)
  jump b2(v7,v8,v9,v10,v19)
block b2(v12:mutbuf,v13:mutbuf,v14:u64,v15:u64,v16:bool)
  branch v16 b3(v12,v13) b4(v12,v13,v14,v15)
block b3(v20:mutbuf,v21:mutbuf)
  v28:u64 = const() {"value":48}
  v29:u64 = const() {"value":4294967290}
  v30:u64 = call(v21,v28,v29) {"function":"qmodulef0_f21"}
  jump b5(v20,v21)
block b4(v24:mutbuf,v25:mutbuf,v26:u64,v27:u64)
  v31:usize = int.cast(v27) {"mode":"wrap"}
  v32:u8 = int.cast(v26) {"mode":"wrap"}
  _ = buffer.store(v24,v31,v32)
  v33:u64 = const() {"value":56}
  v34:u64 = const() {"value":1}
  v35:u64 = int.add.wrap(v27,v34)
  v36:u64 = call(v25,v33,v35) {"function":"qmodulef0_f21"}
  jump b5(v24,v25)
block b5(v37:mutbuf,v38:mutbuf)
  v41:u64 = const() {"value":0}
  ret(v41)
end
fn moduler0_f20(v0:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  v1:u64 = const() {"value":10}
  v2:bool = compare.lt(v0,v1)
  v3:u64 = const() {"value":48}
  v4:u64 = int.add.wrap(v0,v3)
  v5:u64 = const() {"value":87}
  v6:u64 = int.add.wrap(v0,v5)
  v7:u64 = select(v2,v4,v6)
  ret(v7)
end
fn moduler0_f21(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":34}
  v5:u64 = call(v0,v1,v4) {"function":"moduler0_f19"}
  v6:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v6)
block b1(v7:mutbuf,v8:mutbuf,v9:u64,v10:u64,v11:u64)
  v12:bool = compare.lt(v11,v10)
  branch v12 b2(v7,v8,v9,v10,v11) b3(v7,v8)
block b2(v13:mutbuf,v14:mutbuf,v15:u64,v16:u64,v17:u64)
  v23:u64 = int.add.wrap(v15,v17)
  v24:usize = int.cast(v23) {"mode":"wrap"}
  v25:u8 = buffer.load(v14,v24)
  v26:u64 = int.cast(v25) {"mode":"wrap"}
  v27:u64 = const() {"value":32}
  v28:bool = compare.lt(v26,v27)
  branch v28 b4(v13,v14,v15,v16,v17,v26) b5(v13,v14,v15,v16,v17,v26)
block b3(v18:mutbuf,v19:mutbuf)
  v134:u64 = const() {"value":34}
  v135:u64 = call(v18,v19,v134) {"function":"moduler0_f19"}
  v136:u64 = const() {"value":0}
  ret(v136)
block b4(v29:mutbuf,v30:mutbuf,v31:u64,v32:u64,v33:u64,v34:u64)
  v41:u64 = const() {"value":92}
  v42:u64 = call(v29,v30,v41) {"function":"moduler0_f19"}
  v43:u64 = const() {"value":0}
  v44:u64 = const() {"value":8}
  v45:bool = compare.eq(v34,v44)
  v46:u64 = const() {"value":98}
  v47:u64 = select(v45,v46,v43)
  v48:u64 = const() {"value":9}
  v49:bool = compare.eq(v34,v48)
  v50:u64 = const() {"value":116}
  v51:u64 = select(v49,v50,v47)
  v52:u64 = const() {"value":10}
  v53:bool = compare.eq(v34,v52)
  v54:u64 = const() {"value":110}
  v55:u64 = select(v53,v54,v51)
  v56:u64 = const() {"value":12}
  v57:bool = compare.eq(v34,v56)
  v58:u64 = const() {"value":102}
  v59:u64 = select(v57,v58,v55)
  v60:u64 = const() {"value":13}
  v61:bool = compare.eq(v34,v60)
  v62:u64 = const() {"value":114}
  v63:u64 = select(v61,v62,v59)
  v64:bool = compare.ne(v63,v43)
  branch v64 b6(v29,v30,v31,v32,v33,v63) b7(v29,v30,v31,v32,v33,v34)
block b5(v35:mutbuf,v36:mutbuf,v37:u64,v38:u64,v39:u64,v40:u64)
  v100:u64 = const() {"value":34}
  v101:bool = compare.eq(v40,v100)
  v102:u64 = const() {"value":92}
  v103:bool = compare.eq(v40,v102)
  v104:bool = bool.or(v101,v103)
  branch v104 b9(v35,v36,v37,v38,v39,v40) b11(v35,v36,v37,v38,v39,v40)
block b6(v65:mutbuf,v66:mutbuf,v67:u64,v68:u64,v69:u64,v71:u64)
  v79:u64 = call(v65,v66,v71) {"function":"moduler0_f19"}
  jump b12(v65,v66,v67,v68,v69)
block b7(v72:mutbuf,v73:mutbuf,v74:u64,v75:u64,v76:u64,v77:u64)
  v80:u64 = const() {"value":117}
  v81:u64 = call(v72,v73,v80) {"function":"moduler0_f19"}
  v82:u64 = const() {"value":48}
  v83:u64 = call(v72,v73,v82) {"function":"moduler0_f19"}
  v84:u64 = call(v72,v73,v82) {"function":"moduler0_f19"}
  v85:u64 = const() {"value":4}
  v86:u64 = int.shr.checked(v77,v85)
  v87:u64 = call(v86) {"function":"moduler0_f20"}
  v88:u64 = call(v72,v73,v87) {"function":"moduler0_f19"}
  v89:u64 = const() {"value":15}
  v90:u64 = bit.and(v77,v89)
  v91:u64 = call(v90) {"function":"moduler0_f20"}
  v92:u64 = call(v72,v73,v91) {"function":"moduler0_f19"}
  jump b12(v72,v73,v74,v75,v76)
block b9(v105:mutbuf,v106:mutbuf,v107:u64,v108:u64,v109:u64,v110:u64)
  v117:u64 = const() {"value":92}
  v118:u64 = call(v105,v106,v117) {"function":"moduler0_f19"}
  jump b11(v105,v106,v107,v108,v109,v110)
block b11(v119:mutbuf,v120:mutbuf,v121:u64,v122:u64,v123:u64,v124:u64)
  v125:u64 = call(v119,v120,v124) {"function":"moduler0_f19"}
  jump b12(v119,v120,v121,v122,v123)
block b12(v126:mutbuf,v127:mutbuf,v128:u64,v129:u64,v130:u64)
  v132:u64 = const() {"value":1}
  v133:u64 = int.add.wrap(v130,v132)
  jump b1(v126,v127,v128,v129,v133)
end
fn moduler0_f23(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":64}
  v4:u64 = const() {"value":56}
  v5:u64 = int.mul.wrap(v1,v4)
  v6:u64 = int.add.wrap(v3,v5)
  v7:u64 = int.mul.wrap(v2,v4)
  v8:u64 = int.add.wrap(v3,v7)
  v9:u64 = const() {"value":40}
  v10:u64 = int.add.wrap(v6,v9)
  v11:u64 = call(v0,v10) {"function":"qmodulef0_f20"}
  v12:u64 = int.add.wrap(v8,v9)
  v13:u64 = call(v0,v12) {"function":"qmodulef0_f20"}
  v14:u64 = const() {"value":48}
  v15:u64 = int.add.wrap(v6,v14)
  v16:u64 = call(v0,v15) {"function":"qmodulef0_f20"}
  v17:u64 = int.add.wrap(v8,v14)
  v18:u64 = call(v0,v17) {"function":"qmodulef0_f20"}
  v19:u64 = const() {"value":0}
  jump b1(v0,v11,v13,v16,v18,v19)
block b1(v20:mutbuf,v25:u64,v26:u64,v27:u64,v28:u64,v29:u64)
  v30:bool = compare.lt(v29,v27)
  v31:bool = compare.lt(v29,v28)
  v32:bool = bool.and(v30,v31)
  branch v32 b2(v20,v25,v26,v27,v28,v29) b3(v20,v27,v28)
block b2(v33:mutbuf,v38:u64,v39:u64,v40:u64,v41:u64,v42:u64)
  v53:u64 = int.add.wrap(v38,v42)
  v54:usize = int.cast(v53) {"mode":"wrap"}
  v55:u8 = buffer.load(v33,v54)
  v56:u64 = int.cast(v55) {"mode":"wrap"}
  v57:u64 = int.add.wrap(v39,v42)
  v58:usize = int.cast(v57) {"mode":"wrap"}
  v59:u8 = buffer.load(v33,v58)
  v60:u64 = int.cast(v59) {"mode":"wrap"}
  v61:bool = compare.lt(v56,v60)
  branch v61 b4(v33) b5(v33,v38,v39,v40,v41,v42,v56,v60)
block b3(v43:mutbuf,v50:u64,v51:u64)
  v115:bool = compare.le(v50,v51)
  v116:u64 = const() {"value":1}
  v117:u64 = const() {"value":0}
  v118:u64 = select(v115,v116,v117)
  ret(v118)
block b4(v62:mutbuf)
  v86:u64 = const() {"value":1}
  ret(v86)
block b5(v74:mutbuf,v79:u64,v80:u64,v81:u64,v82:u64,v83:u64,v84:u64,v85:u64)
  v87:bool = compare.gt(v84,v85)
  branch v87 b6(v74) b7(v74,v79,v80,v81,v82,v83)
block b6(v88:mutbuf)
  v112:u64 = const() {"value":0}
  ret(v112)
block b7(v100:mutbuf,v105:u64,v106:u64,v107:u64,v108:u64,v109:u64)
  v113:u64 = const() {"value":1}
  v114:u64 = int.add.wrap(v109,v113)
  jump b1(v100,v105,v106,v107,v108,v114)
end
fn moduler0_f24(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":64}
  v3:u64 = const() {"value":56}
  v4:u64 = int.mul.wrap(v1,v3)
  v5:u64 = int.add.wrap(v2,v4)
  v6:u64 = const() {"value":32}
  v7:u64 = int.add.wrap(v5,v6)
  v8:u64 = call(v0,v7) {"function":"qmodulef0_f20"}
  v9:u64 = const() {"value":24}
  v10:u64 = int.add.wrap(v5,v9)
  v11:u64 = call(v0,v10) {"function":"qmodulef0_f20"}
  v12:u64 = const() {"value":1}
  jump b1(v0,v5,v8,v11,v12)
block b1(v13:mutbuf,v15:u64,v16:u64,v17:u64,v18:u64)
  v19:bool = compare.lt(v18,v16)
  branch v19 b2(v13,v15,v16,v17,v18) b3(v13,v15,v17)
block b2(v20:mutbuf,v22:u64,v23:u64,v24:u64,v25:u64)
  v32:u64 = const() {"value":18446744073709551615}
  jump b4(v20,v22,v23,v32,v25,v24,v32)
block b3(v26:mutbuf,v28:u64,v30:u64)
  v336:u64 = const() {"value":24}
  v337:u64 = int.add.wrap(v28,v336)
  v338:u64 = call(v26,v337,v30) {"function":"qmodulef0_f21"}
  v339:u64 = const() {"value":0}
  ret(v339)
block b4(v33:mutbuf,v35:u64,v36:u64,v37:u64,v38:u64,v39:u64,v40:u64)
  v41:u64 = const() {"value":18446744073709551615}
  v42:bool = compare.ne(v39,v41)
  branch v42 b5(v33,v35,v36,v37,v38,v39,v40) b6(v33,v35,v36,v37,v38,v40)
block b5(v43:mutbuf,v45:u64,v46:u64,v47:u64,v48:u64,v49:u64,v50:u64)
  v59:u64 = const() {"value":0}
  jump b7(v43,v45,v46,v47,v48,v49,v50,v49,v59)
block b6(v51:mutbuf,v53:u64,v54:u64,v55:u64,v56:u64,v58:u64)
  v326:u64 = const() {"value":64}
  v327:u64 = const() {"value":56}
  v328:u64 = int.mul.wrap(v58,v327)
  v329:u64 = int.add.wrap(v326,v328)
  v330:u64 = const() {"value":16}
  v331:u64 = int.add.wrap(v329,v330)
  v332:u64 = const() {"value":18446744073709551615}
  v333:u64 = call(v51,v331,v332) {"function":"qmodulef0_f21"}
  v334:u64 = const() {"value":2}
  v335:u64 = int.mul.wrap(v56,v334)
  jump b1(v51,v53,v54,v55,v335)
block b7(v60:mutbuf,v62:u64,v63:u64,v64:u64,v65:u64,v66:u64,v67:u64,v68:u64,v69:u64)
  v70:bool = compare.lt(v69,v65)
  v71:u64 = const() {"value":18446744073709551615}
  v72:bool = compare.ne(v68,v71)
  v73:bool = bool.and(v70,v72)
  branch v73 b8(v60,v62,v63,v64,v65,v66,v67,v68,v69) b9(v60,v62,v63,v64,v65,v66,v67,v68,v69)
block b8(v74:mutbuf,v76:u64,v77:u64,v78:u64,v79:u64,v80:u64,v81:u64,v82:u64,v83:u64)
  v94:u64 = call(v74,v82) {"function":"modulea0_f26"}
  v95:u64 = const() {"value":1}
  v96:u64 = int.add.wrap(v83,v95)
  jump b7(v74,v76,v77,v78,v79,v80,v81,v94,v96)
block b9(v84:mutbuf,v86:u64,v87:u64,v88:u64,v89:u64,v90:u64,v91:u64,v92:u64,v93:u64)
  v97:u64 = const() {"value":0}
  jump b10(v84,v86,v87,v88,v89,v90,v91,v92,v93,v89)
block b10(v98:mutbuf,v100:u64,v101:u64,v102:u64,v103:u64,v104:u64,v105:u64,v106:u64,v107:u64,v108:u64)
  v110:u64 = const() {"value":0}
  v111:bool = compare.gt(v107,v110)
  v112:bool = compare.gt(v108,v110)
  v113:u64 = const() {"value":18446744073709551615}
  v114:bool = compare.ne(v106,v113)
  v115:bool = bool.and(v112,v114)
  v116:bool = bool.or(v111,v115)
  branch v116 b11(v98,v100,v101,v102,v103,v104,v105,v106,v107,v108) b4(v98,v100,v101,v102,v103,v106,v105)
block b11(v117:mutbuf,v119:u64,v120:u64,v121:u64,v122:u64,v123:u64,v124:u64,v125:u64,v126:u64,v127:u64)
  v141:bool = const() {"value":false}
  v142:u64 = const() {"value":0}
  v143:bool = compare.gt(v126,v142)
  branch v143 b13(v117,v119,v120,v121,v122,v123,v124,v125,v126,v127,v141) b18(v117,v119,v120,v121,v122,v123,v124,v125,v126,v127,v141)
block b13(v144:mutbuf,v146:u64,v147:u64,v148:u64,v149:u64,v150:u64,v151:u64,v152:u64,v153:u64,v154:u64,v156:bool)
  v170:u64 = const() {"value":0}
  v171:bool = compare.eq(v154,v170)
  v172:u64 = const() {"value":18446744073709551615}
  v173:bool = compare.eq(v152,v172)
  v174:bool = bool.or(v171,v173)
  branch v174 b15(v144,v146,v147,v148,v149,v150,v151,v152,v153,v154) b16(v144,v146,v147,v148,v149,v150,v151,v152,v153,v154,v156)
block b15(v175:mutbuf,v177:u64,v178:u64,v179:u64,v180:u64,v181:u64,v182:u64,v183:u64,v184:u64,v185:u64)
  v201:bool = const() {"value":true}
  jump b18(v175,v177,v178,v179,v180,v181,v182,v183,v184,v185,v201)
block b16(v188:mutbuf,v190:u64,v191:u64,v192:u64,v193:u64,v194:u64,v195:u64,v196:u64,v197:u64,v198:u64,v200:bool)
  v202:u64 = call(v188,v194,v196) {"function":"moduler0_f23"}
  v203:u64 = const() {"value":1}
  v204:bool = compare.eq(v202,v203)
  v205:bool = const() {"value":true}
  v206:bool = select(v204,v205,v200)
  jump b18(v188,v190,v191,v192,v193,v194,v195,v196,v197,v198,v206)
block b18(v220:mutbuf,v222:u64,v223:u64,v224:u64,v225:u64,v226:u64,v227:u64,v228:u64,v229:u64,v230:u64,v232:bool)
  branch v232 b19(v220,v222,v223,v224,v225,v226,v227,v228,v229,v230) b20(v220,v222,v223,v224,v225,v226,v227,v228,v229,v230)
block b19(v233:mutbuf,v235:u64,v236:u64,v237:u64,v238:u64,v239:u64,v240:u64,v241:u64,v242:u64,v243:u64)
  v259:u64 = call(v233,v239) {"function":"modulea0_f26"}
  v260:u64 = const() {"value":1}
  v261:u64 = int.sub.wrap(v242,v260)
  jump b21(v233,v235,v236,v237,v238,v259,v240,v241,v261,v243,v239)
block b20(v246:mutbuf,v248:u64,v249:u64,v250:u64,v251:u64,v252:u64,v253:u64,v254:u64,v255:u64,v256:u64)
  v262:u64 = call(v246,v254) {"function":"modulea0_f26"}
  v263:u64 = const() {"value":1}
  v264:u64 = int.sub.wrap(v256,v263)
  jump b21(v246,v248,v249,v250,v251,v252,v253,v262,v255,v264,v254)
block b21(v265:mutbuf,v267:u64,v268:u64,v269:u64,v270:u64,v271:u64,v272:u64,v273:u64,v274:u64,v275:u64,v276:u64)
  v278:u64 = const() {"value":18446744073709551615}
  v279:bool = compare.eq(v272,v278)
  branch v279 b10(v265,v267,v268,v276,v270,v271,v276,v273,v274,v275) b23(v265,v267,v268,v269,v270,v271,v272,v273,v274,v275,v276)
block b23(v293:mutbuf,v295:u64,v296:u64,v297:u64,v298:u64,v299:u64,v300:u64,v301:u64,v302:u64,v303:u64,v304:u64)
  v306:u64 = const() {"value":64}
  v307:u64 = const() {"value":56}
  v308:u64 = int.mul.wrap(v300,v307)
  v309:u64 = int.add.wrap(v306,v308)
  v310:u64 = const() {"value":16}
  v311:u64 = int.add.wrap(v309,v310)
  v312:u64 = call(v293,v311,v304) {"function":"qmodulef0_f21"}
  jump b10(v293,v295,v296,v297,v298,v299,v304,v301,v302,v303)
end
