hia-asm.v1 hepta.hia.program.v9 darwin_arm64
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":8}
  v6:bool = compare.lt(v4,v5)
  branch v6 b2(v0,v1,v2,v4,v6) b1(v0,v1,v2,v4)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf,v10:u64)
  v17:u64 = const() {"value":8388608}
  v18:bool = compare.gt(v10,v17)
  jump b2(v7,v8,v9,v10,v18)
block b2(v12:readbuf,v13:mutbuf,v14:mutbuf,v15:u64,v16:bool)
  branch v16 b4(v12,v13,v14,v15,v16) b3(v12,v13,v14,v15)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf,v22:u64)
  v29:usize = buffer.len(v20)
  v30:u64 = int.cast(v29) {"mode":"wrap"}
  v31:u64 = const() {"value":256}
  v32:bool = compare.lt(v30,v31)
  jump b4(v19,v20,v21,v22,v32)
block b4(v24:readbuf,v25:mutbuf,v26:mutbuf,v27:u64,v28:bool)
  branch v28 b5(v24,v25,v26) b6(v24,v25,v26,v27)
block b5(v33:readbuf,v34:mutbuf,v35:mutbuf)
  v41:u64 = const() {"value":4294967295}
  v42:u32 = int.cast(v41) {"mode":"wrap"}
  ret(v42)
block b6(v37:readbuf,v38:mutbuf,v39:mutbuf,v40:u64)
  v43:u64 = const() {"value":0}
  v44:usize = int.cast(v43) {"mode":"wrap"}
  v45:u64 = buffer.load.u64.le(v37,v44)
  v46:u64 = const() {"value":3549210637970262344}
  v47:bool = compare.eq(v45,v46)
  branch v47 b7(v37,v38,v39) b8(v37,v38,v39,v40,v45)
block b7(v48:readbuf,v49:mutbuf,v50:mutbuf)
  v58:u64 = call(v48,v49) {"function":"f1"}
  v59:u32 = int.cast(v58) {"mode":"wrap"}
  ret(v59)
block b8(v53:readbuf,v54:mutbuf,v55:mutbuf,v56:u64,v57:u64)
  v60:u64 = const() {"value":3345456959416527208}
  v61:bool = compare.eq(v57,v60)
  branch v61 b9(v53,v54,v55,v56) b10(v53,v54,v55,v56,v57)
block b9(v62:readbuf,v63:mutbuf,v64:mutbuf,v65:u64)
  v72:u64 = const() {"value":1048576}
  v73:bool = compare.gt(v65,v72)
  branch v73 b11(v62,v63,v64) b12(v62,v63,v64,v65)
block b10(v67:readbuf,v68:mutbuf,v69:mutbuf,v70:u64,v71:u64)
  v92:u64 = const() {"value":3544417922418035016}
  v93:bool = compare.ne(v71,v92)
  v94:u64 = const() {"value":3544404728312056136}
  v95:bool = compare.ne(v71,v94)
  v96:bool = bool.and(v93,v95)
  v97:u64 = const() {"value":3544406854488639816}
  v98:bool = compare.ne(v71,v97)
  v99:bool = bool.and(v96,v98)
  v100:u64 = const() {"value":3616464448526567752}
  v101:bool = compare.ne(v71,v100)
  v102:bool = bool.and(v99,v101)
  branch v102 b13(v67,v68,v69) b14(v67,v68,v69,v70,v71)
block b11(v74:readbuf,v75:mutbuf,v76:mutbuf)
  v84:u64 = const() {"value":4294967295}
  v85:u32 = int.cast(v84) {"mode":"wrap"}
  ret(v85)
block b12(v79:readbuf,v80:mutbuf,v81:mutbuf,v82:u64)
  v86:u64 = const() {"value":0}
  v87:usize = int.cast(v86) {"mode":"wrap"}
  _ = buffer.store.u64.le(v80,v87,v86)
  v88:u64 = const() {"value":8}
  v89:usize = int.cast(v88) {"mode":"wrap"}
  _ = buffer.store.u64.le(v80,v89,v82)
  v90:u64 = const() {"value":1}
  v91:u32 = int.cast(v90) {"mode":"wrap"}
  ret(v91)
block b13(v103:readbuf,v104:mutbuf,v105:mutbuf)
  v113:u64 = const() {"value":4294967295}
  v114:u32 = int.cast(v113) {"mode":"wrap"}
  ret(v114)
block b14(v108:readbuf,v109:mutbuf,v110:mutbuf,v111:u64,v112:u64)
  v115:u64 = const() {"value":3544417922418035016}
  v116:bool = compare.eq(v112,v115)
  v117:u64 = const() {"value":3544406854488639816}
  v118:bool = compare.eq(v112,v117)
  v119:bool = bool.or(v116,v118)
  v120:u64 = const() {"value":3}
  v121:u64 = const() {"value":16}
  v122:u64 = select(v119,v120,v121)
  v123:u64 = const() {"value":8}
  v124:u64 = const() {"value":0}
  jump b15(v108,v109,v110,v111,v112,v122,v123,v124)
block b15(v125:readbuf,v126:mutbuf,v127:mutbuf,v128:u64,v129:u64,v130:u64,v131:u64,v132:u64)
  v133:bool = compare.lt(v132,v130)
  branch v133 b16(v125,v126,v127,v128,v129,v130,v131,v132) b17(v125,v126,v127,v128,v129,v130,v131)
block b16(v134:readbuf,v135:mutbuf,v136:mutbuf,v137:u64,v138:u64,v139:u64,v140:u64,v141:u64)
  v150:u64 = int.sub.wrap(v137,v140)
  v151:u64 = const() {"value":8}
  v152:bool = compare.lt(v150,v151)
  branch v152 b18(v134,v135,v136) b19(v134,v135,v136,v137,v138,v139,v140,v141)
block b17(v142:readbuf,v143:mutbuf,v144:mutbuf,v145:u64,v146:u64,v147:u64,v148:u64)
  v235:bool = compare.ne(v148,v145)
  branch v235 b24(v142,v143,v144) b25(v142,v143,v144,v146,v147)
block b18(v153:readbuf,v154:mutbuf,v155:mutbuf)
  v169:u64 = const() {"value":4294967295}
  v170:u32 = int.cast(v169) {"mode":"wrap"}
  ret(v170)
block b19(v161:readbuf,v162:mutbuf,v163:mutbuf,v164:u64,v165:u64,v166:u64,v167:u64,v168:u64)
  v171:usize = int.cast(v167) {"mode":"wrap"}
  v172:u64 = buffer.load.u64.le(v161,v171)
  v173:u64 = const() {"value":8}
  v174:u64 = int.add.wrap(v167,v173)
  v175:bool = compare.lt(v172,v173)
  v176:u64 = const() {"value":1048576}
  v177:bool = compare.gt(v172,v176)
  v178:bool = bool.or(v175,v177)
  v179:u64 = int.sub.wrap(v164,v174)
  v180:bool = compare.gt(v172,v179)
  v181:bool = bool.or(v178,v180)
  branch v181 b20(v161,v162,v163) b21(v161,v162,v163,v164,v165,v166,v174,v168,v172)
block b20(v182:readbuf,v183:mutbuf,v184:mutbuf)
  v200:u64 = const() {"value":4294967295}
  v201:u32 = int.cast(v200) {"mode":"wrap"}
  ret(v201)
block b21(v191:readbuf,v192:mutbuf,v193:mutbuf,v194:u64,v195:u64,v196:u64,v197:u64,v198:u64,v199:u64)
  v202:usize = int.cast(v197) {"mode":"wrap"}
  v203:u64 = buffer.load.u64.le(v191,v202)
  v204:u64 = const() {"value":3345456959416527208}
  v205:bool = compare.ne(v203,v204)
  branch v205 b22(v191,v192,v193) b23(v191,v192,v193,v194,v195,v196,v197,v198,v199)
block b22(v206:readbuf,v207:mutbuf,v208:mutbuf)
  v224:u64 = const() {"value":4294967295}
  v225:u32 = int.cast(v224) {"mode":"wrap"}
  ret(v225)
block b23(v215:readbuf,v216:mutbuf,v217:mutbuf,v218:u64,v219:u64,v220:u64,v221:u64,v222:u64,v223:u64)
  v226:u64 = const() {"value":16}
  v227:u64 = int.mul.wrap(v226,v222)
  v228:usize = int.cast(v227) {"mode":"wrap"}
  _ = buffer.store.u64.le(v216,v228,v221)
  v229:u64 = const() {"value":8}
  v230:u64 = int.add.wrap(v227,v229)
  v231:usize = int.cast(v230) {"mode":"wrap"}
  _ = buffer.store.u64.le(v216,v231,v223)
  v232:u64 = int.add.wrap(v221,v223)
  v233:u64 = const() {"value":1}
  v234:u64 = int.add.wrap(v222,v233)
  jump b15(v215,v216,v217,v218,v219,v220,v232,v234)
block b24(v236:readbuf,v237:mutbuf,v238:mutbuf)
  v252:u64 = const() {"value":4294967295}
  v253:u32 = int.cast(v252) {"mode":"wrap"}
  ret(v253)
block b25(v244:readbuf,v245:mutbuf,v246:mutbuf,v248:u64,v249:u64)
  v254:u64 = const() {"value":3544406854488639816}
  v255:bool = compare.eq(v248,v254)
  v256:u64 = const() {"value":3616464448526567752}
  v257:bool = compare.eq(v248,v256)
  v258:bool = bool.or(v255,v257)
  v259:u64 = const() {"value":32}
  v260:u64 = int.add.wrap(v249,v259)
  v261:u64 = select(v258,v260,v249)
  v262:u32 = int.cast(v261) {"mode":"wrap"}
  ret(v262)
end
fn f1(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:usize = buffer.len(v0)
  v3:u64 = int.cast(v2) {"mode":"wrap"}
  v4:u64 = const() {"value":32}
  v5:bool = compare.ne(v3,v4)
  branch v5 b1(v0,v1) b2(v0,v1,v5)
block b1(v6:readbuf,v7:mutbuf)
  v12:usize = buffer.len(v6)
  v13:u64 = int.cast(v12) {"mode":"wrap"}
  v14:u64 = const() {"value":136}
  v15:bool = compare.ne(v13,v14)
  jump b2(v6,v7,v15)
block b2(v9:readbuf,v10:mutbuf,v11:bool)
  branch v11 b3(v9,v10) b4(v9,v10)
block b3(v16:readbuf,v17:mutbuf)
  v20:u64 = const() {"value":4294967295}
  ret(v20)
block b4(v18:readbuf,v19:mutbuf)
  v21:usize = buffer.len(v19)
  v22:u64 = int.cast(v21) {"mode":"wrap"}
  v23:u64 = const() {"value":1024}
  v24:bool = compare.lt(v22,v23)
  branch v24 b5(v18,v19) b6(v18,v19)
block b5(v25:readbuf,v26:mutbuf)
  v29:u64 = const() {"value":4294967294}
  ret(v29)
block b6(v27:readbuf,v28:mutbuf)
  v30:usize = buffer.len(v27)
  v31:u64 = int.cast(v30) {"mode":"wrap"}
  v32:u64 = const() {"value":32}
  v33:bool = compare.eq(v31,v32)
  v34:u64 = const() {"value":3}
  v35:u64 = const() {"value":16}
  v36:u64 = select(v33,v34,v35)
  v37:u64 = const() {"value":0}
  v38:u64 = const() {"value":8}
  jump b7(v27,v28,v36,v37,v38)
block b7(v39:readbuf,v40:mutbuf,v41:u64,v42:u64,v43:u64)
  v44:usize = buffer.len(v39)
  v45:u64 = int.cast(v44) {"mode":"wrap"}
  v46:bool = compare.lt(v43,v45)
  branch v46 b8(v39,v40,v41,v42,v43) b9(v39,v40,v41,v42)
block b8(v47:readbuf,v48:mutbuf,v49:u64,v50:u64,v51:u64)
  v57:usize = int.cast(v51) {"mode":"wrap"}
  v58:u64 = buffer.load.u64.le(v47,v57)
  v59:u64 = const() {"value":0}
  v60:bool = compare.eq(v58,v59)
  v61:u64 = const() {"value":786432}
  v62:bool = compare.gt(v58,v61)
  v63:bool = bool.or(v60,v62)
  v64:u64 = const() {"value":3}
  v65:u64 = bit.and(v58,v64)
  v66:bool = compare.ne(v65,v59)
  v67:bool = bool.or(v63,v66)
  branch v67 b10(v47,v48) b11(v47,v48,v49,v50,v51,v58)
block b9(v52:readbuf,v53:mutbuf,v54:u64,v55:u64)
  v84:u64 = const() {"value":0}
  v85:u64 = const() {"value":1024}
  v86:usize = int.cast(v84) {"mode":"wrap"}
  v87:usize = int.cast(v85) {"mode":"wrap"}
  v88:u8 = int.cast(v84) {"mode":"wrap"}
  _ = buffer.fill_range(v53,v86,v87,v88)
  v89:u64 = const() {"value":7}
  v90:u64 = int.add.wrap(v55,v89)
  v91:u64 = const() {"value":4294967288}
  v92:u64 = bit.and(v90,v91)
  v93:u64 = const() {"value":320}
  v94:u64 = int.add.wrap(v92,v93)
  v95:u64 = const() {"value":16}
  v96:u64 = int.mul.wrap(v95,v54)
  v97:u64 = int.add.wrap(v94,v96)
  v98:u64 = const() {"value":3}
  v99:bool = compare.eq(v54,v98)
  v100:u64 = const() {"value":37}
  v101:u64 = const() {"value":180}
  v102:u64 = select(v99,v100,v101)
  v103:u64 = const() {"value":64}
  v104:usize = int.cast(v103) {"mode":"wrap"}
  _ = buffer.store.u64.le(v53,v104,v55)
  v105:u64 = const() {"value":80}
  v106:usize = int.cast(v105) {"mode":"wrap"}
  _ = buffer.store.u64.le(v53,v106,v55)
  v107:u64 = const() {"value":144}
  v108:usize = int.cast(v107) {"mode":"wrap"}
  _ = buffer.store.u64.le(v53,v108,v55)
  v109:u64 = const() {"value":160}
  v110:usize = int.cast(v109) {"mode":"wrap"}
  _ = buffer.store.u64.le(v53,v110,v94)
  v111:u64 = const() {"value":216}
  v112:u64 = const() {"value":32}
  v113:u64 = int.shl.checked(v54,v112)
  v114:u64 = bit.or(v94,v113)
  v115:usize = int.cast(v111) {"mode":"wrap"}
  _ = buffer.store.u64.le(v53,v115,v114)
  v116:u64 = const() {"value":224}
  v117:u64 = int.shl.checked(v102,v112)
  v118:u64 = bit.or(v97,v117)
  v119:usize = int.cast(v116) {"mode":"wrap"}
  _ = buffer.store.u64.le(v53,v119,v118)
  v120:u64 = const() {"value":248}
  v121:u64 = int.shl.checked(v54,v112)
  v122:usize = int.cast(v120) {"mode":"wrap"}
  _ = buffer.store.u64.le(v53,v122,v121)
  v123:u64 = const() {"value":256}
  v124:usize = int.cast(v123) {"mode":"wrap"}
  _ = buffer.store.u64.le(v53,v124,v54)
  v125:u64 = call(v53) {"function":"f2"}
  branch v99 b12(v52,v53,v55,v94,v97,v102) b13(v52,v53,v55,v94,v97,v102)
block b10(v68:readbuf,v69:mutbuf)
  v80:u64 = const() {"value":4294967295}
  ret(v80)
block b11(v74:readbuf,v75:mutbuf,v76:u64,v77:u64,v78:u64,v79:u64)
  v81:u64 = int.add.wrap(v77,v79)
  v82:u64 = const() {"value":8}
  v83:u64 = int.add.wrap(v78,v82)
  jump b7(v74,v75,v76,v81,v83)
block b12(v126:readbuf,v127:mutbuf,v129:u64,v132:u64,v133:u64,v134:u64)
  v144:u64 = int.sub.wrap(v132,v129)
  v145:u64 = call(v126,v127,v144) {"function":"f3"}
  jump b14(v126,v127,v129,v133,v134)
block b13(v135:readbuf,v136:mutbuf,v138:u64,v141:u64,v142:u64,v143:u64)
  v146:u64 = int.sub.wrap(v141,v138)
  v147:u64 = call(v135,v136,v146) {"function":"f4"}
  jump b14(v135,v136,v138,v142,v143)
block b14(v148:readbuf,v149:mutbuf,v151:u64,v155:u64,v156:u64)
  v157:u64 = int.add.wrap(v155,v156)
  v158:u64 = int.sub.wrap(v157,v151)
  ret(v158)
end
fn f2(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":0}
  v2:u64 = const() {"value":72057649854544591}
  v3:usize = int.cast(v1) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v3,v2)
  v4:u64 = const() {"value":8}
  v5:u64 = const() {"value":4294967296}
  v6:usize = int.cast(v4) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v6,v5)
  v7:u64 = const() {"value":16}
  v8:u64 = const() {"value":1202590842884}
  v9:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v9,v8)
  v10:u64 = const() {"value":32}
  v11:u64 = const() {"value":652835029017}
  v12:usize = int.cast(v10) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v12,v11)
  v13:u64 = const() {"value":72}
  v14:u64 = const() {"value":320}
  v15:usize = int.cast(v13) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v15,v14)
  v16:u64 = const() {"value":88}
  v17:u64 = const() {"value":30064771079}
  v18:usize = int.cast(v16) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v18,v17)
  v19:u64 = const() {"value":96}
  v20:u64 = const() {"value":1}
  v21:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v21,v20)
  v22:u64 = const() {"value":104}
  v23:u64 = const() {"value":128060447022943}
  v24:usize = int.cast(v22) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v24,v23)
  v25:u64 = const() {"value":120}
  v26:u64 = const() {"value":92738097012575}
  v27:usize = int.cast(v25) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v27,v26)
  v28:u64 = const() {"value":152}
  v29:u64 = const() {"value":17179869504}
  v30:usize = int.cast(v28) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v30,v29)
  v31:u64 = const() {"value":168}
  v32:u64 = const() {"value":2147484672}
  v33:usize = int.cast(v31) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v33,v32)
  v34:u64 = const() {"value":184}
  v35:u64 = const() {"value":103079215154}
  v36:usize = int.cast(v34) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v36,v35)
  v37:u64 = const() {"value":192}
  v38:u64 = const() {"value":3659174697238529}
  v39:usize = int.cast(v37) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v39,v38)
  v40:u64 = const() {"value":208}
  v41:u64 = const() {"value":103079215106}
  v42:usize = int.cast(v40) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v42,v41)
  v43:u64 = const() {"value":232}
  v44:u64 = const() {"value":343597383691}
  v45:usize = int.cast(v43) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v45,v44)
  ret(v1)
end
fn f3(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":0}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = const() {"value":1163936137217}
  v6:usize = int.cast(v4) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v6,v5)
  v7:u64 = const() {"value":8}
  v8:u64 = int.add.wrap(v2,v7)
  v9:usize = int.cast(v8) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v9,v3)
  v10:usize = int.cast(v7) {"mode":"wrap"}
  v11:u64 = buffer.load.u64.le(v0,v10)
  v12:u64 = int.add.wrap(v3,v11)
  v13:u64 = const() {"value":16}
  v14:u64 = int.add.wrap(v2,v13)
  v15:u64 = const() {"value":1163936137231}
  v16:usize = int.cast(v14) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v16,v15)
  v17:u64 = const() {"value":24}
  v18:u64 = int.add.wrap(v2,v17)
  v19:usize = int.cast(v18) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v19,v12)
  v20:usize = int.cast(v13) {"mode":"wrap"}
  v21:u64 = buffer.load.u64.le(v0,v20)
  v22:u64 = int.add.wrap(v12,v21)
  v23:u64 = const() {"value":32}
  v24:u64 = int.add.wrap(v2,v23)
  v25:u64 = const() {"value":1163936137241}
  v26:usize = int.cast(v24) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v26,v25)
  v27:u64 = const() {"value":40}
  v28:u64 = int.add.wrap(v2,v27)
  v29:usize = int.cast(v28) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v29,v22)
  v30:usize = int.cast(v17) {"mode":"wrap"}
  v31:u64 = buffer.load.u64.le(v0,v30)
  v32:u64 = int.add.wrap(v22,v31)
  v33:u64 = const() {"value":48}
  v34:u64 = int.add.wrap(v2,v33)
  v35:u64 = const() {"value":8026363832889270016}
  v36:usize = int.cast(v34) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v36,v35)
  v37:u64 = const() {"value":56}
  v38:u64 = int.add.wrap(v2,v37)
  v39:u64 = const() {"value":6845597213539266669}
  v40:usize = int.cast(v38) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v40,v39)
  v41:u64 = const() {"value":64}
  v42:u64 = int.add.wrap(v2,v41)
  v43:u64 = const() {"value":7956012719384127848}
  v44:usize = int.cast(v42) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v44,v43)
  v45:u64 = const() {"value":72}
  v46:u64 = int.add.wrap(v2,v45)
  v47:u64 = const() {"value":7017838991334989568}
  v48:usize = int.cast(v46) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v48,v47)
  v49:u64 = const() {"value":80}
  v50:u64 = int.add.wrap(v2,v49)
  v51:u64 = const() {"value":1852405618}
  v52:usize = int.cast(v50) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v52,v51)
  ret(v32)
end
fn f4(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":0}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = const() {"value":1163936137217}
  v6:usize = int.cast(v4) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v6,v5)
  v7:u64 = const() {"value":8}
  v8:u64 = int.add.wrap(v2,v7)
  v9:usize = int.cast(v8) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v9,v3)
  v10:usize = int.cast(v7) {"mode":"wrap"}
  v11:u64 = buffer.load.u64.le(v0,v10)
  v12:u64 = int.add.wrap(v3,v11)
  v13:u64 = const() {"value":16}
  v14:u64 = int.add.wrap(v2,v13)
  v15:u64 = const() {"value":1163936137228}
  v16:usize = int.cast(v14) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v16,v15)
  v17:u64 = const() {"value":24}
  v18:u64 = int.add.wrap(v2,v17)
  v19:usize = int.cast(v18) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v19,v12)
  v20:usize = int.cast(v13) {"mode":"wrap"}
  v21:u64 = buffer.load.u64.le(v0,v20)
  v22:u64 = int.add.wrap(v12,v21)
  v23:u64 = const() {"value":32}
  v24:u64 = int.add.wrap(v2,v23)
  v25:u64 = const() {"value":1163936137242}
  v26:usize = int.cast(v24) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v26,v25)
  v27:u64 = const() {"value":40}
  v28:u64 = int.add.wrap(v2,v27)
  v29:usize = int.cast(v28) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v29,v22)
  v30:usize = int.cast(v17) {"mode":"wrap"}
  v31:u64 = buffer.load.u64.le(v0,v30)
  v32:u64 = int.add.wrap(v22,v31)
  v33:u64 = const() {"value":48}
  v34:u64 = int.add.wrap(v2,v33)
  v35:u64 = const() {"value":1163936137252}
  v36:usize = int.cast(v34) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v36,v35)
  v37:u64 = const() {"value":56}
  v38:u64 = int.add.wrap(v2,v37)
  v39:usize = int.cast(v38) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v39,v32)
  v40:usize = int.cast(v23) {"mode":"wrap"}
  v41:u64 = buffer.load.u64.le(v0,v40)
  v42:u64 = int.add.wrap(v32,v41)
  v43:u64 = const() {"value":64}
  v44:u64 = int.add.wrap(v2,v43)
  v45:u64 = const() {"value":1163936137264}
  v46:usize = int.cast(v44) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v46,v45)
  v47:u64 = const() {"value":72}
  v48:u64 = int.add.wrap(v2,v47)
  v49:usize = int.cast(v48) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v49,v42)
  v50:usize = int.cast(v27) {"mode":"wrap"}
  v51:u64 = buffer.load.u64.le(v0,v50)
  v52:u64 = int.add.wrap(v42,v51)
  v53:u64 = const() {"value":80}
  v54:u64 = int.add.wrap(v2,v53)
  v55:u64 = const() {"value":1163936137277}
  v56:usize = int.cast(v54) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v56,v55)
  v57:u64 = const() {"value":88}
  v58:u64 = int.add.wrap(v2,v57)
  v59:usize = int.cast(v58) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v59,v52)
  v60:usize = int.cast(v33) {"mode":"wrap"}
  v61:u64 = buffer.load.u64.le(v0,v60)
  v62:u64 = int.add.wrap(v52,v61)
  v63:u64 = const() {"value":96}
  v64:u64 = int.add.wrap(v2,v63)
  v65:u64 = const() {"value":1163936137286}
  v66:usize = int.cast(v64) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v66,v65)
  v67:u64 = const() {"value":104}
  v68:u64 = int.add.wrap(v2,v67)
  v69:usize = int.cast(v68) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v69,v62)
  v70:usize = int.cast(v37) {"mode":"wrap"}
  v71:u64 = buffer.load.u64.le(v0,v70)
  v72:u64 = int.add.wrap(v62,v71)
  v73:u64 = const() {"value":112}
  v74:u64 = int.add.wrap(v2,v73)
  v75:u64 = const() {"value":1163936137296}
  v76:usize = int.cast(v74) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v76,v75)
  v77:u64 = const() {"value":120}
  v78:u64 = int.add.wrap(v2,v77)
  v79:usize = int.cast(v78) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v79,v72)
  v80:usize = int.cast(v43) {"mode":"wrap"}
  v81:u64 = buffer.load.u64.le(v0,v80)
  v82:u64 = int.add.wrap(v72,v81)
  v83:u64 = const() {"value":128}
  v84:u64 = int.add.wrap(v2,v83)
  v85:u64 = const() {"value":1163936137306}
  v86:usize = int.cast(v84) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v86,v85)
  v87:u64 = const() {"value":136}
  v88:u64 = int.add.wrap(v2,v87)
  v89:usize = int.cast(v88) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v89,v82)
  v90:usize = int.cast(v47) {"mode":"wrap"}
  v91:u64 = buffer.load.u64.le(v0,v90)
  v92:u64 = int.add.wrap(v82,v91)
  v93:u64 = const() {"value":144}
  v94:u64 = int.add.wrap(v2,v93)
  v95:u64 = const() {"value":1163936137316}
  v96:usize = int.cast(v94) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v96,v95)
  v97:u64 = const() {"value":152}
  v98:u64 = int.add.wrap(v2,v97)
  v99:usize = int.cast(v98) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v99,v92)
  v100:usize = int.cast(v53) {"mode":"wrap"}
  v101:u64 = buffer.load.u64.le(v0,v100)
  v102:u64 = int.add.wrap(v92,v101)
  v103:u64 = const() {"value":160}
  v104:u64 = int.add.wrap(v2,v103)
  v105:u64 = const() {"value":1163936137328}
  v106:usize = int.cast(v104) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v106,v105)
  v107:u64 = const() {"value":168}
  v108:u64 = int.add.wrap(v2,v107)
  v109:usize = int.cast(v108) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v109,v102)
  v110:usize = int.cast(v57) {"mode":"wrap"}
  v111:u64 = buffer.load.u64.le(v0,v110)
  v112:u64 = int.add.wrap(v102,v111)
  v113:u64 = const() {"value":176}
  v114:u64 = int.add.wrap(v2,v113)
  v115:u64 = const() {"value":1163936137340}
  v116:usize = int.cast(v114) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v116,v115)
  v117:u64 = const() {"value":184}
  v118:u64 = int.add.wrap(v2,v117)
  v119:usize = int.cast(v118) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v119,v112)
  v120:usize = int.cast(v63) {"mode":"wrap"}
  v121:u64 = buffer.load.u64.le(v0,v120)
  v122:u64 = int.add.wrap(v112,v121)
  v123:u64 = const() {"value":192}
  v124:u64 = int.add.wrap(v2,v123)
  v125:u64 = const() {"value":1163936137351}
  v126:usize = int.cast(v124) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v126,v125)
  v127:u64 = const() {"value":200}
  v128:u64 = int.add.wrap(v2,v127)
  v129:usize = int.cast(v128) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v129,v122)
  v130:usize = int.cast(v67) {"mode":"wrap"}
  v131:u64 = buffer.load.u64.le(v0,v130)
  v132:u64 = int.add.wrap(v122,v131)
  v133:u64 = const() {"value":208}
  v134:u64 = int.add.wrap(v2,v133)
  v135:u64 = const() {"value":1163936137365}
  v136:usize = int.cast(v134) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v136,v135)
  v137:u64 = const() {"value":216}
  v138:u64 = int.add.wrap(v2,v137)
  v139:usize = int.cast(v138) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v139,v132)
  v140:usize = int.cast(v73) {"mode":"wrap"}
  v141:u64 = buffer.load.u64.le(v0,v140)
  v142:u64 = int.add.wrap(v132,v141)
  v143:u64 = const() {"value":224}
  v144:u64 = int.add.wrap(v2,v143)
  v145:u64 = const() {"value":1163936137375}
  v146:usize = int.cast(v144) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v146,v145)
  v147:u64 = const() {"value":232}
  v148:u64 = int.add.wrap(v2,v147)
  v149:usize = int.cast(v148) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v149,v142)
  v150:usize = int.cast(v77) {"mode":"wrap"}
  v151:u64 = buffer.load.u64.le(v0,v150)
  v152:u64 = int.add.wrap(v142,v151)
  v153:u64 = const() {"value":240}
  v154:u64 = int.add.wrap(v2,v153)
  v155:u64 = const() {"value":1163936137385}
  v156:usize = int.cast(v154) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v156,v155)
  v157:u64 = const() {"value":248}
  v158:u64 = int.add.wrap(v2,v157)
  v159:usize = int.cast(v158) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v159,v152)
  v160:usize = int.cast(v83) {"mode":"wrap"}
  v161:u64 = buffer.load.u64.le(v0,v160)
  v162:u64 = int.add.wrap(v152,v161)
  v163:u64 = const() {"value":256}
  v164:u64 = int.add.wrap(v2,v163)
  v165:u64 = const() {"value":8030585957539929856}
  v166:usize = int.cast(v164) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v166,v165)
  v167:u64 = const() {"value":264}
  v168:u64 = int.add.wrap(v2,v167)
  v169:u64 = const() {"value":7019256251471459445}
  v170:usize = int.cast(v168) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v170,v169)
  v171:u64 = const() {"value":272}
  v172:u64 = int.add.wrap(v2,v171)
  v173:u64 = const() {"value":7954892334484842079}
  v174:usize = int.cast(v172) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v174,v173)
  v175:u64 = const() {"value":280}
  v176:u64 = int.add.wrap(v2,v175)
  v177:u64 = const() {"value":7376721820006678628}
  v178:usize = int.cast(v176) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v178,v177)
  v179:u64 = const() {"value":288}
  v180:u64 = int.add.wrap(v2,v179)
  v181:u64 = const() {"value":7019256251472637804}
  v182:usize = int.cast(v180) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v182,v181)
  v183:u64 = const() {"value":296}
  v184:u64 = int.add.wrap(v2,v183)
  v185:u64 = const() {"value":32199637825053279}
  v186:usize = int.cast(v184) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v186,v185)
  v187:u64 = const() {"value":304}
  v188:u64 = int.add.wrap(v2,v187)
  v189:u64 = const() {"value":8391733737098405983}
  v190:usize = int.cast(v188) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v190,v189)
  v191:u64 = const() {"value":312}
  v192:u64 = int.add.wrap(v2,v191)
  v193:u64 = const() {"value":7595425226866582113}
  v194:usize = int.cast(v192) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v194,v193)
  v195:u64 = const() {"value":320}
  v196:u64 = int.add.wrap(v2,v195)
  v197:u64 = const() {"value":7520730376947851105}
  v198:usize = int.cast(v196) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v198,v197)
  v199:u64 = const() {"value":328}
  v200:u64 = int.add.wrap(v2,v199)
  v201:u64 = const() {"value":29103464921391465}
  v202:usize = int.cast(v200) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v202,v201)
  v203:u64 = const() {"value":336}
  v204:u64 = int.add.wrap(v2,v203)
  v205:u64 = const() {"value":7310012207459821663}
  v206:usize = int.cast(v204) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v206,v205)
  v207:u64 = const() {"value":344}
  v208:u64 = int.add.wrap(v2,v207)
  v209:u64 = const() {"value":8601700918651453543}
  v210:usize = int.cast(v208) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v210,v209)
  v211:u64 = const() {"value":352}
  v212:u64 = int.add.wrap(v2,v211)
  v213:u64 = const() {"value":7019256251471586674}
  v214:usize = int.cast(v212) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v214,v213)
  v215:u64 = const() {"value":360}
  v216:u64 = int.add.wrap(v2,v215)
  v217:u64 = const() {"value":30227109702236255}
  v218:usize = int.cast(v216) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v218,v217)
  v219:u64 = const() {"value":368}
  v220:u64 = int.add.wrap(v2,v219)
  v221:u64 = const() {"value":7521962864922945631}
  v222:usize = int.cast(v220) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v222,v221)
  v223:u64 = const() {"value":376}
  v224:u64 = int.add.wrap(v2,v223)
  v225:u64 = const() {"value":7019256251471848293}
  v226:usize = int.cast(v224) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v226,v225)
  v227:u64 = const() {"value":384}
  v228:u64 = int.add.wrap(v2,v227)
  v229:u64 = const() {"value":6845582915543590751}
  v230:usize = int.cast(v228) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v230,v229)
  v231:u64 = const() {"value":392}
  v232:u64 = int.add.wrap(v2,v231)
  v233:u64 = const() {"value":7812741990598142312}
  v234:usize = int.cast(v232) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v234,v233)
  v235:u64 = const() {"value":400}
  v236:u64 = int.add.wrap(v2,v235)
  v237:u64 = const() {"value":7595425226966655330}
  v238:usize = int.cast(v236) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v238,v237)
  v239:u64 = const() {"value":408}
  v240:u64 = int.add.wrap(v2,v239)
  v241:u64 = const() {"value":6845584087952351073}
  v242:usize = int.cast(v240) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v242,v241)
  v243:u64 = const() {"value":416}
  v244:u64 = int.add.wrap(v2,v243)
  v245:u64 = const() {"value":8391733840143542632}
  v246:usize = int.cast(v244) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v246,v245)
  v247:u64 = const() {"value":424}
  v248:u64 = int.add.wrap(v2,v247)
  v249:u64 = const() {"value":7095244609930419968}
  v250:usize = int.cast(v248) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v250,v249)
  v251:u64 = const() {"value":432}
  v252:u64 = int.add.wrap(v2,v251)
  v253:u64 = const() {"value":7037793}
  v254:usize = int.cast(v252) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v254,v253)
  ret(v162)
end
