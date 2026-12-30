fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:usize = buffer.len(v1)
  v5:usize = buffer.len(v2)
  v6:usize = const() {"value":65552}
  v7:bool = compare.le(v3,v6)
  v8:usize = const() {"value":18}
  v9:bool = compare.ge(v3,v8)
  v10:bool = bool.and(v7,v9)
  v11:usize = const() {"value":8388608}
  v12:bool = compare.eq(v4,v11)
  v13:bool = bool.and(v10,v12)
  v14:usize = const() {"value":16777216}
  v15:bool = compare.eq(v5,v14)
  v16:bool = bool.and(v13,v15)
  branch v16 b2(v0,v1,v2) b1()
block b1()
  v17:u32 = const() {"value":4294967295}
  ret(v17)
block b2(v18:readbuf,v19:mutbuf,v20:mutbuf)
  v21:usize = const() {"value":0}
  v22:u64 = buffer.load.u64.le(v18,v21)
  v23:usize = int.cast(v22) {"mode":"wrap"}
  v24:usize = const() {"value":32768}
  v25:bool = compare.le(v23,v24)
  v26:usize = const() {"value":1}
  v27:bool = compare.ge(v23,v26)
  v28:bool = bool.and(v25,v27)
  branch v28 b4(v18,v19,v20,v23) b3()
block b3()
  v29:u32 = const() {"value":4294967295}
  ret(v29)
block b4(v30:readbuf,v31:mutbuf,v32:mutbuf,v33:usize)
  v34:usize = const() {"value":8}
  v35:u64 = buffer.load.u64.le(v30,v34)
  v36:usize = int.cast(v35) {"mode":"wrap"}
  v37:usize = const() {"value":32768}
  v38:bool = compare.le(v36,v37)
  v39:usize = const() {"value":1}
  v40:bool = compare.ge(v36,v39)
  v41:bool = bool.and(v38,v40)
  branch v41 b6(v30,v31,v32,v33,v36) b5()
block b5()
  v42:u32 = const() {"value":4294967295}
  ret(v42)
block b6(v43:readbuf,v44:mutbuf,v45:mutbuf,v46:usize,v47:usize)
  v48:usize = int.add.wrap(v46,v47)
  v49:usize = const() {"value":16}
  v50:usize = int.add.wrap(v48,v49)
  v51:usize = buffer.len(v43)
  v52:bool = compare.eq(v50,v51)
  branch v52 b8(v43,v44,v45,v46,v47) b7()
block b7()
  v53:u32 = const() {"value":4294967295}
  ret(v53)
block b8(v54:readbuf,v55:mutbuf,v56:mutbuf,v57:usize,v58:usize)
  v59:usize = const() {"value":1048576}
  v60:buffer,v61:bool = buffer.try_new(v59)
  branch v61 b10(v54,v55,v56,v57,v58,v60) b9(v60)
block b9(v62:buffer)
  _ = owner.drop(v62)
  v63:u32 = const() {"value":4294967294}
  ret(v63)
block b10(v64:readbuf,v65:mutbuf,v66:mutbuf,v67:usize,v68:usize,v69:buffer)
  v70:buffer,v71:bool = buffer.try_new(v67)
  branch v71 b12(v64,v65,v66,v67,v68,v69,v70) b11(v69,v70)
block b11(v72:buffer,v73:buffer)
  _ = owner.drop(v72)
  _ = owner.drop(v73)
  v74:u32 = const() {"value":4294967294}
  ret(v74)
block b12(v75:readbuf,v76:mutbuf,v77:mutbuf,v78:usize,v79:usize,v80:buffer,v81:buffer)
  v82:usize = const() {"value":16}
  v83:mutbuf = borrow.mut(v81)
  v84:usize = const() {"value":0}
  _ = buffer.copy_range(v83,v75,v84,v82,v78)
  _ = loan.end(v83)
  v85:usize = const() {"value":0}
  v86:usize = const() {"value":1048576}
  v87:u8 = const() {"value":0}
  _ = buffer.fill_range(v77,v85,v86,v87)
  v88:usize = const() {"value":40}
  v89:u64 = const() {"value":0}
  _ = buffer.store.u64.le(v77,v88,v89)
  v90:usize = const() {"value":48}
  v91:u64 = const() {"value":2048}
  _ = buffer.store.u64.le(v77,v90,v91)
  v92:usize = const() {"value":56}
  v93:u64 = const() {"value":48}
  _ = buffer.store.u64.le(v77,v92,v93)
  v94:readbuf = borrow.read(v81)
  v95:mutbuf = borrow.mut(v80)
  v96:u32 = call(v94,v95,v77) {"function":"f1"}
  v97:usize = int.cast(v96) {"mode":"wrap"}
  _ = loan.end(v95)
  _ = loan.end(v94)
  _ = owner.drop(v81)
  v98:usize = const() {"value":131072}
  v99:bool = compare.le(v97,v98)
  v100:usize = const() {"value":65}
  v101:bool = compare.ge(v97,v100)
  v102:bool = bool.and(v99,v101)
  branch v102 b14(v75,v76,v77,v78,v79,v97,v80) b13(v80)
block b13(v103:buffer)
  _ = owner.drop(v103)
  v104:u32 = const() {"value":4294967280}
  ret(v104)
block b14(v105:readbuf,v106:mutbuf,v107:mutbuf,v108:usize,v109:usize,v110:usize,v111:buffer)
  v112:buffer,v113:bool = buffer.try_new(v110)
  branch v113 b16(v105,v106,v107,v108,v109,v110,v111,v112) b15(v111,v112)
block b15(v114:buffer,v115:buffer)
  _ = owner.drop(v114)
  _ = owner.drop(v115)
  v116:u32 = const() {"value":4294967294}
  ret(v116)
block b16(v117:readbuf,v118:mutbuf,v119:mutbuf,v120:usize,v121:usize,v122:usize,v123:buffer,v124:buffer)
  v125:usize = const() {"value":0}
  v126:mutbuf = borrow.mut(v124)
  v127:readbuf = borrow.read(v123)
  _ = buffer.copy_range(v126,v127,v125,v125,v122)
  _ = loan.end(v127)
  _ = loan.end(v126)
  v128:usize = const() {"value":0}
  v129:usize = const() {"value":1048576}
  v130:u8 = const() {"value":0}
  _ = buffer.fill_range(v119,v128,v129,v130)
  v131:mutbuf = borrow.mut(v123)
  v132:usize = const() {"value":0}
  v133:usize = const() {"value":1048576}
  v134:u8 = const() {"value":0}
  _ = buffer.fill_range(v131,v132,v133,v134)
  v135:readbuf = borrow.read(v124)
  v136:u32 = call(v135,v131,v119) {"function":"f49"}
  v137:usize = int.cast(v136) {"mode":"wrap"}
  _ = loan.end(v131)
  _ = loan.end(v135)
  _ = owner.drop(v124)
  v138:usize = const() {"value":262144}
  v139:bool = compare.le(v137,v138)
  v140:usize = const() {"value":64}
  v141:bool = compare.ge(v137,v140)
  v142:bool = bool.and(v139,v141)
  branch v142 b18(v117,v118,v119,v120,v121,v137,v123) b17(v123)
block b17(v143:buffer)
  _ = owner.drop(v143)
  v144:u32 = const() {"value":4294967282}
  ret(v144)
block b18(v145:readbuf,v146:mutbuf,v147:mutbuf,v148:usize,v149:usize,v150:usize,v151:buffer)
  v152:buffer,v153:bool = buffer.try_new(v150)
  branch v153 b20(v145,v146,v147,v148,v149,v150,v151,v152) b19(v151,v152)
block b19(v154:buffer,v155:buffer)
  _ = owner.drop(v154)
  _ = owner.drop(v155)
  v156:u32 = const() {"value":4294967294}
  ret(v156)
block b20(v157:readbuf,v158:mutbuf,v159:mutbuf,v160:usize,v161:usize,v162:usize,v163:buffer,v164:buffer)
  v165:usize = const() {"value":0}
  v166:mutbuf = borrow.mut(v164)
  v167:readbuf = borrow.read(v163)
  _ = buffer.copy_range(v166,v167,v165,v165,v162)
  _ = loan.end(v166)
  _ = loan.end(v167)
  v168:buffer,v169:bool = buffer.try_new(v161)
  branch v169 b22(v157,v158,v159,v162,v160,v161,v163,v164,v168) b21(v163,v164,v168)
block b21(v170:buffer,v171:buffer,v172:buffer)
  _ = owner.drop(v170)
  _ = owner.drop(v171)
  _ = owner.drop(v172)
  v173:u32 = const() {"value":4294967294}
  ret(v173)
block b22(v174:readbuf,v175:mutbuf,v176:mutbuf,v177:usize,v178:usize,v179:usize,v180:buffer,v181:buffer,v182:buffer)
  v183:usize = const() {"value":16}
  v184:usize = int.add.wrap(v183,v178)
  v185:mutbuf = borrow.mut(v182)
  v186:usize = const() {"value":0}
  _ = buffer.copy_range(v185,v174,v186,v184,v179)
  _ = loan.end(v185)
  v187:usize = const() {"value":0}
  v188:usize = const() {"value":1048576}
  v189:u8 = const() {"value":0}
  _ = buffer.fill_range(v176,v187,v188,v189)
  v190:usize = const() {"value":40}
  v191:u64 = const() {"value":1}
  _ = buffer.store.u64.le(v176,v190,v191)
  v192:usize = const() {"value":48}
  v193:u64 = const() {"value":2048}
  _ = buffer.store.u64.le(v176,v192,v193)
  v194:usize = const() {"value":56}
  v195:u64 = const() {"value":48}
  _ = buffer.store.u64.le(v176,v194,v195)
  v196:readbuf = borrow.read(v182)
  v197:mutbuf = borrow.mut(v180)
  v198:u32 = call(v196,v197,v176) {"function":"f1"}
  v199:usize = int.cast(v198) {"mode":"wrap"}
  _ = loan.end(v197)
  _ = loan.end(v196)
  _ = owner.drop(v182)
  v200:usize = const() {"value":131072}
  v201:bool = compare.le(v199,v200)
  v202:usize = const() {"value":65}
  v203:bool = compare.ge(v199,v202)
  v204:bool = bool.and(v201,v203)
  branch v204 b24(v174,v175,v176,v177,v199,v180,v181) b23(v180,v181)
block b23(v205:buffer,v206:buffer)
  _ = owner.drop(v205)
  _ = owner.drop(v206)
  v207:u32 = const() {"value":4294967281}
  ret(v207)
block b24(v208:readbuf,v209:mutbuf,v210:mutbuf,v211:usize,v212:usize,v213:buffer,v214:buffer)
  v215:buffer,v216:bool = buffer.try_new(v212)
  branch v216 b26(v208,v209,v210,v211,v212,v213,v214,v215) b25(v213,v214,v215)
block b25(v217:buffer,v218:buffer,v219:buffer)
  _ = owner.drop(v217)
  _ = owner.drop(v218)
  _ = owner.drop(v219)
  v220:u32 = const() {"value":4294967294}
  ret(v220)
block b26(v221:readbuf,v222:mutbuf,v223:mutbuf,v224:usize,v225:usize,v226:buffer,v227:buffer,v228:buffer)
  v229:usize = const() {"value":0}
  v230:mutbuf = borrow.mut(v228)
  v231:readbuf = borrow.read(v226)
  _ = buffer.copy_range(v230,v231,v229,v229,v225)
  _ = loan.end(v231)
  _ = loan.end(v230)
  v232:usize = const() {"value":0}
  v233:usize = const() {"value":1048576}
  v234:u8 = const() {"value":0}
  _ = buffer.fill_range(v223,v232,v233,v234)
  v235:mutbuf = borrow.mut(v226)
  v236:usize = const() {"value":0}
  v237:usize = const() {"value":1048576}
  v238:u8 = const() {"value":0}
  _ = buffer.fill_range(v235,v236,v237,v238)
  v239:readbuf = borrow.read(v228)
  v240:u32 = call(v239,v235,v223) {"function":"f49"}
  v241:usize = int.cast(v240) {"mode":"wrap"}
  _ = loan.end(v235)
  _ = loan.end(v239)
  _ = owner.drop(v228)
  v242:usize = const() {"value":262144}
  v243:bool = compare.le(v241,v242)
  v244:usize = const() {"value":64}
  v245:bool = compare.ge(v241,v244)
  v246:bool = bool.and(v243,v245)
  branch v246 b28(v221,v222,v223,v224,v241,v226,v227) b27(v226,v227)
block b27(v247:buffer,v248:buffer)
  _ = owner.drop(v247)
  _ = owner.drop(v248)
  v249:u32 = const() {"value":4294967283}
  ret(v249)
block b28(v250:readbuf,v251:mutbuf,v252:mutbuf,v253:usize,v254:usize,v255:buffer,v256:buffer)
  v257:buffer,v258:bool = buffer.try_new(v254)
  branch v258 b30(v250,v251,v252,v253,v254,v255,v256,v257) b29(v255,v256,v257)
block b29(v259:buffer,v260:buffer,v261:buffer)
  _ = owner.drop(v259)
  _ = owner.drop(v260)
  _ = owner.drop(v261)
  v262:u32 = const() {"value":4294967294}
  ret(v262)
block b30(v263:readbuf,v264:mutbuf,v265:mutbuf,v266:usize,v267:usize,v268:buffer,v269:buffer,v270:buffer)
  v271:usize = const() {"value":0}
  v272:mutbuf = borrow.mut(v270)
  v273:readbuf = borrow.read(v268)
  _ = buffer.copy_range(v272,v273,v271,v271,v267)
  _ = loan.end(v272)
  _ = loan.end(v273)
  _ = owner.drop(v268)
  v274:usize = int.add.wrap(v266,v267)
  v275:usize = const() {"value":50}
  v276:usize = int.add.wrap(v274,v275)
  v277:buffer,v278:bool = buffer.try_new(v276)
  branch v278 b32(v263,v264,v265,v266,v267,v269,v270,v277) b31(v269,v270,v277)
block b31(v279:buffer,v280:buffer,v281:buffer)
  _ = owner.drop(v279)
  _ = owner.drop(v280)
  _ = owner.drop(v281)
  v282:u32 = const() {"value":4294967294}
  ret(v282)
block b32(v283:readbuf,v284:mutbuf,v285:mutbuf,v286:usize,v287:usize,v288:buffer,v289:buffer,v290:buffer)
  v291:mutbuf = borrow.mut(v290)
  v292:usize = const() {"value":0}
  v293:u64 = const() {"value":3544415706399459656}
  _ = buffer.store.u64.le(v291,v292,v293)
  v294:usize = const() {"value":8}
  v295:u64 = const() {"value":2}
  _ = buffer.store.u64.le(v291,v294,v295)
  v296:usize = const() {"value":16}
  v297:u64 = const() {"value":2}
  _ = buffer.store.u64.le(v291,v296,v297)
  v298:usize = const() {"value":24}
  v299:u64 = const() {"value":0}
  _ = buffer.store.u64.le(v291,v298,v299)
  v300:usize = const() {"value":32}
  v301:u64 = const() {"value":12390}
  _ = buffer.store.u64.le(v291,v300,v301)
  v302:usize = const() {"value":0}
  v303:usize = const() {"value":34}
  v304:u64 = int.cast(v286) {"mode":"wrap"}
  _ = buffer.store.u64.le(v291,v303,v304)
  v305:usize = const() {"value":8}
  v306:usize = int.add.wrap(v303,v305)
  v307:readbuf = borrow.read(v288)
  _ = buffer.copy_range(v291,v307,v306,v302,v286)
  _ = loan.end(v307)
  _ = owner.drop(v288)
  v308:usize = int.add.wrap(v306,v286)
  v309:u64 = int.cast(v287) {"mode":"wrap"}
  _ = buffer.store.u64.le(v291,v308,v309)
  v310:usize = const() {"value":8}
  v311:usize = int.add.wrap(v308,v310)
  v312:readbuf = borrow.read(v289)
  _ = buffer.copy_range(v291,v312,v311,v302,v287)
  _ = loan.end(v312)
  _ = owner.drop(v289)
  v313:usize = int.add.wrap(v311,v287)
  _ = loan.end(v291)
  v314:usize = const() {"value":0}
  v315:usize = const() {"value":16777216}
  v316:u8 = const() {"value":0}
  _ = buffer.fill_range(v285,v314,v315,v316)
  v317:readbuf = borrow.read(v290)
  v318:u32 = call(v317,v284,v285) {"function":"f120"}
  _ = loan.end(v317)
  _ = owner.drop(v290)
  ret(v318)
end
