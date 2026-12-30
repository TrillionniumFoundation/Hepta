hia-asm.v1 hepta.hia.program.v9 darwin_object
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":8}
  v6:bool = compare.lt(v4,v5)
  branch v6 b2(v0,v1,v2,v4,v6) b1(v0,v1,v2,v4)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf,v10:u64)
  v17:u64 = const() {"value":1048576}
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
  v60:u64 = const() {"value":3345456959416527208}
  v61:bool = compare.ne(v59,v60)
  branch v61 b9(v51,v52,v53) b10(v51,v52,v53,v54)
block b9(v62:readbuf,v63:mutbuf,v64:mutbuf)
  v70:u64 = const() {"value":4294967295}
  v71:u32 = int.cast(v70) {"mode":"wrap"}
  ret(v71)
block b10(v66:readbuf,v67:mutbuf,v68:mutbuf,v69:u64)
  v72:u64 = const() {"value":2097152}
  v73:u64 = const() {"value":0}
  v74:u64 = call(v66,v67,v68,v73,v69,v72) {"function":"f3"}
  v75:u64 = const() {"value":8192}
  v76:bool = compare.le(v74,v75)
  v77:u64 = const() {"value":1048576}
  v78:bool = compare.gt(v74,v77)
  v79:bool = bool.or(v76,v78)
  branch v79 b11(v66,v67,v68) b12(v66,v67,v68,v72,v74)
block b11(v80:readbuf,v81:mutbuf,v82:mutbuf)
  v92:u64 = const() {"value":4294967295}
  v93:u32 = int.cast(v92) {"mode":"wrap"}
  ret(v93)
block b12(v86:readbuf,v87:mutbuf,v88:mutbuf,v90:u64,v91:u64)
  v94:usize = int.cast(v90) {"mode":"wrap"}
  v95:u64 = buffer.load.u64.le(v88,v94)
  v96:u64 = const() {"value":282584257676671}
  v97:bool = compare.ne(v95,v96)
  branch v97 b13(v86,v87,v88) b14(v86,v87,v88,v90,v91)
block b13(v98:readbuf,v99:mutbuf,v100:mutbuf)
  v110:u64 = const() {"value":4294967295}
  v111:u32 = int.cast(v110) {"mode":"wrap"}
  ret(v111)
block b14(v104:readbuf,v105:mutbuf,v106:mutbuf,v108:u64,v109:u64)
  v112:u64 = const() {"value":96}
  v113:u64 = int.add.wrap(v108,v112)
  v114:usize = int.cast(v113) {"mode":"wrap"}
  v115:u64 = buffer.load.u64.le(v106,v114)
  v116:u64 = const() {"value":8192}
  v117:bool = compare.le(v115,v116)
  v118:bool = compare.gt(v115,v109)
  v119:bool = bool.or(v117,v118)
  v120:u64 = const() {"value":3}
  v121:u64 = bit.and(v115,v120)
  v122:u64 = const() {"value":0}
  v123:bool = compare.ne(v121,v122)
  v124:bool = bool.or(v119,v123)
  branch v124 b15(v104,v105,v106) b16(v104,v105,v106,v108,v115)
block b15(v125:readbuf,v126:mutbuf,v127:mutbuf)
  v139:u64 = const() {"value":4294967295}
  v140:u32 = int.cast(v139) {"mode":"wrap"}
  ret(v140)
block b16(v132:readbuf,v133:mutbuf,v134:mutbuf,v136:u64,v138:u64)
  v141:u64 = const() {"value":8192}
  v142:u64 = int.sub.wrap(v138,v141)
  v143:u64 = const() {"value":786432}
  v144:bool = compare.gt(v142,v143)
  branch v144 b17(v132,v133,v134) b18(v132,v133,v134,v136,v142)
block b17(v145:readbuf,v146:mutbuf,v147:mutbuf)
  v161:u64 = const() {"value":4294967295}
  v162:u32 = int.cast(v161) {"mode":"wrap"}
  ret(v162)
block b18(v153:readbuf,v154:mutbuf,v155:mutbuf,v157:u64,v160:u64)
  v163:u64 = const() {"value":320}
  v164:u64 = int.add.wrap(v163,v160)
  v165:u64 = const() {"value":7}
  v166:u64 = int.add.wrap(v164,v165)
  v167:u64 = const() {"value":4294967288}
  v168:u64 = bit.and(v166,v167)
  v169:u64 = const() {"value":16}
  v170:u64 = int.add.wrap(v168,v169)
  v171:u64 = const() {"value":0}
  v172:u64 = int.add.wrap(v170,v169)
  v173:usize = int.cast(v171) {"mode":"wrap"}
  v174:usize = int.cast(v172) {"mode":"wrap"}
  v175:u8 = int.cast(v171) {"mode":"wrap"}
  _ = buffer.fill_range(v154,v173,v174,v175)
  v176:u64 = call(v154,v160) {"function":"f1"}
  v177:u64 = const() {"value":160}
  v178:usize = int.cast(v177) {"mode":"wrap"}
  _ = buffer.store.u64.le(v154,v178,v168)
  v179:u64 = const() {"value":216}
  v180:u64 = const() {"value":1}
  v181:u64 = const() {"value":32}
  v182:u64 = int.shl.checked(v180,v181)
  v183:u64 = bit.or(v168,v182)
  v184:usize = int.cast(v179) {"mode":"wrap"}
  _ = buffer.store.u64.le(v154,v184,v183)
  v185:u64 = const() {"value":224}
  v186:u64 = const() {"value":12}
  v187:u64 = int.shl.checked(v186,v181)
  v188:u64 = bit.or(v170,v187)
  v189:usize = int.cast(v185) {"mode":"wrap"}
  _ = buffer.store.u64.le(v154,v189,v188)
  v190:u64 = const() {"value":256}
  v191:usize = int.cast(v190) {"mode":"wrap"}
  _ = buffer.store.u64.le(v154,v191,v180)
  v192:u64 = const() {"value":15}
  v193:u64 = int.shl.checked(v192,v181)
  v194:u64 = bit.or(v180,v193)
  v195:u64 = const() {"value":40}
  v196:u64 = int.shl.checked(v180,v195)
  v197:u64 = bit.or(v194,v196)
  v198:usize = int.cast(v168) {"mode":"wrap"}
  _ = buffer.store.u64.le(v154,v198,v197)
  v199:u64 = const() {"value":7954869188804763392}
  v200:usize = int.cast(v170) {"mode":"wrap"}
  _ = buffer.store.u64.le(v154,v200,v199)
  v201:u64 = const() {"value":8}
  v202:u64 = int.add.wrap(v170,v201)
  v203:u64 = const() {"value":7959156}
  v204:usize = int.cast(v202) {"mode":"wrap"}
  _ = buffer.store.u64.le(v154,v204,v203)
  jump b19(v153,v154,v155,v157,v160,v170,v171)
block b19(v205:readbuf,v206:mutbuf,v207:mutbuf,v209:u64,v212:u64,v214:u64,v215:u64)
  v216:u64 = const() {"value":8}
  v217:u64 = int.add.wrap(v215,v216)
  v218:bool = compare.le(v217,v212)
  branch v218 b20(v205,v206,v207,v209,v212,v214,v215) b22(v205,v206,v207,v209,v212,v214,v215)
block b20(v219:readbuf,v220:mutbuf,v221:mutbuf,v223:u64,v226:u64,v228:u64,v229:u64)
  v241:u64 = const() {"value":320}
  v242:u64 = int.add.wrap(v241,v229)
  v243:u64 = const() {"value":8192}
  v244:u64 = int.add.wrap(v223,v243)
  v245:u64 = int.add.wrap(v244,v229)
  v246:usize = int.cast(v245) {"mode":"wrap"}
  v247:u64 = buffer.load.u64.le(v221,v246)
  v248:usize = int.cast(v242) {"mode":"wrap"}
  _ = buffer.store.u64.le(v220,v248,v247)
  v249:u64 = const() {"value":8}
  v250:u64 = int.add.wrap(v229,v249)
  jump b19(v219,v220,v221,v223,v226,v228,v250)
block b22(v251:readbuf,v252:mutbuf,v253:mutbuf,v255:u64,v258:u64,v260:u64,v261:u64)
  v262:bool = compare.lt(v261,v258)
  branch v262 b23(v251,v252,v253,v255,v258,v260,v261) b24(v251,v252,v253,v260)
block b23(v263:readbuf,v264:mutbuf,v265:mutbuf,v267:u64,v270:u64,v272:u64,v273:u64)
  v285:u64 = const() {"value":320}
  v286:u64 = int.add.wrap(v285,v273)
  v287:u64 = const() {"value":8192}
  v288:u64 = int.add.wrap(v267,v287)
  v289:u64 = int.add.wrap(v288,v273)
  v290:usize = int.cast(v289) {"mode":"wrap"}
  v291:u8 = buffer.load(v265,v290)
  v292:u64 = int.cast(v291) {"mode":"wrap"}
  v293:usize = int.cast(v286) {"mode":"wrap"}
  v294:u8 = int.cast(v292) {"mode":"wrap"}
  _ = buffer.store(v264,v293,v294)
  v295:u64 = const() {"value":1}
  v296:u64 = int.add.wrap(v273,v295)
  jump b22(v263,v264,v265,v267,v270,v272,v296)
block b24(v274:readbuf,v275:mutbuf,v276:mutbuf,v283:u64)
  v297:u64 = const() {"value":12}
  v298:u64 = int.add.wrap(v283,v297)
  v299:u32 = int.cast(v298) {"mode":"wrap"}
  ret(v299)
end
fn f1(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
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
fn f2(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45056}
  ret(v6)
end
fn f3(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45057}
  ret(v6)
end
fn f4(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45058}
  ret(v6)
end
fn f5(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45059}
  ret(v6)
end
fn f6(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64,v5:u64)
  v6:u64 = const() {"value":45060}
  ret(v6)
end
