fn f39(v0:readbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf)
  v1:usize = buffer.len(v0)
  v2:u64 = int.cast(v1) {"mode":"wrap"}
  v3:u64 = const() {"value":117}
  v4:bool = compare.lt(v2,v3)
  branch v4 b2(v0,v4) b1(v0)
block b1(v5:readbuf)
  v9:usize = buffer.len(v5)
  v10:u64 = int.cast(v9) {"mode":"wrap"}
  v11:u64 = const() {"value":4096}
  v12:bool = compare.gt(v10,v11)
  jump b2(v5,v12)
block b2(v7:readbuf,v8:bool)
  branch v8 b3(v7) b4(v7)
block b3(v13:readbuf)
  v15:u64 = const() {"value":0}
  ret(v15)
block b4(v14:readbuf)
  v16:u64 = call(v14) {"function":"f40"}
  v17:u64 = const() {"value":1}
  v18:bool = compare.ne(v16,v17)
  branch v18 b5(v14) b6(v14)
block b5(v19:readbuf)
  v21:u64 = const() {"value":0}
  ret(v21)
block b6(v20:readbuf)
  v22:u64 = const() {"value":106}
  v23:u64 = const() {"value":0}
  jump b7(v20,v22,v23)
block b7(v24:readbuf,v25:u64,v26:u64)
  v27:usize = buffer.len(v24)
  v28:u64 = int.cast(v27) {"mode":"wrap"}
  v29:bool = compare.lt(v25,v28)
  branch v29 b8(v24,v25,v26) b9(v24)
block b8(v30:readbuf,v31:u64,v32:u64)
  v36:u64 = const() {"value":6}
  v37:u64 = const() {"value":44480383295520}
  v38:u64 = const() {"value":0}
  v39:u64 = call(v30,v31,v36,v37,v38) {"function":"f41"}
  v40:u64 = const() {"value":1}
  v41:bool = compare.eq(v39,v40)
  branch v41 b10(v30,v31) b11(v30,v31,v32)
block b9(v33:readbuf)
  v194:u64 = const() {"value":0}
  ret(v194)
block b10(v42:readbuf,v43:u64)
  v48:u64 = const() {"value":6}
  v49:u64 = int.add.wrap(v43,v48)
  v50:u64 = call(v42,v49) {"function":"f42"}
  v51:u64 = const() {"value":0}
  v52:bool = compare.eq(v50,v51)
  branch v52 b12(v42) b13(v42,v50)
block b11(v45:readbuf,v46:u64,v47:u64)
  v82:u64 = const() {"value":24}
  v83:bool = compare.eq(v47,v82)
  branch v83 b17(v45,v46,v47,v83) b16(v45,v46,v47)
block b12(v53:readbuf)
  v59:u64 = const() {"value":0}
  ret(v59)
block b13(v56:readbuf,v57:u64)
  v60:u64 = const() {"value":6}
  v61:u64 = int.add.wrap(v57,v60)
  v62:usize = buffer.len(v56)
  v63:u64 = int.cast(v62) {"mode":"wrap"}
  v64:bool = compare.eq(v61,v63)
  branch v64 b14(v56,v57) b15(v56,v64)
block b14(v65:readbuf,v66:u64)
  v73:u64 = const() {"value":6}
  v74:u64 = const() {"value":11426465122857}
  v75:u64 = const() {"value":0}
  v76:u64 = call(v65,v66,v73,v74,v75) {"function":"f41"}
  v77:u64 = const() {"value":1}
  v78:bool = compare.eq(v76,v77)
  jump b15(v65,v78)
block b15(v69:readbuf,v72:bool)
  v79:u64 = const() {"value":1}
  v80:u64 = const() {"value":0}
  v81:u64 = select(v72,v79,v80)
  ret(v81)
block b16(v84:readbuf,v85:u64,v86:u64)
  v92:u64 = const() {"value":2}
  v93:u64 = const() {"value":8224}
  v94:u64 = const() {"value":0}
  v95:u64 = call(v84,v85,v92,v93,v94) {"function":"f41"}
  v96:u64 = const() {"value":1}
  v97:bool = compare.ne(v95,v96)
  jump b17(v84,v85,v86,v97)
block b17(v88:readbuf,v89:u64,v90:u64,v91:bool)
  branch v91 b18(v88) b19(v88,v89,v90)
block b18(v98:readbuf)
  v104:u64 = const() {"value":0}
  ret(v104)
block b19(v101:readbuf,v102:u64,v103:u64)
  v105:u64 = const() {"value":2}
  v106:u64 = int.add.wrap(v102,v105)
  v107:u64 = call(v101,v106) {"function":"f42"}
  v108:u64 = const() {"value":0}
  v109:bool = compare.eq(v107,v108)
  branch v109 b20(v101) b21(v101,v107,v103)
block b20(v110:readbuf)
  v116:u64 = const() {"value":0}
  ret(v116)
block b21(v113:readbuf,v114:u64,v115:u64)
  v117:u64 = const() {"value":6}
  v118:u64 = const() {"value":35446905664826}
  v119:u64 = const() {"value":0}
  v120:u64 = call(v113,v114,v117,v118,v119) {"function":"f41"}
  v121:u64 = const() {"value":1}
  v122:bool = compare.eq(v120,v121)
  branch v122 b22(v113,v114,v115) b23(v113,v114,v115)
block b22(v123:readbuf,v124:u64,v125:u64)
  v129:u64 = const() {"value":6}
  v130:u64 = int.add.wrap(v124,v129)
  jump b26(v123,v130,v125)
block b23(v126:readbuf,v127:u64,v128:u64)
  v131:u64 = const() {"value":8}
  v132:u64 = const() {"value":2323048632891171386}
  v133:u64 = const() {"value":0}
  v134:u64 = call(v126,v127,v131,v132,v133) {"function":"f41"}
  v135:u64 = const() {"value":1}
  v136:bool = compare.eq(v134,v135)
  branch v136 b24(v126,v127,v128) b25(v126)
block b24(v137:readbuf,v138:u64,v139:u64)
  v143:u64 = const() {"value":8}
  v144:u64 = int.add.wrap(v138,v143)
  jump b26(v137,v144,v139)
block b25(v140:readbuf)
  v145:u64 = const() {"value":0}
  ret(v145)
block b26(v146:readbuf,v147:u64,v148:u64)
  v149:u64 = const() {"value":16}
  v150:u64 = const() {"value":2317427963876765539}
  v151:u64 = const() {"value":2478516278289375867}
  v152:u64 = call(v146,v147,v149,v150,v151) {"function":"f41"}
  v153:u64 = const() {"value":1}
  v154:bool = compare.eq(v152,v153)
  branch v154 b27(v146,v147,v148) b28(v146,v147,v148,v154)
block b27(v155:readbuf,v156:u64,v157:u64)
  v163:u64 = const() {"value":16}
  v164:u64 = int.add.wrap(v156,v163)
  v165:u64 = const() {"value":1}
  v166:u64 = const() {"value":58}
  v167:u64 = const() {"value":0}
  v168:u64 = call(v155,v164,v165,v166,v167) {"function":"f41"}
  v169:bool = compare.eq(v168,v165)
  jump b28(v155,v156,v157,v169)
block b28(v159:readbuf,v160:u64,v161:u64,v162:bool)
  branch v162 b29(v159,v160,v161) b30(v159,v160,v161)
block b29(v170:readbuf,v171:u64,v172:u64)
  v176:u64 = const() {"value":17}
  v177:u64 = int.add.wrap(v171,v176)
  v178:u64 = call(v170,v177) {"function":"f43"}
  jump b31(v170,v178,v172)
block b30(v173:readbuf,v174:u64,v175:u64)
  v179:u64 = call(v173,v174) {"function":"f44"}
  jump b31(v173,v179,v175)
block b31(v180:readbuf,v181:u64,v182:u64)
  v183:u64 = const() {"value":0}
  v184:bool = compare.eq(v181,v183)
  branch v184 b32(v180) b33(v180,v181,v182)
block b32(v185:readbuf)
  v191:u64 = const() {"value":0}
  ret(v191)
block b33(v188:readbuf,v189:u64,v190:u64)
  v192:u64 = const() {"value":1}
  v193:u64 = int.add.wrap(v190,v192)
  jump b7(v188,v189,v193)
end
fn f40(v0:readbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf)
  v1:u64 = const() {"value":0}
  v2:u64 = const() {"value":8}
  v3:u64 = const() {"value":3345456959416527208}
  v4:u64 = call(v0,v1,v2,v3,v1) {"function":"f41"}
  v5:u64 = const() {"value":1}
  v6:bool = compare.ne(v4,v5)
  branch v6 b1(v0) b2(v0)
block b1(v7:readbuf)
  v9:u64 = const() {"value":0}
  ret(v9)
block b2(v8:readbuf)
  v10:u64 = const() {"value":8}
  v11:u64 = const() {"value":7022361299818394230}
  v12:u64 = const() {"value":0}
  v13:u64 = call(v8,v10,v10,v11,v12) {"function":"f41"}
  v14:u64 = const() {"value":1}
  v15:bool = compare.ne(v13,v14)
  branch v15 b3(v8) b4(v8)
block b3(v16:readbuf)
  v18:u64 = const() {"value":0}
  ret(v18)
block b4(v17:readbuf)
  v19:u64 = const() {"value":16}
  v20:u64 = const() {"value":8}
  v21:u64 = const() {"value":8030604430060120110}
  v22:u64 = const() {"value":0}
  v23:u64 = call(v17,v19,v20,v21,v22) {"function":"f41"}
  v24:u64 = const() {"value":1}
  v25:bool = compare.ne(v23,v24)
  branch v25 b5(v17) b6(v17)
block b5(v26:readbuf)
  v28:u64 = const() {"value":0}
  ret(v28)
block b6(v27:readbuf)
  v29:u64 = const() {"value":24}
  v30:u64 = const() {"value":8}
  v31:u64 = const() {"value":2322017024661877351}
  v32:u64 = const() {"value":0}
  v33:u64 = call(v27,v29,v30,v31,v32) {"function":"f41"}
  v34:u64 = const() {"value":1}
  v35:bool = compare.ne(v33,v34)
  branch v35 b7(v27) b8(v27)
block b7(v36:readbuf)
  v38:u64 = const() {"value":0}
  ret(v38)
block b8(v37:readbuf)
  v39:u64 = const() {"value":32}
  v40:u64 = const() {"value":8}
  v41:u64 = const() {"value":8097873861480315234}
  v42:u64 = const() {"value":0}
  v43:u64 = call(v37,v39,v40,v41,v42) {"function":"f41"}
  v44:u64 = const() {"value":1}
  v45:bool = compare.ne(v43,v44)
  branch v45 b9(v37) b10(v37)
block b9(v46:readbuf)
  v48:u64 = const() {"value":0}
  ret(v48)
block b10(v47:readbuf)
  v49:u64 = const() {"value":40}
  v50:u64 = const() {"value":8}
  v51:u64 = const() {"value":7953764259998885386}
  v52:u64 = const() {"value":0}
  v53:u64 = call(v47,v49,v50,v51,v52) {"function":"f41"}
  v54:u64 = const() {"value":1}
  v55:bool = compare.ne(v53,v54)
  branch v55 b11(v47) b12(v47)
block b11(v56:readbuf)
  v58:u64 = const() {"value":0}
  ret(v58)
block b12(v57:readbuf)
  v59:u64 = const() {"value":48}
  v60:u64 = const() {"value":8}
  v61:u64 = const() {"value":4213161901941548659}
  v62:u64 = const() {"value":0}
  v63:u64 = call(v57,v59,v60,v61,v62) {"function":"f41"}
  v64:u64 = const() {"value":1}
  v65:bool = compare.ne(v63,v64)
  branch v65 b13(v57) b14(v57)
block b13(v66:readbuf)
  v68:u64 = const() {"value":0}
  ret(v68)
block b14(v67:readbuf)
  v69:u64 = const() {"value":56}
  v70:u64 = const() {"value":8}
  v71:u64 = const() {"value":2891379324305881205}
  v72:u64 = const() {"value":0}
  v73:u64 = call(v67,v69,v70,v71,v72) {"function":"f41"}
  v74:u64 = const() {"value":1}
  v75:bool = compare.ne(v73,v74)
  branch v75 b15(v67) b16(v67)
block b15(v76:readbuf)
  v78:u64 = const() {"value":0}
  ret(v78)
block b16(v77:readbuf)
  v79:u64 = const() {"value":64}
  v80:u64 = const() {"value":8}
  v81:u64 = const() {"value":7306640029972510837}
  v82:u64 = const() {"value":0}
  v83:u64 = call(v77,v79,v80,v81,v82) {"function":"f41"}
  v84:u64 = const() {"value":1}
  v85:bool = compare.ne(v83,v84)
  branch v85 b17(v77) b18(v77)
block b17(v86:readbuf)
  v88:u64 = const() {"value":0}
  ret(v88)
block b18(v87:readbuf)
  v89:u64 = const() {"value":72}
  v90:u64 = const() {"value":8}
  v91:u64 = const() {"value":7954799677964252259}
  v92:u64 = const() {"value":0}
  v93:u64 = call(v87,v89,v90,v91,v92) {"function":"f41"}
  v94:u64 = const() {"value":1}
  v95:bool = compare.ne(v93,v94)
  branch v95 b19(v87) b20(v87)
block b19(v96:readbuf)
  v98:u64 = const() {"value":0}
  ret(v98)
block b20(v97:readbuf)
  v99:u64 = const() {"value":80}
  v100:u64 = const() {"value":8}
  v101:u64 = const() {"value":8241996831013827188}
  v102:u64 = const() {"value":0}
  v103:u64 = call(v97,v99,v100,v101,v102) {"function":"f41"}
  v104:u64 = const() {"value":1}
  v105:bool = compare.ne(v103,v104)
  branch v105 b21(v97) b22(v97)
block b21(v106:readbuf)
  v108:u64 = const() {"value":0}
  ret(v108)
block b22(v107:readbuf)
  v109:u64 = const() {"value":88}
  v110:u64 = const() {"value":8}
  v111:u64 = const() {"value":7738151096044628340}
  v112:u64 = const() {"value":0}
  v113:u64 = call(v107,v109,v110,v111,v112) {"function":"f41"}
  v114:u64 = const() {"value":1}
  v115:bool = compare.ne(v113,v114)
  branch v115 b23(v107) b24(v107)
block b23(v116:readbuf)
  v118:u64 = const() {"value":0}
  ret(v118)
block b24(v117:readbuf)
  v119:u64 = const() {"value":96}
  v120:u64 = const() {"value":8}
  v121:u64 = const() {"value":3037805983271514912}
  v122:u64 = const() {"value":0}
  v123:u64 = call(v117,v119,v120,v121,v122) {"function":"f41"}
  v124:u64 = const() {"value":1}
  v125:bool = compare.ne(v123,v124)
  branch v125 b25(v117) b26(v117)
block b25(v126:readbuf)
  v128:u64 = const() {"value":0}
  ret(v128)
block b26(v127:readbuf)
  v129:u64 = const() {"value":104}
  v130:u64 = const() {"value":2}
  v131:u64 = const() {"value":2601}
  v132:u64 = const() {"value":0}
  v133:u64 = call(v127,v129,v130,v131,v132) {"function":"f41"}
  v134:u64 = const() {"value":1}
  v135:bool = compare.ne(v133,v134)
  v136:u64 = select(v135,v132,v134)
  ret(v136)
end
fn f41(v0:readbuf,v1:u64,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64,v3:u64,v4:u64)
  v5:u64 = int.add.wrap(v1,v2)
  v6:usize = buffer.len(v0)
  v7:u64 = int.cast(v6) {"mode":"wrap"}
  v8:bool = compare.gt(v5,v7)
  branch v8 b1(v0) b2(v0,v1,v2,v3,v4)
block b1(v9:readbuf)
  v19:u64 = const() {"value":0}
  ret(v19)
block b2(v14:readbuf,v15:u64,v16:u64,v17:u64,v18:u64)
  v20:u64 = const() {"value":0}
  jump b3(v14,v15,v16,v17,v18,v20)
block b3(v21:readbuf,v22:u64,v23:u64,v24:u64,v25:u64,v26:u64)
  v27:bool = compare.lt(v26,v23)
  branch v27 b4(v21,v22,v23,v24,v25,v26) b5(v21)
block b4(v28:readbuf,v29:u64,v30:u64,v31:u64,v32:u64,v33:u64)
  v40:u64 = const() {"value":0}
  v41:u64 = const() {"value":8}
  v42:bool = compare.lt(v33,v41)
  branch v42 b6(v28,v29,v30,v31,v32,v33) b7(v28,v29,v30,v31,v32,v33)
block b5(v34:readbuf)
  v97:u64 = const() {"value":1}
  ret(v97)
block b6(v43:readbuf,v44:u64,v45:u64,v46:u64,v47:u64,v48:u64)
  v57:u64 = const() {"value":8}
  v58:u64 = int.mul.wrap(v57,v48)
  v59:u64 = int.shr.checked(v46,v58)
  v60:u64 = const() {"value":255}
  v61:u64 = bit.and(v59,v60)
  jump b8(v43,v44,v45,v46,v47,v48,v61)
block b7(v50:readbuf,v51:u64,v52:u64,v53:u64,v54:u64,v55:u64)
  v62:u64 = const() {"value":8}
  v63:u64 = int.sub.wrap(v55,v62)
  v64:u64 = int.mul.wrap(v62,v63)
  v65:u64 = int.shr.checked(v54,v64)
  v66:u64 = const() {"value":255}
  v67:u64 = bit.and(v65,v66)
  jump b8(v50,v51,v52,v53,v54,v55,v67)
block b8(v68:readbuf,v69:u64,v70:u64,v71:u64,v72:u64,v73:u64,v74:u64)
  v75:u64 = int.add.wrap(v69,v73)
  v76:usize = int.cast(v75) {"mode":"wrap"}
  v77:u8 = buffer.load(v68,v76)
  v78:u64 = int.cast(v77) {"mode":"wrap"}
  v79:bool = compare.ne(v74,v78)
  branch v79 b9(v68) b10(v68,v69,v70,v71,v72,v73)
block b9(v80:readbuf)
  v94:u64 = const() {"value":0}
  ret(v94)
block b10(v87:readbuf,v88:u64,v89:u64,v90:u64,v91:u64,v92:u64)
  v95:u64 = const() {"value":1}
  v96:u64 = int.add.wrap(v92,v95)
  jump b3(v87,v88,v89,v90,v91,v96)
end
fn f42(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  jump b1(v0,v1,v1)
block b1(v2:readbuf,v3:u64,v4:u64)
  v5:usize = buffer.len(v2)
  v6:u64 = int.cast(v5) {"mode":"wrap"}
  v7:bool = compare.lt(v4,v6)
  branch v7 b2(v2,v3,v4) b3(v2)
block b2(v8:readbuf,v9:u64,v10:u64)
  v14:usize = int.cast(v10) {"mode":"wrap"}
  v15:u8 = buffer.load(v8,v14)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":97}
  v18:bool = compare.ge(v16,v17)
  v19:u64 = const() {"value":122}
  v20:bool = compare.le(v16,v19)
  v21:bool = bool.and(v18,v20)
  v22:u64 = const() {"value":65}
  v23:bool = compare.ge(v16,v22)
  v24:u64 = const() {"value":90}
  v25:bool = compare.le(v16,v24)
  v26:bool = bool.and(v23,v25)
  v27:bool = bool.or(v21,v26)
  v28:u64 = const() {"value":95}
  v29:bool = compare.eq(v16,v28)
  v30:bool = bool.or(v27,v29)
  v31:bool = compare.gt(v10,v9)
  v32:u64 = const() {"value":48}
  v33:bool = compare.ge(v16,v32)
  v34:bool = bool.and(v31,v33)
  v35:u64 = const() {"value":57}
  v36:bool = compare.le(v16,v35)
  v37:bool = bool.and(v34,v36)
  v38:bool = bool.or(v30,v37)
  branch v38 b4(v8,v9,v10) b5(v8,v9,v10)
block b3(v11:readbuf)
  v64:u64 = const() {"value":0}
  ret(v64)
block b4(v39:readbuf,v40:u64,v41:u64)
  v47:u64 = int.sub.wrap(v41,v40)
  v48:u64 = const() {"value":24}
  v49:bool = compare.ge(v47,v48)
  branch v49 b6(v39) b7(v39,v40,v41)
block b5(v43:readbuf,v44:u64,v45:u64)
  v61:bool = compare.eq(v45,v44)
  v62:u64 = const() {"value":0}
  v63:u64 = select(v61,v62,v45)
  ret(v63)
block b6(v50:readbuf)
  v58:u64 = const() {"value":0}
  ret(v58)
block b7(v54:readbuf,v55:u64,v56:u64)
  v59:u64 = const() {"value":1}
  v60:u64 = int.add.wrap(v56,v59)
  jump b1(v54,v55,v60)
end
fn f43(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = const() {"value":4}
  v3:u64 = const() {"value":1702195828}
  v4:u64 = const() {"value":0}
  v5:u64 = call(v0,v1,v2,v3,v4) {"function":"f41"}
  v6:u64 = const() {"value":1}
  v7:bool = compare.eq(v5,v6)
  branch v7 b1(v0,v1) b2(v0,v1,v1)
block b1(v8:readbuf,v10:u64)
  v14:u64 = const() {"value":4}
  v15:u64 = int.add.wrap(v10,v14)
  jump b18(v8,v15)
block b2(v11:readbuf,v12:u64,v13:u64)
  v16:u64 = const() {"value":5}
  v17:u64 = const() {"value":435728179558}
  v18:u64 = const() {"value":0}
  v19:u64 = call(v11,v13,v16,v17,v18) {"function":"f41"}
  v20:u64 = const() {"value":1}
  v21:bool = compare.eq(v19,v20)
  branch v21 b3(v11,v13) b4(v11,v12,v13)
block b3(v22:readbuf,v24:u64)
  v28:u64 = const() {"value":5}
  v29:u64 = int.add.wrap(v24,v28)
  jump b18(v22,v29)
block b4(v25:readbuf,v26:u64,v27:u64)
  v30:u64 = const() {"value":0}
  v31:bool = const() {"value":true}
  jump b5(v25,v26,v27,v30,v31)
block b5(v32:readbuf,v33:u64,v34:u64,v35:u64,v36:bool)
  branch v36 b6(v32,v33,v34,v35,v36) b7(v32,v33,v34,v35,v36,v36)
block b6(v37:readbuf,v38:u64,v39:u64,v40:u64,v41:bool)
  v49:usize = buffer.len(v37)
  v50:u64 = int.cast(v49) {"mode":"wrap"}
  v51:bool = compare.lt(v39,v50)
  jump b7(v37,v38,v39,v40,v41,v51)
block b7(v43:readbuf,v44:u64,v45:u64,v46:u64,v47:bool,v48:bool)
  branch v48 b8(v43,v44,v45,v46,v47) b9(v43,v44,v45,v46)
block b8(v52:readbuf,v53:u64,v54:u64,v55:u64,v56:bool)
  v62:usize = int.cast(v54) {"mode":"wrap"}
  v63:u8 = buffer.load(v52,v62)
  v64:u64 = int.cast(v63) {"mode":"wrap"}
  v65:u64 = const() {"value":48}
  v66:bool = compare.lt(v64,v65)
  v67:u64 = const() {"value":57}
  v68:bool = compare.gt(v64,v67)
  v69:bool = bool.or(v66,v68)
  branch v69 b10(v52,v53,v54,v55) b11(v52,v53,v54,v55,v56,v64)
block b9(v57:readbuf,v58:u64,v59:u64,v60:u64)
  v117:bool = compare.eq(v59,v58)
  v118:u64 = const() {"value":255}
  v119:bool = compare.gt(v60,v118)
  v120:bool = bool.or(v117,v119)
  branch v120 b15(v57) b18(v57,v59)
block b10(v70:readbuf,v71:u64,v72:u64,v73:u64)
  v82:bool = const() {"value":false}
  jump b5(v70,v71,v72,v73,v82)
block b11(v76:readbuf,v77:u64,v78:u64,v79:u64,v80:bool,v81:u64)
  v83:u64 = int.sub.wrap(v78,v77)
  v84:u64 = const() {"value":3}
  v85:bool = compare.eq(v83,v84)
  v86:bool = compare.gt(v78,v77)
  v87:u64 = const() {"value":0}
  v88:bool = compare.eq(v79,v87)
  v89:bool = bool.and(v86,v88)
  v90:bool = bool.or(v85,v89)
  branch v90 b12(v76) b13(v76,v77,v78,v79,v80,v81)
block b12(v91:readbuf)
  v103:u64 = const() {"value":0}
  ret(v103)
block b13(v97:readbuf,v98:u64,v99:u64,v100:u64,v101:bool,v102:u64)
  v104:u64 = const() {"value":10}
  v105:u64 = int.mul.wrap(v100,v104)
  v106:u64 = int.add.wrap(v105,v102)
  v107:u64 = const() {"value":48}
  v108:u64 = int.sub.wrap(v106,v107)
  v109:u64 = const() {"value":1}
  v110:u64 = int.add.wrap(v99,v109)
  jump b5(v97,v98,v110,v108,v101)
block b15(v121:readbuf)
  v131:u64 = const() {"value":0}
  ret(v131)
block b18(v135:readbuf,v137:u64)
  v138:u64 = const() {"value":2}
  v139:u64 = const() {"value":2685}
  v140:u64 = const() {"value":0}
  v141:u64 = call(v135,v137,v138,v139,v140) {"function":"f41"}
  v142:u64 = const() {"value":1}
  v143:bool = compare.eq(v141,v142)
  v144:u64 = int.add.wrap(v137,v138)
  v145:u64 = select(v143,v144,v140)
  ret(v145)
end
fn f44(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = call(v0,v1) {"function":"f45"}
  v3:u64 = const() {"value":0}
  v4:bool = compare.eq(v2,v3)
  branch v4 b1(v0) b2(v0,v2)
block b1(v5:readbuf)
  v11:u64 = const() {"value":0}
  ret(v11)
block b2(v8:readbuf,v10:u64)
  v12:u64 = call(v8,v10) {"function":"f42"}
  v13:u64 = const() {"value":0}
  v14:bool = compare.eq(v12,v13)
  branch v14 b3(v8) b4(v8,v12)
block b3(v15:readbuf)
  v21:u64 = const() {"value":0}
  ret(v21)
block b4(v18:readbuf,v20:u64)
  v22:u64 = const() {"value":1}
  jump b5(v18,v20,v22)
block b5(v23:readbuf,v25:u64,v26:u64)
  v27:usize = buffer.len(v23)
  v28:u64 = int.cast(v27) {"mode":"wrap"}
  v29:bool = compare.lt(v25,v28)
  branch v29 b6(v23,v25,v26) b7(v23,v25,v26,v29)
block b6(v30:readbuf,v32:u64,v33:u64)
  v40:usize = int.cast(v32) {"mode":"wrap"}
  v41:u8 = buffer.load(v30,v40)
  v42:u64 = int.cast(v41) {"mode":"wrap"}
  v43:u64 = const() {"value":44}
  v44:bool = compare.eq(v42,v43)
  jump b7(v30,v32,v33,v44)
block b7(v35:readbuf,v37:u64,v38:u64,v39:bool)
  branch v39 b8(v35,v37,v38) b9(v35,v37)
block b8(v45:readbuf,v47:u64,v48:u64)
  v53:u64 = const() {"value":3}
  v54:bool = compare.eq(v48,v53)
  branch v54 b10(v45) b11(v45,v47,v48)
block b9(v49:readbuf,v51:u64)
  v80:u64 = const() {"value":2}
  v81:u64 = const() {"value":2601}
  v82:u64 = const() {"value":0}
  v83:u64 = call(v49,v51,v80,v81,v82) {"function":"f41"}
  v84:u64 = const() {"value":1}
  v85:bool = compare.eq(v83,v84)
  v86:u64 = int.add.wrap(v51,v80)
  v87:u64 = select(v85,v86,v82)
  ret(v87)
block b10(v55:readbuf)
  v63:u64 = const() {"value":0}
  ret(v63)
block b11(v59:readbuf,v61:u64,v62:u64)
  v64:u64 = const() {"value":1}
  v65:u64 = int.add.wrap(v61,v64)
  v66:u64 = call(v59,v65) {"function":"f42"}
  v67:u64 = const() {"value":0}
  v68:bool = compare.eq(v66,v67)
  branch v68 b12(v59) b13(v59,v66,v62)
block b12(v69:readbuf)
  v77:u64 = const() {"value":0}
  ret(v77)
block b13(v73:readbuf,v75:u64,v76:u64)
  v78:u64 = const() {"value":1}
  v79:u64 = int.add.wrap(v76,v78)
  jump b5(v73,v75,v79)
end
fn f45(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = const() {"value":13}
  v3:u64 = const() {"value":3342907191969738345}
  v4:u64 = const() {"value":173684126327}
  v5:u64 = call(v0,v1,v2,v3,v4) {"function":"f41"}
  v6:u64 = const() {"value":1}
  v7:bool = compare.eq(v5,v6)
  branch v7 b1(v0,v1) b2(v0,v1)
block b1(v8:readbuf,v9:u64)
  v12:u64 = const() {"value":13}
  v13:u64 = int.add.wrap(v9,v12)
  ret(v13)
block b2(v10:readbuf,v11:u64)
  v14:u64 = const() {"value":13}
  v15:u64 = const() {"value":3342363011023400553}
  v16:u64 = const() {"value":173684126327}
  v17:u64 = call(v10,v11,v14,v15,v16) {"function":"f41"}
  v18:u64 = const() {"value":1}
  v19:bool = compare.eq(v17,v18)
  branch v19 b3(v10,v11) b4(v10,v11)
block b3(v20:readbuf,v21:u64)
  v24:u64 = const() {"value":13}
  v25:u64 = int.add.wrap(v21,v24)
  ret(v25)
block b4(v22:readbuf,v23:u64)
  v26:u64 = const() {"value":13}
  v27:u64 = const() {"value":3345177735020703337}
  v28:u64 = const() {"value":173684126327}
  v29:u64 = call(v22,v23,v26,v27,v28) {"function":"f41"}
  v30:u64 = const() {"value":1}
  v31:bool = compare.eq(v29,v30)
  branch v31 b5(v22,v23) b6(v22,v23)
block b5(v32:readbuf,v33:u64)
  v36:u64 = const() {"value":13}
  v37:u64 = int.add.wrap(v33,v36)
  ret(v37)
block b6(v34:readbuf,v35:u64)
  v38:u64 = const() {"value":8}
  v39:u64 = const() {"value":2914514470828271970}
  v40:u64 = const() {"value":0}
  v41:u64 = call(v34,v35,v38,v39,v40) {"function":"f41"}
  v42:u64 = const() {"value":1}
  v43:bool = compare.eq(v41,v42)
  branch v43 b7(v34,v35) b8(v34,v35)
block b7(v44:readbuf,v45:u64)
  v48:u64 = const() {"value":8}
  v49:u64 = int.add.wrap(v45,v48)
  ret(v49)
block b8(v46:readbuf,v47:u64)
  v50:u64 = const() {"value":8}
  v51:u64 = const() {"value":2910572622858447202}
  v52:u64 = const() {"value":0}
  v53:u64 = call(v46,v47,v50,v51,v52) {"function":"f41"}
  v54:u64 = const() {"value":1}
  v55:bool = compare.eq(v53,v54)
  branch v55 b9(v46,v47) b10(v46,v47)
block b9(v56:readbuf,v57:u64)
  v60:u64 = const() {"value":8}
  v61:u64 = int.add.wrap(v57,v60)
  ret(v61)
block b10(v58:readbuf,v59:u64)
  v62:u64 = const() {"value":7}
  v63:u64 = const() {"value":11384820914743650}
  v64:u64 = const() {"value":0}
  v65:u64 = call(v58,v59,v62,v63,v64) {"function":"f41"}
  v66:u64 = const() {"value":1}
  v67:bool = compare.eq(v65,v66)
  branch v67 b11(v58,v59) b12(v58,v59)
block b11(v68:readbuf,v69:u64)
  v72:u64 = const() {"value":7}
  v73:u64 = int.add.wrap(v69,v72)
  ret(v73)
block b12(v70:readbuf,v71:u64)
  v74:u64 = const() {"value":8}
  v75:u64 = const() {"value":2915077377832020322}
  v76:u64 = const() {"value":0}
  v77:u64 = call(v70,v71,v74,v75,v76) {"function":"f41"}
  v78:u64 = const() {"value":1}
  v79:bool = compare.eq(v77,v78)
  branch v79 b13(v70,v71) b14(v70,v71)
block b13(v80:readbuf,v81:u64)
  v84:u64 = const() {"value":8}
  v85:u64 = int.add.wrap(v81,v84)
  ret(v85)
block b14(v82:readbuf,v83:u64)
  v86:u64 = const() {"value":11}
  v87:u64 = const() {"value":3343204061216075619}
  v88:u64 = const() {"value":2651244}
  v89:u64 = call(v82,v83,v86,v87,v88) {"function":"f41"}
  v90:u64 = const() {"value":1}
  v91:bool = compare.eq(v89,v90)
  branch v91 b15(v82,v83) b16(v82,v83)
block b15(v92:readbuf,v93:u64)
  v96:u64 = const() {"value":11}
  v97:u64 = int.add.wrap(v93,v96)
  ret(v97)
block b16(v94:readbuf,v95:u64)
  v98:u64 = const() {"value":11}
  v99:u64 = const() {"value":3343204061216075619}
  v100:u64 = const() {"value":2651239}
  v101:u64 = call(v94,v95,v98,v99,v100) {"function":"f41"}
  v102:u64 = const() {"value":1}
  v103:bool = compare.eq(v101,v102)
  branch v103 b17(v94,v95) b18(v94,v95)
block b17(v104:readbuf,v105:u64)
  v108:u64 = const() {"value":11}
  v109:u64 = int.add.wrap(v105,v108)
  ret(v109)
block b18(v106:readbuf,v107:u64)
  v110:u64 = const() {"value":11}
  v111:u64 = const() {"value":3343204061216075619}
  v112:u64 = const() {"value":2647404}
  v113:u64 = call(v106,v107,v110,v111,v112) {"function":"f41"}
  v114:u64 = const() {"value":1}
  v115:bool = compare.eq(v113,v114)
  branch v115 b19(v106,v107) b20(v106,v107)
block b19(v116:readbuf,v117:u64)
  v120:u64 = const() {"value":11}
  v121:u64 = int.add.wrap(v117,v120)
  ret(v121)
block b20(v118:readbuf,v119:u64)
  v122:u64 = const() {"value":11}
  v123:u64 = const() {"value":3343204061216075619}
  v124:u64 = const() {"value":2647399}
  v125:u64 = call(v118,v119,v122,v123,v124) {"function":"f41"}
  v126:u64 = const() {"value":1}
  v127:bool = compare.eq(v125,v126)
  branch v127 b21(v118,v119) b22(v118,v119)
block b21(v128:readbuf,v129:u64)
  v132:u64 = const() {"value":11}
  v133:u64 = int.add.wrap(v129,v132)
  ret(v133)
block b22(v130:readbuf,v131:u64)
  v134:u64 = const() {"value":11}
  v135:u64 = const() {"value":3343204061216075619}
  v136:u64 = const() {"value":2650469}
  v137:u64 = call(v130,v131,v134,v135,v136) {"function":"f41"}
  v138:u64 = const() {"value":1}
  v139:bool = compare.eq(v137,v138)
  branch v139 b23(v130,v131) b24(v130,v131)
block b23(v140:readbuf,v141:u64)
  v144:u64 = const() {"value":11}
  v145:u64 = int.add.wrap(v141,v144)
  ret(v145)
block b24(v142:readbuf,v143:u64)
  v146:u64 = const() {"value":11}
  v147:u64 = const() {"value":3343204061216075619}
  v148:u64 = const() {"value":2647406}
  v149:u64 = call(v142,v143,v146,v147,v148) {"function":"f41"}
  v150:u64 = const() {"value":1}
  v151:bool = compare.eq(v149,v150)
  branch v151 b25(v142,v143) b26(v142,v143)
block b25(v152:readbuf,v153:u64)
  v156:u64 = const() {"value":11}
  v157:u64 = int.add.wrap(v153,v156)
  ret(v157)
block b26(v154:readbuf,v155:u64)
  v158:u64 = const() {"value":9}
  v159:u64 = const() {"value":7236828503246597986}
  v160:u64 = const() {"value":40}
  v161:u64 = call(v154,v155,v158,v159,v160) {"function":"f41"}
  v162:u64 = const() {"value":1}
  v163:bool = compare.eq(v161,v162)
  branch v163 b27(v154,v155) b28(v154,v155)
block b27(v164:readbuf,v165:u64)
  v168:u64 = const() {"value":9}
  v169:u64 = int.add.wrap(v165,v168)
  ret(v169)
block b28(v166:readbuf,v167:u64)
  v170:u64 = const() {"value":8}
  v171:u64 = const() {"value":2914514154040553314}
  v172:u64 = const() {"value":0}
  v173:u64 = call(v166,v167,v170,v171,v172) {"function":"f41"}
  v174:u64 = const() {"value":1}
  v175:bool = compare.eq(v173,v174)
  branch v175 b29(v166,v167) b30(v166,v167)
block b29(v176:readbuf,v177:u64)
  v180:u64 = const() {"value":8}
  v181:u64 = int.add.wrap(v177,v180)
  ret(v181)
block b30(v178:readbuf,v179:u64)
  v182:u64 = const() {"value":9}
  v183:u64 = const() {"value":8390045776481316706}
  v184:u64 = const() {"value":40}
  v185:u64 = call(v178,v179,v182,v183,v184) {"function":"f41"}
  v186:u64 = const() {"value":1}
  v187:bool = compare.eq(v185,v186)
  branch v187 b31(v178,v179) b32(v178,v179)
block b31(v188:readbuf,v189:u64)
  v192:u64 = const() {"value":9}
  v193:u64 = int.add.wrap(v189,v192)
  ret(v193)
block b32(v190:readbuf,v191:u64)
  v194:u64 = const() {"value":7}
  v195:u64 = const() {"value":11386969320613235}
  v196:u64 = const() {"value":0}
  v197:u64 = call(v190,v191,v194,v195,v196) {"function":"f41"}
  v198:u64 = const() {"value":1}
  v199:bool = compare.eq(v197,v198)
  v200:u64 = int.add.wrap(v191,v194)
  v201:u64 = select(v199,v200,v196)
  ret(v201)
end
fn f46(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = call(v0) {"function":"f47"}
  v2:u64 = call(v0) {"function":"f48"}
  v3:u64 = call(v0) {"function":"f49"}
  v4:u64 = call(v0) {"function":"f50"}
  v5:u64 = call(v0) {"function":"f51"}
  v6:u64 = call(v0) {"function":"f52"}
  v7:u64 = call(v0) {"function":"f53"}
  v8:u64 = call(v0) {"function":"f54"}
  v9:u64 = const() {"value":2554}
  ret(v9)
end
fn f47(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":0}
  v2:u64 = const() {"value":7020378893159965307}
  v3:usize = int.cast(v1) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v3,v2)
  v4:u64 = const() {"value":8}
  v5:u64 = const() {"value":7022361299818527266}
  v6:usize = int.cast(v4) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v6,v5)
  v7:u64 = const() {"value":16}
  v8:u64 = const() {"value":8030604430060120110}
  v9:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v9,v8)
  v10:u64 = const() {"value":24}
  v11:u64 = const() {"value":2466132212737733223}
  v12:usize = int.cast(v10) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v12,v11)
  v13:u64 = const() {"value":32}
  v14:u64 = const() {"value":7308345369542074924}
  v15:usize = int.cast(v13) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v15,v14)
  v16:u64 = const() {"value":40}
  v17:u64 = const() {"value":7522819410548111906}
  v18:usize = int.cast(v16) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v18,v17)
  v19:u64 = const() {"value":48}
  v20:u64 = const() {"value":7162263159191139183}
  v21:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v21,v20)
  v22:u64 = const() {"value":56}
  v23:u64 = const() {"value":8386668381597740066}
  v24:usize = int.cast(v22) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v24,v23)
  v25:u64 = const() {"value":64}
  v26:u64 = const() {"value":8888762209185722217}
  v27:usize = int.cast(v25) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v27,v26)
  v28:u64 = const() {"value":72}
  v29:u64 = const() {"value":2482445894426583586}
  v30:usize = int.cast(v28) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v30,v29)
  v31:u64 = const() {"value":80}
  v32:u64 = const() {"value":4189021006120835898}
  v33:usize = int.cast(v31) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v33,v32)
  v34:u64 = const() {"value":88}
  v35:u64 = const() {"value":3180232321487106850}
  v36:usize = int.cast(v34) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v36,v35)
  v37:u64 = const() {"value":96}
  v38:u64 = const() {"value":8888762209185853218}
  v39:usize = int.cast(v37) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v39,v38)
  v40:u64 = const() {"value":104}
  v41:u64 = const() {"value":6573604485152792866}
  v42:usize = int.cast(v40) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v42,v41)
  v43:u64 = const() {"value":112}
  v44:u64 = const() {"value":2462445498543534882}
  v45:usize = int.cast(v43) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v45,v44)
  v46:u64 = const() {"value":120}
  v47:u64 = const() {"value":8879447494551172193}
  v48:usize = int.cast(v46) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v48,v47)
  v49:u64 = const() {"value":128}
  v50:u64 = const() {"value":2466321612234959997}
  v51:usize = int.cast(v49) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v51,v50)
  v52:u64 = const() {"value":136}
  v53:u64 = const() {"value":7795293784860161378}
  v54:usize = int.cast(v52) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v54,v53)
  v55:u64 = const() {"value":144}
  v56:u64 = const() {"value":8391735673234812517}
  v57:usize = int.cast(v55) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v57,v56)
  v58:u64 = const() {"value":152}
  v59:u64 = const() {"value":7881701917252598306}
  v60:usize = int.cast(v58) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v60,v59)
  v61:u64 = const() {"value":160}
  v62:u64 = const() {"value":2462380952680800869}
  v63:usize = int.cast(v61) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v63,v62)
  v64:u64 = const() {"value":168}
  v65:u64 = const() {"value":8440372571050899828}
  v66:usize = int.cast(v64) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v66,v65)
  v67:u64 = const() {"value":176}
  v68:u64 = const() {"value":9033514014259964275}
  v69:usize = int.cast(v67) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v69,v68)
  v70:u64 = const() {"value":184}
  v71:u64 = const() {"value":2482441560564857644}
  v72:usize = int.cast(v70) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v72,v71)
  v73:u64 = const() {"value":192}
  v74:u64 = const() {"value":8391438805099174714}
  v75:usize = int.cast(v73) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v75,v74)
  v76:u64 = const() {"value":200}
  v77:u64 = const() {"value":7022838581582525298}
  v78:usize = int.cast(v76) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v78,v77)
  v79:u64 = const() {"value":208}
  v80:u64 = const() {"value":3906083477080339820}
  v81:usize = int.cast(v79) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v81,v80)
  v82:u64 = const() {"value":216}
  v83:usize = int.cast(v82) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v83,v50)
  v84:u64 = const() {"value":224}
  v85:u64 = const() {"value":2462380979812986723}
  v86:usize = int.cast(v84) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v86,v85)
  v87:u64 = const() {"value":232}
  v88:u64 = const() {"value":2484679924669248879}
  v89:usize = int.cast(v87) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v89,v88)
  v90:u64 = const() {"value":240}
  v91:u64 = const() {"value":7791854224709345646}
  v92:usize = int.cast(v90) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v92,v91)
  v93:u64 = const() {"value":248}
  v94:u64 = const() {"value":8368299584101379433}
  v95:usize = int.cast(v93) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v95,v94)
  v96:u64 = const() {"value":256}
  v97:u64 = const() {"value":8319593519717380217}
  v98:usize = int.cast(v96) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v98,v97)
  v99:u64 = const() {"value":264}
  v100:u64 = const() {"value":3205821301787032169}
  v101:usize = int.cast(v99) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v101,v100)
  v102:u64 = const() {"value":272}
  v103:u64 = const() {"value":4189037491545776763}
  v104:usize = int.cast(v102) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v104,v103)
  v105:u64 = const() {"value":280}
  v106:u64 = const() {"value":7596484244418732635}
  v107:usize = int.cast(v105) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v107,v106)
  v108:u64 = const() {"value":288}
  v109:u64 = const() {"value":6999205549408807277}
  v110:usize = int.cast(v108) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v110,v109)
  v111:u64 = const() {"value":296}
  v112:u64 = const() {"value":9041884596516582516}
  v113:usize = int.cast(v111) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v113,v112)
  v114:u64 = const() {"value":304}
  v115:u64 = const() {"value":7143335878552658476}
  v116:usize = int.cast(v114) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v116,v115)
  v117:u64 = const() {"value":312}
  v118:u64 = const() {"value":7290876388694846831}
  v119:usize = int.cast(v117) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v119,v118)
  ret(v1)
end
fn f48(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":320}
  v2:u64 = const() {"value":2482738414763123313}
  v3:usize = int.cast(v1) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v3,v2)
  v4:u64 = const() {"value":328}
  v5:u64 = const() {"value":7308604895944989498}
  v6:usize = int.cast(v4) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v6,v5)
  v7:u64 = const() {"value":336}
  v8:u64 = const() {"value":8386654100814707234}
  v9:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v9,v8)
  v10:u64 = const() {"value":344}
  v11:u64 = const() {"value":2478510836879076386}
  v12:usize = int.cast(v10) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v12,v11)
  v13:u64 = const() {"value":352}
  v14:u64 = const() {"value":9016888629815026234}
  v15:usize = int.cast(v13) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v15,v14)
  v16:u64 = const() {"value":360}
  v17:u64 = const() {"value":7454127133974887773}
  v18:usize = int.cast(v16) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v18,v17)
  v19:u64 = const() {"value":368}
  v20:u64 = const() {"value":8391160629443568243}
  v21:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v21,v20)
  v22:u64 = const() {"value":376}
  v23:u64 = const() {"value":8247344778156203298}
  v24:usize = int.cast(v22) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v24,v23)
  v25:u64 = const() {"value":384}
  v26:u64 = const() {"value":8008012004868104819}
  v27:usize = int.cast(v25) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v27,v26)
  v28:u64 = const() {"value":392}
  v29:u64 = const() {"value":7378714103834616432}
  v30:usize = int.cast(v28) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v30,v29)
  v31:u64 = const() {"value":400}
  v32:u64 = const() {"value":3180225668762727013}
  v33:usize = int.cast(v31) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v33,v32)
  v34:u64 = const() {"value":408}
  v35:u64 = const() {"value":8888762209202958114}
  v36:usize = int.cast(v34) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v36,v35)
  v37:u64 = const() {"value":416}
  v38:u64 = const() {"value":2466321564960910882}
  v39:usize = int.cast(v37) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v39,v38)
  v40:u64 = const() {"value":424}
  v41:u64 = const() {"value":8368299583984332658}
  v42:usize = int.cast(v40) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v42,v41)
  v43:u64 = const() {"value":432}
  v44:u64 = const() {"value":8319593519717380217}
  v45:usize = int.cast(v43) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v45,v44)
  v46:u64 = const() {"value":440}
  v47:u64 = const() {"value":3205821301787032169}
  v48:usize = int.cast(v46) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v48,v47)
  v49:u64 = const() {"value":448}
  v50:u64 = const() {"value":4189037491545776763}
  v51:usize = int.cast(v49) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v51,v50)
  v52:u64 = const() {"value":456}
  v53:u64 = const() {"value":3180224612255539803}
  v54:usize = int.cast(v52) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v54,v53)
  v55:u64 = const() {"value":464}
  v56:u64 = const() {"value":6711054390891473954}
  v57:usize = int.cast(v55) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v57,v56)
  v58:u64 = const() {"value":472}
  v59:u64 = const() {"value":2482453664105570860}
  v60:usize = int.cast(v58) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v60,v59)
  v61:u64 = const() {"value":480}
  v62:u64 = const() {"value":2481605587247135546}
  v63:usize = int.cast(v61) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v63,v62)
  v64:u64 = const() {"value":488}
  v65:u64 = const() {"value":8241992408387232314}
  v66:usize = int.cast(v64) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v66,v65)
  v67:u64 = const() {"value":496}
  v68:u64 = const() {"value":8008011613659934309}
  v69:usize = int.cast(v67) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v69,v68)
  v70:u64 = const() {"value":504}
  v71:u64 = const() {"value":7936041125127812213}
  v72:usize = int.cast(v70) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v72,v71)
  v73:u64 = const() {"value":512}
  v74:u64 = const() {"value":7954801949900369249}
  v75:usize = int.cast(v73) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v75,v74)
  v76:u64 = const() {"value":520}
  v77:u64 = const() {"value":8368299583899923823}
  v78:usize = int.cast(v76) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v78,v77)
  v79:u64 = const() {"value":528}
  v80:u64 = const() {"value":8026015119008166009}
  v81:usize = int.cast(v79) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v81,v80)
  v82:u64 = const() {"value":536}
  v83:u64 = const() {"value":8875606806125243503}
  v84:usize = int.cast(v82) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v84,v83)
  v85:u64 = const() {"value":544}
  v86:u64 = const() {"value":6573604485152792866}
  v87:usize = int.cast(v85) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v87,v86)
  v88:u64 = const() {"value":552}
  v89:u64 = const() {"value":3180232257062855970}
  v90:usize = int.cast(v88) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v90,v89)
  v91:u64 = const() {"value":560}
  v92:u64 = const() {"value":2479345348945798434}
  v93:usize = int.cast(v91) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v93,v92)
  v94:u64 = const() {"value":568}
  v95:u64 = const() {"value":8318839504901385309}
  v96:usize = int.cast(v94) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v96,v95)
  v97:u64 = const() {"value":576}
  v98:u64 = const() {"value":8101731829141944866}
  v99:usize = int.cast(v97) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v99,v98)
  v100:u64 = const() {"value":584}
  v101:u64 = const() {"value":3345171147407899170}
  v102:usize = int.cast(v100) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v102,v101)
  v103:u64 = const() {"value":592}
  v104:u64 = const() {"value":8462019797803363937}
  v105:usize = int.cast(v103) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v105,v104)
  v106:u64 = const() {"value":600}
  v107:u64 = const() {"value":7020586782324040308}
  v108:usize = int.cast(v106) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v108,v107)
  v109:u64 = const() {"value":608}
  v110:u64 = const() {"value":2480198212592493933}
  v111:usize = int.cast(v109) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v111,v110)
  v112:u64 = const() {"value":616}
  v113:u64 = const() {"value":4189022137156379180}
  v114:usize = int.cast(v112) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v114,v113)
  v115:u64 = const() {"value":624}
  v116:u64 = const() {"value":6736578466737512994}
  v117:usize = int.cast(v115) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v117,v116)
  v118:u64 = const() {"value":632}
  v119:u64 = const() {"value":8315740998478802045}
  v120:usize = int.cast(v118) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v120,v119)
  v121:u64 = const() {"value":0}
  ret(v121)
end
fn f49(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":640}
  v2:u64 = const() {"value":8386021555080739362}
  v3:usize = int.cast(v1) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v3,v2)
  v4:u64 = const() {"value":648}
  v5:u64 = const() {"value":8512501735299969652}
  v6:usize = int.cast(v4) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v6,v5)
  v7:u64 = const() {"value":656}
  v8:u64 = const() {"value":9020773973028596833}
  v9:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v9,v8)
  v10:u64 = const() {"value":664}
  v11:u64 = const() {"value":7143335878552658476}
  v12:usize = int.cast(v10) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v12,v11)
  v13:u64 = const() {"value":672}
  v14:u64 = const() {"value":8008011613912395375}
  v15:usize = int.cast(v13) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v15,v14)
  v16:u64 = const() {"value":680}
  v17:u64 = const() {"value":7936041125127812213}
  v18:usize = int.cast(v16) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v18,v17)
  v19:u64 = const() {"value":688}
  v20:u64 = const() {"value":7312194578069941601}
  v21:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v21,v20)
  v22:u64 = const() {"value":696}
  v23:u64 = const() {"value":8104636694548082546}
  v24:usize = int.cast(v22) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v24,v23)
  v25:u64 = const() {"value":704}
  v26:u64 = const() {"value":8820708292104430181}
  v27:usize = int.cast(v25) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v27,v26)
  v28:u64 = const() {"value":712}
  v29:u64 = const() {"value":2462445889285595749}
  v30:usize = int.cast(v28) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v30,v29)
  v31:u64 = const() {"value":720}
  v32:u64 = const() {"value":4189037517031498096}
  v33:usize = int.cast(v31) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v33,v32)
  v34:u64 = const() {"value":728}
  v35:u64 = const() {"value":2478507435164334939}
  v36:usize = int.cast(v34) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v36,v35)
  v37:u64 = const() {"value":736}
  v38:u64 = const() {"value":2462380906782073402}
  v39:usize = int.cast(v37) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v39,v38)
  v40:u64 = const() {"value":744}
  v41:u64 = const() {"value":8224199788937116020}
  v42:usize = int.cast(v40) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v42,v41)
  v43:u64 = const() {"value":752}
  v44:u64 = const() {"value":9016882058297106789}
  v45:usize = int.cast(v43) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v45,v44)
  v46:u64 = const() {"value":760}
  v47:u64 = const() {"value":2478507435164334892}
  v48:usize = int.cast(v46) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v48,v47)
  v49:u64 = const() {"value":768}
  v50:u64 = const() {"value":2462380979812311610}
  v51:usize = int.cast(v49) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v51,v50)
  v52:u64 = const() {"value":776}
  v53:u64 = const() {"value":7863911818747476340}
  v54:usize = int.cast(v52) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v54,v53)
  v55:u64 = const() {"value":784}
  v56:u64 = const() {"value":3205756333209056373}
  v57:usize = int.cast(v55) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v57,v56)
  v58:u64 = const() {"value":792}
  v59:u64 = const() {"value":4189022123868430971}
  v60:usize = int.cast(v58) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v60,v59)
  v61:u64 = const() {"value":800}
  v62:u64 = const() {"value":8368299584034534434}
  v63:usize = int.cast(v61) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v63,v62)
  v64:u64 = const() {"value":808}
  v65:u64 = const() {"value":8461456907979550841}
  v66:usize = int.cast(v64) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v66,v65)
  v67:u64 = const() {"value":816}
  v68:u64 = const() {"value":3196848897204249204}
  v69:usize = int.cast(v67) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v69,v68)
  v70:u64 = const() {"value":824}
  v71:u64 = const() {"value":8879447468780385314}
  v72:usize = int.cast(v70) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v72,v71)
  v73:u64 = const() {"value":832}
  v74:u64 = const() {"value":2466321560683635490}
  v75:usize = int.cast(v73) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v75,v74)
  v76:u64 = const() {"value":840}
  v77:u64 = const() {"value":8317133809290210159}
  v78:usize = int.cast(v76) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v78,v77)
  v79:u64 = const() {"value":848}
  v80:u64 = const() {"value":7454127133975781989}
  v81:usize = int.cast(v79) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v81,v80)
  v82:u64 = const() {"value":856}
  v83:u64 = const() {"value":8368299837081920115}
  v84:usize = int.cast(v82) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v84,v83)
  v85:u64 = const() {"value":864}
  v86:u64 = const() {"value":2466321629251596897}
  v87:usize = int.cast(v85) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v87,v86)
  v88:u64 = const() {"value":872}
  v89:u64 = const() {"value":9016897374201210226}
  v90:usize = int.cast(v88) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v90,v89)
  v91:u64 = const() {"value":880}
  v92:u64 = const() {"value":7071278284514730540}
  v93:usize = int.cast(v91) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v93,v92)
  v94:u64 = const() {"value":888}
  v95:u64 = const() {"value":2462380928004940146}
  v96:usize = int.cast(v94) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v96,v95)
  v97:u64 = const() {"value":896}
  v98:u64 = const() {"value":2484643538980399220}
  v99:usize = int.cast(v97) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v99,v98)
  v100:u64 = const() {"value":904}
  v101:u64 = const() {"value":2475636339809677921}
  v102:usize = int.cast(v100) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v102,v101)
  v103:u64 = const() {"value":912}
  v104:u64 = const() {"value":8314808384983626355}
  v105:usize = int.cast(v103) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v105,v104)
  v106:u64 = const() {"value":920}
  v107:u64 = const() {"value":8030592660788748916}
  v108:usize = int.cast(v106) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v108,v107)
  v109:u64 = const() {"value":928}
  v110:u64 = const() {"value":8388356080507431970}
  v111:usize = int.cast(v109) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v111,v110)
  v112:u64 = const() {"value":936}
  v113:u64 = const() {"value":7454127484669025570}
  v114:usize = int.cast(v112) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v114,v113)
  v115:u64 = const() {"value":944}
  v116:u64 = const() {"value":8675461350482408549}
  v117:usize = int.cast(v115) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v117,v116)
  v118:u64 = const() {"value":952}
  v119:u64 = const() {"value":2484628536912847476}
  v120:usize = int.cast(v118) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v120,v119)
  v121:u64 = const() {"value":0}
  ret(v121)
end
fn f50(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":960}
  v2:u64 = const() {"value":8675461350482404457}
  v3:usize = int.cast(v1) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v3,v2)
  v4:u64 = const() {"value":968}
  v5:u64 = const() {"value":2482451442228273780}
  v6:usize = int.cast(v4) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v6,v5)
  v7:u64 = const() {"value":976}
  v8:u64 = const() {"value":8315740998478814010}
  v9:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v9,v8)
  v10:u64 = const() {"value":984}
  v11:u64 = const() {"value":2462380931208133154}
  v12:usize = int.cast(v10) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v12,v11)
  v13:u64 = const() {"value":992}
  v14:u64 = const() {"value":6711053317199654501}
  v15:usize = int.cast(v13) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v15,v14)
  v16:u64 = const() {"value":1000}
  v17:u64 = const() {"value":2482453664105570860}
  v18:usize = int.cast(v16) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v18,v17)
  v19:u64 = const() {"value":1008}
  v20:u64 = const() {"value":2481605587247135546}
  v21:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v21,v20)
  v22:u64 = const() {"value":1016}
  v23:u64 = const() {"value":8241992408387232314}
  v24:usize = int.cast(v22) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v24,v23)
  v25:u64 = const() {"value":1024}
  v26:u64 = const() {"value":8008011613911920229}
  v27:usize = int.cast(v25) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v27,v26)
  v28:u64 = const() {"value":1032}
  v29:u64 = const() {"value":7936041125127812213}
  v30:usize = int.cast(v28) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v30,v29)
  v31:u64 = const() {"value":1040}
  v32:u64 = const() {"value":8029111343751982433}
  v33:usize = int.cast(v31) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v33,v32)
  v34:u64 = const() {"value":1048}
  v35:u64 = const() {"value":8104636694548079986}
  v36:usize = int.cast(v34) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v36,v35)
  v37:u64 = const() {"value":1056}
  v38:u64 = const() {"value":7813586345782813285}
  v39:usize = int.cast(v37) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v39,v38)
  v40:u64 = const() {"value":1064}
  v41:u64 = const() {"value":8080069461502950690}
  v42:usize = int.cast(v40) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v42,v41)
  v43:u64 = const() {"value":1072}
  v44:u64 = const() {"value":6573604485252346465}
  v45:usize = int.cast(v43) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v45,v44)
  v46:u64 = const() {"value":1080}
  v47:u64 = const() {"value":4189022123868430971}
  v48:usize = int.cast(v46) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v48,v47)
  v49:u64 = const() {"value":1088}
  v50:u64 = const() {"value":3180232334623271202}
  v51:usize = int.cast(v49) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v51,v50)
  v52:u64 = const() {"value":1096}
  v53:u64 = const() {"value":2466321565012816930}
  v54:usize = int.cast(v52) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v54,v53)
  v55:u64 = const() {"value":1104}
  v56:u64 = const() {"value":2478797710365386098}
  v57:usize = int.cast(v55) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v57,v56)
  v58:u64 = const() {"value":1112}
  v59:u64 = const() {"value":7308604895944977533}
  v60:usize = int.cast(v58) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v60,v59)
  v61:u64 = const() {"value":1120}
  v62:u64 = const() {"value":8462391747553671714}
  v63:usize = int.cast(v61) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v63,v62)
  v64:u64 = const() {"value":1128}
  v65:u64 = const() {"value":7309475734918799988}
  v66:usize = int.cast(v64) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v66,v65)
  v67:u64 = const() {"value":1136}
  v68:u64 = const() {"value":8458451097846168098}
  v69:usize = int.cast(v67) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v69,v68)
  v70:u64 = const() {"value":1144}
  v71:u64 = const() {"value":7020586781539902054}
  v72:usize = int.cast(v70) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v72,v71)
  v73:u64 = const() {"value":1152}
  v74:u64 = const() {"value":3180219882602128749}
  v75:usize = int.cast(v73) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v75,v74)
  v76:u64 = const() {"value":1160}
  v77:usize = int.cast(v76) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v77,v53)
  v78:u64 = const() {"value":1168}
  v79:u64 = const() {"value":3205756328998433653}
  v80:usize = int.cast(v78) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v80,v79)
  v81:u64 = const() {"value":1176}
  v82:usize = int.cast(v81) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v82,v47)
  v83:u64 = const() {"value":1184}
  v84:u64 = const() {"value":2482450348123252002}
  v85:usize = int.cast(v83) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v85,v84)
  v86:u64 = const() {"value":1192}
  v87:u64 = const() {"value":4189022137156379180}
  v88:usize = int.cast(v86) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v88,v87)
  v89:u64 = const() {"value":1200}
  v90:u64 = const() {"value":9016880980378744098}
  v91:usize = int.cast(v89) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v91,v90)
  v92:u64 = const() {"value":1208}
  v93:u64 = const() {"value":2480764749816671325}
  v94:usize = int.cast(v92) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v94,v93)
  v95:u64 = const() {"value":1216}
  v96:u64 = const() {"value":2478227119644244794}
  v97:usize = int.cast(v95) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v97,v96)
  v98:u64 = const() {"value":1224}
  v99:u64 = const() {"value":3180215829047091770}
  v100:usize = int.cast(v98) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v100,v99)
  v101:u64 = const() {"value":1232}
  v102:u64 = const() {"value":8879447434437879074}
  v103:usize = int.cast(v101) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v103,v102)
  v104:u64 = const() {"value":1240}
  v105:u64 = const() {"value":6573604485152792866}
  v106:usize = int.cast(v104) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v106,v105)
  v107:u64 = const() {"value":1248}
  v108:u64 = const() {"value":7306934683317709917}
  v109:usize = int.cast(v107) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v109,v108)
  v110:u64 = const() {"value":1256}
  v111:u64 = const() {"value":7308901721130541684}
  v112:usize = int.cast(v110) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v112,v111)
  v113:u64 = const() {"value":1264}
  v114:u64 = const() {"value":4189034226025004322}
  v115:usize = int.cast(v113) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v115,v114)
  v116:u64 = const() {"value":1272}
  v117:u64 = const() {"value":2479340920599896610}
  v118:usize = int.cast(v116) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v118,v117)
  v119:u64 = const() {"value":0}
  ret(v119)
end
fn f51(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":1280}
  v2:u64 = const() {"value":4189031985231176236}
  v3:usize = int.cast(v1) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v3,v2)
  v4:u64 = const() {"value":1288}
  v5:u64 = const() {"value":4189037491545776763}
  v6:usize = int.cast(v4) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v6,v5)
  v7:u64 = const() {"value":1296}
  v8:u64 = const() {"value":2482738420337156699}
  v9:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v9,v8)
  v10:u64 = const() {"value":1304}
  v11:u64 = const() {"value":8391737126163522092}
  v12:usize = int.cast(v10) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v12,v11)
  v13:u64 = const() {"value":1312}
  v14:u64 = const() {"value":7287435673343241250}
  v15:usize = int.cast(v13) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v15,v14)
  v16:u64 = const() {"value":1320}
  v17:u64 = const() {"value":3196749189689140334}
  v18:usize = int.cast(v16) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v18,v17)
  v19:u64 = const() {"value":1328}
  v20:u64 = const() {"value":2482720789563012130}
  v21:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v21,v20)
  v22:u64 = const() {"value":1336}
  v23:u64 = const() {"value":9042421492896047674}
  v24:usize = int.cast(v22) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v24,v23)
  v25:u64 = const() {"value":1344}
  v26:u64 = const() {"value":4189021006120823933}
  v27:usize = int.cast(v25) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v27,v26)
  v28:u64 = const() {"value":1352}
  v29:u64 = const() {"value":8008011613844106530}
  v30:usize = int.cast(v28) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v30,v29)
  v31:u64 = const() {"value":1360}
  v32:u64 = const() {"value":6999292402634748784}
  v33:usize = int.cast(v31) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v33,v32)
  v34:u64 = const() {"value":1368}
  v35:u64 = const() {"value":8296293768814094194}
  v36:usize = int.cast(v34) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v36,v35)
  v37:u64 = const() {"value":1376}
  v38:u64 = const() {"value":2462380915120305519}
  v39:usize = int.cast(v37) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v39,v38)
  v40:u64 = const() {"value":1384}
  v41:u64 = const() {"value":8386021555077018721}
  v42:usize = int.cast(v40) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v42,v41)
  v43:u64 = const() {"value":1392}
  v44:u64 = const() {"value":3205853999373972084}
  v45:usize = int.cast(v43) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v45,v44)
  v46:u64 = const() {"value":1400}
  v47:u64 = const() {"value":8458360683236454178}
  v48:usize = int.cast(v46) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v48,v47)
  v49:u64 = const() {"value":1408}
  v50:u64 = const() {"value":7020949290837436006}
  v51:usize = int.cast(v49) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v51,v50)
  v52:u64 = const() {"value":1416}
  v53:u64 = const() {"value":2482738414763123300}
  v54:usize = int.cast(v52) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v54,v53)
  v55:u64 = const() {"value":1424}
  v56:u64 = const() {"value":7308604895944989498}
  v57:usize = int.cast(v55) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v57,v56)
  v58:u64 = const() {"value":1432}
  v59:u64 = const() {"value":8368299584163822114}
  v60:usize = int.cast(v58) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v60,v59)
  v61:u64 = const() {"value":1440}
  v62:u64 = const() {"value":4068195471479631993}
  v63:usize = int.cast(v61) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v63,v62)
  v64:u64 = const() {"value":1448}
  v65:u64 = const() {"value":6999292201899228450}
  v66:usize = int.cast(v64) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v66,v65)
  v67:u64 = const() {"value":1456}
  v68:u64 = const() {"value":8656581739003733874}
  v69:usize = int.cast(v67) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v69,v68)
  v70:u64 = const() {"value":1464}
  v71:u64 = const() {"value":8247344778156203298}
  v72:usize = int.cast(v70) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v72,v71)
  v73:u64 = const() {"value":1472}
  v74:u64 = const() {"value":7959380214729548403}
  v75:usize = int.cast(v73) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v75,v74)
  v76:u64 = const() {"value":1480}
  v77:u64 = const() {"value":2466321603649696867}
  v78:usize = int.cast(v76) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v78,v77)
  v79:u64 = const() {"value":1488}
  v80:u64 = const() {"value":8245922088697819764}
  v81:usize = int.cast(v79) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v81,v80)
  v82:u64 = const() {"value":1496}
  v83:u64 = const() {"value":2481605587247112813}
  v84:usize = int.cast(v82) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v84,v83)
  v85:u64 = const() {"value":1504}
  v86:u64 = const() {"value":3180223499623146042}
  v87:usize = int.cast(v85) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v87,v86)
  v88:u64 = const() {"value":1512}
  v89:u64 = const() {"value":8888762209202958114}
  v90:usize = int.cast(v88) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v90,v89)
  v91:u64 = const() {"value":1520}
  v92:u64 = const() {"value":2466321564960910882}
  v93:usize = int.cast(v91) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v93,v92)
  v94:u64 = const() {"value":1528}
  v95:u64 = const() {"value":3180230066998308449}
  v96:usize = int.cast(v94) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v96,v95)
  v97:u64 = const() {"value":1536}
  v98:u64 = const() {"value":2466321565012816930}
  v99:usize = int.cast(v97) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v99,v98)
  v100:u64 = const() {"value":1544}
  v101:u64 = const() {"value":8875606806125230197}
  v102:usize = int.cast(v100) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v102,v101)
  v103:u64 = const() {"value":1552}
  v104:u64 = const() {"value":6573604485152792866}
  v105:usize = int.cast(v103) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v105,v104)
  v106:u64 = const() {"value":1560}
  v107:u64 = const() {"value":2482728546290987554}
  v108:usize = int.cast(v106) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v108,v107)
  v109:u64 = const() {"value":1568}
  v110:u64 = const() {"value":6999205297380205100}
  v111:usize = int.cast(v109) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v111,v110)
  v112:u64 = const() {"value":1576}
  v113:u64 = const() {"value":3196749185226863470}
  v114:usize = int.cast(v112) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v114,v113)
  v115:u64 = const() {"value":1584}
  v116:u64 = const() {"value":4189037538825232674}
  v117:usize = int.cast(v115) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v117,v116)
  v118:u64 = const() {"value":1592}
  v119:u64 = const() {"value":4189034226025004411}
  v120:usize = int.cast(v118) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v120,v119)
  v121:u64 = const() {"value":0}
  ret(v121)
end
fn f52(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":1600}
  v2:u64 = const() {"value":3346848963569738274}
  v3:usize = int.cast(v1) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v3,v2)
  v4:u64 = const() {"value":1608}
  v5:u64 = const() {"value":2462380915371766899}
  v6:usize = int.cast(v4) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v6,v5)
  v7:u64 = const() {"value":1616}
  v8:u64 = const() {"value":9033476732819371375}
  v9:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v9,v8)
  v10:u64 = const() {"value":1624}
  v11:u64 = const() {"value":2482441560564857644}
  v12:usize = int.cast(v10) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v12,v11)
  v13:u64 = const() {"value":1632}
  v14:u64 = const() {"value":8391438805099174714}
  v15:usize = int.cast(v13) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v15,v14)
  v16:u64 = const() {"value":1640}
  v17:u64 = const() {"value":7022838581582525298}
  v18:usize = int.cast(v16) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v18,v17)
  v19:u64 = const() {"value":1648}
  v20:u64 = const() {"value":3205772635512599916}
  v21:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v21,v20)
  v22:u64 = const() {"value":1656}
  v23:u64 = const() {"value":8026296593985597218}
  v24:usize = int.cast(v22) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v24,v23)
  v25:u64 = const() {"value":1664}
  v26:u64 = const() {"value":8462019797804413806}
  v27:usize = int.cast(v25) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v27,v26)
  v28:u64 = const() {"value":1672}
  v29:u64 = const() {"value":7020586782324040308}
  v30:usize = int.cast(v28) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v30,v29)
  v31:u64 = const() {"value":1680}
  v32:u64 = const() {"value":7310594685970572653}
  v33:usize = int.cast(v31) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v33,v32)
  v34:u64 = const() {"value":1688}
  v35:u64 = const() {"value":7309475734918799984}
  v36:usize = int.cast(v34) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v36,v35)
  v37:u64 = const() {"value":1696}
  v38:u64 = const() {"value":7312272889596754466}
  v39:usize = int.cast(v37) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v39,v38)
  v40:u64 = const() {"value":1704}
  v41:u64 = const() {"value":6999292201899228450}
  v42:usize = int.cast(v40) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v42,v41)
  v43:u64 = const() {"value":1712}
  v44:u64 = const() {"value":6999257076131391346}
  v45:usize = int.cast(v43) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v45,v44)
  v46:u64 = const() {"value":1720}
  v47:u64 = const() {"value":8099007542739083892}
  v48:usize = int.cast(v46) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v48,v47)
  v49:u64 = const() {"value":1728}
  v50:u64 = const() {"value":8247344778156203298}
  v51:usize = int.cast(v49) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v51,v50)
  v52:u64 = const() {"value":1736}
  v53:u64 = const() {"value":8008012004868104819}
  v54:usize = int.cast(v52) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v54,v53)
  v55:u64 = const() {"value":1744}
  v56:u64 = const() {"value":3347421820867977840}
  v57:usize = int.cast(v55) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v57,v56)
  v58:u64 = const() {"value":1752}
  v59:u64 = const() {"value":8097879461193868385}
  v60:usize = int.cast(v58) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v60,v59)
  v61:u64 = const() {"value":1760}
  v62:u64 = const() {"value":4189038651132488738}
  v63:usize = int.cast(v61) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v63,v62)
  v64:u64 = const() {"value":1768}
  v65:u64 = const() {"value":2478507435164334939}
  v66:usize = int.cast(v64) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v66,v65)
  v67:u64 = const() {"value":1776}
  v68:u64 = const() {"value":8606216625909539386}
  v69:usize = int.cast(v67) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v69,v68)
  v70:u64 = const() {"value":1784}
  v71:u64 = const() {"value":8751657548838825577}
  v72:usize = int.cast(v70) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v72,v71)
  v73:u64 = const() {"value":1792}
  v74:u64 = const() {"value":7598545786168829296}
  v75:usize = int.cast(v73) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v75,v74)
  v76:u64 = const() {"value":1800}
  v77:u64 = const() {"value":3196849150987756922}
  v78:usize = int.cast(v76) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v78,v77)
  v79:u64 = const() {"value":1808}
  v80:u64 = const() {"value":2482448084909518882}
  v81:usize = int.cast(v79) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v81,v80)
  v82:u64 = const() {"value":1816}
  v83:u64 = const() {"value":7308604895944989498}
  v84:usize = int.cast(v82) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v84,v83)
  v85:u64 = const() {"value":1824}
  v86:u64 = const() {"value":7165919078633323042}
  v87:usize = int.cast(v85) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v87,v86)
  v88:u64 = const() {"value":1832}
  v89:u64 = const() {"value":7309475734918799973}
  v90:usize = int.cast(v88) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v90,v89)
  v91:u64 = const() {"value":1840}
  v92:u64 = const() {"value":7089898801722440226}
  v93:usize = int.cast(v91) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v93,v92)
  v94:u64 = const() {"value":1848}
  v95:u64 = const() {"value":7936040924388419189}
  v96:usize = int.cast(v94) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v96,v95)
  v97:u64 = const() {"value":1856}
  v98:u64 = const() {"value":7309942778256256353}
  v99:usize = int.cast(v97) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v99,v98)
  v100:u64 = const() {"value":1864}
  v101:u64 = const() {"value":8368299584101578099}
  v102:usize = int.cast(v100) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v102,v101)
  v103:u64 = const() {"value":1872}
  v104:u64 = const() {"value":8461456907979550841}
  v105:usize = int.cast(v103) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v105,v104)
  v106:u64 = const() {"value":1880}
  v107:u64 = const() {"value":8875606552341734004}
  v108:usize = int.cast(v106) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v108,v107)
  v109:u64 = const() {"value":1888}
  v110:u64 = const() {"value":2466321564960910882}
  v111:usize = int.cast(v109) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v111,v110)
  v112:u64 = const() {"value":1896}
  v113:u64 = const() {"value":8104636694548083809}
  v114:usize = int.cast(v112) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v114,v113)
  v115:u64 = const() {"value":1904}
  v116:u64 = const() {"value":8820708292104430181}
  v117:usize = int.cast(v115) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v117,v116)
  v118:u64 = const() {"value":1912}
  v119:u64 = const() {"value":7020586781539902053}
  v120:usize = int.cast(v118) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v120,v119)
  v121:u64 = const() {"value":0}
  ret(v121)
end
fn f53(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":1920}
  v2:u64 = const() {"value":8392569103283545453}
  v3:usize = int.cast(v1) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v3,v2)
  v4:u64 = const() {"value":1928}
  v5:u64 = const() {"value":8751657548839677541}
  v6:usize = int.cast(v4) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v6,v5)
  v7:u64 = const() {"value":1936}
  v8:u64 = const() {"value":7598545786168829296}
  v9:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v9,v8)
  v10:u64 = const() {"value":1944}
  v11:u64 = const() {"value":8368299837650789754}
  v12:usize = int.cast(v10) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v12,v11)
  v13:u64 = const() {"value":1952}
  v14:u64 = const() {"value":6999292260503089765}
  v15:usize = int.cast(v13) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v15,v14)
  v16:u64 = const() {"value":1960}
  v17:u64 = const() {"value":8296293768814094194}
  v18:usize = int.cast(v16) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v18,v17)
  v19:u64 = const() {"value":1968}
  v20:u64 = const() {"value":2462380915120305519}
  v21:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v21,v20)
  v22:u64 = const() {"value":1976}
  v23:u64 = const() {"value":3180232296052778354}
  v24:usize = int.cast(v22) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v24,v23)
  v25:u64 = const() {"value":1984}
  v26:u64 = const() {"value":7599665407677392418}
  v27:usize = int.cast(v25) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v27,v26)
  v28:u64 = const() {"value":1992}
  v29:u64 = const() {"value":8392569103048664942}
  v30:usize = int.cast(v28) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v30,v29)
  v31:u64 = const() {"value":2000}
  v32:u64 = const() {"value":8008011865939799653}
  v33:usize = int.cast(v31) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v33,v32)
  v34:u64 = const() {"value":2008}
  v35:u64 = const() {"value":8101260403410608752}
  v36:usize = int.cast(v34) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v36,v35)
  v37:u64 = const() {"value":2016}
  v38:u64 = const() {"value":7306934683317709858}
  v39:usize = int.cast(v37) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v39,v38)
  v40:u64 = const() {"value":2024}
  v41:u64 = const() {"value":8392569429299962484}
  v42:usize = int.cast(v40) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v42,v41)
  v43:u64 = const() {"value":2032}
  v44:u64 = const() {"value":7235352188770155810}
  v45:usize = int.cast(v43) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v45,v44)
  v46:u64 = const() {"value":2040}
  v47:u64 = const() {"value":7162247766341728802}
  v48:usize = int.cast(v46) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v48,v47)
  v49:u64 = const() {"value":2048}
  v50:u64 = const() {"value":2482451442228273780}
  v51:usize = int.cast(v49) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v51,v50)
  v52:u64 = const() {"value":2056}
  v53:u64 = const() {"value":8315740998478814010}
  v54:usize = int.cast(v52) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v54,v53)
  v55:u64 = const() {"value":2064}
  v56:u64 = const() {"value":8386021555080739362}
  v57:usize = int.cast(v55) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v57,v56)
  v58:u64 = const() {"value":2072}
  v59:u64 = const() {"value":8512501735299969652}
  v60:usize = int.cast(v58) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v60,v59)
  v61:u64 = const() {"value":2080}
  v62:u64 = const() {"value":3617580320090844257}
  v63:usize = int.cast(v61) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v63,v62)
  v64:u64 = const() {"value":2088}
  v65:u64 = const() {"value":3835151770396996665}
  v66:usize = int.cast(v64) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v66,v65)
  v67:u64 = const() {"value":2096}
  v68:u64 = const() {"value":2466321612234959997}
  v69:usize = int.cast(v67) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v69,v68)
  v70:u64 = const() {"value":2104}
  v71:u64 = const() {"value":2462380979812986723}
  v72:usize = int.cast(v70) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v72,v71)
  v73:u64 = const() {"value":2112}
  v74:u64 = const() {"value":2484679924669248879}
  v75:usize = int.cast(v73) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v75,v74)
  v76:u64 = const() {"value":2120}
  v77:u64 = const() {"value":7575681442595561838}
  v78:usize = int.cast(v76) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v78,v77)
  v79:u64 = const() {"value":2128}
  v80:u64 = const() {"value":3180214690829661806}
  v81:usize = int.cast(v79) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v81,v80)
  v82:u64 = const() {"value":2136}
  v83:u64 = const() {"value":2466321565012816930}
  v84:usize = int.cast(v82) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v84,v83)
  v85:u64 = const() {"value":2144}
  v86:u64 = const() {"value":6736643409642140533}
  v87:usize = int.cast(v85) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v87,v86)
  v88:u64 = const() {"value":2152}
  v89:u64 = const() {"value":8317411230712078892}
  v90:usize = int.cast(v88) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v90,v89)
  v91:u64 = const() {"value":2160}
  v92:u64 = const() {"value":7310505669069322786}
  v93:usize = int.cast(v91) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v93,v92)
  v94:u64 = const() {"value":2168}
  v95:u64 = const() {"value":8101732167314468210}
  v96:usize = int.cast(v94) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v96,v95)
  v97:u64 = const() {"value":2176}
  v98:u64 = const() {"value":3180232265932356130}
  v99:usize = int.cast(v97) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v99,v98)
  v100:u64 = const() {"value":2184}
  v101:u64 = const() {"value":2482439374615180834}
  v102:usize = int.cast(v100) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v102,v101)
  v103:u64 = const() {"value":2192}
  v104:u64 = const() {"value":7809653445419490106}
  v105:usize = int.cast(v103) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v105,v104)
  v106:u64 = const() {"value":2200}
  v107:u64 = const() {"value":8875606943027324009}
  v108:usize = int.cast(v106) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v108,v107)
  v109:u64 = const() {"value":2208}
  v110:u64 = const() {"value":8026578068961519906}
  v111:usize = int.cast(v109) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v111,v110)
  v112:u64 = const() {"value":2216}
  v113:u64 = const() {"value":8318270704313329006}
  v114:usize = int.cast(v112) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v114,v113)
  v115:u64 = const() {"value":2224}
  v116:u64 = const() {"value":7454127133977950754}
  v117:usize = int.cast(v115) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v117,v116)
  v118:u64 = const() {"value":2232}
  v119:u64 = const() {"value":6999205550361289331}
  v120:usize = int.cast(v118) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v120,v119)
  v121:u64 = const() {"value":0}
  ret(v121)
end
fn f54(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":2240}
  v2:u64 = const() {"value":2484643539065140340}
  v3:usize = int.cast(v1) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v3,v2)
  v4:u64 = const() {"value":2248}
  v5:u64 = const() {"value":3619243069702693238}
  v6:usize = int.cast(v4) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v6,v5)
  v7:u64 = const() {"value":2256}
  v8:u64 = const() {"value":2481605587247117877}
  v9:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v9,v8)
  v10:u64 = const() {"value":2264}
  v11:u64 = const() {"value":2482736212740350522}
  v12:usize = int.cast(v10) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v12,v11)
  v13:u64 = const() {"value":2272}
  v14:u64 = const() {"value":6573604489682428460}
  v15:usize = int.cast(v13) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v15,v14)
  v16:u64 = const() {"value":2280}
  v17:u64 = const() {"value":4189022123868430971}
  v18:usize = int.cast(v16) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v18,v17)
  v19:u64 = const() {"value":2288}
  v20:u64 = const() {"value":2479359582450052130}
  v21:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v21,v20)
  v22:u64 = const() {"value":2296}
  v23:u64 = const() {"value":4189022137156379180}
  v24:usize = int.cast(v22) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v24,v23)
  v25:u64 = const() {"value":2304}
  v26:u64 = const() {"value":9033514013399676194}
  v27:usize = int.cast(v25) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v27,v26)
  v28:u64 = const() {"value":2312}
  v29:u64 = const() {"value":7881706585693760605}
  v30:usize = int.cast(v28) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v30,v29)
  v31:u64 = const() {"value":2320}
  v32:u64 = const() {"value":8368299837081920115}
  v33:usize = int.cast(v31) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v33,v32)
  v34:u64 = const() {"value":2328}
  v35:u64 = const() {"value":8008098577034080869}
  v36:usize = int.cast(v34) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v36,v35)
  v37:u64 = const() {"value":2336}
  v38:u64 = const() {"value":2482720835462898288}
  v39:usize = int.cast(v37) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v39,v38)
  v40:u64 = const() {"value":2344}
  v41:u64 = const() {"value":8315181395361538604}
  v42:usize = int.cast(v40) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v42,v41)
  v43:u64 = const() {"value":2352}
  v44:u64 = const() {"value":7453005948452026914}
  v45:usize = int.cast(v43) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v45,v44)
  v46:u64 = const() {"value":2360}
  v47:u64 = const() {"value":3196849287889840244}
  v48:usize = int.cast(v46) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v48,v47)
  v49:u64 = const() {"value":2368}
  v50:u64 = const() {"value":8319383698820982050}
  v51:usize = int.cast(v49) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v51,v50)
  v52:u64 = const() {"value":2376}
  v53:u64 = const() {"value":7233174017410808354}
  v54:usize = int.cast(v52) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v54,v53)
  v55:u64 = const() {"value":2384}
  v56:u64 = const() {"value":7310584035475074082}
  v57:usize = int.cast(v55) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v57,v56)
  v58:u64 = const() {"value":2392}
  v59:u64 = const() {"value":2481590538883705890}
  v60:usize = int.cast(v58) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v60,v59)
  v61:u64 = const() {"value":2400}
  v62:u64 = const() {"value":8751185043426258013}
  v63:usize = int.cast(v61) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v63,v62)
  v64:u64 = const() {"value":2408}
  v65:u64 = const() {"value":8390876208520378914}
  v66:usize = int.cast(v64) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v66,v65)
  v67:u64 = const() {"value":2416}
  v68:u64 = const() {"value":2478507435164314658}
  v69:usize = int.cast(v67) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v69,v68)
  v70:u64 = const() {"value":2424}
  v71:u64 = const() {"value":8080069206808601146}
  v72:usize = int.cast(v70) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v72,v71)
  v73:u64 = const() {"value":2432}
  v74:u64 = const() {"value":6573604485252346465}
  v75:usize = int.cast(v73) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v75,v74)
  v76:u64 = const() {"value":2440}
  v77:usize = int.cast(v76) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v77,v17)
  v78:u64 = const() {"value":2448}
  v79:u64 = const() {"value":8368299583816758050}
  v80:usize = int.cast(v78) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v80,v79)
  v81:u64 = const() {"value":2456}
  v82:u64 = const() {"value":7309942778256257145}
  v83:usize = int.cast(v81) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v83,v82)
  v84:u64 = const() {"value":2464}
  v85:u64 = const() {"value":3205756333209052257}
  v86:usize = int.cast(v84) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v86,v85)
  v87:u64 = const() {"value":2472}
  v88:usize = int.cast(v87) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v88,v17)
  v89:u64 = const() {"value":2480}
  v90:u64 = const() {"value":8368299584102032418}
  v91:usize = int.cast(v89) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v91,v90)
  v92:u64 = const() {"value":2488}
  v93:u64 = const() {"value":8461456907979550841}
  v94:usize = int.cast(v92) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v94,v93)
  v95:u64 = const() {"value":2496}
  v96:u64 = const() {"value":8875606552341734004}
  v97:usize = int.cast(v95) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v97,v96)
  v98:u64 = const() {"value":2504}
  v99:u64 = const() {"value":2466321564960910882}
  v100:usize = int.cast(v98) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v100,v99)
  v101:u64 = const() {"value":2512}
  v102:u64 = const() {"value":8751657548839415156}
  v103:usize = int.cast(v101) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v103,v102)
  v104:u64 = const() {"value":2520}
  v105:u64 = const() {"value":8391733474446435696}
  v106:usize = int.cast(v104) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v106,v105)
  v107:u64 = const() {"value":2528}
  v108:u64 = const() {"value":2462445888294253922}
  v109:usize = int.cast(v107) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v109,v108)
  v110:u64 = const() {"value":2536}
  v111:u64 = const() {"value":2482449257487164786}
  v112:usize = int.cast(v110) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v112,v111)
  v113:u64 = const() {"value":2544}
  v114:u64 = const() {"value":6710981591325367098}
  v115:usize = int.cast(v113) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v115,v114)
  v116:u64 = const() {"value":2552}
  v117:u64 = const() {"value":125}
  v118:usize = int.cast(v116) {"mode":"wrap"}
  v119:u8 = int.cast(v117) {"mode":"wrap"}
  _ = buffer.store(v0,v118,v119)
  v120:u64 = const() {"value":2553}
  v121:u64 = const() {"value":44}
  v122:usize = int.cast(v120) {"mode":"wrap"}
  v123:u8 = int.cast(v121) {"mode":"wrap"}
  _ = buffer.store(v0,v122,v123)
  v124:u64 = const() {"value":0}
  ret(v124)
end
