fn f39(v0:readbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf)
  v1:usize = buffer.len(v0)
  v2:u64 = int.cast(v1) {"mode":"wrap"}
  v3:u64 = const() {"value":119}
  v4:bool = compare.lt(v2,v3)
  branch v4 b2(v0,v4) b1(v0)
block b1(v5:readbuf)
  v9:usize = buffer.len(v5)
  v10:u64 = int.cast(v9) {"mode":"wrap"}
  v11:u64 = const() {"value":4096}
  v12:bool = compare.gt(v10,v11)
  jump b2(v5,v12)
block b2(v7:readbuf,v8:bool)
  branch v8 b4(v7,v8) b3(v7)
block b3(v13:readbuf)
  v17:u64 = call(v13) {"function":"f40"}
  v18:u64 = const() {"value":1}
  v19:bool = compare.ne(v17,v18)
  jump b4(v13,v19)
block b4(v15:readbuf,v16:bool)
  branch v16 b5(v15) b6(v15)
block b5(v20:readbuf)
  v22:u64 = const() {"value":0}
  ret(v22)
block b6(v21:readbuf)
  v23:u64 = const() {"value":106}
  v24:u64 = call(v21,v23) {"function":"f55"}
  v25:u64 = const() {"value":1}
  jump b7(v21,v24,v25)
block b7(v26:readbuf,v27:u64,v28:u64)
  v29:u64 = const() {"value":0}
  v30:bool = compare.gt(v27,v29)
  branch v30 b8(v26,v27,v28) b9(v26,v27,v28,v30)
block b8(v31:readbuf,v32:u64,v33:u64)
  v39:usize = buffer.len(v31)
  v40:u64 = int.cast(v39) {"mode":"wrap"}
  v41:bool = compare.lt(v32,v40)
  jump b9(v31,v32,v33,v41)
block b9(v35:readbuf,v36:u64,v37:u64,v38:bool)
  branch v38 b10(v35,v36,v37) b11(v35,v36)
block b10(v42:readbuf,v43:u64,v44:u64)
  v48:u64 = const() {"value":4}
  v49:bool = compare.ge(v44,v48)
  branch v49 b12(v42) b13(v42,v43,v44)
block b11(v45:readbuf,v46:u64)
  v70:usize = buffer.len(v45)
  v71:u64 = int.cast(v70) {"mode":"wrap"}
  v72:bool = compare.eq(v46,v71)
  v73:u64 = const() {"value":1}
  v74:u64 = const() {"value":0}
  v75:u64 = select(v72,v73,v74)
  ret(v75)
block b12(v50:readbuf)
  v56:u64 = const() {"value":0}
  ret(v56)
block b13(v53:readbuf,v54:u64,v55:u64)
  v57:u64 = call(v53,v54) {"function":"f56"}
  v58:u64 = const() {"value":0}
  v59:bool = compare.eq(v57,v58)
  branch v59 b14(v53) b15(v53,v57,v55)
block b14(v60:readbuf)
  v66:u64 = const() {"value":0}
  ret(v66)
block b15(v63:readbuf,v64:u64,v65:u64)
  v67:u64 = call(v63,v64) {"function":"f55"}
  v68:u64 = const() {"value":1}
  v69:u64 = int.add.wrap(v65,v68)
  jump b7(v63,v67,v69)
end
fn f55(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = const() {"value":1}
  v3:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v3)
block b1(v4:readbuf,v6:u64,v7:u64,v8:u64,v9:u64)
  v10:usize = buffer.len(v4)
  v11:u64 = int.cast(v10) {"mode":"wrap"}
  v12:bool = compare.lt(v6,v11)
  branch v12 b2(v4,v6,v7,v8,v9) b3(v4)
block b2(v13:readbuf,v15:u64,v16:u64,v17:u64,v18:u64)
  v25:u64 = call(v13,v15) {"function":"f60"}
  v26:u64 = const() {"value":0}
  v27:bool = compare.gt(v25,v26)
  branch v27 b4(v13,v16,v17,v18,v25) b5(v13,v15,v16,v17,v18)
block b3(v19:readbuf)
  v252:u64 = const() {"value":0}
  ret(v252)
block b4(v28:readbuf,v31:u64,v32:u64,v33:u64,v34:u64)
  v42:u64 = const() {"value":0}
  v43:u64 = int.add.wrap(v34,v42)
  v44:u64 = const() {"value":4}
  v45:u64 = const() {"value":174354021}
  v46:u64 = call(v28,v43,v44,v45,v42) {"function":"f41"}
  v47:u64 = const() {"value":1}
  v48:bool = compare.eq(v46,v47)
  branch v48 b6(v28,v34) b7(v28,v34,v31,v32,v33)
block b5(v35:readbuf,v37:u64,v38:u64,v39:u64,v40:u64)
  v85:u64 = const() {"value":24}
  v86:bool = compare.ge(v39,v85)
  branch v86 b10(v35) b11(v35,v37,v38,v39,v40)
block b6(v49:readbuf,v51:u64)
  v63:u64 = const() {"value":4}
  v64:u64 = int.add.wrap(v51,v63)
  ret(v64)
block b7(v56:readbuf,v58:u64,v59:u64,v60:u64,v61:u64)
  v65:u64 = const() {"value":6}
  v66:bool = compare.ge(v59,v65)
  branch v66 b8(v56) b9(v56,v58,v59,v60,v61)
block b8(v67:readbuf)
  v81:u64 = const() {"value":0}
  ret(v81)
block b9(v74:readbuf,v76:u64,v77:u64,v78:u64,v79:u64)
  v82:u64 = call(v74,v76) {"function":"f58"}
  v83:u64 = const() {"value":1}
  v84:u64 = int.add.wrap(v77,v83)
  jump b24(v74,v82,v84,v78,v79)
block b10(v87:readbuf)
  v101:u64 = const() {"value":0}
  ret(v101)
block b11(v94:readbuf,v96:u64,v97:u64,v98:u64,v99:u64)
  v102:u64 = call(v94,v96) {"function":"f59"}
  v103:u64 = const() {"value":0}
  v104:bool = compare.eq(v102,v103)
  branch v104 b12(v94) b13(v94,v102,v97,v98,v99)
block b12(v105:readbuf)
  v119:u64 = const() {"value":0}
  ret(v119)
block b13(v112:readbuf,v114:u64,v115:u64,v116:u64,v117:u64)
  v120:u64 = const() {"value":0}
  v121:u64 = int.add.wrap(v114,v120)
  v122:u64 = const() {"value":16}
  v123:u64 = const() {"value":2317427963876765539}
  v124:u64 = const() {"value":2478516278289375867}
  v125:u64 = call(v112,v121,v122,v123,v124) {"function":"f41"}
  v126:u64 = const() {"value":1}
  v127:bool = compare.eq(v125,v126)
  branch v127 b14(v112,v114,v115,v116,v117) b15(v112,v114,v115,v116,v117,v127)
block b14(v128:readbuf,v130:u64,v131:u64,v132:u64,v133:u64)
  v144:u64 = const() {"value":16}
  v145:u64 = int.add.wrap(v130,v144)
  v146:u64 = const() {"value":1}
  v147:u64 = const() {"value":58}
  v148:u64 = const() {"value":0}
  v149:u64 = call(v128,v145,v146,v147,v148) {"function":"f41"}
  v150:bool = compare.eq(v149,v146)
  jump b15(v128,v130,v131,v132,v133,v150)
block b15(v136:readbuf,v138:u64,v139:u64,v140:u64,v141:u64,v143:bool)
  branch v143 b16(v136,v138,v139,v140,v141) b17(v136,v138,v139,v140,v141)
block b16(v151:readbuf,v153:u64,v154:u64,v155:u64,v156:u64)
  v165:u64 = const() {"value":17}
  v166:u64 = int.add.wrap(v153,v165)
  v167:u64 = call(v151,v166) {"function":"f43"}
  jump b23(v151,v167,v154,v155,v156)
block b17(v158:readbuf,v160:u64,v161:u64,v162:u64,v163:u64)
  v168:u64 = const() {"value":0}
  v169:u64 = int.add.wrap(v160,v168)
  v170:u64 = const() {"value":5}
  v171:u64 = const() {"value":173617733987}
  v172:u64 = call(v158,v169,v170,v171,v168) {"function":"f41"}
  v173:u64 = const() {"value":1}
  v174:bool = compare.eq(v172,v173)
  branch v174 b18(v158,v160,v161,v162,v163) b19(v158,v160,v161,v162,v163)
block b18(v175:readbuf,v177:u64,v178:u64,v179:u64,v180:u64)
  v189:u64 = const() {"value":3}
  v190:bool = compare.ge(v180,v189)
  branch v190 b20(v175) b21(v175,v177,v178,v179,v180)
block b19(v182:readbuf,v184:u64,v185:u64,v186:u64,v187:u64)
  v211:u64 = call(v182,v184) {"function":"f44"}
  jump b23(v182,v211,v185,v186,v187)
block b20(v191:readbuf)
  v205:u64 = const() {"value":0}
  ret(v205)
block b21(v198:readbuf,v200:u64,v201:u64,v202:u64,v203:u64)
  v206:u64 = const() {"value":5}
  v207:u64 = int.add.wrap(v200,v206)
  v208:u64 = call(v198,v207) {"function":"f61"}
  v209:u64 = const() {"value":1}
  v210:u64 = int.add.wrap(v203,v209)
  jump b23(v198,v208,v201,v202,v210)
block b23(v219:readbuf,v221:u64,v222:u64,v223:u64,v224:u64)
  v226:u64 = const() {"value":1}
  v227:u64 = int.add.wrap(v223,v226)
  jump b24(v219,v221,v222,v227,v224)
block b24(v228:readbuf,v230:u64,v231:u64,v232:u64,v233:u64)
  v235:u64 = const() {"value":0}
  v236:bool = compare.eq(v230,v235)
  branch v236 b25(v228) b1(v228,v230,v231,v232,v233)
block b25(v237:readbuf)
  v251:u64 = const() {"value":0}
  ret(v251)
end
fn f56(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = const() {"value":3}
  v5:u64 = const() {"value":2125414}
  v6:u64 = call(v0,v3,v4,v5,v2) {"function":"f41"}
  v7:u64 = const() {"value":1}
  v8:bool = compare.eq(v6,v7)
  branch v8 b1(v0,v1) b2(v0)
block b1(v9:readbuf,v11:u64)
  v15:u64 = const() {"value":3}
  v16:u64 = int.add.wrap(v11,v15)
  v18:u64 = const() {"value":0}
  v19:u64 = int.add.wrap(v16,v18)
  v20:u64 = const() {"value":2633830}
  v21:u64 = call(v9,v19,v15,v20,v18) {"function":"f41"}
  v22:u64 = const() {"value":1}
  v23:bool = compare.eq(v21,v22)
  branch v23 b3(v9) b4(v9,v16)
block b2(v12:readbuf)
  v17:u64 = const() {"value":0}
  ret(v17)
block b3(v24:readbuf)
  v30:u64 = const() {"value":0}
  ret(v30)
block b4(v27:readbuf,v29:u64)
  v31:u64 = call(v27,v29) {"function":"f42"}
  v32:u64 = const() {"value":0}
  v33:bool = compare.eq(v31,v32)
  branch v33 b5(v27) b6(v27,v31)
block b5(v34:readbuf)
  v40:u64 = const() {"value":0}
  ret(v40)
block b6(v37:readbuf,v39:u64)
  v41:u64 = call(v37,v39) {"function":"f57"}
  v42:u64 = const() {"value":0}
  v43:bool = compare.eq(v41,v42)
  branch v43 b7(v37) b8(v37,v41)
block b7(v44:readbuf)
  v50:u64 = const() {"value":0}
  ret(v50)
block b8(v47:readbuf,v49:u64)
  v51:u64 = const() {"value":0}
  v52:u64 = int.add.wrap(v49,v51)
  v53:u64 = const() {"value":8}
  v54:u64 = const() {"value":2970252769450929440}
  v55:u64 = call(v47,v52,v53,v54,v51) {"function":"f41"}
  v56:u64 = const() {"value":1}
  v57:bool = compare.eq(v55,v56)
  branch v57 b9(v47,v49) b10(v47,v49)
block b9(v58:readbuf,v60:u64)
  v64:u64 = const() {"value":8}
  v65:u64 = int.add.wrap(v60,v64)
  jump b13(v58,v65)
block b10(v61:readbuf,v63:u64)
  v66:u64 = const() {"value":0}
  v67:u64 = int.add.wrap(v63,v66)
  v68:u64 = const() {"value":10}
  v69:u64 = const() {"value":8029744585104043296}
  v70:u64 = const() {"value":10604}
  v71:u64 = call(v61,v67,v68,v69,v70) {"function":"f41"}
  v72:u64 = const() {"value":1}
  v73:bool = compare.eq(v71,v72)
  branch v73 b11(v61,v63) b12(v61)
block b11(v74:readbuf,v76:u64)
  v80:u64 = const() {"value":10}
  v81:u64 = int.add.wrap(v76,v80)
  jump b13(v74,v81)
block b12(v77:readbuf)
  v82:u64 = const() {"value":0}
  ret(v82)
block b13(v83:readbuf,v85:u64)
  v86:u64 = const() {"value":0}
  v87:u64 = int.add.wrap(v85,v86)
  v88:u64 = const() {"value":16}
  v89:u64 = const() {"value":8319383698820982048}
  v90:u64 = const() {"value":8751185043426126120}
  v91:u64 = call(v83,v87,v88,v89,v90) {"function":"f41"}
  v92:u64 = const() {"value":1}
  v93:bool = compare.eq(v91,v92)
  branch v93 b14(v83,v85) b15(v83,v85,v93)
block b14(v94:readbuf,v96:u64)
  v102:u64 = const() {"value":16}
  v103:u64 = int.add.wrap(v96,v102)
  v104:u64 = const() {"value":732244449034531624}
  v105:u64 = const() {"value":8391086176323202146}
  v106:u64 = call(v94,v103,v102,v104,v105) {"function":"f41"}
  v107:u64 = const() {"value":1}
  v108:bool = compare.eq(v106,v107)
  jump b15(v94,v96,v108)
block b15(v98:readbuf,v100:u64,v101:bool)
  branch v101 b16(v98,v100) b17(v98,v100,v101)
block b16(v109:readbuf,v111:u64)
  v117:u64 = const() {"value":32}
  v118:u64 = int.add.wrap(v111,v117)
  v119:u64 = const() {"value":7}
  v120:u64 = const() {"value":2860010811191905}
  v121:u64 = const() {"value":0}
  v122:u64 = call(v109,v118,v119,v120,v121) {"function":"f41"}
  v123:u64 = const() {"value":1}
  v124:bool = compare.eq(v122,v123)
  jump b17(v109,v111,v124)
block b17(v113:readbuf,v115:u64,v116:bool)
  v125:u64 = const() {"value":39}
  v126:u64 = int.add.wrap(v115,v125)
  v127:u64 = const() {"value":0}
  v128:u64 = select(v116,v126,v127)
  ret(v128)
end
fn f57(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = const() {"value":1}
  v5:u64 = const() {"value":40}
  v6:u64 = call(v0,v3,v4,v5,v2) {"function":"f41"}
  v7:bool = compare.eq(v6,v4)
  branch v7 b1(v0,v1) b2(v0)
block b1(v8:readbuf,v10:u64)
  v14:u64 = const() {"value":1}
  v15:u64 = int.add.wrap(v10,v14)
  v17:u64 = const() {"value":0}
  jump b3(v8,v15,v17)
block b2(v11:readbuf)
  v16:u64 = const() {"value":0}
  ret(v16)
block b3(v18:readbuf,v20:u64,v21:u64)
  v22:u64 = const() {"value":3}
  v23:bool = compare.lt(v21,v22)
  branch v23 b4(v18,v20,v21) b5(v18)
block b4(v24:readbuf,v26:u64,v27:u64)
  v32:u64 = call(v24,v26) {"function":"f42"}
  v33:u64 = const() {"value":0}
  v34:bool = compare.eq(v32,v33)
  branch v34 b6(v24) b7(v24,v32,v27)
block b5(v28:readbuf)
  v117:u64 = const() {"value":0}
  ret(v117)
block b6(v35:readbuf)
  v43:u64 = const() {"value":0}
  ret(v43)
block b7(v39:readbuf,v41:u64,v42:u64)
  v44:u64 = const() {"value":0}
  v45:u64 = int.add.wrap(v41,v44)
  v46:u64 = const() {"value":3}
  v47:u64 = const() {"value":3700026}
  v48:u64 = call(v39,v45,v46,v47,v44) {"function":"f41"}
  v49:u64 = const() {"value":1}
  v50:bool = compare.eq(v48,v49)
  branch v50 b8(v39,v41,v42) b9(v39,v41,v42)
block b8(v51:readbuf,v53:u64,v54:u64)
  v59:u64 = const() {"value":3}
  v60:u64 = int.add.wrap(v53,v59)
  jump b12(v51,v60,v54)
block b9(v55:readbuf,v57:u64,v58:u64)
  v61:u64 = const() {"value":0}
  v62:u64 = int.add.wrap(v57,v61)
  v63:u64 = const() {"value":5}
  v64:u64 = const() {"value":465726038586}
  v65:u64 = call(v55,v62,v63,v64,v61) {"function":"f41"}
  v66:u64 = const() {"value":1}
  v67:bool = compare.eq(v65,v66)
  branch v67 b10(v55,v57,v58) b11(v55)
block b10(v68:readbuf,v70:u64,v71:u64)
  v76:u64 = const() {"value":5}
  v77:u64 = int.add.wrap(v70,v76)
  jump b12(v68,v77,v71)
block b11(v72:readbuf)
  v78:u64 = const() {"value":0}
  ret(v78)
block b12(v79:readbuf,v81:u64,v82:u64)
  v83:u64 = const() {"value":0}
  v84:u64 = int.add.wrap(v81,v83)
  v85:u64 = const() {"value":1}
  v86:u64 = const() {"value":41}
  v87:u64 = call(v79,v84,v85,v86,v83) {"function":"f41"}
  v88:bool = compare.eq(v87,v85)
  branch v88 b13(v79,v81) b14(v79,v81,v82)
block b13(v89:readbuf,v91:u64)
  v97:u64 = const() {"value":1}
  v98:u64 = int.add.wrap(v91,v97)
  ret(v98)
block b14(v93:readbuf,v95:u64,v96:u64)
  v99:u64 = const() {"value":0}
  v100:u64 = int.add.wrap(v95,v99)
  v101:u64 = const() {"value":1}
  v102:u64 = const() {"value":44}
  v103:u64 = call(v93,v100,v101,v102,v99) {"function":"f41"}
  v104:bool = compare.eq(v103,v101)
  branch v104 b15(v93,v95,v96) b16(v93)
block b15(v105:readbuf,v107:u64,v108:u64)
  v113:u64 = const() {"value":1}
  v114:u64 = int.add.wrap(v107,v113)
  v116:u64 = int.add.wrap(v108,v113)
  jump b3(v105,v114,v116)
block b16(v109:readbuf)
  v115:u64 = const() {"value":0}
  ret(v115)
end
fn f58(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = const() {"value":6}
  v5:u64 = const() {"value":35645601836130}
  v6:u64 = call(v0,v3,v4,v5,v2) {"function":"f41"}
  v7:u64 = const() {"value":1}
  v8:bool = compare.eq(v6,v7)
  branch v8 b1(v0,v1) b2(v0)
block b1(v9:readbuf,v11:u64)
  v15:u64 = const() {"value":6}
  v16:u64 = int.add.wrap(v11,v15)
  v17:u64 = call(v9,v16) {"function":"f42"}
  v19:u64 = const() {"value":0}
  v20:bool = compare.eq(v17,v19)
  branch v20 b3(v9) b4(v9,v17)
block b2(v12:readbuf)
  v18:u64 = const() {"value":0}
  ret(v18)
block b3(v21:readbuf)
  v27:u64 = const() {"value":0}
  ret(v27)
block b4(v24:readbuf,v26:u64)
  v28:u64 = call(v24,v26) {"function":"f57"}
  v29:u64 = const() {"value":0}
  v30:bool = compare.gt(v28,v29)
  branch v30 b5(v24,v28) b6(v24,v28,v30)
block b5(v31:readbuf,v33:u64)
  v39:u64 = const() {"value":0}
  v40:u64 = int.add.wrap(v33,v39)
  v41:u64 = const() {"value":1}
  v42:u64 = const() {"value":10}
  v43:u64 = call(v31,v40,v41,v42,v39) {"function":"f41"}
  v44:bool = compare.eq(v43,v41)
  jump b6(v31,v33,v44)
block b6(v35:readbuf,v37:u64,v38:bool)
  v45:u64 = const() {"value":1}
  v46:u64 = int.add.wrap(v37,v45)
  v47:u64 = const() {"value":0}
  v48:u64 = select(v38,v46,v47)
  ret(v48)
end
fn f59(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = const() {"value":2}
  v5:u64 = const() {"value":8224}
  v6:u64 = call(v0,v3,v4,v5,v2) {"function":"f41"}
  v7:u64 = const() {"value":1}
  v8:bool = compare.eq(v6,v7)
  branch v8 b1(v0,v1) b2(v0)
block b1(v9:readbuf,v11:u64)
  v15:u64 = const() {"value":2}
  v16:u64 = int.add.wrap(v11,v15)
  v17:u64 = call(v9,v16) {"function":"f42"}
  v19:u64 = const() {"value":0}
  v20:bool = compare.eq(v17,v19)
  branch v20 b3(v9) b4(v9,v17)
block b2(v12:readbuf)
  v18:u64 = const() {"value":0}
  ret(v18)
block b3(v21:readbuf)
  v27:u64 = const() {"value":0}
  ret(v27)
block b4(v24:readbuf,v26:u64)
  v28:u64 = const() {"value":0}
  v29:u64 = int.add.wrap(v26,v28)
  v30:u64 = const() {"value":6}
  v31:u64 = const() {"value":35446905664826}
  v32:u64 = call(v24,v29,v30,v31,v28) {"function":"f41"}
  v33:u64 = const() {"value":1}
  v34:bool = compare.eq(v32,v33)
  branch v34 b5(v24,v26) b6(v24,v26)
block b5(v35:readbuf,v37:u64)
  v41:u64 = const() {"value":6}
  v42:u64 = int.add.wrap(v37,v41)
  ret(v42)
block b6(v38:readbuf,v40:u64)
  v43:u64 = const() {"value":0}
  v44:u64 = int.add.wrap(v40,v43)
  v45:u64 = const() {"value":8}
  v46:u64 = const() {"value":2323048632891171386}
  v47:u64 = call(v38,v44,v45,v46,v43) {"function":"f41"}
  v48:u64 = const() {"value":1}
  v49:bool = compare.eq(v47,v48)
  v50:u64 = int.add.wrap(v40,v45)
  v51:u64 = select(v49,v50,v43)
  ret(v51)
end
fn f60(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = const() {"value":0}
  v3:u64 = int.add.wrap(v1,v2)
  v4:u64 = const() {"value":6}
  v5:u64 = const() {"value":44480383295520}
  v6:u64 = call(v0,v3,v4,v5,v2) {"function":"f41"}
  v7:u64 = const() {"value":1}
  v8:bool = compare.eq(v6,v7)
  branch v8 b1(v0,v1) b2(v0,v1)
block b1(v9:readbuf,v11:u64)
  v15:u64 = const() {"value":6}
  v16:u64 = int.add.wrap(v11,v15)
  v17:u64 = call(v9,v16) {"function":"f42"}
  v18:u64 = const() {"value":0}
  v19:bool = compare.gt(v17,v18)
  branch v19 b3(v9,v17) b4(v9,v17,v19)
block b2(v12:readbuf,v14:u64)
  v39:u64 = const() {"value":0}
  v40:u64 = int.add.wrap(v14,v39)
  v41:u64 = const() {"value":7}
  v42:u64 = const() {"value":9130814678376480}
  v43:u64 = call(v12,v40,v41,v42,v39) {"function":"f41"}
  v44:u64 = const() {"value":1}
  v45:bool = compare.eq(v43,v44)
  branch v45 b5(v12,v14) b6(v12,v14)
block b3(v20:readbuf,v22:u64)
  v28:u64 = const() {"value":0}
  v29:u64 = int.add.wrap(v22,v28)
  v30:u64 = const() {"value":2}
  v31:u64 = const() {"value":2601}
  v32:u64 = call(v20,v29,v30,v31,v28) {"function":"f41"}
  v33:u64 = const() {"value":1}
  v34:bool = compare.eq(v32,v33)
  jump b4(v20,v22,v34)
block b4(v24:readbuf,v26:u64,v27:bool)
  v35:u64 = const() {"value":2}
  v36:u64 = int.add.wrap(v26,v35)
  v37:u64 = const() {"value":0}
  v38:u64 = select(v27,v36,v37)
  ret(v38)
block b5(v46:readbuf,v48:u64)
  v52:u64 = const() {"value":7}
  v53:u64 = int.add.wrap(v48,v52)
  v54:u64 = call(v46,v53) {"function":"f62"}
  jump b17(v46,v54)
block b6(v49:readbuf,v51:u64)
  v55:u64 = const() {"value":0}
  v56:u64 = int.add.wrap(v51,v55)
  v57:u64 = const() {"value":9}
  v58:u64 = const() {"value":7521977167448776736}
  v59:u64 = const() {"value":32}
  v60:u64 = call(v49,v56,v57,v58,v59) {"function":"f41"}
  v61:u64 = const() {"value":1}
  v62:bool = compare.eq(v60,v61)
  branch v62 b7(v49,v51) b8(v49)
block b7(v63:readbuf,v65:u64)
  v69:u64 = const() {"value":9}
  v70:u64 = int.add.wrap(v65,v69)
  v71:u64 = call(v63,v70) {"function":"f42"}
  v72:u64 = const() {"value":0}
  v73:bool = compare.gt(v71,v72)
  branch v73 b9(v63,v71) b10(v63,v71,v73)
block b8(v66:readbuf)
  v124:u64 = const() {"value":0}
  ret(v124)
block b9(v74:readbuf,v76:u64)
  v82:u64 = const() {"value":0}
  v83:u64 = int.add.wrap(v76,v82)
  v84:u64 = const() {"value":1}
  v85:u64 = const() {"value":32}
  v86:u64 = call(v74,v83,v84,v85,v82) {"function":"f41"}
  v87:bool = compare.eq(v86,v84)
  jump b10(v74,v76,v87)
block b10(v78:readbuf,v80:u64,v81:bool)
  branch v81 b11(v78,v80) b12(v78)
block b11(v88:readbuf,v90:u64)
  v94:u64 = const() {"value":1}
  v95:u64 = int.add.wrap(v90,v94)
  v96:u64 = call(v88,v95) {"function":"f62"}
  v98:u64 = const() {"value":0}
  v99:bool = compare.gt(v96,v98)
  branch v99 b13(v88,v96) b14(v88,v96,v99)
block b12(v91:readbuf)
  v97:u64 = const() {"value":0}
  ret(v97)
block b13(v100:readbuf,v102:u64)
  v108:u64 = const() {"value":0}
  v109:u64 = int.add.wrap(v102,v108)
  v110:u64 = const() {"value":1}
  v111:u64 = const() {"value":32}
  v112:u64 = call(v100,v109,v110,v111,v108) {"function":"f41"}
  v113:bool = compare.eq(v112,v110)
  jump b14(v100,v102,v113)
block b14(v104:readbuf,v106:u64,v107:bool)
  branch v107 b15(v104,v106) b16(v104)
block b15(v114:readbuf,v116:u64)
  v120:u64 = const() {"value":1}
  v121:u64 = int.add.wrap(v116,v120)
  v122:u64 = call(v114,v121) {"function":"f62"}
  jump b17(v114,v122)
block b16(v117:readbuf)
  v123:u64 = const() {"value":0}
  ret(v123)
block b17(v125:readbuf,v127:u64)
  v128:u64 = const() {"value":0}
  v129:bool = compare.gt(v127,v128)
  branch v129 b18(v125,v127) b19(v125,v127,v129)
block b18(v130:readbuf,v132:u64)
  v138:u64 = const() {"value":0}
  v139:u64 = int.add.wrap(v132,v138)
  v140:u64 = const() {"value":1}
  v141:u64 = const() {"value":10}
  v142:u64 = call(v130,v139,v140,v141,v138) {"function":"f41"}
  v143:bool = compare.eq(v142,v140)
  jump b19(v130,v132,v143)
block b19(v134:readbuf,v136:u64,v137:bool)
  v144:u64 = const() {"value":1}
  v145:u64 = int.add.wrap(v136,v144)
  v146:u64 = const() {"value":0}
  v147:u64 = select(v137,v145,v146)
  ret(v147)
end
fn f61(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"f63"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.gt(v2,v3)
  branch v4 b1(v0,v2) b2(v0,v2,v4)
block b1(v5:readbuf,v7:u64)
  v13:u64 = const() {"value":0}
  v14:u64 = int.add.wrap(v7,v13)
  v15:u64 = const() {"value":14}
  v16:u64 = const() {"value":8386668381597760288}
  v17:u64 = const() {"value":37633081110377}
  v18:u64 = call(v5,v14,v15,v16,v17) {"function":"f41"}
  v19:u64 = const() {"value":1}
  v20:bool = compare.eq(v18,v19)
  jump b2(v5,v7,v20)
block b2(v9:readbuf,v11:u64,v12:bool)
  branch v12 b3(v9,v11) b11(v9)
block b3(v21:readbuf,v23:u64)
  v27:u64 = const() {"value":14}
  v28:u64 = int.add.wrap(v23,v27)
  v29:u64 = call(v21,v28) {"function":"f42"}
  v30:u64 = const() {"value":0}
  v31:bool = compare.eq(v29,v30)
  branch v31 b5(v21) b6(v21,v29,v28)
block b5(v32:readbuf)
  v40:u64 = const() {"value":0}
  ret(v40)
block b6(v36:readbuf,v38:u64,v39:u64)
  v41:u64 = const() {"value":0}
  v42:u64 = int.add.wrap(v38,v41)
  v43:u64 = const() {"value":3}
  v44:u64 = const() {"value":687394}
  v45:u64 = call(v36,v42,v43,v44,v41) {"function":"f41"}
  v46:u64 = const() {"value":1}
  v47:bool = compare.eq(v45,v46)
  branch v47 b7(v36,v38,v39) b8(v36,v38,v47)
block b7(v48:readbuf,v50:u64,v51:u64)
  v58:u64 = const() {"value":1}
  v59:u64 = call(v48,v51,v50,v58) {"function":"f64"}
  v60:bool = compare.eq(v59,v58)
  jump b8(v48,v50,v60)
block b8(v53:readbuf,v55:u64,v57:bool)
  branch v57 b9(v53,v55) b11(v53)
block b9(v61:readbuf,v63:u64)
  v69:u64 = const() {"value":3}
  v70:u64 = int.add.wrap(v63,v69)
  ret(v70)
block b11(v71:readbuf)
  v74:u64 = const() {"value":0}
  ret(v74)
end
fn f62(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"f42"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.gt(v2,v3)
  branch v4 b1(v0,v1,v2) b2(v0,v1,v2,v4)
block b1(v5:readbuf,v6:u64,v7:u64)
  v13:u64 = const() {"value":0}
  v14:u64 = int.add.wrap(v7,v13)
  v15:u64 = const() {"value":1}
  v16:u64 = const() {"value":40}
  v17:u64 = call(v5,v14,v15,v16,v13) {"function":"f41"}
  v18:bool = compare.eq(v17,v15)
  jump b2(v5,v6,v7,v18)
block b2(v9:readbuf,v10:u64,v11:u64,v12:bool)
  branch v12 b3(v9,v10,v11) b4(v9,v11,v12)
block b3(v19:readbuf,v20:u64,v21:u64)
  v27:u64 = const() {"value":0}
  v28:u64 = call(v19,v20,v21,v27) {"function":"f64"}
  v29:u64 = const() {"value":1}
  v30:bool = compare.eq(v28,v29)
  jump b4(v19,v21,v30)
block b4(v23:readbuf,v25:u64,v26:bool)
  branch v26 b5(v23,v25) b6(v23)
block b5(v31:readbuf,v33:u64)
  v37:u64 = const() {"value":1}
  v38:u64 = int.add.wrap(v33,v37)
  v39:u64 = call(v31,v38) {"function":"f63"}
  ret(v39)
block b6(v34:readbuf)
  v40:u64 = const() {"value":0}
  ret(v40)
end
fn f63(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = const() {"value":0}
  jump b1(v0,v1,v2)
block b1(v3:readbuf,v5:u64,v6:u64)
  v7:u64 = const() {"value":3}
  v8:bool = compare.lt(v6,v7)
  branch v8 b2(v3,v5,v6) b3(v3)
block b2(v9:readbuf,v11:u64,v12:u64)
  v17:u64 = call(v9,v11) {"function":"f42"}
  v18:u64 = const() {"value":0}
  v19:bool = compare.eq(v17,v18)
  branch v19 b4(v9) b5(v9,v17,v12)
block b3(v13:readbuf)
  v63:u64 = const() {"value":0}
  ret(v63)
block b4(v20:readbuf)
  v28:u64 = const() {"value":0}
  ret(v28)
block b5(v24:readbuf,v26:u64,v27:u64)
  v29:u64 = const() {"value":0}
  v30:u64 = int.add.wrap(v26,v29)
  v31:u64 = const() {"value":1}
  v32:u64 = const() {"value":41}
  v33:u64 = call(v24,v30,v31,v32,v29) {"function":"f41"}
  v34:bool = compare.eq(v33,v31)
  branch v34 b6(v24,v26) b7(v24,v26,v27)
block b6(v35:readbuf,v37:u64)
  v43:u64 = const() {"value":1}
  v44:u64 = int.add.wrap(v37,v43)
  ret(v44)
block b7(v39:readbuf,v41:u64,v42:u64)
  v45:u64 = const() {"value":0}
  v46:u64 = int.add.wrap(v41,v45)
  v47:u64 = const() {"value":1}
  v48:u64 = const() {"value":44}
  v49:u64 = call(v39,v46,v47,v48,v45) {"function":"f41"}
  v50:bool = compare.eq(v49,v47)
  branch v50 b8(v39,v41,v42) b9(v39)
block b8(v51:readbuf,v53:u64,v54:u64)
  v59:u64 = const() {"value":1}
  v60:u64 = int.add.wrap(v53,v59)
  v62:u64 = int.add.wrap(v54,v59)
  jump b1(v51,v60,v62)
block b9(v55:readbuf)
  v61:u64 = const() {"value":0}
  ret(v61)
end
fn f64(v0:readbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64,v3:u64)
  jump b1(v0,v1,v2,v3,v2)
block b1(v4:readbuf,v5:u64,v6:u64,v7:u64,v8:u64)
  v9:usize = buffer.len(v4)
  v10:u64 = int.cast(v9) {"mode":"wrap"}
  v11:bool = compare.lt(v8,v10)
  branch v11 b2(v4,v5,v6,v7,v8) b3(v4)
block b2(v12:readbuf,v13:u64,v14:u64,v15:u64,v16:u64)
  v22:usize = int.cast(v16) {"mode":"wrap"}
  v23:u8 = buffer.load(v12,v22)
  v24:u64 = int.cast(v23) {"mode":"wrap"}
  v25:u64 = const() {"value":10}
  v26:bool = compare.eq(v24,v25)
  branch v26 b4(v12,v13,v14,v15,v16) b19(v12,v13,v14,v15,v16)
block b3(v17:readbuf)
  v149:u64 = const() {"value":0}
  ret(v149)
block b4(v27:readbuf,v28:u64,v29:u64,v30:u64,v31:u64)
  v37:u64 = const() {"value":1}
  v38:bool = compare.eq(v30,v37)
  branch v38 b6(v27,v28,v29,v30,v31) b7(v27,v28,v29,v30,v31)
block b6(v39:readbuf,v40:u64,v41:u64,v42:u64,v43:u64)
  v49:u64 = const() {"value":0}
  v50:u64 = int.add.wrap(v43,v49)
  v51:u64 = const() {"value":4}
  v52:u64 = const() {"value":544105994}
  v53:u64 = call(v39,v50,v51,v52,v49) {"function":"f41"}
  v54:u64 = const() {"value":1}
  v55:bool = compare.eq(v53,v54)
  branch v55 b8(v39,v40,v41,v42,v43) b9(v39,v40,v41,v42,v43,v55)
block b7(v44:readbuf,v45:u64,v46:u64,v47:u64,v48:u64)
  v84:u64 = const() {"value":0}
  v85:u64 = int.add.wrap(v48,v84)
  v86:u64 = const() {"value":5}
  v87:u64 = const() {"value":44634629386}
  v88:u64 = call(v44,v85,v86,v87,v84) {"function":"f41"}
  v89:u64 = const() {"value":1}
  v90:bool = compare.eq(v88,v89)
  branch v90 b12(v44) b13(v44,v45,v46,v47,v48)
block b8(v56:readbuf,v57:u64,v58:u64,v59:u64,v60:u64)
  v68:u64 = const() {"value":4}
  v69:u64 = int.add.wrap(v60,v68)
  v70:u64 = call(v56,v57,v58,v69) {"function":"f65"}
  v71:u64 = const() {"value":1}
  v72:bool = compare.eq(v70,v71)
  jump b9(v56,v57,v58,v59,v60,v72)
block b9(v62:readbuf,v63:u64,v64:u64,v65:u64,v66:u64,v67:bool)
  branch v67 b10(v62) b19(v62,v63,v64,v65,v66)
block b10(v73:readbuf)
  v83:u64 = const() {"value":1}
  ret(v83)
block b12(v91:readbuf)
  v101:u64 = const() {"value":0}
  ret(v101)
block b13(v96:readbuf,v97:u64,v98:u64,v99:u64,v100:u64)
  v102:u64 = const() {"value":0}
  v103:u64 = int.add.wrap(v100,v102)
  v104:u64 = const() {"value":7}
  v105:u64 = const() {"value":9125274070049290}
  v106:u64 = call(v96,v103,v104,v105,v102) {"function":"f41"}
  v107:u64 = const() {"value":1}
  v108:bool = compare.eq(v106,v107)
  branch v108 b14(v96,v97,v98,v99,v100) b15(v96,v97,v98,v99,v100,v108)
block b14(v109:readbuf,v110:u64,v111:u64,v112:u64,v113:u64)
  v121:u64 = const() {"value":7}
  v122:u64 = int.add.wrap(v113,v121)
  v123:u64 = call(v109,v110,v111,v122) {"function":"f65"}
  v124:u64 = const() {"value":1}
  v125:bool = compare.eq(v123,v124)
  jump b15(v109,v110,v111,v112,v113,v125)
block b15(v115:readbuf,v116:u64,v117:u64,v118:u64,v119:u64,v120:bool)
  branch v120 b16(v115) b19(v115,v116,v117,v118,v119)
block b16(v126:readbuf)
  v136:u64 = const() {"value":1}
  ret(v136)
block b19(v142:readbuf,v143:u64,v144:u64,v145:u64,v146:u64)
  v147:u64 = const() {"value":1}
  v148:u64 = int.add.wrap(v146,v147)
  jump b1(v142,v143,v144,v145,v148)
end
fn f65(v0:readbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = int.sub.wrap(v2,v1)
  v5:u64 = int.add.wrap(v3,v4)
  v6:usize = buffer.len(v0)
  v7:u64 = int.cast(v6) {"mode":"wrap"}
  v8:bool = compare.ge(v5,v7)
  branch v8 b1(v0) b3(v0,v2,v1,v3)
block b1(v9:readbuf)
  v17:u64 = const() {"value":0}
  ret(v17)
block b3(v18:readbuf,v20:u64,v22:u64,v23:u64)
  v24:bool = compare.lt(v22,v20)
  branch v24 b4(v18,v20,v22,v23) b5(v18,v23)
block b4(v25:readbuf,v27:u64,v29:u64,v30:u64)
  v37:usize = int.cast(v29) {"mode":"wrap"}
  v38:u8 = buffer.load(v25,v37)
  v39:u64 = int.cast(v38) {"mode":"wrap"}
  v40:usize = int.cast(v30) {"mode":"wrap"}
  v41:u8 = buffer.load(v25,v40)
  v42:u64 = int.cast(v41) {"mode":"wrap"}
  v43:bool = compare.ne(v39,v42)
  branch v43 b6(v25) b7(v25,v27,v29,v30)
block b5(v31:readbuf,v36:u64)
  v60:usize = int.cast(v36) {"mode":"wrap"}
  v61:u8 = buffer.load(v31,v60)
  v62:u64 = int.cast(v61) {"mode":"wrap"}
  v63:u64 = const() {"value":40}
  v64:bool = compare.eq(v62,v63)
  v65:u64 = const() {"value":1}
  v66:u64 = const() {"value":0}
  v67:u64 = select(v64,v65,v66)
  ret(v67)
block b6(v44:readbuf)
  v56:u64 = const() {"value":0}
  ret(v56)
block b7(v50:readbuf,v52:u64,v54:u64,v55:u64)
  v57:u64 = const() {"value":1}
  v58:u64 = int.add.wrap(v54,v57)
  v59:u64 = int.add.wrap(v55,v57)
  jump b3(v50,v52,v58,v59)
end
