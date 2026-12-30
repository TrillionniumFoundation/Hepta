hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":3276800}
  v6:bool = compare.ne(v4,v5)
  branch v6 b2(v0,v1,v2,v6) b1(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v15:usize = buffer.len(v8)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":4194304}
  v18:bool = compare.lt(v16,v17)
  jump b2(v7,v8,v9,v18)
block b2(v11:readbuf,v12:mutbuf,v13:mutbuf,v14:bool)
  branch v14 b4(v11,v12,v13,v14) b3(v11,v12,v13)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf)
  v27:usize = buffer.len(v21)
  v28:u64 = int.cast(v27) {"mode":"wrap"}
  v29:u64 = const() {"value":4194304}
  v30:bool = compare.lt(v28,v29)
  jump b4(v19,v20,v21,v30)
block b4(v23:readbuf,v24:mutbuf,v25:mutbuf,v26:bool)
  branch v26 b5(v23,v24,v25) b6(v23,v24,v25)
block b5(v31:readbuf,v32:mutbuf,v33:mutbuf)
  v37:u64 = const() {"value":4294967295}
  v38:u32 = int.cast(v37) {"mode":"wrap"}
  ret(v38)
block b6(v34:readbuf,v35:mutbuf,v36:mutbuf)
  v39:u64 = const() {"value":0}
  v40:usize = int.cast(v39) {"mode":"wrap"}
  v41:u64 = buffer.load.u64.le(v34,v40)
  v42:u64 = const() {"value":282584257676671}
  v43:bool = compare.ne(v41,v42)
  branch v43 b8(v34,v35,v36,v43) b7(v34,v35,v36)
block b7(v44:readbuf,v45:mutbuf,v46:mutbuf)
  v52:u64 = const() {"value":24}
  v53:usize = int.cast(v52) {"mode":"wrap"}
  v54:u64 = buffer.load.u64.le(v44,v53)
  v55:u64 = const() {"value":2097392}
  v56:bool = compare.ne(v54,v55)
  jump b8(v44,v45,v46,v56)
block b8(v48:readbuf,v49:mutbuf,v50:mutbuf,v51:bool)
  branch v51 b9(v48,v49,v50) b10(v48,v49,v50)
block b9(v57:readbuf,v58:mutbuf,v59:mutbuf)
  v63:u64 = const() {"value":4294967295}
  v64:u32 = int.cast(v63) {"mode":"wrap"}
  ret(v64)
block b10(v60:readbuf,v61:mutbuf,v62:mutbuf)
  v65:u64 = const() {"value":96}
  v66:usize = int.cast(v65) {"mode":"wrap"}
  v67:u64 = buffer.load.u64.le(v60,v66)
  v68:u64 = const() {"value":2971416}
  v69:bool = compare.ne(v67,v68)
  branch v69 b12(v60,v61,v62,v69) b11(v60,v61,v62)
block b11(v70:readbuf,v71:mutbuf,v72:mutbuf)
  v78:u64 = const() {"value":128}
  v79:usize = int.cast(v78) {"mode":"wrap"}
  v80:u64 = buffer.load.u64.le(v70,v79)
  v81:u64 = const() {"value":3014656}
  v82:bool = compare.ne(v80,v81)
  jump b12(v70,v71,v72,v82)
block b12(v74:readbuf,v75:mutbuf,v76:mutbuf,v77:bool)
  branch v77 b14(v74,v75,v76,v77) b13(v74,v75,v76)
block b13(v83:readbuf,v84:mutbuf,v85:mutbuf)
  v91:u64 = const() {"value":160}
  v92:usize = int.cast(v91) {"mode":"wrap"}
  v93:u64 = buffer.load.u64.le(v83,v92)
  v94:u64 = const() {"value":75038720}
  v95:bool = compare.ne(v93,v94)
  jump b14(v83,v84,v85,v95)
block b14(v87:readbuf,v88:mutbuf,v89:mutbuf,v90:bool)
  branch v90 b15(v87,v88,v89) b16(v87,v88,v89)
block b15(v96:readbuf,v97:mutbuf,v98:mutbuf)
  v102:u64 = const() {"value":4294967295}
  v103:u32 = int.cast(v102) {"mode":"wrap"}
  ret(v103)
block b16(v99:readbuf,v100:mutbuf,v101:mutbuf)
  v104:u64 = const() {"value":3014656}
  v105:u64 = const() {"value":84284}
  v106:u64 = call(v99,v104,v105) {"function":"f1"}
  v107:u64 = const() {"value":1}
  v108:bool = compare.ne(v106,v107)
  branch v108 b18(v99,v100,v101,v108) b17(v99,v100,v101)
block b17(v109:readbuf,v110:mutbuf,v111:mutbuf)
  v117:u64 = const() {"value":3145728}
  v118:u64 = const() {"value":93288}
  v119:u64 = call(v109,v117,v118) {"function":"f1"}
  v120:u64 = const() {"value":1}
  v121:bool = compare.ne(v119,v120)
  jump b18(v109,v110,v111,v121)
block b18(v113:readbuf,v114:mutbuf,v115:mutbuf,v116:bool)
  branch v116 b19(v113,v114,v115) b20(v113,v114,v115)
block b19(v122:readbuf,v123:mutbuf,v124:mutbuf)
  v128:u64 = const() {"value":4294967295}
  v129:u32 = int.cast(v128) {"mode":"wrap"}
  ret(v129)
block b20(v125:readbuf,v126:mutbuf,v127:mutbuf)
  v130:u64 = const() {"value":8392}
  v131:u64 = const() {"value":2971416}
  v132:u64 = int.add.wrap(v130,v131)
  v133:u64 = const() {"value":8192}
  v134:u64 = int.sub.wrap(v132,v133)
  v135:u64 = const() {"value":84284}
  v136:u64 = int.add.wrap(v134,v135)
  v137:u64 = int.sub.wrap(v136,v133)
  v138:u64 = const() {"value":93288}
  v139:u64 = int.add.wrap(v137,v138)
  v140:u64 = int.sub.wrap(v139,v133)
  v141:u64 = const() {"value":65535}
  v142:u64 = int.add.wrap(v140,v141)
  v143:u64 = const() {"value":4294901760}
  v144:u64 = bit.and(v142,v143)
  v145:u64 = const() {"value":3145728}
  v146:bool = compare.gt(v144,v145)
  branch v146 b21(v125,v126,v127) b22(v125,v126,v127,v130,v134,v137,v140,v144)
block b21(v147:readbuf,v148:mutbuf,v149:mutbuf)
  v163:u64 = const() {"value":4294967295}
  v164:u32 = int.cast(v163) {"mode":"wrap"}
  ret(v164)
block b22(v155:readbuf,v156:mutbuf,v157:mutbuf,v158:u64,v159:u64,v160:u64,v161:u64,v162:u64)
  v165:u64 = const() {"value":0}
  v166:u64 = const() {"value":8192}
  v167:u64 = call(v155,v156,v165,v165,v166) {"function":"f2"}
  v168:u64 = const() {"value":2971416}
  v169:u64 = int.sub.wrap(v168,v166)
  v170:u64 = call(v155,v156,v166,v158,v169) {"function":"f2"}
  v171:u64 = const() {"value":3014656}
  v172:u64 = int.add.wrap(v171,v166)
  v173:u64 = const() {"value":84284}
  v174:u64 = int.sub.wrap(v173,v166)
  v175:u64 = call(v155,v156,v172,v159,v174) {"function":"f2"}
  v176:u64 = const() {"value":3145728}
  v177:u64 = int.add.wrap(v176,v166)
  v178:u64 = const() {"value":93288}
  v179:u64 = int.sub.wrap(v178,v166)
  v180:u64 = call(v155,v156,v177,v160,v179) {"function":"f2"}
  v181:u64 = const() {"value":96}
  v182:usize = int.cast(v181) {"mode":"wrap"}
  _ = buffer.store.u64.le(v156,v182,v161)
  v183:u64 = const() {"value":104}
  v184:usize = int.cast(v183) {"mode":"wrap"}
  _ = buffer.store.u64.le(v156,v184,v161)
  v185:u64 = const() {"value":128}
  v186:usize = int.cast(v185) {"mode":"wrap"}
  _ = buffer.store.u64.le(v156,v186,v162)
  v187:u64 = const() {"value":160}
  v188:u64 = const() {"value":79691776}
  v189:usize = int.cast(v187) {"mode":"wrap"}
  _ = buffer.store.u64.le(v156,v189,v188)
  v190:u64 = const() {"value":2847636477}
  v191:u64 = call(v156,v166,v190) {"function":"f3"}
  v192:u64 = const() {"value":8196}
  v193:u64 = const() {"value":2835417056}
  v194:u64 = call(v156,v192,v193) {"function":"f3"}
  v195:u64 = const() {"value":8200}
  v196:u64 = const() {"value":2835484642}
  v197:u64 = call(v156,v195,v196) {"function":"f3"}
  v198:u64 = const() {"value":8204}
  v199:u64 = const() {"value":2835552228}
  v200:u64 = call(v156,v198,v199) {"function":"f3"}
  v201:u64 = const() {"value":8208}
  v202:u64 = const() {"value":4177526943}
  v203:u64 = call(v156,v201,v202) {"function":"f3"}
  v204:u64 = const() {"value":8212}
  v205:u64 = call(v156,v204,v159) {"function":"f4"}
  v206:u64 = const() {"value":8216}
  v207:u64 = const() {"value":872416544}
  v208:u64 = call(v156,v206,v207) {"function":"f3"}
  v209:u64 = const() {"value":8220}
  v210:u64 = const() {"value":1896087583}
  v211:u64 = call(v156,v209,v210) {"function":"f3"}
  v212:u64 = const() {"value":8224}
  v213:u64 = const() {"value":1409287427}
  v214:u64 = call(v156,v212,v213) {"function":"f3"}
  v215:u64 = const() {"value":8228}
  v216:u64 = const() {"value":1897398303}
  v217:u64 = call(v156,v215,v216) {"function":"f3"}
  v218:u64 = const() {"value":8232}
  v219:u64 = const() {"value":1409287330}
  v220:u64 = call(v156,v218,v219) {"function":"f3"}
  v221:u64 = const() {"value":8236}
  v222:u64 = const() {"value":1393064966}
  v223:u64 = call(v156,v221,v222) {"function":"f3"}
  v224:u64 = const() {"value":8240}
  v225:u64 = const() {"value":301997063}
  v226:u64 = call(v156,v224,v225) {"function":"f3"}
  v227:u64 = const() {"value":8244}
  v228:u64 = const() {"value":4177535974}
  v229:u64 = call(v156,v227,v228) {"function":"f3"}
  v230:u64 = const() {"value":8248}
  v231:u64 = const() {"value":2839611360}
  v232:u64 = call(v156,v230,v231) {"function":"f3"}
  v233:u64 = const() {"value":8252}
  v234:u64 = const() {"value":2332491776}
  v235:u64 = call(v156,v233,v234) {"function":"f3"}
  v236:u64 = const() {"value":8256}
  v237:u64 = const() {"value":3406233633}
  v238:u64 = call(v156,v236,v237) {"function":"f3"}
  v239:u64 = const() {"value":8260}
  v240:u64 = const() {"value":2839678946}
  v241:u64 = call(v156,v239,v240) {"function":"f3"}
  v242:u64 = const() {"value":8264}
  v243:u64 = const() {"value":2839746532}
  v244:u64 = call(v156,v242,v243) {"function":"f3"}
  v245:u64 = const() {"value":8268}
  v246:u64 = const() {"value":1895826655}
  v247:u64 = call(v156,v245,v246) {"function":"f3"}
  v248:u64 = const() {"value":8272}
  v249:u64 = const() {"value":1409286208}
  v250:u64 = call(v156,v248,v249) {"function":"f3"}
  v251:u64 = const() {"value":8276}
  v252:u64 = const() {"value":3533740546}
  v253:u64 = call(v156,v251,v252) {"function":"f3"}
  v254:u64 = const() {"value":8280}
  v255:u64 = call(v156,v254,v158) {"function":"f4"}
  v256:u64 = const() {"value":8284}
  v257:u64 = const() {"value":872416000}
  v258:u64 = call(v156,v256,v257) {"function":"f3"}
  v259:u64 = const() {"value":8288}
  v260:u64 = const() {"value":1900281887}
  v261:u64 = call(v156,v259,v260) {"function":"f3"}
  v262:u64 = const() {"value":8292}
  v263:u64 = const() {"value":1409286856}
  v264:u64 = call(v156,v262,v263) {"function":"f3"}
  v265:u64 = const() {"value":8296}
  v266:u64 = const() {"value":4181730278}
  v267:u64 = call(v156,v265,v266) {"function":"f3"}
  v268:u64 = const() {"value":8300}
  v269:u64 = call(v156,v268,v246) {"function":"f3"}
  v270:u64 = const() {"value":8304}
  v271:u64 = const() {"value":1409286401}
  v272:u64 = call(v156,v270,v271) {"function":"f3"}
  v273:u64 = const() {"value":8308}
  v274:u64 = const() {"value":4181726183}
  v275:u64 = call(v156,v273,v274) {"function":"f3"}
  v276:u64 = const() {"value":8312}
  v277:u64 = const() {"value":3107983592}
  v278:u64 = call(v156,v276,v277) {"function":"f3"}
  v279:u64 = const() {"value":8316}
  v280:u64 = const() {"value":1384120361}
  v281:u64 = call(v156,v279,v280) {"function":"f3"}
  v282:u64 = const() {"value":8320}
  v283:u64 = const() {"value":1923094249}
  v284:u64 = call(v156,v282,v283) {"function":"f3"}
  v285:u64 = const() {"value":8324}
  v286:u64 = const() {"value":1795752223}
  v287:u64 = call(v156,v285,v286) {"function":"f3"}
  v288:u64 = const() {"value":8328}
  v289:u64 = const() {"value":1409286561}
  v290:u64 = call(v156,v288,v289) {"function":"f3"}
  v291:u64 = const() {"value":8332}
  v292:u64 = const() {"value":335544333}
  v293:u64 = call(v156,v291,v292) {"function":"f3"}
  v294:u64 = const() {"value":8336}
  v295:u64 = const() {"value":704644065}
  v296:u64 = call(v156,v294,v295) {"function":"f3"}
  v297:u64 = const() {"value":8340}
  v298:u64 = const() {"value":3533740544}
  v299:u64 = call(v156,v297,v298) {"function":"f3"}
  v300:u64 = const() {"value":8344}
  v301:u64 = call(v156,v300,v240) {"function":"f3"}
  v302:u64 = const() {"value":8348}
  v303:u64 = call(v156,v302,v243) {"function":"f3"}
  v304:u64 = const() {"value":8352}
  v305:u64 = const() {"value":4177526918}
  v306:u64 = call(v156,v304,v305) {"function":"f3"}
  v307:u64 = const() {"value":8356}
  v308:u64 = const() {"value":1895830751}
  v309:u64 = call(v156,v307,v308) {"function":"f3"}
  v310:u64 = const() {"value":8360}
  v311:u64 = const() {"value":1409286240}
  v312:u64 = call(v156,v310,v311) {"function":"f3"}
  v313:u64 = const() {"value":8364}
  v314:u64 = call(v156,v313,v159) {"function":"f4"}
  v315:u64 = const() {"value":8368}
  v316:u64 = const() {"value":335544324}
  v317:u64 = call(v156,v315,v316) {"function":"f3"}
  v318:u64 = const() {"value":8372}
  v319:u64 = call(v156,v318,v160) {"function":"f4"}
  v320:u64 = const() {"value":8376}
  v321:u64 = const() {"value":335544322}
  v322:u64 = call(v156,v320,v321) {"function":"f3"}
  v323:u64 = const() {"value":8380}
  v324:u64 = const() {"value":310378528}
  v325:u64 = call(v156,v323,v324) {"function":"f3"}
  v326:u64 = const() {"value":8384}
  v327:u64 = const() {"value":2831514621}
  v328:u64 = call(v156,v326,v327) {"function":"f3"}
  v329:u64 = const() {"value":8388}
  v330:u64 = const() {"value":3596551104}
  v331:u64 = call(v156,v329,v330) {"function":"f3"}
  v332:u32 = int.cast(v162) {"mode":"wrap"}
  ret(v332)
end
fn f1(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:usize = int.cast(v1) {"mode":"wrap"}
  v4:u64 = buffer.load.u64.le(v0,v3)
  v5:u64 = const() {"value":282584257676671}
  v6:bool = compare.ne(v4,v5)
  branch v6 b2(v0,v1,v2,v6) b1(v0,v1,v2)
block b1(v7:readbuf,v8:u64,v9:u64)
  v15:u64 = const() {"value":24}
  v16:u64 = int.add.wrap(v8,v15)
  v17:usize = int.cast(v16) {"mode":"wrap"}
  v18:u64 = buffer.load.u64.le(v7,v17)
  v19:u64 = const() {"value":4194544}
  v20:bool = compare.ne(v18,v19)
  jump b2(v7,v8,v9,v20)
block b2(v11:readbuf,v12:u64,v13:u64,v14:bool)
  branch v14 b3(v11) b4(v11,v12,v13)
block b3(v21:readbuf)
  v27:u64 = const() {"value":0}
  ret(v27)
block b4(v24:readbuf,v25:u64,v26:u64)
  v28:u64 = const() {"value":96}
  v29:u64 = int.add.wrap(v25,v28)
  v30:usize = int.cast(v29) {"mode":"wrap"}
  v31:u64 = buffer.load.u64.le(v24,v30)
  v32:bool = compare.ne(v31,v26)
  branch v32 b6(v24,v25,v32) b5(v24,v25)
block b5(v33:readbuf,v34:u64)
  v41:u64 = const() {"value":128}
  v42:u64 = int.add.wrap(v34,v41)
  v43:usize = int.cast(v42) {"mode":"wrap"}
  v44:u64 = buffer.load.u64.le(v33,v43)
  v45:u64 = const() {"value":131072}
  v46:bool = compare.ne(v44,v45)
  jump b6(v33,v34,v46)
block b6(v37:readbuf,v38:u64,v40:bool)
  branch v40 b7(v37) b8(v37,v38)
block b7(v47:readbuf)
  v53:u64 = const() {"value":0}
  ret(v53)
block b8(v50:readbuf,v51:u64)
  v54:u64 = const() {"value":160}
  v55:u64 = int.add.wrap(v51,v54)
  v56:usize = int.cast(v55) {"mode":"wrap"}
  v57:u64 = buffer.load.u64.le(v50,v56)
  v58:u64 = const() {"value":11796480}
  v59:bool = compare.ne(v57,v58)
  branch v59 b9(v50) b10(v50,v51)
block b9(v60:readbuf)
  v66:u64 = const() {"value":0}
  ret(v66)
block b10(v63:readbuf,v64:u64)
  v67:u64 = const() {"value":8192}
  v68:u64 = int.add.wrap(v64,v67)
  v69:usize = int.cast(v68) {"mode":"wrap"}
  v70:u64 = buffer.load.u64.le(v63,v69)
  v71:u64 = const() {"value":10448355523509058557}
  v72:bool = compare.ne(v70,v71)
  v73:u64 = const() {"value":0}
  v74:u64 = const() {"value":1}
  v75:u64 = select(v72,v73,v74)
  ret(v75)
end
fn f2(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4,v5)
block b1(v6:readbuf,v7:mutbuf,v8:u64,v9:u64,v10:u64,v11:u64)
  v12:u64 = const() {"value":8}
  v13:u64 = int.add.wrap(v11,v12)
  v14:bool = compare.le(v13,v10)
  branch v14 b2(v6,v7,v8,v9,v10,v11) b4(v6,v7,v8,v9,v10,v11)
block b2(v15:readbuf,v16:mutbuf,v17:u64,v18:u64,v19:u64,v20:u64)
  v27:u64 = int.add.wrap(v18,v20)
  v28:u64 = int.add.wrap(v17,v20)
  v29:usize = int.cast(v28) {"mode":"wrap"}
  v30:u64 = buffer.load.u64.le(v15,v29)
  v31:usize = int.cast(v27) {"mode":"wrap"}
  _ = buffer.store.u64.le(v16,v31,v30)
  v32:u64 = const() {"value":8}
  v33:u64 = int.add.wrap(v20,v32)
  jump b1(v15,v16,v17,v18,v19,v33)
block b4(v34:readbuf,v35:mutbuf,v36:u64,v37:u64,v38:u64,v39:u64)
  v40:bool = compare.lt(v39,v38)
  branch v40 b5(v34,v35,v36,v37,v38,v39) b6(v34,v35)
block b5(v41:readbuf,v42:mutbuf,v43:u64,v44:u64,v45:u64,v46:u64)
  v53:u64 = int.add.wrap(v44,v46)
  v54:u64 = int.add.wrap(v43,v46)
  v55:usize = int.cast(v54) {"mode":"wrap"}
  v56:u8 = buffer.load(v41,v55)
  v57:u64 = int.cast(v56) {"mode":"wrap"}
  v58:usize = int.cast(v53) {"mode":"wrap"}
  v59:u8 = int.cast(v57) {"mode":"wrap"}
  _ = buffer.store(v42,v58,v59)
  v60:u64 = const() {"value":1}
  v61:u64 = int.add.wrap(v46,v60)
  jump b4(v41,v42,v43,v44,v45,v61)
block b6(v47:readbuf,v48:mutbuf)
  v62:u64 = const() {"value":1}
  ret(v62)
end
fn f3(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:usize = int.cast(v1) {"mode":"wrap"}
  v4:u8 = int.cast(v2) {"mode":"wrap"}
  _ = buffer.store(v0,v3,v4)
  v5:u64 = const() {"value":1}
  v6:u64 = int.add.wrap(v1,v5)
  v7:u64 = const() {"value":8}
  v8:u64 = int.shr.checked(v2,v7)
  v9:usize = int.cast(v6) {"mode":"wrap"}
  v10:u8 = int.cast(v8) {"mode":"wrap"}
  _ = buffer.store(v0,v9,v10)
  v11:u64 = const() {"value":2}
  v12:u64 = int.add.wrap(v1,v11)
  v13:u64 = const() {"value":16}
  v14:u64 = int.shr.checked(v2,v13)
  v15:usize = int.cast(v12) {"mode":"wrap"}
  v16:u8 = int.cast(v14) {"mode":"wrap"}
  _ = buffer.store(v0,v15,v16)
  v17:u64 = const() {"value":3}
  v18:u64 = int.add.wrap(v1,v17)
  v19:u64 = const() {"value":24}
  v20:u64 = int.shr.checked(v2,v19)
  v21:usize = int.cast(v18) {"mode":"wrap"}
  v22:u8 = int.cast(v20) {"mode":"wrap"}
  _ = buffer.store(v0,v21,v22)
  ret(v5)
end
fn f4(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":2483027968}
  v4:u64 = int.sub.wrap(v2,v1)
  v5:u64 = const() {"value":2}
  v6:u64 = int.shr.checked(v4,v5)
  v7:u64 = bit.or(v3,v6)
  v8:u64 = call(v0,v1,v7) {"function":"f3"}
  ret(v8)
end
