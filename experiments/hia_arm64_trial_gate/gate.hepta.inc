hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":6160}
  v6:bool = compare.ne(v4,v5)
  branch v6 b2(v0,v1,v2,v6) b1(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v15:usize = buffer.len(v8)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":152}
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
  v30:u64 = const() {"value":3544416823225174344}
  v31:bool = compare.ne(v29,v30)
  branch v31 b5(v22,v23,v24) b6(v22,v23,v24)
block b5(v32:readbuf,v33:mutbuf,v34:mutbuf)
  v38:u64 = const() {"value":4294967295}
  v39:u32 = int.cast(v38) {"mode":"wrap"}
  ret(v39)
block b6(v35:readbuf,v36:mutbuf,v37:mutbuf)
  v40:u64 = const() {"value":8}
  v41:usize = int.cast(v40) {"mode":"wrap"}
  v42:u64 = buffer.load.u64.le(v35,v41)
  v43:u64 = const() {"value":50000}
  v44:bool = compare.lt(v42,v43)
  v45:u64 = const() {"value":999999}
  v46:bool = compare.gt(v42,v45)
  v47:bool = bool.or(v44,v46)
  branch v47 b7(v35,v36,v37) b8(v35,v36,v37,v42)
block b7(v48:readbuf,v49:mutbuf,v50:mutbuf)
  v56:u64 = const() {"value":4294967295}
  v57:u32 = int.cast(v56) {"mode":"wrap"}
  ret(v57)
block b8(v52:readbuf,v53:mutbuf,v54:mutbuf,v55:u64)
  v58:u64 = const() {"value":16}
  v59:u64 = const() {"value":24}
  v60:u64 = const() {"value":0}
  jump b9(v52,v53,v54,v55,v58,v59,v60,v60)
block b9(v61:readbuf,v62:mutbuf,v63:mutbuf,v64:u64,v65:u64,v66:u64,v67:u64,v68:u64)
  v69:u64 = const() {"value":4}
  v70:bool = compare.lt(v68,v69)
  branch v70 b10(v61,v62,v63,v64,v65,v66,v67,v68) b11(v61,v62,v63,v64,v67)
block b10(v71:readbuf,v72:mutbuf,v73:mutbuf,v74:u64,v75:u64,v76:u64,v77:u64,v78:u64)
  v87:u64 = const() {"value":0}
  v88:u64 = const() {"value":1}
  jump b12(v71,v72,v73,v74,v75,v76,v77,v78,v87,v87,v88)
block b11(v79:readbuf,v80:mutbuf,v81:mutbuf,v82:u64,v85:u64)
  v307:u64 = const() {"value":0}
  v308:u64 = const() {"value":3544418983644055880}
  v309:usize = int.cast(v307) {"mode":"wrap"}
  _ = buffer.store.u64.le(v80,v309,v308)
  v310:u64 = const() {"value":8}
  v311:usize = int.cast(v310) {"mode":"wrap"}
  _ = buffer.store.u64.le(v80,v311,v82)
  v312:u64 = const() {"value":16}
  v313:usize = int.cast(v312) {"mode":"wrap"}
  _ = buffer.store.u64.le(v80,v313,v85)
  v314:u64 = const() {"value":152}
  v315:u32 = int.cast(v314) {"mode":"wrap"}
  ret(v315)
block b12(v89:readbuf,v90:mutbuf,v91:mutbuf,v92:u64,v93:u64,v94:u64,v95:u64,v96:u64,v97:u64,v98:u64,v99:u64)
  v100:u64 = const() {"value":4}
  v101:bool = compare.lt(v97,v100)
  branch v101 b13(v89,v90,v91,v92,v93,v94,v95,v96,v97,v98,v99) b14(v89,v90,v91,v92,v93,v94,v95,v96,v98,v99)
block b13(v102:readbuf,v103:mutbuf,v104:mutbuf,v105:u64,v106:u64,v107:u64,v108:u64,v109:u64,v110:u64,v111:u64,v112:u64)
  v124:u64 = const() {"value":0}
  jump b15(v102,v103,v104,v105,v106,v107,v108,v109,v110,v111,v112,v124,v124)
block b14(v113:readbuf,v114:mutbuf,v115:mutbuf,v116:u64,v117:u64,v118:u64,v119:u64,v120:u64,v122:u64,v123:u64)
  v264:u64 = const() {"value":64}
  v265:bool = compare.ge(v122,v264)
  v266:u64 = const() {"value":1}
  v267:bool = compare.eq(v123,v266)
  v268:bool = bool.and(v265,v267)
  branch v268 b22(v113,v114,v115,v116,v117,v118,v119,v120) b24(v113,v114,v115,v116,v117,v118,v119,v120)
block b15(v125:readbuf,v126:mutbuf,v127:mutbuf,v128:u64,v129:u64,v130:u64,v131:u64,v132:u64,v133:u64,v134:u64,v135:u64,v136:u64,v137:u64)
  v138:u64 = const() {"value":24}
  v139:bool = compare.lt(v136,v138)
  branch v139 b16(v125,v126,v127,v128,v129,v130,v131,v132,v133,v134,v135,v136,v137) b17(v125,v126,v127,v128,v129,v130,v131,v132,v133,v134,v135,v137)
block b16(v140:readbuf,v141:mutbuf,v142:mutbuf,v143:u64,v144:u64,v145:u64,v146:u64,v147:u64,v148:u64,v149:u64,v150:u64,v151:u64,v152:u64)
  v166:usize = int.cast(v144) {"mode":"wrap"}
  v167:u64 = buffer.load.u64.le(v140,v166)
  v168:bool = compare.ne(v167,v148)
  branch v168 b18(v140,v141,v142) b19(v140,v141,v142,v143,v144,v145,v146,v147,v148,v149,v150,v151,v152)
block b17(v153:readbuf,v154:mutbuf,v155:mutbuf,v156:u64,v157:u64,v158:u64,v159:u64,v160:u64,v161:u64,v162:u64,v163:u64,v165:u64)
  v254:usize = int.cast(v158) {"mode":"wrap"}
  _ = buffer.store.u64.le(v154,v254,v165)
  v255:u64 = const() {"value":8}
  v256:u64 = int.add.wrap(v158,v255)
  v257:u64 = int.add.wrap(v162,v165)
  v258:u64 = const() {"value":13}
  v259:bool = compare.lt(v165,v258)
  v260:u64 = const() {"value":0}
  v261:u64 = select(v259,v260,v163)
  v262:u64 = const() {"value":1}
  v263:u64 = int.add.wrap(v161,v262)
  jump b12(v153,v154,v155,v156,v157,v256,v159,v160,v263,v257,v261)
block b18(v169:readbuf,v170:mutbuf,v171:mutbuf)
  v195:u64 = const() {"value":4294967295}
  v196:u32 = int.cast(v195) {"mode":"wrap"}
  ret(v196)
block b19(v182:readbuf,v183:mutbuf,v184:mutbuf,v185:u64,v186:u64,v187:u64,v188:u64,v189:u64,v190:u64,v191:u64,v192:u64,v193:u64,v194:u64)
  v197:u64 = const() {"value":8}
  v198:u64 = int.add.wrap(v186,v197)
  v199:usize = int.cast(v198) {"mode":"wrap"}
  v200:u64 = buffer.load.u64.le(v182,v199)
  v201:u64 = const() {"value":4294967295}
  v202:u64 = bit.and(v200,v201)
  v203:u64 = const() {"value":32}
  v204:u64 = int.shr.checked(v200,v203)
  v205:u64 = const() {"value":0}
  v206:bool = compare.eq(v202,v205)
  v207:bool = compare.eq(v204,v205)
  v208:bool = bool.or(v206,v207)
  branch v208 b20(v182,v183,v184) b21(v182,v183,v184,v185,v186,v187,v188,v189,v190,v191,v192,v193,v194,v202,v204)
block b20(v209:readbuf,v210:mutbuf,v211:mutbuf)
  v241:u64 = const() {"value":4294967295}
  v242:u32 = int.cast(v241) {"mode":"wrap"}
  ret(v242)
block b21(v225:readbuf,v226:mutbuf,v227:mutbuf,v228:u64,v229:u64,v230:u64,v231:u64,v232:u64,v233:u64,v234:u64,v235:u64,v236:u64,v237:u64,v239:u64,v240:u64)
  v243:u64 = const() {"value":1000000}
  v244:u64 = int.mul.wrap(v239,v243)
  v245:u64 = int.sub.wrap(v243,v228)
  v246:u64 = int.mul.wrap(v240,v245)
  v247:bool = compare.le(v244,v246)
  v248:u64 = const() {"value":1}
  v249:u64 = int.add.wrap(v237,v248)
  v250:u64 = select(v247,v249,v237)
  v251:u64 = const() {"value":16}
  v252:u64 = int.add.wrap(v229,v251)
  v253:u64 = int.add.wrap(v236,v248)
  jump b15(v225,v226,v227,v228,v252,v230,v231,v232,v233,v234,v235,v253,v250)
block b22(v269:readbuf,v270:mutbuf,v271:mutbuf,v272:u64,v273:u64,v274:u64,v275:u64,v276:u64)
  v291:u64 = const() {"value":1}
  v292:u64 = int.shl.checked(v291,v276)
  v293:u64 = bit.or(v275,v292)
  jump b24(v269,v270,v271,v272,v273,v274,v293,v276)
block b24(v294:readbuf,v295:mutbuf,v296:mutbuf,v297:u64,v298:u64,v299:u64,v300:u64,v301:u64)
  v305:u64 = const() {"value":1}
  v306:u64 = int.add.wrap(v301,v305)
  jump b9(v294,v295,v296,v297,v298,v299,v300,v306)
end
