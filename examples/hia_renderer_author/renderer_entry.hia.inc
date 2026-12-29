hia-asm.v1 hepta.hia.program.v8 assembly_renderer
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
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
  v28:u64 = call(v24,v27) {"function":"f38"}
  v29:u64 = const() {"value":0}
  v30:bool = compare.ne(v28,v29)
  branch v30 b5(v22,v23,v24) b6(v22,v23,v24)
block b5(v31:readbuf,v32:mutbuf,v33:mutbuf)
  v37:u64 = const() {"value":4294967291}
  v38:u32 = int.cast(v37) {"mode":"wrap"}
  ret(v38)
block b6(v34:readbuf,v35:mutbuf,v36:mutbuf)
  v39:u64 = const() {"value":48}
  v40:u64 = call(v36,v39) {"function":"f38"}
  v41:u64 = call(v35,v39,v40) {"function":"f39"}
  v42:u64 = const() {"value":56}
  v43:u64 = call(v36,v42) {"function":"f38"}
  v44:u64 = call(v35,v42,v43) {"function":"f39"}
  v45:u32 = call(v34,v36,v35) {"function":"f25"}
  v46:u64 = int.cast(v45) {"mode":"wrap"}
  v47:u64 = call(v46) {"function":"f26"}
  v48:u64 = const() {"value":4294967292}
  v49:bool = compare.ge(v47,v48)
  branch v49 b7(v34,v35,v36,v47) b8(v34,v35,v36)
block b7(v50:readbuf,v51:mutbuf,v52:mutbuf,v53:u64)
  v58:u32 = int.cast(v53) {"mode":"wrap"}
  ret(v58)
block b8(v54:readbuf,v55:mutbuf,v56:mutbuf)
  v59:u64 = const() {"value":48}
  v60:u64 = const() {"value":0}
  v61:u64 = call(v56,v59,v60) {"function":"f39"}
  v62:u64 = const() {"value":56}
  v63:u64 = call(v56,v62,v60) {"function":"f39"}
  v64:u64 = const() {"value":1}
  v65:u64 = const() {"value":2}
  v66:u64 = bit.or(v64,v65)
  v67:u64 = const() {"value":4}
  v68:u64 = bit.or(v66,v67)
  v69:u64 = const() {"value":8}
  v70:u64 = call(v56,v60,v69) {"function":"f12"}
  v71:u64 = const() {"value":18446744073709551615}
  v72:bool = compare.ne(v70,v71)
  branch v72 b9(v54,v55,v56,v68,v70) b15(v54,v55,v56,v68,v70)
block b9(v73:readbuf,v74:mutbuf,v75:mutbuf,v77:u64,v78:u64)
  v85:u64 = const() {"value":8}
  v86:u64 = bit.or(v77,v85)
  v87:u64 = call(v75,v78) {"function":"f9"}
  v88:u64 = const() {"value":5}
  v89:bool = compare.ne(v87,v88)
  branch v89 b12(v73,v74,v75,v86,v78,v89) b11(v73,v74,v75,v86,v78)
block b11(v90:readbuf,v91:mutbuf,v92:mutbuf,v94:u64,v95:u64)
  v104:u64 = call(v92,v95) {"function":"f10"}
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
  v128:u64 = call(v123,v127,v125) {"function":"f13"}
  v129:bool = compare.eq(v128,v127)
  branch v129 b16(v121,v122,v123) b17(v121,v122,v123,v126)
block b16(v130:readbuf,v131:mutbuf,v132:mutbuf)
  v142:u64 = const() {"value":4294967291}
  v143:u32 = int.cast(v142) {"mode":"wrap"}
  ret(v143)
block b17(v136:readbuf,v137:mutbuf,v138:mutbuf,v141:u64)
  v144:u64 = const() {"value":0}
  v145:u64 = const() {"value":1}
  v146:u64 = call(v138,v144,v145) {"function":"f12"}
  v147:u64 = const() {"value":20}
  v148:u64 = const() {"value":7595371767660569960}
  v149:u64 = const() {"value":7021788497383009889}
  v150:u64 = const() {"value":913714797}
  v151:u64 = call(v138,v146,v147,v148,v149,v150) {"function":"f15"}
  v152:bool = compare.eq(v151,v144)
  branch v152 b18(v136,v137,v138,v141,v146) b28(v136,v137,v138,v141,v146)
block b18(v153:readbuf,v154:mutbuf,v155:mutbuf,v158:u64,v159:u64)
  v167:u64 = const() {"value":20}
  v168:u64 = const() {"value":7595371767660569960}
  v169:u64 = const() {"value":7021788497383009889}
  v170:u64 = const() {"value":930492013}
  v171:u64 = call(v155,v159,v167,v168,v169,v170) {"function":"f15"}
  v172:u64 = const() {"value":0}
  v173:bool = compare.eq(v171,v172)
  branch v173 b20(v153,v154,v155,v158,v159) b28(v153,v154,v155,v158,v159)
block b20(v174:readbuf,v175:mutbuf,v176:mutbuf,v179:u64,v180:u64)
  v188:u64 = const() {"value":20}
  v189:u64 = const() {"value":7595371767660569960}
  v190:u64 = const() {"value":7021788497383009889}
  v191:u64 = const() {"value":947269229}
  v192:u64 = call(v176,v180,v188,v189,v190,v191) {"function":"f15"}
  v193:u64 = const() {"value":0}
  v194:bool = compare.eq(v192,v193)
  branch v194 b22(v174,v175,v176,v179,v180) b28(v174,v175,v176,v179,v180)
block b22(v195:readbuf,v196:mutbuf,v197:mutbuf,v200:u64,v201:u64)
  v209:u64 = const() {"value":20}
  v210:u64 = const() {"value":7595371767660569960}
  v211:u64 = const() {"value":7021788497383009889}
  v212:u64 = const() {"value":964046445}
  v213:u64 = call(v197,v201,v209,v210,v211,v212) {"function":"f15"}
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
  v255:u64 = call(v248,v253,v254) {"function":"f12"}
  v256:u64 = const() {"value":11}
  v257:u64 = const() {"value":3345456959416527208}
  v258:u64 = const() {"value":2109814}
  v259:u64 = call(v247,v248,v256,v257,v258,v253) {"function":"f16"}
  v260:u64 = const() {"value":1}
  v261:u64 = call(v247,v248,v252,v260) {"function":"f7"}
  v262:u64 = const() {"value":32}
  v263:u64 = call(v247,v248,v260,v262,v253,v253) {"function":"f16"}
  v264:u64 = call(v247,v248,v255,v253) {"function":"f7"}
  v265:u64 = const() {"value":10}
  v266:u64 = call(v247,v248,v260,v265,v253,v253) {"function":"f16"}
  v267:u64 = const() {"value":18446744073709551615}
  v268:bool = compare.ne(v251,v267)
  branch v268 b29(v246,v247,v248,v251) b31(v246,v247,v248)
block b29(v269:readbuf,v270:mutbuf,v271:mutbuf,v274:u64)
  v285:u64 = const() {"value":8}
  v286:u64 = const() {"value":2914801418683578469}
  v287:u64 = const() {"value":0}
  v288:u64 = call(v270,v271,v285,v286,v287,v287) {"function":"f16"}
  v289:u64 = call(v270,v271,v274,v287) {"function":"f6"}
  v290:u64 = const() {"value":2}
  v291:u64 = const() {"value":2601}
  v292:u64 = call(v270,v271,v290,v291,v287,v287) {"function":"f16"}
  jump b31(v269,v270,v271)
block b31(v293:readbuf,v294:mutbuf,v295:mutbuf)
  v301:u64 = const() {"value":0}
  v302:u64 = const() {"value":4}
  v303:u64 = call(v295,v301,v302) {"function":"f12"}
  v304:u64 = call(v295,v303) {"function":"f9"}
  v305:u64 = const() {"value":5}
  v306:bool = compare.ne(v304,v305)
  branch v306 b33(v293,v294,v295,v303,v306) b32(v293,v294,v295,v303)
block b32(v307:readbuf,v308:mutbuf,v309:mutbuf,v315:u64)
  v327:u64 = call(v309,v315) {"function":"f10"}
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
  v350:u64 = call(v341,v347) {"function":"f11"}
  jump b36(v339,v340,v341,v350)
block b36(v351:readbuf,v352:mutbuf,v353:mutbuf,v360:u64)
  v361:u64 = const() {"value":18446744073709551615}
  v362:bool = compare.ne(v360,v361)
  branch v362 b37(v351,v352,v353,v360) b38(v351,v352,v353)
block b37(v363:readbuf,v364:mutbuf,v365:mutbuf,v372:u64)
  v383:u64 = call(v363,v364,v365,v372) {"function":"f1"}
  v384:u64 = call(v365,v372) {"function":"f22"}
  jump b36(v363,v364,v365,v384)
block b38(v373:readbuf,v374:mutbuf,v375:mutbuf)
  v385:u64 = const() {"value":48}
  v386:u64 = call(v375,v385) {"function":"f38"}
  v387:u64 = const() {"value":0}
  v388:bool = compare.ne(v386,v387)
  branch v388 b39(v373,v374,v375) b40(v373,v374,v375)
block b39(v389:readbuf,v390:mutbuf,v391:mutbuf)
  v409:u64 = const() {"value":48}
  v410:u64 = call(v391,v409) {"function":"f38"}
  v411:u32 = int.cast(v410) {"mode":"wrap"}
  ret(v411)
block b40(v399:readbuf,v400:mutbuf,v401:mutbuf)
  v412:u64 = const() {"value":56}
  v413:u64 = call(v401,v412) {"function":"f38"}
  v414:u32 = int.cast(v413) {"mode":"wrap"}
  ret(v414)
end
