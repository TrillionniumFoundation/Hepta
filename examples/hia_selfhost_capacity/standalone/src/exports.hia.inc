fn modulem0_f108(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = call(v0,v1,v2) {"function":"modulem0_f70"}
  v6:usize = const() {"value":48}
  v7:u8 = buffer.load(v1,v6)
  v8:u64 = int.cast(v7) {"mode":"wrap"}
  v9:u64 = const() {"value":2}
  v10:bool = compare.eq(v8,v9)
  branch v10 b1(v0,v1,v3,v4) b3(v0,v1)
block b1(v11:mutbuf,v12:mutbuf,v14:u64,v15:u64)
  v21:u64 = int.sub.wrap(v14,v15)
  v22:u64 = const() {"value":4}
  v23:u64 = int.sub.wrap(v21,v22)
  v24:u64 = call(v11,v15,v23) {"function":"modulem0_f26"}
  jump b3(v11,v12)
block b3(v25:mutbuf,v26:mutbuf)
  v30:u64 = const() {"value":0}
  ret(v30)
end
fn modulem0_f109(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v3:usize = const() {"value":48}
  v4:u8 = buffer.load(v1,v3)
  v5:u64 = int.cast(v4) {"mode":"wrap"}
  v6:u64 = const() {"value":2}
  v7:bool = compare.eq(v5,v6)
  branch v7 b1(v0,v1) b3(v0,v1)
block b1(v8:mutbuf,v9:mutbuf)
  v12:u64 = const() {"value":440}
  v13:u64 = call(v9,v12) {"function":"modulem0_f37"}
  v14:u64 = const() {"value":448}
  v15:u64 = call(v9,v14) {"function":"modulem0_f37"}
  v16:u64 = int.sub.wrap(v15,v13)
  v17:u64 = const() {"value":4}
  v18:u64 = int.sub.wrap(v16,v17)
  v19:u64 = call(v8,v13,v18) {"function":"modulem0_f26"}
  v20:u64 = const() {"value":96}
  v21:u64 = const() {"value":56}
  v22:u64 = call(v9,v21) {"function":"modulem0_f39"}
  v23:u64 = call(v8,v20,v22) {"function":"modulem0_f36"}
  v24:u64 = const() {"value":104}
  v25:u64 = call(v9,v21) {"function":"modulem0_f39"}
  v26:u64 = call(v8,v24,v25) {"function":"modulem0_f36"}
  jump b3(v8,v9)
block b3(v27:mutbuf,v28:mutbuf)
  v29:u64 = const() {"value":0}
  ret(v29)
end
fn modulem0_f110(v0:bool,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:bool,v1:mutbuf,v2:u64)
  branch v0 b1(v1,v2) b3(v1)
block b1(v4:mutbuf,v5:u64)
  v9:u64 = call(v4,v5) {"function":"modulem0_f35"}
  jump b3(v4)
block b3(v11:mutbuf)
  v13:u64 = const() {"value":0}
  ret(v13)
end
fn modulem0_f111(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v3:usize = const() {"value":32}
  v4:u8 = buffer.load(v1,v3)
  v5:u64 = int.cast(v4) {"mode":"wrap"}
  v6:u64 = const() {"value":24}
  v7:u64 = call(v1,v6) {"function":"modulem0_f39"}
  v8:u64 = int.add.wrap(v7,v5)
  v9:u64 = const() {"value":0}
  v10:u64 = call(v1,v9) {"function":"modulem0_f39"}
  v11:u64 = int.sub.wrap(v10,v5)
  v12:u64 = int.sub.wrap(v11,v8)
  v13:bool = compare.eq(v12,v9)
  v14:u64 = const() {"value":128}
  v15:bool = compare.gt(v12,v14)
  v16:bool = bool.or(v13,v15)
  branch v16 b1(v0,v1) b2(v0,v1,v8,v12)
block b1(v17:readbuf,v18:mutbuf)
  v27:u64 = const() {"value":67}
  v28:u64 = call(v18,v27) {"function":"modulem0_f35"}
  ret(v28)
block b2(v22:readbuf,v23:mutbuf,v25:u64,v26:u64)
  v29:u64 = const() {"value":0}
  v30:u64 = const() {"value":5381}
  jump b3(v22,v23,v25,v26,v29,v30)
block b3(v31:readbuf,v32:mutbuf,v34:u64,v35:u64,v36:u64,v37:u64)
  v40:bool = compare.lt(v36,v35)
  branch v40 b4(v31,v32,v34,v35,v36,v37) b5(v31,v32,v34,v35,v37)
block b4(v41:readbuf,v42:mutbuf,v44:u64,v45:u64,v46:u64,v47:u64)
  v59:u64 = int.add.wrap(v44,v46)
  v60:usize = int.cast(v59) {"mode":"wrap"}
  v61:u8 = buffer.load(v41,v60)
  v62:u64 = int.cast(v61) {"mode":"wrap"}
  v63:u64 = const() {"value":0}
  v64:u64 = const() {"value":32}
  v65:u64 = bit.or(v62,v64)
  v66:u64 = const() {"value":97}
  v67:u64 = int.sub.wrap(v65,v66)
  v68:u64 = const() {"value":26}
  v69:bool = compare.lt(v67,v68)
  v70:u64 = const() {"value":95}
  v71:bool = compare.eq(v62,v70)
  v72:bool = bool.or(v69,v71)
  v73:u64 = const() {"value":1}
  v74:u64 = select(v72,v73,v63)
  v75:bool = compare.ne(v46,v63)
  v76:u64 = const() {"value":48}
  v77:u64 = int.sub.wrap(v62,v76)
  v78:u64 = const() {"value":10}
  v79:bool = compare.lt(v77,v78)
  v80:bool = bool.and(v75,v79)
  v81:u64 = select(v80,v73,v74)
  v82:bool = compare.eq(v81,v63)
  branch v82 b6(v41,v42) b7(v41,v42,v44,v45,v46,v47,v62)
block b5(v50:readbuf,v51:mutbuf,v53:u64,v54:u64,v56:u64)
  v110:u64 = const() {"value":6}
  v111:bool = compare.ge(v54,v110)
  branch v111 b8(v50,v51,v53,v54,v56) b12(v50,v51,v53,v54,v56)
block b6(v83:readbuf,v84:mutbuf)
  v101:u64 = const() {"value":67}
  v102:u64 = call(v84,v101) {"function":"modulem0_f35"}
  ret(v102)
block b7(v92:readbuf,v93:mutbuf,v95:u64,v96:u64,v97:u64,v98:u64,v99:u64)
  v103:u64 = const() {"value":33}
  v104:u64 = int.mul.wrap(v98,v103)
  v105:u64 = bit.xor(v104,v99)
  v106:u64 = const() {"value":4294967295}
  v107:u64 = bit.and(v105,v106)
  v108:u64 = const() {"value":1}
  v109:u64 = int.add.wrap(v97,v108)
  jump b3(v92,v93,v95,v96,v109,v107)
block b8(v112:readbuf,v113:mutbuf,v115:u64,v116:u64,v118:u64)
  v130:u64 = const() {"value":6}
  v131:u64 = const() {"value":104871984914271}
  v132:u64 = const() {"value":0}
  v133:u64 = call(v112,v115,v130,v130,v131,v132,v132,v132) {"function":"modulem0_f34"}
  v134:u64 = const() {"value":1}
  v135:bool = compare.eq(v133,v134)
  branch v135 b10(v112,v113) b12(v112,v113,v115,v116,v118)
block b10(v136:readbuf,v137:mutbuf)
  v154:u64 = const() {"value":67}
  v155:u64 = call(v137,v154) {"function":"modulem0_f35"}
  ret(v155)
block b12(v156:readbuf,v157:mutbuf,v159:u64,v160:u64,v162:u64)
  v165:u64 = const() {"value":456}
  v166:u64 = call(v157,v165,v159) {"function":"modulem0_f36"}
  v167:u64 = const() {"value":464}
  v168:u64 = call(v157,v167,v160) {"function":"modulem0_f36"}
  v169:u64 = const() {"value":472}
  v170:u64 = call(v157,v169,v162) {"function":"modulem0_f36"}
  v171:u64 = const() {"value":0}
  ret(v171)
end
fn modulem0_f112(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v4:usize = const() {"value":464}
  v5:u8 = buffer.load(v1,v4)
  v6:u64 = int.cast(v5) {"mode":"wrap"}
  v7:u64 = const() {"value":8}
  v8:u64 = int.add.wrap(v2,v7)
  v9:usize = int.cast(v8) {"mode":"wrap"}
  v10:u8 = buffer.load(v1,v9)
  v11:u64 = int.cast(v10) {"mode":"wrap"}
  v12:bool = compare.ne(v6,v11)
  branch v12 b1(v0,v1) b2(v0,v1,v2,v6)
block b1(v13:readbuf,v14:mutbuf)
  v21:u64 = const() {"value":0}
  ret(v21)
block b2(v17:readbuf,v18:mutbuf,v19:u64,v20:u64)
  v22:u64 = const() {"value":456}
  v23:u64 = call(v18,v22) {"function":"modulem0_f39"}
  v24:u64 = call(v18,v19) {"function":"modulem0_f39"}
  v25:u64 = const() {"value":0}
  jump b3(v17,v18,v20,v23,v24,v25)
block b3(v26:readbuf,v27:mutbuf,v29:u64,v30:u64,v31:u64,v32:u64)
  v33:bool = compare.lt(v32,v29)
  branch v33 b4(v26,v27,v29,v30,v31,v32) b5(v26,v27)
block b4(v34:readbuf,v35:mutbuf,v37:u64,v38:u64,v39:u64,v40:u64)
  v48:u64 = int.add.wrap(v38,v40)
  v49:usize = int.cast(v48) {"mode":"wrap"}
  v50:u8 = buffer.load(v34,v49)
  v51:u64 = int.cast(v50) {"mode":"wrap"}
  v52:u64 = int.add.wrap(v39,v40)
  v53:usize = int.cast(v52) {"mode":"wrap"}
  v54:u8 = buffer.load(v34,v53)
  v55:u64 = int.cast(v54) {"mode":"wrap"}
  v56:bool = compare.ne(v51,v55)
  branch v56 b6(v34,v35) b7(v34,v35,v37,v38,v39,v40)
block b5(v41:readbuf,v42:mutbuf)
  v74:u64 = const() {"value":1}
  ret(v74)
block b6(v57:readbuf,v58:mutbuf)
  v71:u64 = const() {"value":0}
  ret(v71)
block b7(v64:readbuf,v65:mutbuf,v67:u64,v68:u64,v69:u64,v70:u64)
  v72:u64 = const() {"value":1}
  v73:u64 = int.add.wrap(v70,v72)
  jump b3(v64,v65,v67,v68,v69,v73)
end
fn modulem0_f113(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":0}
  v6:bool = compare.eq(v4,v5)
  branch v6 b1(v0,v1) b2(v0,v1,v2,v3,v4,v5)
block b1(v7:readbuf,v8:mutbuf)
  v21:u64 = const() {"value":0}
  ret(v21)
block b2(v14:readbuf,v15:mutbuf,v16:u64,v17:u64,v18:u64,v19:u64)
  v22:u64 = const() {"value":472}
  v23:u64 = call(v15,v22) {"function":"modulem0_f39"}
  jump b3(v14,v15,v16,v17,v18,v19,v23)
block b3(v24:readbuf,v25:mutbuf,v26:u64,v27:u64,v28:u64,v29:u64,v31:u64)
  v32:bool = compare.lt(v29,v28)
  branch v32 b4(v24,v25,v26,v27,v28,v29,v31) b5(v24,v25,v28)
block b4(v33:readbuf,v34:mutbuf,v35:u64,v36:u64,v37:u64,v38:u64,v40:u64)
  v49:u64 = int.mul.wrap(v38,v36)
  v50:u64 = int.add.wrap(v35,v49)
  v51:u64 = const() {"value":16}
  v52:u64 = int.add.wrap(v50,v51)
  v53:u64 = call(v34,v52) {"function":"modulem0_f39"}
  v54:bool = compare.eq(v53,v40)
  branch v54 b6(v33,v34,v35,v36,v37,v38,v50,v40) b10(v33,v34,v35,v36,v37,v38,v40)
block b5(v41:readbuf,v42:mutbuf,v45:u64)
  ret(v45)
block b6(v55:readbuf,v56:mutbuf,v57:u64,v58:u64,v59:u64,v60:u64,v61:u64,v62:u64)
  v71:u64 = call(v55,v56,v61) {"function":"modulem0_f112"}
  v72:u64 = const() {"value":1}
  v73:bool = compare.eq(v71,v72)
  branch v73 b8(v55,v56,v60) b10(v55,v56,v57,v58,v59,v60,v62)
block b8(v74:readbuf,v75:mutbuf,v79:u64)
  ret(v79)
block b10(v90:readbuf,v91:mutbuf,v92:u64,v93:u64,v94:u64,v95:u64,v97:u64)
  v98:u64 = const() {"value":1}
  v99:u64 = int.add.wrap(v95,v98)
  jump b3(v90,v91,v92,v93,v94,v99,v97)
end
fn modulem0_f114(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v4:usize = const() {"value":32}
  v5:u8 = buffer.load(v1,v4)
  v6:u64 = int.cast(v5) {"mode":"wrap"}
  v7:u64 = const() {"value":1}
  v8:u64 = int.sub.wrap(v7,v2)
  v9:bool = compare.ne(v6,v8)
  branch v9 b1(v0,v1) b2(v0,v1,v2)
block b1(v10:readbuf,v11:mutbuf)
  v16:u64 = const() {"value":49}
  v17:u64 = call(v11,v16) {"function":"modulem0_f35"}
  ret(v17)
block b2(v13:readbuf,v14:mutbuf,v15:u64)
  v18:u64 = call(v13,v14) {"function":"modulem0_f111"}
  v19:u64 = const() {"value":40}
  v20:u64 = call(v14,v19) {"function":"modulem0_f39"}
  v21:u64 = const() {"value":0}
  v22:bool = compare.ne(v20,v21)
  branch v22 b3(v13,v14) b4(v13,v14,v15)
block b3(v23:readbuf,v24:mutbuf)
  v29:u64 = const() {"value":0}
  ret(v29)
block b4(v26:readbuf,v27:mutbuf,v28:u64)
  v30:u64 = const() {"value":456}
  v31:u64 = call(v27,v30) {"function":"modulem0_f37"}
  v32:u64 = const() {"value":464}
  v33:u64 = call(v27,v32) {"function":"modulem0_f37"}
  v34:u64 = call(v26,v31,v33) {"function":"modulem0_f115"}
  v35:u64 = const() {"value":1}
  v36:bool = compare.eq(v34,v35)
  branch v36 b5(v26,v27) b6(v26,v27,v28)
block b5(v37:readbuf,v38:mutbuf)
  v43:u64 = const() {"value":67}
  v44:u64 = call(v38,v43) {"function":"modulem0_f35"}
  ret(v44)
block b6(v40:readbuf,v41:mutbuf,v42:u64)
  v45:u64 = const() {"value":0}
  v46:u64 = const() {"value":1}
  v47:bool = compare.eq(v42,v46)
  branch v47 b7(v40,v41) b8(v40,v41,v45)
block b7(v48:readbuf,v49:mutbuf)
  v59:usize = const() {"value":64}
  v61:u64 = buffer.load.u64.le(v49,v59)
  v62:u64 = const() {"value":1024}
  v63:bool = compare.ge(v61,v62)
  branch v63 b9(v48,v49) b10(v48,v49,v61)
block b8(v53:readbuf,v54:mutbuf,v56:u64)
  v170:usize = const() {"value":432}
  v171:u8 = buffer.load(v54,v170)
  v172:u64 = int.cast(v171) {"mode":"wrap"}
  v173:u64 = const() {"value":0}
  v174:bool = compare.eq(v172,v173)
  branch v174 b20(v53,v54) b25(v53,v54,v56)
block b9(v64:readbuf,v65:mutbuf)
  v74:u64 = const() {"value":2}
  v75:u64 = call(v65,v74) {"function":"modulem0_f35"}
  ret(v75)
block b10(v69:readbuf,v70:mutbuf,v72:u64)
  v76:u64 = const() {"value":4096}
  v77:u64 = const() {"value":320}
  v78:u64 = int.mul.wrap(v72,v77)
  v79:u64 = int.add.wrap(v76,v78)
  v81:usize = const() {"value":48}
  v82:u8 = buffer.load(v70,v81)
  v83:u64 = int.cast(v82) {"mode":"wrap"}
  v84:u64 = const() {"value":0}
  v85:bool = compare.eq(v83,v84)
  branch v85 b11(v69,v70,v72,v79) b12(v69,v70,v72,v79,v85)
block b11(v86:readbuf,v87:mutbuf,v89:u64,v90:u64)
  v99:usize = const() {"value":432}
  v100:u8 = buffer.load(v87,v99)
  v101:u64 = int.cast(v100) {"mode":"wrap"}
  v102:u64 = const() {"value":1}
  v103:bool = compare.eq(v101,v102)
  jump b12(v86,v87,v89,v90,v103)
block b12(v92:readbuf,v93:mutbuf,v95:u64,v96:u64,v97:bool)
  branch v97 b13(v92,v93,v95,v96) b14(v92,v93,v95,v96)
block b13(v104:readbuf,v105:mutbuf,v107:u64,v108:u64)
  v116:u64 = const() {"value":4336}
  v117:u64 = const() {"value":320}
  v118:u64 = call(v104,v105,v116,v117,v107) {"function":"modulem0_f113"}
  v119:bool = compare.ne(v118,v107)
  branch v119 b15(v104,v105) b16(v104,v105,v107,v108)
block b14(v109:readbuf,v110:mutbuf,v112:u64,v113:u64)
  v147:u64 = const() {"value":240}
  v148:u64 = int.add.wrap(v113,v147)
  v149:u64 = call(v109,v110,v148) {"function":"modulem0_f112"}
  v150:u64 = const() {"value":1}
  v151:bool = compare.ne(v149,v150)
  branch v151 b17(v109,v110) b25(v109,v110,v112)
block b15(v120:readbuf,v121:mutbuf)
  v130:u64 = const() {"value":67}
  v131:u64 = call(v121,v130) {"function":"modulem0_f35"}
  ret(v131)
block b16(v125:readbuf,v126:mutbuf,v128:u64,v129:u64)
  v132:u64 = const() {"value":240}
  v133:u64 = int.add.wrap(v129,v132)
  v134:u64 = const() {"value":456}
  v135:u64 = call(v126,v134) {"function":"modulem0_f37"}
  v136:u64 = call(v126,v133,v135) {"function":"modulem0_f36"}
  v137:u64 = const() {"value":248}
  v138:u64 = int.add.wrap(v129,v137)
  v139:u64 = const() {"value":464}
  v140:u64 = call(v126,v139) {"function":"modulem0_f37"}
  v141:u64 = call(v126,v138,v140) {"function":"modulem0_f36"}
  v142:u64 = const() {"value":256}
  v143:u64 = int.add.wrap(v129,v142)
  v144:u64 = const() {"value":472}
  v145:u64 = call(v126,v144) {"function":"modulem0_f37"}
  v146:u64 = call(v126,v143,v145) {"function":"modulem0_f36"}
  jump b25(v125,v126,v128)
block b17(v152:readbuf,v153:mutbuf)
  v162:u64 = const() {"value":67}
  v163:u64 = call(v153,v162) {"function":"modulem0_f35"}
  ret(v163)
block b20(v175:readbuf,v176:mutbuf)
  v187:u64 = const() {"value":4336}
  v188:u64 = const() {"value":320}
  v189:u64 = const() {"value":1024}
  v190:u64 = call(v176,v189) {"function":"modulem0_f37"}
  v191:u64 = call(v175,v176,v187,v188,v190) {"function":"modulem0_f113"}
  v192:u64 = call(v176,v189) {"function":"modulem0_f37"}
  v193:bool = compare.eq(v191,v192)
  branch v193 b22(v175,v176) b25(v175,v176,v191)
block b22(v194:readbuf,v195:mutbuf)
  v204:u64 = const() {"value":23}
  v205:u64 = call(v195,v204) {"function":"modulem0_f35"}
  ret(v205)
block b25(v211:readbuf,v212:mutbuf,v214:u64)
  v216:u64 = call(v211,v212) {"function":"modulem0_f30"}
  ret(v214)
end
fn modulem0_f115(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":5}
  v4:u64 = const() {"value":500136108641}
  v5:u64 = const() {"value":0}
  v6:u64 = call(v0,v1,v2,v3,v4,v5,v5,v5) {"function":"modulem0_f34"}
  v7:u64 = const() {"value":1}
  v8:bool = compare.eq(v6,v7)
  branch v8 b1(v0) b2(v0,v1,v2)
block b1(v9:readbuf)
  v15:u64 = const() {"value":1}
  ret(v15)
block b2(v12:readbuf,v13:u64,v14:u64)
  v16:u64 = const() {"value":6}
  v17:u64 = const() {"value":109330211561827}
  v18:u64 = const() {"value":0}
  v19:u64 = call(v12,v13,v14,v16,v17,v18,v18,v18) {"function":"modulem0_f34"}
  v20:u64 = const() {"value":1}
  v21:bool = compare.eq(v19,v20)
  branch v21 b3(v12) b4(v12,v13,v14)
block b3(v22:readbuf)
  v28:u64 = const() {"value":1}
  ret(v28)
block b4(v25:readbuf,v26:u64,v27:u64)
  v29:u64 = const() {"value":6}
  v30:u64 = const() {"value":109330211561837}
  v31:u64 = const() {"value":0}
  v32:u64 = call(v25,v26,v27,v29,v30,v31,v31,v31) {"function":"modulem0_f34"}
  v33:u64 = const() {"value":1}
  v34:bool = compare.eq(v32,v33)
  branch v34 b5(v25) b6(v25,v26,v27)
block b5(v35:readbuf)
  v41:u64 = const() {"value":1}
  ret(v41)
block b6(v38:readbuf,v39:u64,v40:u64)
  v42:u64 = const() {"value":4}
  v43:u64 = const() {"value":1701147238}
  v44:u64 = const() {"value":0}
  v45:u64 = call(v38,v39,v40,v42,v43,v44,v44,v44) {"function":"modulem0_f34"}
  v46:u64 = const() {"value":1}
  v47:bool = compare.eq(v45,v46)
  branch v47 b7(v38) b8(v38,v39,v40)
block b7(v48:readbuf)
  v54:u64 = const() {"value":1}
  ret(v54)
block b8(v51:readbuf,v52:u64,v53:u64)
  v55:u64 = const() {"value":6}
  v56:u64 = const() {"value":133523611411821}
  v57:u64 = const() {"value":0}
  v58:u64 = call(v51,v52,v53,v55,v56,v57,v57,v57) {"function":"modulem0_f34"}
  v59:u64 = const() {"value":1}
  v60:bool = compare.eq(v58,v59)
  branch v60 b9(v51) b10(v51,v52,v53)
block b9(v61:readbuf)
  v67:u64 = const() {"value":1}
  ret(v67)
block b10(v64:readbuf,v65:u64,v66:u64)
  v68:u64 = const() {"value":7}
  v69:u64 = const() {"value":28559193597109613}
  v70:u64 = const() {"value":0}
  v71:u64 = call(v64,v65,v66,v68,v69,v70,v70,v70) {"function":"modulem0_f34"}
  v72:u64 = const() {"value":1}
  v73:bool = compare.eq(v71,v72)
  branch v73 b11(v64) b12(v64,v65,v66)
block b11(v74:readbuf)
  v80:u64 = const() {"value":1}
  ret(v80)
block b12(v77:readbuf,v78:u64,v79:u64)
  v81:u64 = const() {"value":6}
  v82:u64 = const() {"value":127979077068141}
  v83:u64 = const() {"value":0}
  v84:u64 = call(v77,v78,v79,v81,v82,v83,v83,v83) {"function":"modulem0_f34"}
  v85:u64 = const() {"value":1}
  v86:bool = compare.eq(v84,v85)
  v87:u64 = select(v86,v85,v83)
  ret(v87)
end
fn modulem0_f116(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":0}
  v4:u64 = const() {"value":260}
  v5:bool = compare.eq(v2,v4)
  v6:u64 = const() {"value":1}
  v7:u64 = select(v5,v6,v3)
  v9:usize = const() {"value":32}
  v10:u8 = buffer.load(v1,v9)
  v11:u64 = int.cast(v10) {"mode":"wrap"}
  v12:bool = compare.ne(v11,v7)
  branch v12 b1(v0,v1) b2(v0,v1)
block b1(v13:readbuf,v14:mutbuf)
  v21:u64 = const() {"value":48}
  v22:u64 = call(v14,v21) {"function":"modulem0_f35"}
  ret(v22)
block b2(v17:readbuf,v18:mutbuf)
  v23:u64 = call(v17,v18) {"function":"modulem0_f111"}
  v24:u64 = const() {"value":40}
  v25:u64 = call(v18,v24) {"function":"modulem0_f39"}
  v26:u64 = const() {"value":0}
  v27:bool = compare.ne(v25,v26)
  branch v27 b3(v17,v18) b4(v17,v18)
block b3(v28:readbuf,v29:mutbuf)
  v36:u64 = const() {"value":0}
  ret(v36)
block b4(v32:readbuf,v33:mutbuf)
  v37:u64 = const() {"value":472}
  v38:u64 = call(v33,v37) {"function":"modulem0_f39"}
  v39:u64 = const() {"value":2654435761}
  v40:u64 = int.mul.wrap(v38,v39)
  v41:u64 = const() {"value":4294967295}
  v42:u64 = bit.and(v40,v41)
  v43:u64 = const() {"value":21}
  v44:u64 = int.shr.checked(v42,v43)
  v45:u64 = const() {"value":0}
  jump b5(v32,v33,v44,v45)
block b5(v46:readbuf,v47:mutbuf,v50:u64,v51:u64)
  v54:u64 = const() {"value":2048}
  v55:bool = compare.lt(v51,v54)
  branch v55 b6(v46,v47,v50,v51) b7(v46,v47)
block b6(v56:readbuf,v57:mutbuf,v60:u64,v61:u64)
  v72:u64 = const() {"value":955152}
  v73:u64 = const() {"value":24}
  v74:u64 = int.mul.wrap(v60,v73)
  v75:u64 = int.add.wrap(v72,v74)
  v76:u64 = const() {"value":8}
  v77:u64 = int.add.wrap(v75,v76)
  v78:usize = int.cast(v77) {"mode":"wrap"}
  v79:u8 = buffer.load(v57,v78)
  v80:u64 = int.cast(v79) {"mode":"wrap"}
  v81:u64 = const() {"value":0}
  v82:bool = compare.eq(v80,v81)
  branch v82 b8(v56,v57,v75) b9(v56,v57,v60,v61,v75)
block b7(v64:readbuf,v65:mutbuf)
  v167:u64 = const() {"value":37}
  v168:u64 = call(v65,v167) {"function":"modulem0_f35"}
  ret(v168)
block b8(v83:readbuf,v84:mutbuf,v89:u64)
  v99:u64 = const() {"value":480}
  v100:u64 = call(v84,v99) {"function":"modulem0_f39"}
  v101:u64 = const() {"value":2048}
  v102:bool = compare.ge(v100,v101)
  branch v102 b10(v83,v84) b11(v83,v84,v89,v100)
block b9(v91:readbuf,v92:mutbuf,v95:u64,v96:u64,v97:u64)
  v139:u64 = call(v91,v92,v97) {"function":"modulem0_f112"}
  v140:u64 = const() {"value":1}
  v141:bool = compare.eq(v139,v140)
  branch v141 b12(v91,v92,v97) b13(v91,v92,v95,v96)
block b10(v103:readbuf,v104:mutbuf)
  v119:u64 = const() {"value":37}
  v120:u64 = call(v104,v119) {"function":"modulem0_f35"}
  ret(v120)
block b11(v111:readbuf,v112:mutbuf,v117:u64,v118:u64)
  v121:u64 = const() {"value":456}
  v122:u64 = call(v112,v121) {"function":"modulem0_f39"}
  v123:u64 = call(v112,v117,v122) {"function":"modulem0_f36"}
  v124:u64 = const() {"value":8}
  v125:u64 = int.add.wrap(v117,v124)
  v127:usize = const() {"value":464}
  v128:u8 = buffer.load(v112,v127)
  v129:u64 = int.cast(v128) {"mode":"wrap"}
  v130:u64 = call(v112,v125,v129) {"function":"modulem0_f36"}
  v131:u64 = const() {"value":16}
  v132:u64 = int.add.wrap(v117,v131)
  v133:u64 = call(v112,v132,v118) {"function":"modulem0_f36"}
  v134:u64 = const() {"value":480}
  v135:u64 = const() {"value":1}
  v136:u64 = int.add.wrap(v118,v135)
  v137:u64 = call(v112,v134,v136) {"function":"modulem0_f36"}
  v138:u64 = call(v111,v112) {"function":"modulem0_f30"}
  ret(v118)
block b12(v142:readbuf,v143:mutbuf,v148:u64)
  v158:u64 = const() {"value":16}
  v159:u64 = int.add.wrap(v148,v158)
  v160:u64 = call(v143,v159) {"function":"modulem0_f39"}
  v161:u64 = call(v142,v143) {"function":"modulem0_f30"}
  ret(v160)
block b13(v150:readbuf,v151:mutbuf,v154:u64,v155:u64)
  v162:u64 = const() {"value":1}
  v163:u64 = int.add.wrap(v154,v162)
  v164:u64 = const() {"value":2047}
  v165:u64 = bit.and(v163,v164)
  v166:u64 = int.add.wrap(v155,v162)
  jump b5(v150,v151,v165,v166)
end
fn modulem0_f117(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  v3:u64 = call(v1,v2) {"function":"modulem0_f39"}
  jump b1(v0,v1,v3)
block b1(v4:readbuf,v5:mutbuf,v6:u64)
  v7:usize = buffer.len(v4)
  v8:u64 = int.cast(v7) {"mode":"wrap"}
  v9:bool = compare.lt(v6,v8)
  branch v9 b2(v4,v5,v6) b3(v4,v5,v6,v9)
block b2(v10:readbuf,v11:mutbuf,v12:u64)
  v18:usize = int.cast(v12) {"mode":"wrap"}
  v19:u8 = buffer.load(v10,v18)
  v20:u64 = int.cast(v19) {"mode":"wrap"}
  v21:u64 = const() {"value":32}
  v22:bool = compare.eq(v20,v21)
  jump b3(v10,v11,v12,v22)
block b3(v14:readbuf,v15:mutbuf,v16:u64,v17:bool)
  branch v17 b4(v14,v15,v16) b5(v14,v15,v16)
block b4(v23:readbuf,v24:mutbuf,v25:u64)
  v29:u64 = const() {"value":1}
  v30:u64 = int.add.wrap(v25,v29)
  jump b1(v23,v24,v30)
block b5(v26:readbuf,v27:mutbuf,v28:u64)
  v31:usize = buffer.len(v26)
  v32:u64 = int.cast(v31) {"mode":"wrap"}
  v33:bool = compare.lt(v28,v32)
  branch v33 b6(v26,v27,v28) b14(v26,v27)
block b6(v34:readbuf,v35:mutbuf,v36:u64)
  v40:usize = int.cast(v36) {"mode":"wrap"}
  v41:u8 = buffer.load(v34,v40)
  v42:u64 = int.cast(v41) {"mode":"wrap"}
  v43:u64 = const() {"value":58}
  v44:bool = compare.eq(v42,v43)
  v45:u64 = const() {"value":44}
  v46:bool = compare.eq(v42,v45)
  v47:bool = bool.or(v44,v46)
  branch v47 b8(v34,v35) b9(v34,v35,v42)
block b8(v48:readbuf,v49:mutbuf)
  v56:u64 = const() {"value":1}
  ret(v56)
block b9(v52:readbuf,v53:mutbuf,v55:u64)
  v57:u64 = const() {"value":8}
  v58:u64 = call(v53,v57) {"function":"modulem0_f39"}
  v59:u64 = const() {"value":95}
  v60:bool = compare.eq(v58,v59)
  branch v60 b10(v52,v53,v55) b11(v52,v53,v60)
block b10(v61:readbuf,v62:mutbuf,v64:u64)
  v71:u64 = const() {"value":61}
  v72:bool = compare.eq(v64,v71)
  jump b11(v61,v62,v72)
block b11(v66:readbuf,v67:mutbuf,v70:bool)
  branch v70 b12(v66,v67) b14(v66,v67)
block b12(v73:readbuf,v74:mutbuf)
  v81:u64 = const() {"value":2}
  ret(v81)
block b14(v82:readbuf,v83:mutbuf)
  v85:u64 = const() {"value":0}
  ret(v85)
end
fn modulem0_f118(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v4:usize = const() {"value":32}
  v5:u8 = buffer.load(v1,v4)
  v6:u64 = int.cast(v5) {"mode":"wrap"}
  v7:u64 = const() {"value":0}
  v8:bool = compare.ne(v6,v7)
  branch v8 b1(v0,v1) b2(v0,v1,v2)
block b1(v9:readbuf,v10:mutbuf)
  v15:u64 = const() {"value":48}
  v16:u64 = call(v10,v15) {"function":"modulem0_f35"}
  ret(v16)
block b2(v12:readbuf,v13:mutbuf,v14:u64)
  v17:u64 = call(v12,v13) {"function":"modulem0_f111"}
  v18:u64 = const() {"value":40}
  v19:u64 = call(v13,v18) {"function":"modulem0_f39"}
  v20:u64 = const() {"value":0}
  v21:bool = compare.ne(v19,v20)
  branch v21 b3(v12,v13) b4(v12,v13,v14)
block b3(v22:readbuf,v23:mutbuf)
  v28:u64 = const() {"value":0}
  ret(v28)
block b4(v25:readbuf,v26:mutbuf,v27:u64)
  v29:u64 = const() {"value":488}
  v30:u64 = call(v26,v29) {"function":"modulem0_f37"}
  v31:u64 = const() {"value":1004304}
  v32:u64 = const() {"value":24}
  v33:u64 = call(v25,v26,v31,v32,v30) {"function":"modulem0_f113"}
  v34:u64 = const() {"value":1}
  v35:bool = compare.eq(v27,v34)
  branch v35 b5(v25,v26,v30,v33) b6(v25,v26,v30,v33)
block b5(v36:readbuf,v37:mutbuf,v39:u64,v40:u64)
  v46:bool = compare.ne(v40,v39)
  v47:u64 = const() {"value":256}
  v48:bool = compare.ge(v39,v47)
  v49:bool = bool.or(v46,v48)
  branch v49 b7(v36,v37) b8(v36,v37,v39,v40)
block b6(v41:readbuf,v42:mutbuf,v44:u64,v45:u64)
  v83:bool = compare.eq(v45,v44)
  branch v83 b9(v41,v42) b11(v41,v42,v45)
block b7(v50:readbuf,v51:mutbuf)
  v60:u64 = const() {"value":11}
  v61:u64 = call(v51,v60) {"function":"modulem0_f35"}
  ret(v61)
block b8(v55:readbuf,v56:mutbuf,v58:u64,v59:u64)
  v62:u64 = const() {"value":1004304}
  v63:u64 = const() {"value":24}
  v64:u64 = int.mul.wrap(v58,v63)
  v65:u64 = int.add.wrap(v62,v64)
  v66:u64 = const() {"value":456}
  v67:u64 = call(v56,v66) {"function":"modulem0_f37"}
  v68:u64 = call(v56,v65,v67) {"function":"modulem0_f36"}
  v69:u64 = const() {"value":8}
  v70:u64 = int.add.wrap(v65,v69)
  v71:u64 = const() {"value":464}
  v72:u64 = call(v56,v71) {"function":"modulem0_f37"}
  v73:u64 = call(v56,v70,v72) {"function":"modulem0_f36"}
  v74:u64 = const() {"value":16}
  v75:u64 = int.add.wrap(v65,v74)
  v76:u64 = const() {"value":472}
  v77:u64 = call(v56,v76) {"function":"modulem0_f37"}
  v78:u64 = call(v56,v75,v77) {"function":"modulem0_f36"}
  v79:u64 = const() {"value":488}
  v80:u64 = const() {"value":1}
  v81:u64 = int.add.wrap(v58,v80)
  v82:u64 = call(v56,v79,v81) {"function":"modulem0_f36"}
  jump b11(v55,v56,v59)
block b9(v84:readbuf,v85:mutbuf)
  v94:u64 = const() {"value":19}
  v95:u64 = call(v85,v94) {"function":"modulem0_f35"}
  ret(v95)
block b11(v96:readbuf,v97:mutbuf,v100:u64)
  v101:u64 = call(v96,v97) {"function":"modulem0_f30"}
  ret(v100)
end
fn modulem0_f119(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  v3:u64 = call(v1,v2) {"function":"modulem0_f39"}
  v4:u64 = const() {"value":8}
  v5:u64 = call(v1,v4) {"function":"modulem0_f39"}
  v6:u64 = const() {"value":16}
  v7:u64 = call(v1,v6) {"function":"modulem0_f37"}
  v8:u64 = const() {"value":24}
  v9:u64 = call(v1,v8) {"function":"modulem0_f39"}
  v11:usize = const() {"value":32}
  v12:u8 = buffer.load(v1,v11)
  v13:u64 = int.cast(v12) {"mode":"wrap"}
  v14:u64 = const() {"value":120}
  v15:u64 = call(v1,v14) {"function":"modulem0_f39"}
  v16:u64 = const() {"value":488}
  v17:u64 = call(v1,v16,v2) {"function":"modulem0_f36"}
  v18:u64 = const() {"value":1}
  jump b1(v0,v1,v3,v5,v7,v9,v13,v15,v18)
block b1(v19:readbuf,v20:mutbuf,v21:u64,v22:u64,v23:u64,v24:u64,v25:u64,v26:u64,v27:u64)
  v29:u64 = const() {"value":1}
  v30:bool = compare.eq(v27,v29)
  branch v30 b3(v19,v20,v21,v22,v23,v24,v25,v26,v27,v30) b2(v19,v20,v21,v22,v23,v24,v25,v26,v27)
block b2(v31:readbuf,v32:mutbuf,v33:u64,v34:u64,v35:u64,v36:u64,v37:u64,v38:u64,v39:u64)
  v53:u64 = const() {"value":8}
  v54:u64 = call(v32,v53) {"function":"modulem0_f39"}
  v55:u64 = const() {"value":310}
  v56:bool = compare.ne(v54,v55)
  jump b3(v31,v32,v33,v34,v35,v36,v37,v38,v39,v56)
block b3(v42:readbuf,v43:mutbuf,v44:u64,v45:u64,v46:u64,v47:u64,v48:u64,v49:u64,v50:u64,v52:bool)
  branch v52 b5(v42,v43,v44,v45,v46,v47,v48,v49,v50,v52) b4(v42,v43,v44,v45,v46,v47,v48,v49,v50)
block b4(v57:readbuf,v58:mutbuf,v59:u64,v60:u64,v61:u64,v62:u64,v63:u64,v64:u64,v65:u64)
  v79:u64 = call(v57,v58) {"function":"modulem0_f117"}
  v80:u64 = const() {"value":0}
  v81:bool = compare.ne(v79,v80)
  jump b5(v57,v58,v59,v60,v61,v62,v63,v64,v65,v81)
block b5(v68:readbuf,v69:mutbuf,v70:u64,v71:u64,v72:u64,v73:u64,v74:u64,v75:u64,v76:u64,v78:bool)
  branch v78 b6(v68,v69,v70,v71,v72,v73,v74,v75,v76) b7(v68,v69,v70,v71,v72,v73,v74,v75,v76,v78)
block b6(v82:readbuf,v83:mutbuf,v84:u64,v85:u64,v86:u64,v87:u64,v88:u64,v89:u64,v90:u64)
  v104:u64 = const() {"value":40}
  v105:u64 = call(v83,v104) {"function":"modulem0_f39"}
  v106:u64 = const() {"value":0}
  v107:bool = compare.eq(v105,v106)
  jump b7(v82,v83,v84,v85,v86,v87,v88,v89,v90,v107)
block b7(v93:readbuf,v94:mutbuf,v95:u64,v96:u64,v97:u64,v98:u64,v99:u64,v100:u64,v101:u64,v103:bool)
  branch v103 b8(v93,v94,v95,v96,v97,v98,v99,v100,v101) b9(v93,v94,v95,v96,v97,v98,v99,v100)
block b8(v108:readbuf,v109:mutbuf,v110:u64,v111:u64,v112:u64,v113:u64,v114:u64,v115:u64,v116:u64)
  v128:u64 = const() {"value":0}
  v129:bool = compare.eq(v116,v128)
  branch v129 b10(v108,v109,v110,v111,v112,v113,v114,v115) b11(v108,v109,v110,v111,v112,v113,v114,v115,v129)
block b9(v118:readbuf,v119:mutbuf,v120:u64,v121:u64,v122:u64,v123:u64,v124:u64,v125:u64)
  v308:u64 = const() {"value":0}
  v309:u64 = call(v119,v308,v120) {"function":"modulem0_f38"}
  v310:u64 = const() {"value":8}
  v311:u64 = call(v119,v310,v121) {"function":"modulem0_f38"}
  v312:u64 = const() {"value":16}
  v313:u64 = call(v119,v312,v122) {"function":"modulem0_f36"}
  v314:u64 = const() {"value":24}
  v315:u64 = call(v119,v314,v123) {"function":"modulem0_f38"}
  v317:usize = const() {"value":32}
  v318:u8 = int.cast(v124) {"mode":"wrap"}
  _ = buffer.store(v119,v317,v318)
  v319:u64 = const() {"value":120}
  v320:u64 = call(v119,v319,v125) {"function":"modulem0_f38"}
  ret(v308)
block b10(v130:readbuf,v131:mutbuf,v132:u64,v133:u64,v134:u64,v135:u64,v136:u64,v137:u64)
  v152:u64 = const() {"value":8}
  v153:u64 = call(v131,v152) {"function":"modulem0_f39"}
  v154:u64 = const() {"value":309}
  v155:bool = compare.eq(v153,v154)
  jump b11(v130,v131,v132,v133,v134,v135,v136,v137,v155)
block b11(v141:readbuf,v142:mutbuf,v143:u64,v144:u64,v145:u64,v146:u64,v147:u64,v148:u64,v151:bool)
  branch v151 b12(v141,v142,v143,v144,v145,v146,v147,v148) b13(v141,v142,v143,v144,v145,v146,v147,v148,v151)
block b12(v156:readbuf,v157:mutbuf,v158:u64,v159:u64,v160:u64,v161:u64,v162:u64,v163:u64)
  v178:u64 = call(v156,v157) {"function":"modulem0_f117"}
  v179:u64 = const() {"value":0}
  v180:bool = compare.eq(v178,v179)
  jump b13(v156,v157,v158,v159,v160,v161,v162,v163,v180)
block b13(v167:readbuf,v168:mutbuf,v169:u64,v170:u64,v171:u64,v172:u64,v173:u64,v174:u64,v177:bool)
  branch v177 b14(v167,v168,v169,v170,v171,v172,v173,v174) b16(v167,v168,v169,v170,v171,v172,v173,v174)
block b14(v181:readbuf,v182:mutbuf,v183:u64,v184:u64,v185:u64,v186:u64,v187:u64,v188:u64)
  v201:u64 = call(v181,v182) {"function":"modulem0_f30"}
  v202:u64 = const() {"value":1}
  v203:u64 = call(v181,v182,v202) {"function":"modulem0_f118"}
  jump b16(v181,v182,v183,v184,v185,v186,v187,v188)
block b16(v204:readbuf,v205:mutbuf,v206:u64,v207:u64,v208:u64,v209:u64,v210:u64,v211:u64)
  v214:u64 = const() {"value":0}
  v215:u64 = call(v205,v214) {"function":"modulem0_f39"}
  jump b17(v204,v205,v206,v207,v208,v209,v210,v211,v214,v215)
block b17(v216:readbuf,v217:mutbuf,v218:u64,v219:u64,v220:u64,v221:u64,v222:u64,v223:u64,v224:u64,v225:u64)
  v226:usize = buffer.len(v216)
  v227:u64 = int.cast(v226) {"mode":"wrap"}
  v228:bool = compare.lt(v225,v227)
  branch v228 b18(v216,v217,v218,v219,v220,v221,v222,v223,v224,v225) b19(v216,v217,v218,v219,v220,v221,v222,v223,v224,v225,v228)
block b18(v229:readbuf,v230:mutbuf,v231:u64,v232:u64,v233:u64,v234:u64,v235:u64,v236:u64,v237:u64,v238:u64)
  v251:usize = int.cast(v238) {"mode":"wrap"}
  v252:u8 = buffer.load(v229,v251)
  v253:u64 = int.cast(v252) {"mode":"wrap"}
  v254:u64 = const() {"value":10}
  v255:bool = compare.ne(v253,v254)
  jump b19(v229,v230,v231,v232,v233,v234,v235,v236,v237,v238,v255)
block b19(v240:readbuf,v241:mutbuf,v242:u64,v243:u64,v244:u64,v245:u64,v246:u64,v247:u64,v248:u64,v249:u64,v250:bool)
  branch v250 b20(v240,v241,v242,v243,v244,v245,v246,v247,v248,v249) b21(v240,v241,v242,v243,v244,v245,v246,v247,v248,v249)
block b20(v256:readbuf,v257:mutbuf,v258:u64,v259:u64,v260:u64,v261:u64,v262:u64,v263:u64,v264:u64,v265:u64)
  v276:u64 = const() {"value":1}
  v277:u64 = int.add.wrap(v265,v276)
  jump b17(v256,v257,v258,v259,v260,v261,v262,v263,v264,v277)
block b21(v266:readbuf,v267:mutbuf,v268:u64,v269:u64,v270:u64,v271:u64,v272:u64,v273:u64,v274:u64,v275:u64)
  v278:usize = buffer.len(v266)
  v279:u64 = int.cast(v278) {"mode":"wrap"}
  v280:bool = compare.eq(v275,v279)
  branch v280 b22(v266,v267) b23(v266,v267,v268,v269,v270,v271,v272,v273,v274,v275)
block b22(v281:readbuf,v282:mutbuf)
  v301:u64 = const() {"value":46}
  v302:u64 = call(v282,v301) {"function":"modulem0_f35"}
  ret(v302)
block b23(v291:readbuf,v292:mutbuf,v293:u64,v294:u64,v295:u64,v296:u64,v297:u64,v298:u64,v299:u64,v300:u64)
  v303:u64 = const() {"value":0}
  v304:u64 = const() {"value":1}
  v305:u64 = int.add.wrap(v300,v304)
  v306:u64 = call(v292,v303,v305) {"function":"modulem0_f38"}
  v307:u64 = call(v291,v292) {"function":"modulem0_f30"}
  jump b1(v291,v292,v293,v294,v295,v296,v297,v298,v299)
end
fn modulem0_f120(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":640}
  v3:u64 = const() {"value":0}
  v4:u64 = call(v1,v2,v3) {"function":"modulem0_f36"}
  v5:u64 = const() {"value":648}
  v6:u64 = call(v1,v5,v3) {"function":"modulem0_f36"}
  v7:u64 = const() {"value":8}
  v8:u64 = call(v1,v7) {"function":"modulem0_f39"}
  v9:u64 = const() {"value":397}
  v10:bool = compare.ne(v8,v9)
  branch v10 b1(v0,v1) b2(v0,v1)
block b1(v11:readbuf,v12:mutbuf)
  v15:u64 = const() {"value":0}
  ret(v15)
block b2(v13:readbuf,v14:mutbuf)
  v16:u64 = const() {"value":640}
  v17:u64 = const() {"value":1}
  v18:u64 = call(v14,v16,v17) {"function":"modulem0_f36"}
  v19:u64 = call(v13,v14) {"function":"modulem0_f30"}
  v20:u64 = call(v14) {"function":"modulem0_f28"}
  v21:u64 = const() {"value":40}
  v22:u64 = call(v13,v14,v21) {"function":"modulem0_f27"}
  v23:u64 = const() {"value":0}
  jump b3(v13,v14,v23)
block b3(v24:readbuf,v25:mutbuf,v26:u64)
  v28:u64 = const() {"value":8}
  v29:u64 = call(v25,v28) {"function":"modulem0_f39"}
  v30:u64 = const() {"value":41}
  v31:bool = compare.ne(v29,v30)
  branch v31 b4(v24,v25,v26) b5(v24,v25,v26,v31)
block b4(v32:readbuf,v33:mutbuf,v34:u64)
  v42:u64 = const() {"value":40}
  v43:u64 = call(v33,v42) {"function":"modulem0_f39"}
  v44:u64 = const() {"value":0}
  v45:bool = compare.eq(v43,v44)
  jump b5(v32,v33,v34,v45)
block b5(v37:readbuf,v38:mutbuf,v39:u64,v41:bool)
  branch v41 b6(v37,v38,v39) b7(v37,v38,v39)
block b6(v46:readbuf,v47:mutbuf,v48:u64)
  v54:u64 = const() {"value":128}
  v55:bool = compare.ge(v48,v54)
  branch v55 b9(v46,v47,v48,v55) b8(v46,v47,v48)
block b7(v50:readbuf,v51:mutbuf,v52:u64)
  v178:u64 = const() {"value":41}
  v179:u64 = call(v50,v51,v178) {"function":"modulem0_f27"}
  v180:u64 = const() {"value":10}
  v181:u64 = call(v50,v51,v180) {"function":"modulem0_f27"}
  v182:u64 = const() {"value":0}
  v183:bool = compare.eq(v52,v182)
  branch v183 b24(v50,v51,v52,v183) b23(v50,v51,v52)
block b8(v56:readbuf,v57:mutbuf,v58:u64)
  v67:usize = const() {"value":32}
  v68:u8 = buffer.load(v57,v67)
  v69:u64 = int.cast(v68) {"mode":"wrap"}
  v70:u64 = const() {"value":0}
  v71:bool = compare.ne(v69,v70)
  jump b9(v56,v57,v58,v71)
block b9(v61:readbuf,v62:mutbuf,v63:u64,v65:bool)
  branch v65 b10(v61,v62) b11(v61,v62,v63)
block b10(v72:readbuf,v73:mutbuf)
  v80:u64 = const() {"value":68}
  v81:u64 = call(v73,v80) {"function":"modulem0_f35"}
  ret(v81)
block b11(v76:readbuf,v77:mutbuf,v78:u64)
  v82:u64 = call(v76,v77) {"function":"modulem0_f111"}
  v83:u64 = const() {"value":40}
  v84:u64 = call(v77,v83) {"function":"modulem0_f39"}
  v85:u64 = const() {"value":0}
  v86:bool = compare.ne(v84,v85)
  branch v86 b12(v76,v77) b13(v76,v77,v78)
block b12(v87:readbuf,v88:mutbuf)
  v95:u64 = const() {"value":0}
  ret(v95)
block b13(v91:readbuf,v92:mutbuf,v93:u64)
  v96:u64 = const() {"value":1010448}
  v97:u64 = const() {"value":48}
  v98:u64 = call(v91,v92,v96,v97,v93) {"function":"modulem0_f113"}
  v99:bool = compare.ne(v98,v93)
  branch v99 b14(v91,v92) b15(v91,v92,v93)
block b14(v100:readbuf,v101:mutbuf)
  v108:u64 = const() {"value":68}
  v109:u64 = call(v101,v108) {"function":"modulem0_f35"}
  ret(v109)
block b15(v104:readbuf,v105:mutbuf,v106:u64)
  v110:u64 = const() {"value":456}
  v111:u64 = call(v105,v110) {"function":"modulem0_f37"}
  v112:u64 = const() {"value":464}
  v113:u64 = call(v105,v112) {"function":"modulem0_f37"}
  v114:u64 = call(v104,v111,v113) {"function":"modulem0_f124"}
  v115:u64 = const() {"value":1}
  v116:bool = compare.eq(v114,v115)
  branch v116 b16(v104,v105) b17(v104,v105,v106)
block b16(v117:readbuf,v118:mutbuf)
  v125:u64 = const() {"value":68}
  v126:u64 = call(v118,v125) {"function":"modulem0_f35"}
  ret(v126)
block b17(v121:readbuf,v122:mutbuf,v123:u64)
  v127:u64 = const() {"value":1010448}
  v128:u64 = const() {"value":48}
  v129:u64 = int.mul.wrap(v123,v128)
  v130:u64 = int.add.wrap(v127,v129)
  v131:u64 = const() {"value":456}
  v132:u64 = call(v122,v131) {"function":"modulem0_f37"}
  v133:u64 = call(v122,v130,v132) {"function":"modulem0_f36"}
  v134:u64 = const() {"value":8}
  v135:u64 = int.add.wrap(v130,v134)
  v136:u64 = const() {"value":464}
  v137:u64 = call(v122,v136) {"function":"modulem0_f37"}
  v138:u64 = call(v122,v135,v137) {"function":"modulem0_f36"}
  v139:u64 = const() {"value":16}
  v140:u64 = int.add.wrap(v130,v139)
  v141:u64 = const() {"value":472}
  v142:u64 = call(v122,v141) {"function":"modulem0_f37"}
  v143:u64 = call(v122,v140,v142) {"function":"modulem0_f36"}
  v144:u64 = call(v121,v122) {"function":"modulem0_f30"}
  v145:u64 = const() {"value":1}
  v146:u64 = int.add.wrap(v123,v145)
  v147:u64 = call(v122,v134) {"function":"modulem0_f39"}
  v148:u64 = const() {"value":41}
  v149:bool = compare.ne(v147,v148)
  branch v149 b18(v121,v122,v146) b3(v121,v122,v146)
block b18(v150:readbuf,v151:mutbuf,v152:u64)
  v158:u64 = const() {"value":44}
  v159:u64 = call(v150,v151,v158) {"function":"modulem0_f27"}
  v160:u64 = const() {"value":8}
  v161:u64 = call(v151,v160) {"function":"modulem0_f39"}
  v162:u64 = const() {"value":41}
  v163:bool = compare.eq(v161,v162)
  branch v163 b20(v150,v151) b3(v150,v151,v152)
block b20(v164:readbuf,v165:mutbuf)
  v172:u64 = const() {"value":68}
  v173:u64 = call(v165,v172) {"function":"modulem0_f35"}
  ret(v173)
block b23(v184:readbuf,v185:mutbuf,v186:u64)
  v195:usize = const() {"value":232}
  v196:u8 = buffer.load(v185,v195)
  v197:u64 = int.cast(v196) {"mode":"wrap"}
  v198:u64 = const() {"value":2}
  v199:bool = compare.eq(v197,v198)
  jump b24(v184,v185,v186,v199)
block b24(v189:readbuf,v190:mutbuf,v191:u64,v193:bool)
  branch v193 b25(v189,v190) b26(v189,v190,v191)
block b25(v200:readbuf,v201:mutbuf)
  v208:u64 = const() {"value":68}
  v209:u64 = call(v201,v208) {"function":"modulem0_f35"}
  ret(v209)
block b26(v204:readbuf,v205:mutbuf,v206:u64)
  v211:u64 = const() {"value":1}
  v212:usize = const() {"value":232}
  v213:u8 = const() {"value":1}
  _ = buffer.store(v205,v212,v213)
  v214:u64 = const() {"value":648}
  v215:u64 = call(v205,v214,v206) {"function":"modulem0_f36"}
  v216:u64 = int.add.wrap(v206,v211)
  v217:u64 = call(v205,v216) {"function":"modulem0_f44"}
  v218:u64 = const() {"value":0}
  ret(v218)
end
fn modulem0_f121(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  v3:u64 = const() {"value":640}
  v4:u64 = call(v1,v3) {"function":"modulem0_f37"}
  v5:bool = compare.eq(v4,v2)
  branch v5 b2(v0,v1,v2,v5) b1(v0,v1,v2)
block b1(v6:readbuf,v7:mutbuf,v8:u64)
  v23:usize = const() {"value":432}
  v24:u8 = buffer.load(v7,v23)
  v25:u64 = int.cast(v24) {"mode":"wrap"}
  v26:u64 = const() {"value":1}
  v27:bool = compare.eq(v25,v26)
  jump b2(v6,v7,v8,v27)
block b2(v14:readbuf,v15:mutbuf,v16:u64,v21:bool)
  branch v21 b3(v14,v15) b5(v14,v15,v16)
block b3(v28:readbuf,v29:mutbuf)
  v42:u64 = const() {"value":0}
  ret(v42)
block b5(v43:readbuf,v44:mutbuf,v45:u64)
  v50:u64 = const() {"value":648}
  v51:u64 = call(v44,v50) {"function":"modulem0_f37"}
  v52:bool = compare.lt(v45,v51)
  branch v52 b6(v43,v44,v45) b7(v43,v44)
block b6(v53:readbuf,v54:mutbuf,v55:u64)
  v67:u64 = const() {"value":1010448}
  v68:u64 = const() {"value":48}
  v69:u64 = int.mul.wrap(v55,v68)
  v70:u64 = int.add.wrap(v67,v69)
  v71:u64 = const() {"value":456}
  v72:u64 = call(v54,v70) {"function":"modulem0_f37"}
  v73:u64 = call(v54,v71,v72) {"function":"modulem0_f36"}
  v74:u64 = const() {"value":464}
  v75:u64 = const() {"value":8}
  v76:u64 = int.add.wrap(v70,v75)
  v77:u64 = call(v54,v76) {"function":"modulem0_f37"}
  v78:u64 = call(v54,v74,v77) {"function":"modulem0_f36"}
  v79:u64 = const() {"value":472}
  v80:u64 = const() {"value":16}
  v81:u64 = int.add.wrap(v70,v80)
  v82:u64 = call(v54,v81) {"function":"modulem0_f37"}
  v83:u64 = call(v54,v79,v82) {"function":"modulem0_f36"}
  v86:u64 = const() {"value":4336}
  v87:u64 = const() {"value":320}
  v89:usize = const() {"value":64}
  v91:u64 = buffer.load.u64.le(v54,v89)
  v92:u64 = call(v53,v54,v86,v87,v91) {"function":"modulem0_f113"}
  v94:u64 = buffer.load.u64.le(v54,v89)
  v95:bool = compare.eq(v92,v94)
  branch v95 b8(v53,v54) b9(v53,v54,v55,v70,v92)
block b7(v60:readbuf,v61:mutbuf)
  v267:u64 = const() {"value":0}
  ret(v267)
block b8(v96:readbuf,v97:mutbuf)
  v110:u64 = const() {"value":68}
  v111:u64 = call(v97,v110) {"function":"modulem0_f35"}
  ret(v111)
block b9(v103:readbuf,v104:mutbuf,v105:u64,v106:u64,v107:u64)
  v112:u64 = const() {"value":24}
  v113:u64 = int.add.wrap(v106,v112)
  v114:u64 = call(v104,v113,v107) {"function":"modulem0_f36"}
  v115:u64 = const() {"value":4096}
  v116:u64 = const() {"value":320}
  v117:u64 = int.mul.wrap(v107,v116)
  v118:u64 = int.add.wrap(v115,v117)
  v119:u64 = const() {"value":184}
  v120:u64 = int.add.wrap(v118,v119)
  v121:u64 = call(v104,v120) {"function":"modulem0_f37"}
  v122:u64 = const() {"value":1}
  v123:bool = compare.gt(v121,v122)
  branch v123 b10(v103,v104) b11(v103,v104,v105,v118)
block b10(v124:readbuf,v125:mutbuf)
  v138:u64 = const() {"value":68}
  v139:u64 = call(v125,v138) {"function":"modulem0_f35"}
  ret(v139)
block b11(v131:readbuf,v132:mutbuf,v133:u64,v136:u64)
  v140:u64 = const() {"value":184}
  v141:u64 = int.add.wrap(v136,v140)
  v142:u64 = call(v132,v141) {"function":"modulem0_f37"}
  v143:u64 = const() {"value":1}
  v144:bool = compare.eq(v142,v143)
  branch v144 b12(v131,v132,v133,v136) b16(v131,v132,v133,v136)
block b12(v145:readbuf,v146:mutbuf,v147:u64,v150:u64)
  v159:u64 = const() {"value":32}
  v160:u64 = int.add.wrap(v150,v159)
  v161:u64 = call(v146,v160) {"function":"modulem0_f37"}
  v162:u64 = call(v161) {"function":"modulem0_f98"}
  v163:u64 = const() {"value":0}
  v164:bool = compare.eq(v162,v163)
  branch v164 b14(v145,v146) b16(v145,v146,v147,v150)
block b14(v165:readbuf,v166:mutbuf)
  v179:u64 = const() {"value":68}
  v180:u64 = call(v166,v179) {"function":"modulem0_f35"}
  ret(v180)
block b16(v181:readbuf,v182:mutbuf,v183:u64,v186:u64)
  v188:u64 = const() {"value":0}
  jump b17(v181,v182,v183,v186,v188)
block b17(v189:readbuf,v190:mutbuf,v191:u64,v194:u64,v195:u64)
  v196:u64 = const() {"value":24}
  v197:u64 = int.add.wrap(v194,v196)
  v198:u64 = call(v190,v197) {"function":"modulem0_f37"}
  v199:bool = compare.lt(v195,v198)
  branch v199 b18(v189,v190,v191,v194,v195) b19(v189,v190,v191)
block b18(v200:readbuf,v201:mutbuf,v202:u64,v205:u64,v206:u64)
  v214:u64 = const() {"value":48}
  v215:u64 = int.add.wrap(v205,v214)
  v216:u64 = const() {"value":8}
  v217:u64 = int.mul.wrap(v206,v216)
  v218:u64 = int.add.wrap(v215,v217)
  v219:u64 = call(v201,v218) {"function":"modulem0_f37"}
  v220:u64 = call(v219) {"function":"modulem0_f98"}
  v221:u64 = const() {"value":0}
  v222:bool = compare.eq(v220,v221)
  branch v222 b21(v200,v201,v202,v205,v206,v222) b20(v200,v201,v202,v205,v206)
block b19(v207:readbuf,v208:mutbuf,v209:u64)
  v265:u64 = const() {"value":1}
  v266:u64 = int.add.wrap(v209,v265)
  jump b5(v207,v208,v266)
block b20(v223:readbuf,v224:mutbuf,v225:u64,v228:u64,v229:u64)
  v239:u64 = const() {"value":48}
  v240:u64 = int.add.wrap(v228,v239)
  v241:u64 = const() {"value":8}
  v242:u64 = int.mul.wrap(v229,v241)
  v243:u64 = int.add.wrap(v240,v242)
  v244:u64 = call(v224,v243) {"function":"modulem0_f37"}
  v245:u64 = const() {"value":16}
  v246:bool = compare.eq(v244,v245)
  jump b21(v223,v224,v225,v228,v229,v246)
block b21(v231:readbuf,v232:mutbuf,v233:u64,v236:u64,v237:u64,v238:bool)
  branch v238 b22(v231,v232) b23(v231,v232,v233,v236,v237)
block b22(v247:readbuf,v248:mutbuf)
  v261:u64 = const() {"value":68}
  v262:u64 = call(v248,v261) {"function":"modulem0_f35"}
  ret(v262)
block b23(v254:readbuf,v255:mutbuf,v256:u64,v259:u64,v260:u64)
  v263:u64 = const() {"value":1}
  v264:u64 = int.add.wrap(v260,v263)
  jump b17(v254,v255,v256,v259,v264)
end
fn modulem0_f122(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":24}
  v4:u64 = int.add.wrap(v2,v3)
  v5:u64 = call(v1,v4) {"function":"modulem0_f37"}
  v6:u64 = const() {"value":4096}
  v7:u64 = const() {"value":320}
  v8:u64 = int.mul.wrap(v5,v7)
  v9:u64 = int.add.wrap(v6,v8)
  v10:u64 = int.add.wrap(v9,v3)
  v11:u64 = call(v1,v10) {"function":"modulem0_f37"}
  v12:u64 = const() {"value":4}
  v13:u64 = int.add.wrap(v11,v12)
  v14:u64 = const() {"value":16}
  v15:u64 = int.mul.wrap(v13,v14)
  v16:u64 = const() {"value":32}
  v17:u64 = int.add.wrap(v2,v16)
  v18:u64 = const() {"value":56}
  v19:u64 = call(v1,v18) {"function":"modulem0_f39"}
  v20:u64 = call(v1,v17,v19) {"function":"modulem0_f36"}
  v21:u64 = const() {"value":3850979413}
  v22:u64 = call(v0,v1,v21,v12) {"function":"modulem0_f45"}
  v23:u64 = const() {"value":15499592}
  v24:u64 = const() {"value":3}
  v25:u64 = call(v0,v1,v23,v24) {"function":"modulem0_f45"}
  v26:u64 = call(v0,v1,v15) {"function":"modulem0_f24"}
  v27:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v5,v9,v11,v15,v27)
block b1(v28:mutbuf,v29:mutbuf,v30:u64,v31:u64,v32:u64,v33:u64,v34:u64,v35:u64)
  v36:bool = compare.lt(v35,v33)
  branch v36 b2(v28,v29,v30,v31,v32,v33,v34,v35) b3(v28,v29,v30,v31,v32,v34)
block b2(v37:mutbuf,v38:mutbuf,v39:u64,v40:u64,v41:u64,v42:u64,v43:u64,v44:u64)
  v53:u64 = const() {"value":0}
  v54:bool = compare.eq(v44,v53)
  branch v54 b4(v37,v38,v39,v40,v41,v42,v43,v44) b6(v37,v38,v39,v40,v41,v42,v43,v44)
block b3(v45:mutbuf,v46:mutbuf,v47:u64,v48:u64,v49:u64,v51:u64)
  v280:u64 = const() {"value":141}
  v281:u64 = const() {"value":7}
  v282:u64 = const() {"value":5}
  v283:u64 = const() {"value":0}
  v284:u64 = int.sub.wrap(v283,v51)
  v285:u64 = call(v45,v46,v280,v281,v282,v284) {"function":"modulem0_f20"}
  v286:u64 = const() {"value":6}
  v287:u64 = const() {"value":18446744073709551552}
  v288:u64 = call(v45,v46,v280,v286,v282,v287) {"function":"modulem0_f20"}
  v289:u64 = const() {"value":232}
  v290:u64 = call(v45,v46,v289) {"function":"modulem0_f25"}
  v291:u64 = const() {"value":1}
  v292:u64 = call(v45,v46,v291,v48) {"function":"modulem0_f21"}
  v293:u64 = const() {"value":184}
  v294:u64 = int.add.wrap(v49,v293)
  v295:u64 = call(v46,v294) {"function":"modulem0_f37"}
  v296:bool = compare.eq(v295,v283)
  branch v296 b25(v45,v46,v47) b26(v45,v46,v47,v49)
block b4(v55:mutbuf,v56:mutbuf,v57:u64,v58:u64,v59:u64,v60:u64,v61:u64,v62:u64)
  v71:u64 = const() {"value":16288072}
  v72:u64 = const() {"value":3}
  v73:u64 = call(v55,v56,v71,v72) {"function":"modulem0_f45"}
  jump b6(v55,v56,v57,v58,v59,v60,v61,v62)
block b6(v74:mutbuf,v75:mutbuf,v76:u64,v77:u64,v78:u64,v79:u64,v80:u64,v81:u64)
  v82:u64 = const() {"value":1}
  v83:bool = compare.eq(v81,v82)
  branch v83 b7(v74,v75,v76,v77,v78,v79,v80,v81) b9(v74,v75,v76,v77,v78,v79,v80,v81)
block b7(v84:mutbuf,v85:mutbuf,v86:u64,v87:u64,v88:u64,v89:u64,v90:u64,v91:u64)
  v100:u64 = const() {"value":15763784}
  v101:u64 = const() {"value":3}
  v102:u64 = call(v84,v85,v100,v101) {"function":"modulem0_f45"}
  jump b9(v84,v85,v86,v87,v88,v89,v90,v91)
block b9(v103:mutbuf,v104:mutbuf,v105:u64,v106:u64,v107:u64,v108:u64,v109:u64,v110:u64)
  v111:u64 = const() {"value":2}
  v112:bool = compare.eq(v110,v111)
  branch v112 b10(v103,v104,v105,v106,v107,v108,v109,v110) b12(v103,v104,v105,v106,v107,v108,v109,v110)
block b10(v113:mutbuf,v114:mutbuf,v115:u64,v116:u64,v117:u64,v118:u64,v119:u64,v120:u64)
  v129:u64 = const() {"value":13666632}
  v130:u64 = const() {"value":3}
  v131:u64 = call(v113,v114,v129,v130) {"function":"modulem0_f45"}
  jump b12(v113,v114,v115,v116,v117,v118,v119,v120)
block b12(v132:mutbuf,v133:mutbuf,v134:u64,v135:u64,v136:u64,v137:u64,v138:u64,v139:u64)
  v140:u64 = const() {"value":3}
  v141:bool = compare.eq(v139,v140)
  branch v141 b13(v132,v133,v134,v135,v136,v137,v138,v139) b15(v132,v133,v134,v135,v136,v137,v138,v139)
block b13(v142:mutbuf,v143:mutbuf,v144:u64,v145:u64,v146:u64,v147:u64,v148:u64,v149:u64)
  v158:u64 = const() {"value":13142344}
  v159:u64 = const() {"value":3}
  v160:u64 = call(v142,v143,v158,v159) {"function":"modulem0_f45"}
  jump b15(v142,v143,v144,v145,v146,v147,v148,v149)
block b15(v161:mutbuf,v162:mutbuf,v163:u64,v164:u64,v165:u64,v166:u64,v167:u64,v168:u64)
  v169:u64 = const() {"value":4}
  v170:bool = compare.eq(v168,v169)
  branch v170 b16(v161,v162,v163,v164,v165,v166,v167,v168) b18(v161,v162,v163,v164,v165,v166,v167,v168)
block b16(v171:mutbuf,v172:mutbuf,v173:u64,v174:u64,v175:u64,v176:u64,v177:u64,v178:u64)
  v187:u64 = const() {"value":12618060}
  v188:u64 = const() {"value":3}
  v189:u64 = call(v171,v172,v187,v188) {"function":"modulem0_f45"}
  jump b18(v171,v172,v173,v174,v175,v176,v177,v178)
block b18(v190:mutbuf,v191:mutbuf,v192:u64,v193:u64,v194:u64,v195:u64,v196:u64,v197:u64)
  v198:u64 = const() {"value":5}
  v199:bool = compare.eq(v197,v198)
  branch v199 b19(v190,v191,v192,v193,v194,v195,v196,v197) b21(v190,v191,v192,v193,v194,v195,v196,v197)
block b19(v200:mutbuf,v201:mutbuf,v202:u64,v203:u64,v204:u64,v205:u64,v206:u64,v207:u64)
  v216:u64 = const() {"value":13142348}
  v217:u64 = const() {"value":3}
  v218:u64 = call(v200,v201,v216,v217) {"function":"modulem0_f45"}
  jump b21(v200,v201,v202,v203,v204,v205,v206,v207)
block b21(v219:mutbuf,v220:mutbuf,v221:u64,v222:u64,v223:u64,v224:u64,v225:u64,v226:u64)
  v227:u64 = const() {"value":6}
  v228:bool = compare.ge(v226,v227)
  branch v228 b22(v219,v220,v221,v222,v223,v224,v225,v226) b24(v219,v220,v221,v222,v223,v224,v225,v226)
block b22(v229:mutbuf,v230:mutbuf,v231:u64,v232:u64,v233:u64,v234:u64,v235:u64,v236:u64)
  v245:u64 = const() {"value":139}
  v246:u64 = const() {"value":0}
  v247:u64 = const() {"value":5}
  v248:u64 = const() {"value":16}
  v249:u64 = const() {"value":6}
  v250:u64 = int.sub.wrap(v236,v249)
  v251:u64 = const() {"value":8}
  v252:u64 = int.mul.wrap(v250,v251)
  v253:u64 = int.add.wrap(v248,v252)
  v254:u64 = call(v229,v230,v245,v246,v247,v253) {"function":"modulem0_f20"}
  jump b24(v229,v230,v231,v232,v233,v234,v235,v236)
block b24(v255:mutbuf,v256:mutbuf,v257:u64,v258:u64,v259:u64,v260:u64,v261:u64,v262:u64)
  v263:u64 = const() {"value":48}
  v264:u64 = int.add.wrap(v259,v263)
  v265:u64 = const() {"value":8}
  v266:u64 = int.mul.wrap(v262,v265)
  v267:u64 = int.add.wrap(v264,v266)
  v268:u64 = call(v256,v267) {"function":"modulem0_f37"}
  v269:u64 = call(v255,v256,v268) {"function":"modulem0_f19"}
  v270:u64 = const() {"value":137}
  v271:u64 = const() {"value":0}
  v272:u64 = const() {"value":5}
  v273:u64 = int.sub.wrap(v271,v261)
  v274:u64 = const() {"value":16}
  v275:u64 = int.mul.wrap(v262,v274)
  v276:u64 = int.add.wrap(v273,v275)
  v277:u64 = call(v255,v256,v270,v271,v272,v276) {"function":"modulem0_f20"}
  v278:u64 = const() {"value":1}
  v279:u64 = int.add.wrap(v262,v278)
  jump b1(v255,v256,v257,v258,v259,v260,v261,v279)
block b25(v297:mutbuf,v298:mutbuf,v299:u64)
  v313:u64 = const() {"value":49201}
  v314:u64 = const() {"value":2}
  v315:u64 = call(v297,v298,v313,v314) {"function":"modulem0_f45"}
  jump b27(v297,v298,v299)
block b26(v305:mutbuf,v306:mutbuf,v307:u64,v309:u64)
  v316:u64 = const() {"value":139}
  v317:u64 = const() {"value":0}
  v318:u64 = const() {"value":5}
  v319:u64 = const() {"value":18446744073709551552}
  v320:u64 = call(v305,v306,v316,v317,v318,v319) {"function":"modulem0_f20"}
  v321:u64 = const() {"value":32}
  v322:u64 = int.add.wrap(v309,v321)
  v323:u64 = call(v306,v322) {"function":"modulem0_f37"}
  v324:u64 = call(v305,v306,v323) {"function":"modulem0_f19"}
  jump b27(v305,v306,v307)
block b27(v325:mutbuf,v326:mutbuf,v327:u64)
  v333:u64 = const() {"value":50121}
  v334:u64 = const() {"value":2}
  v335:u64 = call(v325,v326,v333,v334) {"function":"modulem0_f45"}
  v336:u64 = const() {"value":40}
  v337:u64 = int.add.wrap(v327,v336)
  v338:u64 = const() {"value":56}
  v339:u64 = call(v326,v338) {"function":"modulem0_f39"}
  v340:u64 = const() {"value":32}
  v341:u64 = int.add.wrap(v327,v340)
  v342:u64 = call(v326,v341) {"function":"modulem0_f37"}
  v343:u64 = int.sub.wrap(v339,v342)
  v344:u64 = call(v326,v337,v343) {"function":"modulem0_f36"}
  v345:u64 = const() {"value":0}
  ret(v345)
end
fn modulem0_f123(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v4:usize = const() {"value":48}
  v5:u8 = buffer.load(v2,v4)
  v6:u64 = int.cast(v5) {"mode":"wrap"}
  v7:u64 = const() {"value":0}
  v8:bool = compare.eq(v6,v7)
  branch v8 b1(v0,v1,v2) b2(v0,v1,v2)
block b1(v9:readbuf,v10:mutbuf,v11:mutbuf)
  v15:u64 = const() {"value":0}
  ret(v15)
block b2(v12:readbuf,v13:mutbuf,v14:mutbuf)
  v16:u64 = const() {"value":648}
  v17:u64 = call(v14,v16) {"function":"modulem0_f37"}
  v18:u64 = const() {"value":0}
  jump b3(v12,v13,v14,v17,v18)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf,v22:u64,v23:u64)
  v25:bool = compare.lt(v23,v22)
  branch v25 b4(v19,v20,v21,v22,v23) b5(v19,v20,v21,v22)
block b4(v26:readbuf,v27:mutbuf,v28:mutbuf,v29:u64,v30:u64)
  v38:u64 = const() {"value":1010448}
  v39:u64 = const() {"value":48}
  v40:u64 = int.mul.wrap(v30,v39)
  v41:u64 = int.add.wrap(v38,v40)
  v42:u64 = call(v27,v28,v41) {"function":"modulem0_f122"}
  v43:u64 = const() {"value":1}
  v44:u64 = int.add.wrap(v30,v43)
  jump b3(v26,v27,v28,v29,v44)
block b5(v32:readbuf,v33:mutbuf,v34:mutbuf,v35:u64)
  v45:u64 = const() {"value":56}
  v46:u64 = call(v34,v45) {"function":"modulem0_f39"}
  v47:u64 = const() {"value":64}
  v48:u64 = int.sub.wrap(v46,v47)
  v49:u64 = call(v33,v34) {"function":"modulem0_f42"}
  v50:u64 = call(v34,v45) {"function":"modulem0_f39"}
  v51:u64 = const() {"value":0}
  v52:u64 = call(v33,v34,v51) {"function":"modulem0_f23"}
  v53:u64 = call(v33,v34,v51) {"function":"modulem0_f23"}
  v54:u64 = call(v33,v34,v51) {"function":"modulem0_f23"}
  v55:u64 = const() {"value":281487861612544}
  v56:u64 = call(v33,v34,v55) {"function":"modulem0_f23"}
  v57:u64 = call(v33,v34,v51) {"function":"modulem0_f23"}
  v58:u64 = call(v33,v34,v51) {"function":"modulem0_f23"}
  v59:u64 = const() {"value":1}
  jump b6(v32,v33,v34,v35,v51,v48,v50,v59)
block b6(v60:readbuf,v61:mutbuf,v62:mutbuf,v63:u64,v64:u64,v66:u64,v67:u64,v68:u64)
  v69:bool = compare.lt(v64,v63)
  branch v69 b7(v60,v61,v62,v63,v64,v66,v67,v68) b8(v60,v61,v62,v63,v66,v67,v68)
block b7(v70:readbuf,v71:mutbuf,v72:mutbuf,v73:u64,v74:u64,v76:u64,v77:u64,v78:u64)
  v88:u64 = const() {"value":1010448}
  v89:u64 = const() {"value":48}
  v90:u64 = int.mul.wrap(v74,v89)
  v91:u64 = int.add.wrap(v88,v90)
  v92:u64 = const() {"value":281552286121984}
  v93:u64 = int.add.wrap(v92,v78)
  v94:u64 = call(v71,v72,v93) {"function":"modulem0_f23"}
  v95:u64 = const() {"value":32}
  v96:u64 = int.add.wrap(v91,v95)
  v97:u64 = call(v72,v96) {"function":"modulem0_f37"}
  v98:u64 = const() {"value":64}
  v99:u64 = int.sub.wrap(v97,v98)
  v100:u64 = call(v71,v72,v99) {"function":"modulem0_f23"}
  v101:u64 = const() {"value":40}
  v102:u64 = int.add.wrap(v91,v101)
  v103:u64 = call(v72,v102) {"function":"modulem0_f37"}
  v104:u64 = call(v71,v72,v103) {"function":"modulem0_f23"}
  v105:u64 = const() {"value":8}
  v106:u64 = int.add.wrap(v91,v105)
  v107:u64 = call(v72,v106) {"function":"modulem0_f37"}
  v108:u64 = int.add.wrap(v78,v107)
  v109:u64 = const() {"value":1}
  v110:u64 = int.add.wrap(v108,v109)
  v111:u64 = int.add.wrap(v74,v109)
  jump b6(v70,v71,v72,v73,v111,v76,v77,v110)
block b8(v79:readbuf,v80:mutbuf,v81:mutbuf,v82:u64,v85:u64,v86:u64,v87:u64)
  v112:u64 = const() {"value":2}
  v113:u64 = int.add.wrap(v82,v112)
  v114:u64 = const() {"value":344}
  v115:u64 = call(v81,v114) {"function":"modulem0_f37"}
  v116:u64 = const() {"value":0}
  v117:bool = compare.ne(v115,v116)
  branch v117 b9(v79,v80,v81,v82,v85,v86,v87,v113) b11(v79,v80,v81,v82,v85,v86,v87,v113)
block b9(v118:readbuf,v119:mutbuf,v120:mutbuf,v121:u64,v124:u64,v125:u64,v126:u64,v127:u64)
  v138:u64 = const() {"value":77309411328}
  v139:u64 = int.add.wrap(v138,v126)
  v140:u64 = call(v119,v120,v139) {"function":"modulem0_f23"}
  v141:u64 = const() {"value":0}
  v142:u64 = call(v119,v120,v141) {"function":"modulem0_f23"}
  v143:u64 = call(v119,v120,v141) {"function":"modulem0_f23"}
  v144:u64 = const() {"value":77309411335}
  v145:u64 = int.add.wrap(v144,v126)
  v146:u64 = call(v119,v120,v145) {"function":"modulem0_f23"}
  v147:u64 = call(v119,v120,v141) {"function":"modulem0_f23"}
  v148:u64 = call(v119,v120,v141) {"function":"modulem0_f23"}
  v149:u64 = const() {"value":2}
  v150:u64 = int.add.wrap(v127,v149)
  jump b11(v118,v119,v120,v121,v124,v125,v126,v150)
block b11(v151:readbuf,v152:mutbuf,v153:mutbuf,v154:u64,v157:u64,v158:u64,v159:u64,v160:u64)
  v161:u64 = const() {"value":56}
  v162:u64 = call(v153,v161) {"function":"modulem0_f39"}
  v163:u64 = const() {"value":0}
  v164:u64 = call(v152,v153,v163) {"function":"modulem0_f25"}
  jump b12(v151,v152,v153,v154,v163,v157,v158,v159,v160,v162)
block b12(v165:readbuf,v166:mutbuf,v167:mutbuf,v168:u64,v169:u64,v171:u64,v172:u64,v173:u64,v174:u64,v175:u64)
  v177:bool = compare.lt(v169,v168)
  branch v177 b13(v165,v166,v167,v168,v169,v171,v172,v173,v174,v175) b14(v165,v166,v167,v171,v172,v173,v174,v175)
block b13(v178:readbuf,v179:mutbuf,v180:mutbuf,v181:u64,v182:u64,v184:u64,v185:u64,v186:u64,v187:u64,v188:u64)
  v202:u64 = const() {"value":1010448}
  v203:u64 = const() {"value":48}
  v204:u64 = int.mul.wrap(v182,v203)
  v205:u64 = int.add.wrap(v202,v204)
  v206:u64 = const() {"value":0}
  jump b15(v178,v179,v180,v181,v182,v205,v184,v185,v186,v187,v188,v206)
block b14(v190:readbuf,v191:mutbuf,v192:mutbuf,v196:u64,v197:u64,v198:u64,v199:u64,v200:u64)
  v259:u64 = const() {"value":344}
  v260:u64 = call(v192,v259) {"function":"modulem0_f37"}
  v261:u64 = const() {"value":0}
  v262:bool = compare.ne(v260,v261)
  branch v262 b18(v190,v191,v192,v196,v197,v198,v199,v200) b20(v190,v191,v192,v196,v197,v198,v199,v200)
block b15(v207:readbuf,v208:mutbuf,v209:mutbuf,v210:u64,v211:u64,v212:u64,v213:u64,v214:u64,v215:u64,v216:u64,v217:u64,v218:u64)
  v219:u64 = const() {"value":8}
  v220:u64 = int.add.wrap(v212,v219)
  v221:u64 = call(v209,v220) {"function":"modulem0_f37"}
  v222:bool = compare.lt(v218,v221)
  branch v222 b16(v207,v208,v209,v210,v211,v212,v213,v214,v215,v216,v217,v218) b17(v207,v208,v209,v210,v211,v213,v214,v215,v216,v217)
block b16(v223:readbuf,v224:mutbuf,v225:mutbuf,v226:u64,v227:u64,v228:u64,v229:u64,v230:u64,v231:u64,v232:u64,v233:u64,v234:u64)
  v247:u64 = call(v225,v228) {"function":"modulem0_f37"}
  v248:u64 = int.add.wrap(v247,v234)
  v249:usize = int.cast(v248) {"mode":"wrap"}
  v250:u8 = buffer.load(v223,v249)
  v251:u64 = int.cast(v250) {"mode":"wrap"}
  v252:u64 = call(v224,v225,v251) {"function":"modulem0_f25"}
  v253:u64 = const() {"value":1}
  v254:u64 = int.add.wrap(v234,v253)
  jump b15(v223,v224,v225,v226,v227,v228,v229,v230,v231,v232,v233,v254)
block b17(v235:readbuf,v236:mutbuf,v237:mutbuf,v238:u64,v239:u64,v241:u64,v242:u64,v243:u64,v244:u64,v245:u64)
  v255:u64 = const() {"value":0}
  v256:u64 = call(v236,v237,v255) {"function":"modulem0_f25"}
  v257:u64 = const() {"value":1}
  v258:u64 = int.add.wrap(v239,v257)
  jump b12(v235,v236,v237,v238,v258,v241,v242,v243,v244,v245)
block b18(v263:readbuf,v264:mutbuf,v265:mutbuf,v269:u64,v270:u64,v271:u64,v272:u64,v273:u64)
  v287:u64 = const() {"value":109330211561827}
  v288:u64 = const() {"value":7}
  v289:u64 = call(v264,v265,v287,v288) {"function":"modulem0_f45"}
  v290:u64 = const() {"value":1701147238}
  v291:u64 = const() {"value":5}
  v292:u64 = call(v264,v265,v290,v291) {"function":"modulem0_f45"}
  v293:u64 = const() {"value":12}
  v294:u64 = int.add.wrap(v271,v293)
  jump b20(v263,v264,v265,v269,v270,v294,v272,v273)
block b20(v295:readbuf,v296:mutbuf,v297:mutbuf,v301:u64,v302:u64,v303:u64,v304:u64,v305:u64)
  v307:u64 = const() {"value":56}
  v308:u64 = call(v297,v307) {"function":"modulem0_f39"}
  v309:u64 = const() {"value":3314777386191695360}
  v310:u64 = const() {"value":8}
  v311:u64 = call(v296,v297,v309,v310) {"function":"modulem0_f45"}
  v312:u64 = const() {"value":3314757496449366387}
  v313:u64 = call(v296,v297,v312,v310) {"function":"modulem0_f45"}
  v314:u64 = const() {"value":3314757496449692787}
  v315:u64 = call(v296,v297,v314,v310) {"function":"modulem0_f45"}
  v316:u64 = const() {"value":7089075323386685555}
  v317:u64 = call(v296,v297,v316,v310) {"function":"modulem0_f45"}
  v318:u64 = const() {"value":5129148576381677056}
  v319:u64 = call(v296,v297,v318,v310) {"function":"modulem0_f45"}
  v320:u64 = const() {"value":7738135737529095502}
  v321:u64 = call(v296,v297,v320,v310) {"function":"modulem0_f45"}
  v322:u64 = const() {"value":8371735875514674688}
  v323:u64 = call(v296,v297,v322,v310) {"function":"modulem0_f45"}
  v324:u64 = const() {"value":7632997}
  v325:u64 = const() {"value":4}
  v326:u64 = call(v296,v297,v324,v325) {"function":"modulem0_f45"}
  v327:u64 = call(v296,v297) {"function":"modulem0_f42"}
  v328:u64 = call(v297,v307) {"function":"modulem0_f39"}
  v329:u64 = call(v296,v297) {"function":"modulem0_f78"}
  v330:u64 = call(v297,v307) {"function":"modulem0_f39"}
  v332:usize = const() {"value":48}
  v333:u8 = buffer.load(v297,v332)
  v334:u64 = int.cast(v333) {"mode":"wrap"}
  v335:u64 = const() {"value":2}
  v336:bool = compare.eq(v334,v335)
  branch v336 b21(v295,v296,v297,v301,v302,v303,v304,v305,v308,v328,v330) b23(v295,v296,v297,v301,v302,v303,v304,v305,v308,v328)
block b21(v337:readbuf,v338:mutbuf,v339:mutbuf,v343:u64,v344:u64,v345:u64,v346:u64,v347:u64,v349:u64,v350:u64,v351:u64)
  v367:u64 = const() {"value":40}
  v368:u64 = call(v338,v367,v351) {"function":"modulem0_f36"}
  v369:u64 = const() {"value":60}
  v370:u64 = const() {"value":262151}
  v371:u64 = call(v338,v369,v370) {"function":"modulem0_f26"}
  jump b23(v337,v338,v339,v343,v344,v345,v346,v347,v349,v350)
block b23(v372:readbuf,v373:mutbuf,v374:mutbuf,v378:u64,v379:u64,v380:u64,v381:u64,v382:u64,v384:u64,v385:u64)
  v387:u64 = const() {"value":0}
  v388:u64 = call(v373,v374,v387,v387,v387,v387,v387,v387,v387) {"function":"modulem0_f43"}
  v389:u64 = const() {"value":4294967297}
  v390:u64 = const() {"value":6}
  v391:u64 = const() {"value":64}
  v392:u64 = const() {"value":16}
  v393:u64 = call(v373,v374,v389,v390,v391,v378,v387,v392,v387) {"function":"modulem0_f43"}
  v394:u64 = const() {"value":8589934599}
  v395:u64 = const() {"value":24}
  v396:u64 = int.mul.wrap(v381,v395)
  v397:u64 = const() {"value":8589934595}
  v398:u64 = const() {"value":8}
  v399:u64 = call(v373,v374,v394,v387,v379,v396,v397,v398,v395) {"function":"modulem0_f43"}
  v400:u64 = const() {"value":12884901903}
  v401:u64 = const() {"value":1}
  v402:u64 = call(v373,v374,v400,v387,v382,v380,v387,v401,v387) {"function":"modulem0_f43"}
  v403:u64 = const() {"value":12884901911}
  v404:u64 = const() {"value":60}
  v405:u64 = call(v373,v374,v403,v387,v384,v404,v387,v401,v387) {"function":"modulem0_f43"}
  v406:u64 = const() {"value":4294967329}
  v407:u64 = int.add.wrap(v384,v404)
  v408:u64 = call(v373,v374,v406,v387,v407,v387,v387,v401,v387) {"function":"modulem0_f43"}
  v409:u64 = const() {"value":17179869233}
  v410:u64 = const() {"value":344}
  v411:u64 = call(v374,v410) {"function":"modulem0_f37"}
  v412:u64 = int.mul.wrap(v411,v395)
  v413:u64 = const() {"value":4294967298}
  v414:u64 = call(v373,v374,v409,v387,v385,v412,v413,v398,v395) {"function":"modulem0_f43"}
  ret(v387)
end
fn modulem0_f124(v0:readbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":5}
  v4:u64 = const() {"value":500136108641}
  v5:u64 = const() {"value":0}
  v6:u64 = call(v0,v1,v2,v3,v4,v5,v5,v5) {"function":"modulem0_f34"}
  v7:u64 = const() {"value":1}
  v8:bool = compare.eq(v6,v7)
  branch v8 b1(v0) b2(v0,v1,v2)
block b1(v9:readbuf)
  v15:u64 = const() {"value":1}
  ret(v15)
block b2(v12:readbuf,v13:u64,v14:u64)
  v16:u64 = const() {"value":6}
  v17:u64 = const() {"value":109330211561827}
  v18:u64 = const() {"value":0}
  v19:u64 = call(v12,v13,v14,v16,v17,v18,v18,v18) {"function":"modulem0_f34"}
  v20:u64 = const() {"value":1}
  v21:bool = compare.eq(v19,v20)
  branch v21 b3(v12) b4(v12,v13,v14)
block b3(v22:readbuf)
  v28:u64 = const() {"value":1}
  ret(v28)
block b4(v25:readbuf,v26:u64,v27:u64)
  v29:u64 = const() {"value":6}
  v30:u64 = const() {"value":109330211561837}
  v31:u64 = const() {"value":0}
  v32:u64 = call(v25,v26,v27,v29,v30,v31,v31,v31) {"function":"modulem0_f34"}
  v33:u64 = const() {"value":1}
  v34:bool = compare.eq(v32,v33)
  branch v34 b5(v25) b6(v25,v26,v27)
block b5(v35:readbuf)
  v41:u64 = const() {"value":1}
  ret(v41)
block b6(v38:readbuf,v39:u64,v40:u64)
  v42:u64 = const() {"value":4}
  v43:u64 = const() {"value":1701147238}
  v44:u64 = const() {"value":0}
  v45:u64 = call(v38,v39,v40,v42,v43,v44,v44,v44) {"function":"modulem0_f34"}
  v46:u64 = const() {"value":1}
  v47:bool = compare.eq(v45,v46)
  branch v47 b7(v38) b8(v38,v39,v40)
block b7(v48:readbuf)
  v54:u64 = const() {"value":1}
  ret(v54)
block b8(v51:readbuf,v52:u64,v53:u64)
  v55:u64 = const() {"value":6}
  v56:u64 = const() {"value":127979077068141}
  v57:u64 = const() {"value":0}
  v58:u64 = call(v51,v52,v53,v55,v56,v57,v57,v57) {"function":"modulem0_f34"}
  v59:u64 = const() {"value":1}
  v60:bool = compare.eq(v58,v59)
  branch v60 b9(v51) b10(v51,v52,v53)
block b9(v61:readbuf)
  v67:u64 = const() {"value":1}
  ret(v67)
block b10(v64:readbuf,v65:u64,v66:u64)
  v68:u64 = const() {"value":6}
  v69:u64 = const() {"value":133523611411821}
  v70:u64 = const() {"value":0}
  v71:u64 = call(v64,v65,v66,v68,v69,v70,v70,v70) {"function":"modulem0_f34"}
  v72:u64 = const() {"value":1}
  v73:bool = compare.eq(v71,v72)
  branch v73 b11(v64) b12(v64,v65,v66)
block b11(v74:readbuf)
  v80:u64 = const() {"value":1}
  ret(v80)
block b12(v77:readbuf,v78:u64,v79:u64)
  v81:u64 = const() {"value":7}
  v82:u64 = const() {"value":28559193597109613}
  v83:u64 = const() {"value":0}
  v84:u64 = call(v77,v78,v79,v81,v82,v83,v83,v83) {"function":"modulem0_f34"}
  v85:u64 = const() {"value":1}
  v86:bool = compare.eq(v84,v85)
  branch v86 b13(v77) b14(v77,v78,v79)
block b13(v87:readbuf)
  v93:u64 = const() {"value":1}
  ret(v93)
block b14(v90:readbuf,v91:u64,v92:u64)
  v94:u64 = const() {"value":5}
  v95:u64 = const() {"value":499985049951}
  v96:u64 = const() {"value":0}
  v97:u64 = call(v90,v91,v92,v94,v95,v96,v96,v96) {"function":"modulem0_f34"}
  v98:u64 = const() {"value":1}
  v99:bool = compare.eq(v97,v98)
  branch v99 b15(v90) b16(v90,v91,v92)
block b15(v100:readbuf)
  v106:u64 = const() {"value":1}
  ret(v106)
block b16(v103:readbuf,v104:u64,v105:u64)
  v107:u64 = const() {"value":5}
  v108:u64 = const() {"value":452823967327}
  v109:u64 = const() {"value":0}
  v110:u64 = call(v103,v104,v105,v107,v108,v109,v109,v109) {"function":"modulem0_f34"}
  v111:u64 = const() {"value":1}
  v112:bool = compare.eq(v110,v111)
  branch v112 b17(v103) b18(v103,v104,v105)
block b17(v113:readbuf)
  v119:u64 = const() {"value":1}
  ret(v119)
block b18(v116:readbuf,v117:u64,v118:u64)
  v120:u64 = const() {"value":14}
  v121:u64 = const() {"value":8313484862005141343}
  v122:u64 = const() {"value":104863580184948}
  v123:u64 = const() {"value":0}
  v124:u64 = call(v116,v117,v118,v120,v121,v122,v123,v123) {"function":"modulem0_f34"}
  v125:u64 = const() {"value":1}
  v126:bool = compare.eq(v124,v125)
  branch v126 b19(v116) b20(v116,v117,v118)
block b19(v127:readbuf)
  v133:u64 = const() {"value":1}
  ret(v133)
block b20(v130:readbuf,v131:u64,v132:u64)
  v134:u64 = const() {"value":14}
  v135:u64 = const() {"value":7594862693843165023}
  v136:u64 = const() {"value":111576429125998}
  v137:u64 = const() {"value":0}
  v138:u64 = call(v130,v131,v132,v134,v135,v136,v137,v137) {"function":"modulem0_f34"}
  v139:u64 = const() {"value":1}
  v140:bool = compare.eq(v138,v139)
  branch v140 b21(v130) b22(v130,v131,v132)
block b21(v141:readbuf)
  v147:u64 = const() {"value":1}
  ret(v147)
block b22(v144:readbuf,v145:u64,v146:u64)
  v148:u64 = const() {"value":12}
  v149:u64 = const() {"value":7018964951538884447}
  v150:u64 = const() {"value":1701602414}
  v151:u64 = const() {"value":0}
  v152:u64 = call(v144,v145,v146,v148,v149,v150,v151,v151) {"function":"modulem0_f34"}
  v153:u64 = const() {"value":1}
  v154:bool = compare.eq(v152,v153)
  branch v154 b23(v144) b24(v144,v145,v146)
block b23(v155:readbuf)
  v161:u64 = const() {"value":1}
  ret(v161)
block b24(v158:readbuf,v159:u64,v160:u64)
  v162:u64 = const() {"value":25}
  v163:u64 = const() {"value":7450486912199182687}
  v164:u64 = const() {"value":4849625224053027689}
  v165:u64 = const() {"value":7809911718920744812}
  v166:u64 = const() {"value":101}
  v167:u64 = call(v158,v159,v160,v162,v163,v164,v165,v166) {"function":"modulem0_f34"}
  v168:u64 = const() {"value":1}
  v169:bool = compare.eq(v167,v168)
  branch v169 b25(v158) b26(v158,v159,v160)
block b25(v170:readbuf)
  v176:u64 = const() {"value":1}
  ret(v176)
block b26(v173:readbuf,v174:u64,v175:u64)
  v177:u64 = const() {"value":27}
  v178:u64 = const() {"value":8243105053453601119}
  v179:u64 = const() {"value":6085037597357860709}
  v180:u64 = const() {"value":7013342044712878925}
  v181:u64 = const() {"value":6646882}
  v182:u64 = call(v173,v174,v175,v177,v178,v179,v180,v181) {"function":"modulem0_f34"}
  v183:u64 = const() {"value":1}
  v184:bool = compare.eq(v182,v183)
  v185:u64 = const() {"value":0}
  v186:u64 = select(v184,v183,v185)
  ret(v186)
end
fn modulem0_f125(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64,v8:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64,v7:u64,v8:u64)
  v9:u64 = const() {"value":398}
  v10:bool = compare.ge(v2,v9)
  branch v10 b1(v0,v1,v2,v3,v4,v5,v6,v7,v8,v10) b2(v0,v1,v2,v3,v4,v5,v6,v7,v8,v10,v10)
block b1(v11:mutbuf,v12:mutbuf,v13:u64,v14:u64,v15:u64,v16:u64,v17:u64,v18:u64,v19:u64,v20:bool)
  v33:u64 = const() {"value":1048568}
  v34:u64 = call(v12,v33) {"function":"modulem0_f37"}
  v35:u64 = const() {"value":9}
  v36:bool = compare.ne(v34,v35)
  jump b2(v11,v12,v13,v14,v15,v16,v17,v18,v19,v20,v36)
block b2(v22:mutbuf,v23:mutbuf,v24:u64,v25:u64,v26:u64,v27:u64,v28:u64,v29:u64,v30:u64,v31:bool,v32:bool)
  branch v32 b3(v22,v23) b4(v22,v23,v24,v25,v26,v27,v28,v29,v30,v31)
block b3(v37:mutbuf,v38:mutbuf)
  v57:u64 = const() {"value":68}
  v58:u64 = call(v38,v57) {"function":"modulem0_f35"}
  ret(v58)
block b4(v47:mutbuf,v48:mutbuf,v49:u64,v50:u64,v51:u64,v52:u64,v53:u64,v54:u64,v55:u64,v56:bool)
  v59:u64 = call(v48,v51) {"function":"modulem0_f52"}
  v60:u64 = const() {"value":6}
  v61:bool = compare.ne(v53,v60)
  v62:u64 = const() {"value":7}
  v63:bool = compare.ne(v53,v62)
  v64:bool = bool.and(v61,v63)
  v65:u64 = const() {"value":2}
  v66:bool = compare.ne(v54,v65)
  v67:bool = bool.or(v64,v66)
  branch v67 b5(v47,v48) b6(v47,v48,v49,v50,v51,v52,v53,v55,v56)
block b5(v68:mutbuf,v69:mutbuf)
  v88:u64 = const() {"value":29}
  v89:u64 = call(v69,v88) {"function":"modulem0_f35"}
  ret(v89)
block b6(v78:mutbuf,v79:mutbuf,v80:u64,v81:u64,v82:u64,v83:u64,v84:u64,v86:u64,v87:bool)
  v90:u64 = const() {"value":356}
  v91:bool = compare.eq(v80,v90)
  v92:u64 = const() {"value":398}
  v93:bool = compare.eq(v80,v92)
  v94:bool = bool.or(v91,v93)
  v95:u64 = const() {"value":399}
  v96:bool = compare.eq(v80,v95)
  v97:bool = bool.or(v94,v96)
  v98:u64 = const() {"value":1}
  v99:u64 = const() {"value":4}
  v100:u64 = select(v87,v98,v99)
  branch v97 b7(v78,v79,v80,v81,v82,v83,v86,v87,v97,v100) b8(v78,v79,v80,v81,v82,v83,v84,v86,v87,v97,v100)
block b7(v101:mutbuf,v102:mutbuf,v103:u64,v104:u64,v105:u64,v106:u64,v109:u64,v110:bool,v111:bool,v112:u64)
  v125:u64 = const() {"value":2}
  v126:bool = compare.ne(v104,v125)
  v127:bool = compare.ne(v109,v112)
  v128:bool = bool.or(v126,v127)
  branch v128 b9(v101,v102) b19(v101,v102,v103,v105,v106,v110,v111)
block b8(v113:mutbuf,v114:mutbuf,v115:u64,v116:u64,v117:u64,v118:u64,v119:u64,v121:u64,v122:bool,v123:bool,v124:u64)
  v155:u64 = const() {"value":3}
  v156:bool = compare.ne(v116,v155)
  branch v156 b12(v113,v114,v115,v117,v118,v119,v122,v123,v124,v156) b11(v113,v114,v115,v117,v118,v119,v121,v122,v123,v124)
block b9(v129:mutbuf,v130:mutbuf)
  v153:u64 = const() {"value":30}
  v154:u64 = call(v130,v153) {"function":"modulem0_f35"}
  ret(v154)
block b11(v157:mutbuf,v158:mutbuf,v159:u64,v161:u64,v162:u64,v163:u64,v165:u64,v166:bool,v167:bool,v168:u64)
  v183:u64 = const() {"value":0}
  v184:bool = compare.ne(v165,v183)
  jump b12(v157,v158,v159,v161,v162,v163,v166,v167,v168,v184)
block b12(v170:mutbuf,v171:mutbuf,v172:u64,v174:u64,v175:u64,v176:u64,v179:bool,v180:bool,v181:u64,v182:bool)
  branch v182 b14(v170,v171,v172,v174,v175,v179,v180,v181,v182) b13(v170,v171,v172,v174,v175,v176,v179,v180,v181)
block b13(v185:mutbuf,v186:mutbuf,v187:u64,v189:u64,v190:u64,v191:u64,v194:bool,v195:bool,v196:u64)
  v211:u64 = const() {"value":7}
  v212:bool = compare.ne(v191,v211)
  jump b14(v185,v186,v187,v189,v190,v194,v195,v196,v212)
block b14(v198:mutbuf,v199:mutbuf,v200:u64,v202:u64,v203:u64,v207:bool,v208:bool,v209:u64,v210:bool)
  branch v210 b16(v198,v199,v200,v202,v203,v207,v208,v210) b15(v198,v199,v200,v202,v203,v207,v208,v209)
block b15(v213:mutbuf,v214:mutbuf,v215:u64,v217:u64,v218:u64,v222:bool,v223:bool,v224:u64)
  v241:u64 = const() {"value":569360}
  v242:u64 = call(v214,v241) {"function":"modulem0_f37"}
  v243:u64 = call(v214,v242) {"function":"modulem0_f9"}
  v244:bool = compare.ne(v243,v224)
  jump b16(v213,v214,v215,v217,v218,v222,v223,v244)
block b16(v226:mutbuf,v227:mutbuf,v228:u64,v230:u64,v231:u64,v235:bool,v236:bool,v238:bool)
  branch v238 b17(v226,v227) b19(v226,v227,v228,v230,v231,v235,v236)
block b17(v245:mutbuf,v246:mutbuf)
  v269:u64 = const() {"value":30}
  v270:u64 = call(v246,v269) {"function":"modulem0_f35"}
  ret(v270)
block b19(v271:mutbuf,v272:mutbuf,v273:u64,v275:u64,v276:u64,v280:bool,v281:bool)
  v283:u64 = const() {"value":1}
  v284:u64 = const() {"value":0}
  v285:u64 = call(v271,v272,v283,v276,v284) {"function":"modulem0_f17"}
  v286:u64 = const() {"value":2}
  v287:u64 = call(v271,v272,v286,v275,v283) {"function":"modulem0_f17"}
  branch v280 b20(v271,v272,v273,v275,v280,v281) b21(v271,v272,v273,v275,v280,v281)
block b20(v288:mutbuf,v289:mutbuf,v290:u64,v292:u64,v297:bool,v298:bool)
  v312:u64 = const() {"value":3112728001591624}
  v313:u64 = const() {"value":7}
  v314:u64 = call(v288,v289,v312,v313) {"function":"modulem0_f45"}
  v315:u64 = const() {"value":8289150555944266056}
  v316:u64 = call(v288,v289,v315) {"function":"modulem0_f23"}
  v317:u64 = const() {"value":724738}
  v318:u64 = const() {"value":3}
  v319:u64 = call(v288,v289,v317,v318) {"function":"modulem0_f45"}
  jump b22(v288,v289,v290,v292,v297,v298)
block b21(v300:mutbuf,v301:mutbuf,v302:u64,v304:u64,v309:bool,v310:bool)
  v320:u64 = const() {"value":3112727934482760}
  v321:u64 = const() {"value":7}
  v322:u64 = call(v300,v301,v320,v321) {"function":"modulem0_f45"}
  jump b22(v300,v301,v302,v304,v309,v310)
block b22(v323:mutbuf,v324:mutbuf,v325:u64,v327:u64,v332:bool,v333:bool)
  v335:u64 = const() {"value":0}
  v336:u64 = call(v323,v324,v335,v327,v335) {"function":"modulem0_f17"}
  v337:u64 = const() {"value":13107528}
  v338:u64 = const() {"value":3}
  v339:u64 = call(v323,v324,v337,v338) {"function":"modulem0_f45"}
  branch v333 b23(v323,v324,v325,v332) b24(v323,v324,v325,v332)
block b23(v340:mutbuf,v341:mutbuf,v342:u64,v349:bool)
  branch v349 b25(v340,v341,v342) b26(v340,v341)
block b24(v352:mutbuf,v353:mutbuf,v354:u64,v361:bool)
  v447:u64 = const() {"value":2}
  v450:u64 = const() {"value":569360}
  v451:u64 = call(v353,v450) {"function":"modulem0_f37"}
  v452:u64 = const() {"value":0}
  v453:u64 = call(v352,v353,v447,v451,v452) {"function":"modulem0_f17"}
  branch v361 b31(v352,v353,v354) b32(v352,v353)
block b25(v364:mutbuf,v365:mutbuf,v366:u64)
  v388:u64 = const() {"value":35656}
  v389:u64 = const() {"value":3}
  v390:u64 = call(v364,v365,v388,v389) {"function":"modulem0_f45"}
  v391:u64 = const() {"value":399}
  v392:bool = compare.eq(v366,v391)
  branch v392 b27(v364,v365) b37(v364,v365)
block b26(v376:mutbuf,v377:mutbuf)
  v432:u64 = const() {"value":46607}
  v433:u64 = const() {"value":3}
  v434:u64 = call(v376,v377,v432,v433) {"function":"modulem0_f45"}
  jump b37(v376,v377)
block b27(v393:mutbuf,v394:mutbuf)
  v417:u64 = const() {"value":13111112}
  v418:u64 = const() {"value":3}
  v419:u64 = call(v393,v394,v417,v418) {"function":"modulem0_f45"}
  jump b37(v393,v394)
block b31(v454:mutbuf,v455:mutbuf,v456:u64)
  v478:u64 = const() {"value":401}
  v479:bool = compare.eq(v456,v478)
  branch v479 b33(v454,v455) b35(v454,v455)
block b32(v466:mutbuf,v467:mutbuf)
  v522:u64 = const() {"value":4232}
  v523:u64 = const() {"value":2}
  v524:u64 = call(v466,v467,v522,v523) {"function":"modulem0_f45"}
  jump b37(v466,v467)
block b33(v480:mutbuf,v481:mutbuf)
  v504:u64 = const() {"value":13242184}
  v505:u64 = const() {"value":3}
  v506:u64 = call(v480,v481,v504,v505) {"function":"modulem0_f45"}
  jump b35(v480,v481)
block b35(v507:mutbuf,v508:mutbuf)
  v519:u64 = const() {"value":1083720}
  v520:u64 = const() {"value":3}
  v521:u64 = call(v507,v508,v519,v520) {"function":"modulem0_f45"}
  jump b37(v507,v508)
block b37(v537:mutbuf,v538:mutbuf)
  v549:u64 = const() {"value":0}
  ret(v549)
end
