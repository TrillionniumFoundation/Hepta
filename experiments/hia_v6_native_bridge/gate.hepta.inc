hia-asm.v1 hepta.hia.program.v8 selfhost_exec
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":33}
  v6:bool = compare.lt(v4,v5)
  branch v6 b2(v0,v1,v2,v4,v6) b1(v0,v1,v2,v4)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf,v10:u64)
  v17:u64 = const() {"value":65536}
  v18:bool = compare.gt(v10,v17)
  jump b2(v7,v8,v9,v10,v18)
block b2(v12:readbuf,v13:mutbuf,v14:mutbuf,v15:u64,v16:bool)
  branch v16 b4(v12,v13,v14,v15,v16) b3(v12,v13,v14,v15)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf,v22:u64)
  v29:usize = buffer.len(v20)
  v30:u64 = int.cast(v29) {"mode":"wrap"}
  v31:bool = compare.lt(v30,v22)
  jump b4(v19,v20,v21,v22,v31)
block b4(v24:readbuf,v25:mutbuf,v26:mutbuf,v27:u64,v28:bool)
  branch v28 b5(v24,v25,v26) b6(v24,v25,v26,v27)
block b5(v32:readbuf,v33:mutbuf,v34:mutbuf)
  v40:u64 = const() {"value":4294967295}
  v41:u32 = int.cast(v40) {"mode":"wrap"}
  ret(v41)
block b6(v36:readbuf,v37:mutbuf,v38:mutbuf,v39:u64)
  v42:u64 = call(v36) {"function":"f80"}
  v43:u64 = const() {"value":0}
  v44:bool = compare.eq(v42,v43)
  branch v44 b7(v36,v37,v38) b8(v36,v37,v38,v39)
block b7(v45:readbuf,v46:mutbuf,v47:mutbuf)
  v53:u64 = const() {"value":4294967295}
  v54:u32 = int.cast(v53) {"mode":"wrap"}
  ret(v54)
block b8(v49:readbuf,v50:mutbuf,v51:mutbuf,v52:u64)
  v55:u32 = call(v49,v50,v51) {"function":"f76"}
  v56:u64 = int.cast(v55) {"mode":"wrap"}
  v57:u64 = call(v56) {"function":"f28"}
  v58:u64 = const() {"value":0}
  v59:bool = compare.ne(v57,v58)
  branch v59 b9(v49,v50,v51) b10(v49,v50,v51,v52)
block b9(v60:readbuf,v61:mutbuf,v62:mutbuf)
  v68:u64 = const() {"value":4294967295}
  v69:u32 = int.cast(v68) {"mode":"wrap"}
  ret(v69)
block b10(v64:readbuf,v65:mutbuf,v66:mutbuf,v67:u64)
  v70:u64 = const() {"value":0}
  v71:u64 = const() {"value":1}
  v72:u64 = call(v66,v70,v71) {"function":"f17"}
  v73:u64 = call(v66,v72) {"function":"f42"}
  v74:u64 = const() {"value":6}
  v75:bool = compare.ne(v73,v74)
  branch v75 b11(v64,v65,v66) b12(v64,v65,v66,v67)
block b11(v76:readbuf,v77:mutbuf,v78:mutbuf)
  v84:u64 = const() {"value":4294967295}
  v85:u32 = int.cast(v84) {"mode":"wrap"}
  ret(v85)
block b12(v80:readbuf,v81:mutbuf,v82:mutbuf,v83:u64)
  v86:u64 = call(v82) {"function":"f77"}
  v87:u64 = const() {"value":0}
  v88:bool = compare.eq(v86,v87)
  branch v88 b13(v80,v81,v82) b14(v80,v81,v82,v83)
block b13(v89:readbuf,v90:mutbuf,v91:mutbuf)
  v97:u64 = const() {"value":4294967295}
  v98:u32 = int.cast(v97) {"mode":"wrap"}
  ret(v98)
block b14(v93:readbuf,v94:mutbuf,v95:mutbuf,v96:u64)
  v99:u64 = const() {"value":0}
  jump b15(v93,v94,v95,v96,v99)
block b15(v100:readbuf,v101:mutbuf,v102:mutbuf,v103:u64,v104:u64)
  v105:bool = compare.lt(v104,v103)
  branch v105 b16(v100,v101,v102,v103,v104) b17(v100,v101,v102,v103)
block b16(v106:readbuf,v107:mutbuf,v108:mutbuf,v109:u64,v110:u64)
  v116:usize = int.cast(v110) {"mode":"wrap"}
  v117:u8 = buffer.load(v106,v116)
  v118:u64 = int.cast(v117) {"mode":"wrap"}
  v119:u8 = int.cast(v118) {"mode":"wrap"}
  _ = buffer.store(v107,v116,v119)
  v120:u64 = const() {"value":1}
  v121:u64 = int.add.wrap(v110,v120)
  jump b15(v106,v107,v108,v109,v121)
block b17(v111:readbuf,v112:mutbuf,v113:mutbuf,v114:u64)
  v122:u64 = const() {"value":30}
  v123:u64 = const() {"value":56}
  v124:usize = int.cast(v122) {"mode":"wrap"}
  v125:u8 = int.cast(v123) {"mode":"wrap"}
  _ = buffer.store(v112,v124,v125)
  v126:u32 = int.cast(v114) {"mode":"wrap"}
  ret(v126)
end
fn f77(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":0}
  v2:u64 = const() {"value":4}
  v3:u64 = call(v0,v1,v2) {"function":"f17"}
  v4:u64 = const() {"value":8}
  v5:u64 = call(v0,v1,v4) {"function":"f17"}
  v6:u64 = call(v0,v3) {"function":"f15"}
  v7:u64 = const() {"value":1}
  v8:bool = compare.ne(v6,v7)
  branch v8 b2(v0,v3,v5,v8) b1(v0,v3,v5)
block b1(v9:mutbuf,v10:u64,v11:u64)
  v17:u64 = call(v9,v11) {"function":"f15"}
  v18:u64 = const() {"value":1}
  v19:bool = compare.ne(v17,v18)
  jump b2(v9,v10,v11,v19)
block b2(v13:mutbuf,v14:u64,v15:u64,v16:bool)
  branch v16 b3(v13) b4(v13,v14,v15)
block b3(v20:mutbuf)
  v26:u64 = const() {"value":0}
  ret(v26)
block b4(v23:mutbuf,v24:u64,v25:u64)
  v27:u64 = call(v23,v25) {"function":"f16"}
  v28:u64 = const() {"value":6}
  v29:u64 = const() {"value":127978876068212}
  v30:u64 = const() {"value":0}
  v31:u64 = call(v23,v27,v28,v29,v30,v30) {"function":"f20"}
  v32:bool = compare.eq(v31,v30)
  branch v32 b5(v23) b6(v23,v24)
block b5(v33:mutbuf)
  v39:u64 = const() {"value":0}
  ret(v39)
block b6(v36:mutbuf,v37:u64)
  v40:u64 = call(v36,v37) {"function":"f16"}
  v41:u64 = const() {"value":32}
  v42:u64 = call(v36,v40,v41) {"function":"f17"}
  v43:u64 = call(v36,v42) {"function":"f15"}
  v44:u64 = const() {"value":2}
  v45:bool = compare.ne(v43,v44)
  branch v45 b7(v36) b8(v36,v40,v42)
block b7(v46:mutbuf)
  v56:u64 = const() {"value":0}
  ret(v56)
block b8(v51:mutbuf,v54:u64,v55:u64)
  v57:u64 = call(v51,v55) {"function":"f16"}
  jump b9(v51,v54,v57)
block b9(v58:mutbuf,v61:u64,v63:u64)
  v64:u64 = const() {"value":18446744073709551615}
  v65:bool = compare.ne(v63,v64)
  branch v65 b10(v58,v61,v63) b11(v58,v61)
block b10(v66:mutbuf,v69:u64,v71:u64)
  v78:u64 = const() {"value":16777216}
  v79:u64 = call(v66,v71,v78) {"function":"f17"}
  v80:u64 = const() {"value":3}
  v81:u64 = const() {"value":3289961}
  v82:u64 = const() {"value":0}
  v83:u64 = call(v66,v79,v80,v81,v82,v82) {"function":"f20"}
  v84:bool = compare.eq(v83,v82)
  branch v84 b12(v66) b13(v66,v69,v71)
block b11(v72:mutbuf,v75:u64)
  v99:u64 = const() {"value":64}
  v100:u64 = call(v72,v75,v99) {"function":"f17"}
  v101:u64 = call(v72,v100) {"function":"f15"}
  v102:u64 = const() {"value":1}
  v103:bool = compare.ne(v101,v102)
  branch v103 b15(v72,v75,v103) b14(v72,v75,v100)
block b12(v85:mutbuf)
  v97:u64 = const() {"value":0}
  ret(v97)
block b13(v91:mutbuf,v94:u64,v96:u64)
  v98:u64 = call(v91,v96) {"function":"f26"}
  jump b9(v91,v94,v98)
block b14(v104:mutbuf,v107:u64,v110:u64)
  v120:u64 = call(v104,v110) {"function":"f16"}
  v121:u64 = const() {"value":3}
  v122:u64 = const() {"value":3289961}
  v123:u64 = const() {"value":0}
  v124:u64 = call(v104,v120,v121,v122,v123,v123) {"function":"f20"}
  v125:bool = compare.eq(v124,v123)
  jump b15(v104,v107,v125)
block b15(v112:mutbuf,v115:u64,v119:bool)
  branch v119 b16(v112) b17(v112,v115)
block b16(v126:mutbuf)
  v140:u64 = const() {"value":0}
  ret(v140)
block b17(v133:mutbuf,v136:u64)
  v141:u64 = const() {"value":128}
  v142:u64 = call(v133,v136,v141) {"function":"f17"}
  v143:u64 = call(v133,v142) {"function":"f15"}
  v144:u64 = const() {"value":1}
  v145:bool = compare.ne(v143,v144)
  branch v145 b19(v133,v136,v145) b18(v133,v136,v142)
block b18(v146:mutbuf,v149:u64,v153:u64)
  v164:u64 = call(v146,v153) {"function":"f16"}
  v165:u64 = const() {"value":4}
  v166:u64 = const() {"value":1885434484}
  v167:u64 = const() {"value":0}
  v168:u64 = call(v146,v164,v165,v166,v167,v167) {"function":"f20"}
  v169:bool = compare.eq(v168,v167)
  jump b19(v146,v149,v169)
block b19(v155:mutbuf,v158:u64,v163:bool)
  branch v163 b20(v155) b21(v155,v158)
block b20(v170:mutbuf)
  v186:u64 = const() {"value":0}
  ret(v186)
block b21(v178:mutbuf,v181:u64)
  v187:u64 = const() {"value":1024}
  v188:u64 = call(v178,v181,v187) {"function":"f17"}
  v189:u64 = const() {"value":18446744073709551615}
  v190:bool = compare.ne(v188,v189)
  branch v190 b22(v178) b23(v178,v181)
block b22(v191:mutbuf)
  v207:u64 = const() {"value":0}
  ret(v207)
block b23(v199:mutbuf,v202:u64)
  v208:u64 = const() {"value":512}
  v209:u64 = call(v199,v202,v208) {"function":"f17"}
  v210:u64 = call(v199,v209) {"function":"f16"}
  jump b24(v199,v210)
block b24(v211:mutbuf,v219:u64)
  v220:u64 = const() {"value":18446744073709551615}
  v221:bool = compare.ne(v219,v220)
  branch v221 b25(v211,v219) b26(v211)
block b25(v222:mutbuf,v230:u64)
  v240:u64 = const() {"value":32}
  v241:u64 = call(v222,v230,v240) {"function":"f17"}
  v242:u64 = call(v222,v241) {"function":"f78"}
  v243:u64 = const() {"value":0}
  v244:bool = compare.eq(v242,v243)
  branch v244 b27(v222) b28(v222,v230)
block b26(v231:mutbuf)
  v443:u64 = const() {"value":1}
  ret(v443)
block b27(v245:mutbuf)
  v263:u64 = const() {"value":0}
  ret(v263)
block b28(v254:mutbuf,v262:u64)
  v264:u64 = const() {"value":4096}
  v265:u64 = call(v254,v262,v264) {"function":"f17"}
  v266:u64 = call(v254,v265) {"function":"f16"}
  jump b29(v254,v262,v266)
block b29(v267:mutbuf,v275:u64,v276:u64)
  v277:u64 = const() {"value":18446744073709551615}
  v278:bool = compare.ne(v276,v277)
  branch v278 b30(v267,v275,v276) b31(v267,v275)
block b30(v279:mutbuf,v287:u64,v288:u64)
  v299:u64 = const() {"value":16384}
  v300:u64 = call(v279,v288,v299) {"function":"f17"}
  v301:u64 = call(v279,v300) {"function":"f81"}
  v302:u64 = const() {"value":0}
  v303:bool = compare.eq(v301,v302)
  branch v303 b32(v279) b33(v279,v287,v288)
block b31(v289:mutbuf,v297:u64)
  v352:u64 = const() {"value":8192}
  v353:u64 = call(v289,v297,v352) {"function":"f17"}
  v354:u64 = const() {"value":16384}
  v355:u64 = call(v289,v353,v354) {"function":"f17"}
  v356:u64 = const() {"value":4}
  v357:u64 = const() {"value":1886221674}
  v358:u64 = const() {"value":0}
  v359:u64 = call(v289,v355,v356,v357,v358,v358) {"function":"f20"}
  v360:bool = compare.eq(v359,v358)
  branch v360 b36(v289,v297,v355) b37(v289,v297,v355,v360)
block b32(v304:mutbuf)
  v324:u64 = const() {"value":0}
  ret(v324)
block b33(v314:mutbuf,v322:u64,v323:u64)
  v325:u64 = const() {"value":65536}
  v326:u64 = call(v314,v323,v325) {"function":"f17"}
  v327:u64 = call(v314,v326) {"function":"f78"}
  v328:u64 = const() {"value":0}
  v329:bool = compare.eq(v327,v328)
  branch v329 b34(v314) b35(v314,v322,v323)
block b34(v330:mutbuf)
  v350:u64 = const() {"value":0}
  ret(v350)
block b35(v340:mutbuf,v348:u64,v349:u64)
  v351:u64 = call(v340,v349) {"function":"f26"}
  jump b29(v340,v348,v351)
block b36(v361:mutbuf,v369:u64,v371:u64)
  v385:u64 = const() {"value":6}
  v386:u64 = const() {"value":114776262931042}
  v387:u64 = const() {"value":0}
  v388:u64 = call(v361,v371,v385,v386,v387,v387) {"function":"f20"}
  v389:bool = compare.eq(v388,v387)
  jump b37(v361,v369,v371,v389)
block b37(v373:mutbuf,v381:u64,v383:u64,v384:bool)
  branch v384 b38(v373,v381,v383) b39(v373,v381,v384)
block b38(v390:mutbuf,v398:u64,v400:u64)
  v414:u64 = const() {"value":3}
  v415:u64 = const() {"value":7628146}
  v416:u64 = const() {"value":0}
  v417:u64 = call(v390,v400,v414,v415,v416,v416) {"function":"f20"}
  v418:bool = compare.eq(v417,v416)
  jump b39(v390,v398,v418)
block b39(v402:mutbuf,v410:u64,v413:bool)
  branch v413 b40(v402) b41(v402,v410)
block b40(v419:mutbuf)
  v441:u64 = const() {"value":0}
  ret(v441)
block b41(v430:mutbuf,v438:u64)
  v442:u64 = call(v430,v438) {"function":"f26"}
  jump b24(v430,v442)
end
fn f78(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"f16"}
  jump b1(v0,v2)
block b1(v3:mutbuf,v5:u64)
  v6:u64 = const() {"value":18446744073709551615}
  v7:bool = compare.ne(v5,v6)
  branch v7 b2(v3,v5) b3(v3)
block b2(v8:mutbuf,v10:u64)
  v14:u64 = const() {"value":16777216}
  v15:u64 = call(v8,v10,v14) {"function":"f17"}
  v16:u64 = const() {"value":3}
  v17:u64 = const() {"value":3289961}
  v18:u64 = const() {"value":0}
  v19:u64 = call(v8,v15,v16,v17,v18,v18) {"function":"f20"}
  v20:bool = compare.eq(v19,v18)
  branch v20 b4(v8,v10,v15) b5(v8,v10,v15,v20)
block b3(v11:mutbuf)
  v61:u64 = const() {"value":1}
  ret(v61)
block b4(v21:mutbuf,v23:u64,v24:u64)
  v31:u64 = const() {"value":3}
  v32:u64 = const() {"value":3421801}
  v33:u64 = const() {"value":0}
  v34:u64 = call(v21,v24,v31,v32,v33,v33) {"function":"f20"}
  v35:bool = compare.eq(v34,v33)
  jump b5(v21,v23,v24,v35)
block b5(v26:mutbuf,v28:u64,v29:u64,v30:bool)
  branch v30 b6(v26,v28,v29) b7(v26,v28,v30)
block b6(v36:mutbuf,v38:u64,v39:u64)
  v46:u64 = const() {"value":4}
  v47:u64 = const() {"value":1819242338}
  v48:u64 = const() {"value":0}
  v49:u64 = call(v36,v39,v46,v47,v48,v48) {"function":"f20"}
  v50:bool = compare.eq(v49,v48)
  jump b7(v36,v38,v50)
block b7(v41:mutbuf,v43:u64,v45:bool)
  branch v45 b8(v41) b9(v41,v43)
block b8(v51:mutbuf)
  v59:u64 = const() {"value":0}
  ret(v59)
block b9(v55:mutbuf,v57:u64)
  v60:u64 = call(v55,v57) {"function":"f26"}
  jump b1(v55,v60)
end
fn f79(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3)
block b1(v4:readbuf,v5:u64,v6:u64,v7:u64)
  v8:u64 = const() {"value":8}
  v9:bool = compare.lt(v7,v8)
  branch v9 b2(v4,v5,v6,v7) b3(v4)
block b2(v10:readbuf,v11:u64,v12:u64,v13:u64)
  v18:u64 = int.add.wrap(v11,v13)
  v19:usize = int.cast(v18) {"mode":"wrap"}
  v20:u8 = buffer.load(v10,v19)
  v21:u64 = int.cast(v20) {"mode":"wrap"}
  v22:u64 = const() {"value":255}
  v23:u64 = bit.and(v12,v22)
  v24:bool = compare.ne(v21,v23)
  branch v24 b4(v10) b5(v10,v11,v12,v13)
block b3(v14:readbuf)
  v38:u64 = const() {"value":1}
  ret(v38)
block b4(v25:readbuf)
  v33:u64 = const() {"value":0}
  ret(v33)
block b5(v29:readbuf,v30:u64,v31:u64,v32:u64)
  v34:u64 = const() {"value":8}
  v35:u64 = int.shr.checked(v31,v34)
  v36:u64 = const() {"value":1}
  v37:u64 = int.add.wrap(v32,v36)
  jump b1(v29,v30,v35,v37)
end
fn f80(v0:readbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf)
  v1:u64 = const() {"value":0}
  v2:u64 = const() {"value":7020378893159965307}
  v3:u64 = call(v0,v1,v2) {"function":"f79"}
  v4:bool = compare.eq(v3,v1)
  branch v4 b1(v0) b2(v0)
block b1(v5:readbuf)
  v7:u64 = const() {"value":0}
  ret(v7)
block b2(v6:readbuf)
  v8:u64 = const() {"value":8}
  v9:u64 = const() {"value":7022361299818527266}
  v10:u64 = call(v6,v8,v9) {"function":"f79"}
  v11:u64 = const() {"value":0}
  v12:bool = compare.eq(v10,v11)
  branch v12 b3(v6) b4(v6)
block b3(v13:readbuf)
  v15:u64 = const() {"value":0}
  ret(v15)
block b4(v14:readbuf)
  v16:u64 = const() {"value":16}
  v17:u64 = const() {"value":8030604430060120110}
  v18:u64 = call(v14,v16,v17) {"function":"f79"}
  v19:u64 = const() {"value":0}
  v20:bool = compare.eq(v18,v19)
  branch v20 b5(v14) b6(v14)
block b5(v21:readbuf)
  v23:u64 = const() {"value":0}
  ret(v23)
block b6(v22:readbuf)
  v24:u64 = const() {"value":24}
  v25:u64 = const() {"value":2465287787807601255}
  v26:u64 = call(v22,v24,v25) {"function":"f79"}
  v27:u64 = const() {"value":0}
  v28:bool = compare.eq(v26,v27)
  branch v28 b7(v22) b8(v22)
block b7(v29:readbuf)
  v31:u64 = const() {"value":0}
  ret(v31)
block b8(v30:readbuf)
  v32:u64 = const() {"value":32}
  v33:usize = int.cast(v32) {"mode":"wrap"}
  v34:u8 = buffer.load(v30,v33)
  v35:u64 = int.cast(v34) {"mode":"wrap"}
  v36:u64 = const() {"value":44}
  v37:bool = compare.eq(v35,v36)
  v38:u64 = const() {"value":1}
  v39:u64 = const() {"value":0}
  v40:u64 = select(v37,v38,v39)
  ret(v40)
end
fn f81(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = const() {"value":5}
  v4:u64 = const() {"value":500152823651}
  v5:u64 = call(v0,v1,v3,v4,v2,v2) {"function":"f20"}
  v6:u64 = bit.or(v2,v5)
  v7:u64 = const() {"value":8}
  v8:u64 = const() {"value":8391157609330404969}
  v9:u64 = call(v0,v1,v7,v8,v2,v2) {"function":"f20"}
  v10:u64 = bit.or(v6,v9)
  v11:u64 = const() {"value":15}
  v12:u64 = const() {"value":3343752772246072937}
  v13:u64 = const() {"value":28259009574561891}
  v14:u64 = call(v0,v1,v11,v12,v13,v2) {"function":"f20"}
  v15:u64 = bit.or(v10,v14)
  v16:u64 = const() {"value":3342907191969738345}
  v17:u64 = call(v0,v1,v11,v16,v13,v2) {"function":"f20"}
  v18:u64 = bit.or(v15,v17)
  v19:u64 = const() {"value":3342363011023400553}
  v20:u64 = call(v0,v1,v11,v19,v13,v2) {"function":"f20"}
  v21:u64 = bit.or(v18,v20)
  v22:u64 = const() {"value":3347979251993570921}
  v23:u64 = call(v0,v1,v11,v22,v13,v2) {"function":"f20"}
  v24:u64 = bit.or(v21,v23)
  v25:u64 = const() {"value":3345441639286206057}
  v26:u64 = call(v0,v1,v11,v25,v13,v2) {"function":"f20"}
  v27:u64 = bit.or(v24,v26)
  v28:u64 = const() {"value":10}
  v29:u64 = const() {"value":3343204061216075619}
  v30:u64 = const() {"value":25959}
  v31:u64 = call(v0,v1,v28,v29,v30,v2) {"function":"f20"}
  v32:u64 = bit.or(v27,v31)
  v33:u64 = const() {"value":29799}
  v34:u64 = call(v0,v1,v28,v29,v33,v2) {"function":"f20"}
  v35:u64 = bit.or(v32,v34)
  v36:u64 = const() {"value":25966}
  v37:u64 = call(v0,v1,v28,v29,v36,v2) {"function":"f20"}
  v38:u64 = bit.or(v35,v37)
  v39:u64 = const() {"value":29804}
  v40:u64 = call(v0,v1,v28,v29,v39,v2) {"function":"f20"}
  v41:u64 = bit.or(v38,v40)
  v42:u64 = const() {"value":7236828503246597986}
  v43:u64 = call(v0,v1,v7,v42,v2,v2) {"function":"f20"}
  v44:u64 = bit.or(v41,v43)
  v45:u64 = const() {"value":7}
  v46:u64 = const() {"value":32210392523435874}
  v47:u64 = call(v0,v1,v45,v46,v2,v2) {"function":"f20"}
  v48:u64 = bit.or(v44,v47)
  v49:u64 = const() {"value":6}
  v50:u64 = const() {"value":127970252186995}
  v51:u64 = call(v0,v1,v49,v50,v2,v2) {"function":"f20"}
  v52:u64 = bit.or(v48,v51)
  ret(v52)
end
