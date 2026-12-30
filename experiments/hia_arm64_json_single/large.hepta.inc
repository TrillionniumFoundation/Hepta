hia-asm.v1 hepta.hia.program.v9 native64_cli
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v2)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":1048576}
  v6:bool = compare.ne(v4,v5)
  branch v6 b2(v0,v1,v2,v6) b1(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v15:usize = buffer.len(v8)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":1048576}
  v18:bool = compare.ne(v16,v17)
  jump b2(v7,v8,v9,v18)
block b2(v11:readbuf,v12:mutbuf,v13:mutbuf,v14:bool)
  branch v14 b3(v11,v12,v13) b4(v11,v12,v13)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf)
  v25:u64 = const() {"value":4294967294}
  v26:u32 = int.cast(v25) {"mode":"wrap"}
  ret(v26)
block b4(v22:readbuf,v23:mutbuf,v24:mutbuf)
  v27:u32 = call(v22,v24,v23) {"function":"f4"}
  v28:u64 = int.cast(v27) {"mode":"wrap"}
  v29:u64 = call(v28) {"function":"f2"}
  v30:u64 = const() {"value":1048576}
  v31:bool = compare.gt(v29,v30)
  branch v31 b5(v22,v23,v24,v29) b6(v22,v23,v24,v29)
block b5(v32:readbuf,v33:mutbuf,v34:mutbuf,v35:u64)
  v40:u32 = int.cast(v35) {"mode":"wrap"}
  ret(v40)
block b6(v36:readbuf,v37:mutbuf,v38:mutbuf,v39:u64)
  v41:u64 = const() {"value":858112}
  v42:bool = compare.gt(v39,v41)
  branch v42 b7(v36,v37,v38) b8(v36,v37,v38,v39)
block b7(v43:readbuf,v44:mutbuf,v45:mutbuf)
  v51:u64 = const() {"value":4294967294}
  v52:u32 = int.cast(v51) {"mode":"wrap"}
  ret(v52)
block b8(v47:readbuf,v48:mutbuf,v49:mutbuf,v50:u64)
  v53:u64 = const() {"value":1048568}
  v54:usize = int.cast(v53) {"mode":"wrap"}
  _ = buffer.store.u64.le(v49,v54,v50)
  v55:u32 = call(v49,v48) {"function":"f27"}
  v56:u64 = int.cast(v55) {"mode":"wrap"}
  v57:u64 = call(v56) {"function":"f2"}
  v58:u64 = const() {"value":1048576}
  v59:bool = compare.gt(v57,v58)
  branch v59 b9(v47,v48,v49,v57) b10(v47,v48,v49,v57)
block b9(v60:readbuf,v61:mutbuf,v62:mutbuf,v64:u64)
  v70:u32 = int.cast(v64) {"mode":"wrap"}
  ret(v70)
block b10(v65:readbuf,v66:mutbuf,v67:mutbuf,v69:u64)
  v71:u64 = const() {"value":0}
  v72:bool = compare.eq(v69,v71)
  v73:u64 = const() {"value":786432}
  v74:bool = compare.gt(v69,v73)
  v75:bool = bool.or(v72,v74)
  v76:u64 = const() {"value":3}
  v77:u64 = bit.and(v69,v76)
  v78:bool = compare.ne(v77,v71)
  v79:bool = bool.or(v75,v78)
  branch v79 b11(v65,v66,v67) b12(v65,v66,v67,v69)
block b11(v80:readbuf,v81:mutbuf,v82:mutbuf)
  v90:u64 = const() {"value":4294967294}
  v91:u32 = int.cast(v90) {"mode":"wrap"}
  ret(v91)
block b12(v85:readbuf,v86:mutbuf,v87:mutbuf,v89:u64)
  v92:u64 = const() {"value":8192}
  v93:u64 = int.add.wrap(v92,v89)
  v94:u64 = const() {"value":65535}
  v95:u64 = int.add.wrap(v93,v94)
  v96:u64 = const() {"value":18446744073709486080}
  v97:u64 = bit.and(v95,v96)
  v98:u64 = const() {"value":0}
  v99:usize = int.cast(v98) {"mode":"wrap"}
  v100:usize = int.cast(v97) {"mode":"wrap"}
  v101:u8 = int.cast(v98) {"mode":"wrap"}
  _ = buffer.fill_range(v87,v99,v100,v101)
  v102:u64 = const() {"value":858112}
  v103:u64 = const() {"value":187000}
  v104:usize = int.cast(v102) {"mode":"wrap"}
  v105:usize = int.cast(v103) {"mode":"wrap"}
  _ = buffer.fill_range(v86,v104,v105,v101)
  v106:u64 = const() {"value":240}
  _ = buffer.store.u64.le(v86,v104,v106)
  v107:u64 = call(v87,v86) {"function":"f50"}
  v108:u64 = const() {"value":858120}
  v109:usize = int.cast(v108) {"mode":"wrap"}
  v110:u64 = buffer.load.u64.le(v86,v109)
  v111:bool = compare.ne(v110,v98)
  branch v111 b14(v85,v86,v87,v89,v93,v97,v111) b13(v85,v86,v87,v89,v93,v97)
block b13(v112:readbuf,v113:mutbuf,v114:mutbuf,v116:u64,v117:u64,v118:u64)
  v128:u64 = const() {"value":858112}
  v129:usize = int.cast(v128) {"mode":"wrap"}
  v130:u64 = buffer.load.u64.le(v113,v129)
  v131:u64 = const() {"value":8192}
  v132:bool = compare.gt(v130,v131)
  jump b14(v112,v113,v114,v116,v117,v118,v132)
block b14(v120:readbuf,v121:mutbuf,v122:mutbuf,v124:u64,v125:u64,v126:u64,v127:bool)
  branch v127 b16(v120,v121,v122,v124,v125,v126,v127) b15(v120,v121,v122,v124,v125,v126)
block b15(v133:readbuf,v134:mutbuf,v135:mutbuf,v137:u64,v138:u64,v139:u64)
  v149:u64 = call(v135,v134) {"function":"f34"}
  v150:u64 = const() {"value":1}
  v151:bool = compare.ne(v149,v150)
  jump b16(v133,v134,v135,v137,v138,v139,v151)
block b16(v141:readbuf,v142:mutbuf,v143:mutbuf,v145:u64,v146:u64,v147:u64,v148:bool)
  branch v148 b17(v141,v142,v143) b18(v141,v142,v143,v145,v146,v147)
block b17(v152:readbuf,v153:mutbuf,v154:mutbuf)
  v166:u64 = const() {"value":4294967295}
  v167:u32 = int.cast(v166) {"mode":"wrap"}
  ret(v167)
block b18(v159:readbuf,v160:mutbuf,v161:mutbuf,v163:u64,v164:u64,v165:u64)
  v168:u64 = call(v161,v164,v165) {"function":"f1"}
  v169:u64 = const() {"value":0}
  v170:u64 = const() {"value":8192}
  v171:u64 = call(v160,v161,v169,v170,v163) {"function":"f3"}
  v172:u64 = call(v161,v160,v169,v169,v165) {"function":"f3"}
  v173:u32 = int.cast(v165) {"mode":"wrap"}
  ret(v173)
end
fn f1(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":0}
  v4:u64 = const() {"value":282584257676671}
  v5:usize = int.cast(v3) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v5,v4)
  v6:u64 = const() {"value":16}
  v7:u64 = const() {"value":4306960386}
  v8:usize = int.cast(v6) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v8,v7)
  v9:u64 = const() {"value":24}
  v10:u64 = const() {"value":4194544}
  v11:usize = int.cast(v9) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v11,v10)
  v12:u64 = const() {"value":32}
  v13:u64 = const() {"value":64}
  v14:usize = int.cast(v12) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v14,v13)
  v15:u64 = const() {"value":48}
  v16:u64 = const() {"value":15762873573703680}
  v17:usize = int.cast(v15) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v17,v16)
  v18:u64 = const() {"value":56}
  v19:u64 = const() {"value":3}
  v20:usize = int.cast(v18) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v20,v19)
  v21:u64 = const() {"value":21474836481}
  v22:usize = int.cast(v13) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v22,v21)
  v23:u64 = const() {"value":80}
  v24:u64 = const() {"value":4194304}
  v25:usize = int.cast(v23) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v25,v24)
  v26:u64 = const() {"value":88}
  v27:usize = int.cast(v26) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v27,v24)
  v28:u64 = const() {"value":96}
  v29:usize = int.cast(v28) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v29,v1)
  v30:u64 = const() {"value":104}
  v31:usize = int.cast(v30) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v31,v1)
  v32:u64 = const() {"value":112}
  v33:u64 = const() {"value":65536}
  v34:usize = int.cast(v32) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v34,v33)
  v35:u64 = const() {"value":120}
  v36:u64 = const() {"value":25769803777}
  v37:usize = int.cast(v35) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v37,v36)
  v38:u64 = const() {"value":128}
  v39:usize = int.cast(v38) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v39,v2)
  v40:u64 = const() {"value":136}
  v41:u64 = const() {"value":5242880}
  v42:usize = int.cast(v40) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v42,v41)
  v43:u64 = const() {"value":144}
  v44:usize = int.cast(v43) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v44,v41)
  v45:u64 = const() {"value":160}
  v46:u64 = const() {"value":15990784}
  v47:usize = int.cast(v45) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v47,v46)
  v48:u64 = const() {"value":168}
  v49:usize = int.cast(v48) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v49,v33)
  v50:u64 = const() {"value":176}
  v51:u64 = const() {"value":27455186257}
  v52:usize = int.cast(v50) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v52,v51)
  v53:u64 = const() {"value":224}
  v54:usize = int.cast(v53) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v54,v6)
  ret(v3)
end
fn f2(v0:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64)
  ret(v0)
end
fn f3(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4,v5)
block b1(v6:mutbuf,v7:mutbuf,v8:u64,v9:u64,v10:u64,v11:u64)
  v12:u64 = const() {"value":8}
  v13:u64 = int.add.wrap(v11,v12)
  v14:bool = compare.le(v13,v10)
  branch v14 b2(v6,v7,v8,v9,v10,v11) b4(v6,v7,v8,v9,v10,v11)
block b2(v15:mutbuf,v16:mutbuf,v17:u64,v18:u64,v19:u64,v20:u64)
  v27:u64 = int.add.wrap(v18,v20)
  v28:u64 = int.add.wrap(v17,v20)
  v29:usize = int.cast(v28) {"mode":"wrap"}
  v30:u64 = buffer.load.u64.le(v15,v29)
  v31:usize = int.cast(v27) {"mode":"wrap"}
  _ = buffer.store.u64.le(v16,v31,v30)
  v32:u64 = const() {"value":8}
  v33:u64 = int.add.wrap(v20,v32)
  jump b1(v15,v16,v17,v18,v19,v33)
block b4(v34:mutbuf,v35:mutbuf,v36:u64,v37:u64,v38:u64,v39:u64)
  v40:bool = compare.lt(v39,v38)
  branch v40 b5(v34,v35,v36,v37,v38,v39) b6(v34,v35)
block b5(v41:mutbuf,v42:mutbuf,v43:u64,v44:u64,v45:u64,v46:u64)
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
block b6(v47:mutbuf,v48:mutbuf)
  v62:u64 = const() {"value":0}
  ret(v62)
end
fn f4(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v1)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":40}
  v6:bool = compare.lt(v4,v5)
  branch v6 b2(v0,v1,v2,v6) b1(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v15:usize = buffer.len(v9)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":24584}
  v18:bool = compare.lt(v16,v17)
  jump b2(v7,v8,v9,v18)
block b2(v11:readbuf,v12:mutbuf,v13:mutbuf,v14:bool)
  branch v14 b3(v11,v12,v13) b4(v11,v12,v13)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf)
  v25:u64 = const() {"value":4294967294}
  v26:u32 = int.cast(v25) {"mode":"wrap"}
  ret(v26)
block b4(v22:readbuf,v23:mutbuf,v24:mutbuf)
  v27:u64 = const() {"value":0}
  v28:usize = int.cast(v27) {"mode":"wrap"}
  _ = buffer.store.u64.le(v24,v28,v27)
  v29:u64 = const() {"value":8}
  v30:usize = int.cast(v29) {"mode":"wrap"}
  _ = buffer.store.u64.le(v24,v30,v27)
  v31:u64 = const() {"value":16}
  v32:u64 = const() {"value":40}
  v33:usize = int.cast(v31) {"mode":"wrap"}
  _ = buffer.store.u64.le(v24,v33,v32)
  v34:u64 = const() {"value":24}
  v35:u64 = const() {"value":1592}
  v36:usize = int.cast(v34) {"mode":"wrap"}
  v37:usize = int.cast(v35) {"mode":"wrap"}
  v38:u8 = int.cast(v27) {"mode":"wrap"}
  _ = buffer.fill_range(v24,v36,v37,v38)
  v39:u64 = const() {"value":2048}
  v40:usize = int.cast(v39) {"mode":"wrap"}
  _ = buffer.store.u64.le(v24,v40,v27)
  v41:u64 = const() {"value":8192}
  v42:usize = int.cast(v41) {"mode":"wrap"}
  _ = buffer.store.u64.le(v24,v42,v27)
  v43:u64 = const() {"value":30}
  v44:u64 = const() {"value":3345456959416527208}
  v45:u64 = const() {"value":7022361299818393974}
  v46:u64 = const() {"value":8030604430060120110}
  v47:u64 = const() {"value":129941775676007}
  v48:u64 = call(v22,v24,v43,v44,v45,v46,v47) {"function":"f14"}
  v49:u64 = const() {"value":2}
  v50:u64 = const() {"value":8248}
  v51:u64 = call(v22,v24,v49,v50,v27,v27,v27) {"function":"f13"}
  v52:bool = compare.eq(v51,v27)
  branch v52 b5(v22,v23,v24) b7(v22,v23,v24)
block b5(v53:readbuf,v54:mutbuf,v55:mutbuf)
  v59:u64 = const() {"value":2}
  v60:u64 = const() {"value":8249}
  v61:u64 = const() {"value":0}
  v62:u64 = call(v53,v55,v59,v60,v61,v61,v61) {"function":"f14"}
  jump b7(v53,v54,v55)
block b7(v63:readbuf,v64:mutbuf,v65:mutbuf)
  v66:u64 = call(v63,v65) {"function":"f5"}
  v67:u64 = const() {"value":0}
  v68:bool = compare.eq(v66,v67)
  branch v68 b8(v63,v64,v65) b9(v63,v64,v65)
block b8(v69:readbuf,v70:mutbuf,v71:mutbuf)
  v75:u64 = const() {"value":4294967295}
  v76:u32 = int.cast(v75) {"mode":"wrap"}
  ret(v76)
block b9(v72:readbuf,v73:mutbuf,v74:mutbuf)
  v77:u64 = const() {"value":0}
  jump b10(v72,v73,v74,v77,v77,v77)
block b10(v78:readbuf,v79:mutbuf,v80:mutbuf,v81:u64,v82:u64,v83:u64)
  v84:u64 = const() {"value":0}
  v85:usize = int.cast(v84) {"mode":"wrap"}
  v86:u64 = buffer.load.u64.le(v80,v85)
  v87:usize = buffer.len(v78)
  v88:u64 = int.cast(v87) {"mode":"wrap"}
  v89:bool = compare.lt(v86,v88)
  branch v89 b11(v78,v79,v80,v81,v82,v83) b12(v78,v79,v80,v81,v82,v83)
block b11(v90:readbuf,v91:mutbuf,v92:mutbuf,v93:u64,v94:u64,v95:u64)
  v102:u64 = const() {"value":4}
  v103:u64 = const() {"value":174354021}
  v104:u64 = const() {"value":0}
  v105:u64 = call(v90,v92,v102,v103,v104,v104,v104) {"function":"f13"}
  v106:u64 = const() {"value":1}
  v107:bool = compare.eq(v105,v106)
  branch v107 b13(v90,v91,v92,v93,v94,v95) b14(v90,v91,v92,v93,v94,v95)
block b12(v96:readbuf,v97:mutbuf,v98:mutbuf,v99:u64,v100:u64,v101:u64)
  v328:u64 = const() {"value":0}
  v329:bool = compare.ne(v101,v328)
  v330:bool = compare.eq(v100,v328)
  v331:bool = bool.or(v329,v330)
  branch v331 b34(v96,v97,v98) b35(v96,v97,v98,v99,v100)
block b13(v108:readbuf,v109:mutbuf,v110:mutbuf,v111:u64,v112:u64,v113:u64)
  v120:u64 = const() {"value":1}
  v121:bool = compare.ne(v113,v120)
  branch v121 b15(v108,v109,v110) b16(v108,v109,v110,v111,v112)
block b14(v114:readbuf,v115:mutbuf,v116:mutbuf,v117:u64,v118:u64,v119:u64)
  v137:u64 = const() {"value":16}
  v138:usize = int.cast(v137) {"mode":"wrap"}
  v139:u64 = buffer.load.u64.le(v116,v138)
  v140:usize = buffer.len(v115)
  v141:u64 = int.cast(v140) {"mode":"wrap"}
  v142:u64 = int.sub.wrap(v141,v139)
  v143:u64 = const() {"value":40}
  v144:bool = compare.lt(v142,v143)
  branch v144 b17(v114,v115,v116) b18(v114,v115,v116,v117,v118,v119,v139)
block b15(v122:readbuf,v123:mutbuf,v124:mutbuf)
  v134:u64 = const() {"value":4294967295}
  v135:u32 = int.cast(v134) {"mode":"wrap"}
  ret(v135)
block b16(v128:readbuf,v129:mutbuf,v130:mutbuf,v131:u64,v132:u64)
  v136:u64 = const() {"value":0}
  jump b31(v128,v129,v130,v131,v132,v136)
block b17(v145:readbuf,v146:mutbuf,v147:mutbuf)
  v159:u64 = const() {"value":4294967294}
  v160:u32 = int.cast(v159) {"mode":"wrap"}
  ret(v160)
block b18(v152:readbuf,v153:mutbuf,v154:mutbuf,v155:u64,v156:u64,v157:u64,v158:u64)
  v161:u64 = const() {"value":16}
  v162:u64 = const() {"value":40}
  v163:u64 = int.add.wrap(v158,v162)
  v164:usize = int.cast(v161) {"mode":"wrap"}
  _ = buffer.store.u64.le(v154,v164,v163)
  v165:u64 = const() {"value":3}
  v166:u64 = const() {"value":2125414}
  v167:u64 = const() {"value":0}
  v168:u64 = call(v152,v154,v165,v166,v167,v167,v167) {"function":"f13"}
  v169:u64 = const() {"value":1}
  v170:bool = compare.eq(v168,v169)
  branch v170 b19(v152,v153,v154,v155,v156,v157,v158) b20(v152,v153,v154,v155,v156,v157,v158)
block b19(v171:readbuf,v172:mutbuf,v173:mutbuf,v174:u64,v175:u64,v176:u64,v177:u64)
  v185:u64 = const() {"value":0}
  v186:bool = compare.ne(v176,v185)
  v187:u64 = const() {"value":192}
  v188:bool = compare.eq(v175,v187)
  v189:bool = bool.or(v186,v188)
  branch v189 b21(v171,v172,v173) b22(v171,v172,v173,v174,v175,v177)
block b20(v178:readbuf,v179:mutbuf,v180:mutbuf,v181:u64,v182:u64,v183:u64,v184:u64)
  v209:u64 = const() {"value":0}
  v210:bool = compare.eq(v183,v209)
  branch v210 b23(v178,v179,v180) b24(v178,v179,v180,v181,v182,v183,v184)
block b21(v190:readbuf,v191:mutbuf,v192:mutbuf)
  v204:u64 = const() {"value":4294967295}
  v205:u32 = int.cast(v204) {"mode":"wrap"}
  ret(v205)
block b22(v197:readbuf,v198:mutbuf,v199:mutbuf,v200:u64,v201:u64,v203:u64)
  v206:u64 = call(v197,v198,v199,v203,v201) {"function":"f6"}
  v207:u64 = const() {"value":1}
  v208:u64 = int.add.wrap(v201,v207)
  jump b28(v197,v198,v199,v200,v208,v207)
block b23(v211:readbuf,v212:mutbuf,v213:mutbuf)
  v225:u64 = const() {"value":4294967295}
  v226:u32 = int.cast(v225) {"mode":"wrap"}
  ret(v226)
block b24(v218:readbuf,v219:mutbuf,v220:mutbuf,v221:u64,v222:u64,v223:u64,v224:u64)
  v227:u64 = const() {"value":6}
  v228:u64 = const() {"value":35645601836130}
  v229:u64 = const() {"value":0}
  v230:u64 = call(v218,v220,v227,v228,v229,v229,v229) {"function":"f13"}
  v231:u64 = const() {"value":1}
  v232:bool = compare.eq(v230,v231)
  branch v232 b25(v218,v219,v220,v221,v222,v223,v224) b26(v218,v219,v220,v221,v222,v223,v224)
block b25(v233:readbuf,v234:mutbuf,v235:mutbuf,v236:u64,v237:u64,v238:u64,v239:u64)
  v247:u64 = call(v233,v235) {"function":"f23"}
  v248:u64 = const() {"value":32}
  v249:usize = int.cast(v248) {"mode":"wrap"}
  v250:u64 = buffer.load.u64.le(v235,v249)
  v251:u64 = const() {"value":1}
  v252:u64 = int.add.wrap(v250,v251)
  _ = buffer.store.u64.le(v235,v249,v252)
  v253:u64 = const() {"value":40}
  v254:u64 = const() {"value":0}
  v255:u64 = call(v233,v235,v251,v253,v254,v254,v254) {"function":"f14"}
  v256:u64 = call(v233,v234,v235,v251) {"function":"f7"}
  v257:u64 = const() {"value":2}
  v258:u64 = call(v234,v239,v257,v247,v254,v254,v256) {"function":"f17"}
  jump b28(v233,v234,v235,v236,v237,v238)
block b26(v240:readbuf,v241:mutbuf,v242:mutbuf,v243:u64,v244:u64,v245:u64,v246:u64)
  v259:u64 = const() {"value":2}
  v260:u64 = const() {"value":8224}
  v261:u64 = const() {"value":0}
  v262:u64 = call(v240,v242,v259,v260,v261,v261,v261) {"function":"f14"}
  v263:u64 = call(v240,v241,v242,v246) {"function":"f9"}
  jump b28(v240,v241,v242,v243,v244,v245)
block b28(v271:readbuf,v272:mutbuf,v273:mutbuf,v274:u64,v275:u64,v276:u64)
  v278:u64 = const() {"value":1}
  v279:u64 = const() {"value":10}
  v280:u64 = const() {"value":0}
  v281:u64 = call(v271,v273,v278,v279,v280,v280,v280) {"function":"f14"}
  v282:u64 = int.add.wrap(v274,v278)
  v283:u64 = const() {"value":16000}
  v284:bool = compare.gt(v282,v283)
  branch v284 b29(v271,v272,v273) b31(v271,v272,v273,v282,v275,v276)
block b29(v285:readbuf,v286:mutbuf,v287:mutbuf)
  v299:u64 = const() {"value":4294967295}
  v300:u32 = int.cast(v299) {"mode":"wrap"}
  ret(v300)
block b31(v301:readbuf,v302:mutbuf,v303:mutbuf,v304:u64,v305:u64,v306:u64)
  v307:u64 = const() {"value":8}
  v308:usize = int.cast(v307) {"mode":"wrap"}
  v309:u64 = buffer.load.u64.le(v303,v308)
  v310:u64 = const() {"value":0}
  v311:bool = compare.ne(v309,v310)
  branch v311 b32(v301,v302,v303) b10(v301,v302,v303,v304,v305,v306)
block b32(v312:readbuf,v313:mutbuf,v314:mutbuf)
  v324:u64 = const() {"value":8}
  v325:usize = int.cast(v324) {"mode":"wrap"}
  v326:u64 = buffer.load.u64.le(v314,v325)
  v327:u32 = int.cast(v326) {"mode":"wrap"}
  ret(v327)
block b34(v332:readbuf,v333:mutbuf,v334:mutbuf)
  v344:u64 = const() {"value":4294967295}
  v345:u32 = int.cast(v344) {"mode":"wrap"}
  ret(v345)
block b35(v338:readbuf,v339:mutbuf,v340:mutbuf,v341:u64,v342:u64)
  v346:u64 = call(v339,v340,v342) {"function":"f25"}
  v347:u64 = const() {"value":0}
  v348:bool = compare.eq(v346,v347)
  branch v348 b36(v338,v339,v340) b37(v338,v339,v340,v341,v342)
block b36(v349:readbuf,v350:mutbuf,v351:mutbuf)
  v361:u64 = const() {"value":4294967295}
  v362:u32 = int.cast(v361) {"mode":"wrap"}
  ret(v362)
block b37(v355:readbuf,v356:mutbuf,v357:mutbuf,v358:u64,v359:u64)
  v363:u64 = const() {"value":0}
  v364:u64 = const() {"value":4707197519245953352}
  v365:u64 = const() {"value":16}
  v366:usize = int.cast(v365) {"mode":"wrap"}
  v367:u64 = buffer.load.u64.le(v357,v366)
  v368:u64 = const() {"value":1}
  v369:u64 = call(v356,v363,v364,v367,v358,v359,v368) {"function":"f17"}
  v370:u64 = buffer.load.u64.le(v357,v366)
  v371:u32 = int.cast(v370) {"mode":"wrap"}
  ret(v371)
end
fn f5(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  v3:usize = int.cast(v2) {"mode":"wrap"}
  v4:u64 = buffer.load.u64.le(v1,v3)
  jump b1(v0,v1,v4,v4)
block b1(v5:readbuf,v6:mutbuf,v7:u64,v8:u64)
  v9:usize = buffer.len(v5)
  v10:u64 = int.cast(v9) {"mode":"wrap"}
  v11:bool = compare.lt(v8,v10)
  branch v11 b2(v5,v6,v7,v8) b3(v5,v6)
block b2(v12:readbuf,v13:mutbuf,v14:u64,v15:u64)
  v20:usize = int.cast(v15) {"mode":"wrap"}
  v21:u8 = buffer.load(v12,v20)
  v22:u64 = int.cast(v21) {"mode":"wrap"}
  v23:u64 = const() {"value":10}
  v24:bool = compare.eq(v22,v23)
  branch v24 b4(v12,v13,v14,v15) b5(v12,v13,v14,v15,v22)
block b3(v16:readbuf,v17:mutbuf)
  v80:u64 = const() {"value":0}
  ret(v80)
block b4(v25:readbuf,v26:mutbuf,v27:u64,v28:u64)
  v35:u64 = const() {"value":0}
  v36:u64 = const() {"value":1}
  v37:u64 = int.add.wrap(v28,v36)
  v38:usize = int.cast(v35) {"mode":"wrap"}
  _ = buffer.store.u64.le(v26,v38,v37)
  v39:bool = compare.gt(v28,v27)
  v40:u64 = int.sub.wrap(v28,v27)
  v41:u64 = const() {"value":128}
  v42:bool = compare.le(v40,v41)
  v43:bool = bool.and(v39,v42)
  v44:u64 = select(v43,v36,v35)
  ret(v44)
block b5(v30:readbuf,v31:mutbuf,v32:u64,v33:u64,v34:u64)
  v45:u64 = const() {"value":95}
  v46:bool = compare.ne(v34,v45)
  v47:u64 = const() {"value":65}
  v48:bool = compare.lt(v34,v47)
  v49:u64 = const() {"value":90}
  v50:bool = compare.gt(v34,v49)
  v51:bool = bool.or(v48,v50)
  v52:bool = bool.and(v46,v51)
  v53:u64 = const() {"value":97}
  v54:bool = compare.lt(v34,v53)
  v55:u64 = const() {"value":122}
  v56:bool = compare.gt(v34,v55)
  v57:bool = bool.or(v54,v56)
  v58:bool = bool.and(v52,v57)
  v59:bool = compare.eq(v33,v32)
  v60:u64 = const() {"value":48}
  v61:bool = compare.lt(v34,v60)
  v62:bool = bool.or(v59,v61)
  v63:u64 = const() {"value":57}
  v64:bool = compare.gt(v34,v63)
  v65:bool = bool.or(v62,v64)
  v66:bool = bool.and(v58,v65)
  branch v66 b6(v30,v31) b7(v30,v31,v32,v33)
block b6(v67:readbuf,v68:mutbuf)
  v77:u64 = const() {"value":0}
  ret(v77)
block b7(v72:readbuf,v73:mutbuf,v74:u64,v75:u64)
  v78:u64 = const() {"value":1}
  v79:u64 = int.add.wrap(v75,v78)
  jump b1(v72,v73,v74,v79)
end
fn f6(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64,v4:u64)
  v5:u64 = call(v0,v2,v4) {"function":"f24"}
  v6:u64 = const() {"value":1}
  v7:u64 = const() {"value":40}
  v8:u64 = const() {"value":0}
  v9:u64 = call(v0,v2,v6,v7,v8,v8,v8) {"function":"f14"}
  v10:u64 = call(v0,v1,v2,v8) {"function":"f7"}
  v11:u64 = const() {"value":5}
  v12:u64 = const() {"value":172339637536}
  v13:u64 = call(v0,v2,v11,v12,v8,v8,v8) {"function":"f14"}
  v14:bool = compare.ne(v4,v8)
  branch v14 b1(v0,v1,v2,v3,v4,v10,v8) b2(v0,v1,v2,v3,v4,v10,v8,v14)
block b1(v15:readbuf,v16:mutbuf,v17:mutbuf,v18:u64,v19:u64,v20:u64,v21:u64)
  v31:u64 = const() {"value":24}
  v32:usize = int.cast(v31) {"mode":"wrap"}
  v33:u64 = buffer.load.u64.le(v17,v32)
  v34:u64 = const() {"value":1}
  v35:bool = compare.eq(v33,v34)
  jump b2(v15,v16,v17,v18,v19,v20,v21,v35)
block b2(v23:readbuf,v24:mutbuf,v25:mutbuf,v26:u64,v27:u64,v28:u64,v29:u64,v30:bool)
  branch v30 b3(v23,v24,v25,v26,v27,v28,v29) b4(v23,v24,v25,v26,v27,v28)
block b3(v36:readbuf,v37:mutbuf,v38:mutbuf,v39:u64,v40:u64,v41:u64,v42:u64)
  v50:u64 = const() {"value":0}
  v51:bool = compare.ne(v41,v50)
  branch v51 b5(v36,v37,v38,v39,v40,v41,v42) b7(v36,v37,v38,v39,v40,v41,v42)
block b4(v43:readbuf,v44:mutbuf,v45:mutbuf,v46:u64,v47:u64,v48:u64)
  v79:u64 = call(v43,v45) {"function":"f11"}
  v80:u64 = const() {"value":26}
  v81:u64 = const() {"value":8386658421572968489}
  v82:u64 = const() {"value":8587348958965278835}
  v83:u64 = const() {"value":7021802503053535602}
  v84:u64 = const() {"value":10608}
  v85:u64 = call(v43,v45,v80,v81,v82,v83,v84) {"function":"f14"}
  jump b8(v43,v44,v45,v46,v47,v48,v79)
block b5(v52:readbuf,v53:mutbuf,v54:mutbuf,v55:u64,v56:u64,v57:u64,v58:u64)
  v66:u64 = call(v54) {"function":"f15"}
  jump b7(v52,v53,v54,v55,v56,v57,v58)
block b7(v67:readbuf,v68:mutbuf,v69:mutbuf,v70:u64,v71:u64,v72:u64,v73:u64)
  v74:u64 = const() {"value":11}
  v75:u64 = const() {"value":8386658421572968489}
  v76:u64 = const() {"value":2697331}
  v77:u64 = const() {"value":0}
  v78:u64 = call(v67,v69,v74,v75,v76,v77,v77) {"function":"f14"}
  jump b8(v67,v68,v69,v70,v71,v72,v73)
block b8(v86:readbuf,v87:mutbuf,v88:mutbuf,v89:u64,v90:u64,v91:u64,v92:u64)
  v93:u64 = const() {"value":7}
  v94:u64 = const() {"value":11392531555050784}
  v95:u64 = const() {"value":0}
  v96:u64 = call(v86,v88,v93,v94,v95,v95,v95) {"function":"f14"}
  v97:u64 = call(v86,v88) {"function":"f23"}
  v98:bool = compare.ne(v97,v95)
  branch v98 b9(v86,v87,v88,v89,v90,v91,v92) b11(v86,v87,v88,v89,v90,v91,v92)
block b9(v99:readbuf,v100:mutbuf,v101:mutbuf,v102:u64,v103:u64,v104:u64,v105:u64)
  v113:u64 = call(v101) {"function":"f15"}
  jump b11(v99,v100,v101,v102,v103,v104,v105)
block b11(v114:readbuf,v115:mutbuf,v116:mutbuf,v117:u64,v118:u64,v119:u64,v120:u64)
  v121:u64 = const() {"value":1}
  v122:u64 = const() {"value":41}
  v123:u64 = const() {"value":0}
  v124:u64 = call(v114,v116,v121,v122,v123,v123,v123) {"function":"f14"}
  v125:u64 = call(v115,v117,v121,v118,v119,v120,v123) {"function":"f17"}
  ret(v123)
end
fn f7(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":0}
  v5:u64 = const() {"value":1}
  v6:u64 = const() {"value":41}
  v7:u64 = call(v0,v2,v5,v6,v4,v4,v4) {"function":"f13"}
  v8:bool = compare.eq(v7,v5)
  branch v8 b1(v0,v1,v2) b3(v0,v1,v2,v3,v4)
block b1(v9:readbuf,v10:mutbuf,v11:mutbuf)
  v19:u64 = const() {"value":0}
  ret(v19)
block b3(v20:readbuf,v21:mutbuf,v22:mutbuf,v23:u64,v24:u64)
  v25:u64 = const() {"value":64}
  v26:bool = compare.lt(v24,v25)
  branch v26 b4(v20,v21,v22,v23,v24) b5(v20,v21,v22,v23,v24,v26)
block b4(v27:readbuf,v28:mutbuf,v29:mutbuf,v30:u64,v31:u64)
  v39:u64 = const() {"value":8}
  v40:usize = int.cast(v39) {"mode":"wrap"}
  v41:u64 = buffer.load.u64.le(v29,v40)
  v42:u64 = const() {"value":0}
  v43:bool = compare.eq(v41,v42)
  jump b5(v27,v28,v29,v30,v31,v43)
block b5(v33:readbuf,v34:mutbuf,v35:mutbuf,v36:u64,v37:u64,v38:bool)
  branch v38 b6(v33,v34,v35,v36,v37) b7(v33,v34,v35)
block b6(v44:readbuf,v45:mutbuf,v46:mutbuf,v47:u64,v48:u64)
  v54:u64 = call(v46,v47) {"function":"f21"}
  v55:u64 = call(v44,v46,v54) {"function":"f22"}
  v56:u64 = const() {"value":1}
  v57:bool = compare.eq(v47,v56)
  branch v57 b8(v44,v45,v46,v47,v48,v55) b9(v44,v45,v46,v47,v48,v55)
block b7(v49:readbuf,v50:mutbuf,v51:mutbuf)
  v124:u64 = call(v51) {"function":"f15"}
  v125:u64 = const() {"value":0}
  ret(v125)
block b8(v58:readbuf,v59:mutbuf,v60:mutbuf,v61:u64,v62:u64,v63:u64)
  v70:u64 = call(v59,v60,v63) {"function":"f16"}
  jump b13(v58,v59,v60,v61,v62)
block b9(v64:readbuf,v65:mutbuf,v66:mutbuf,v67:u64,v68:u64,v69:u64)
  v71:bool = compare.ne(v69,v68)
  branch v71 b10(v64,v65,v66,v67,v68) b13(v64,v65,v66,v67,v68)
block b10(v72:readbuf,v73:mutbuf,v74:mutbuf,v75:u64,v76:u64)
  v84:u64 = const() {"value":8}
  v85:u64 = const() {"value":4294967295}
  v86:usize = int.cast(v84) {"mode":"wrap"}
  _ = buffer.store.u64.le(v74,v86,v85)
  jump b13(v72,v73,v74,v75,v76)
block b13(v93:readbuf,v94:mutbuf,v95:mutbuf,v96:u64,v97:u64)
  v99:u64 = const() {"value":1}
  v100:u64 = const() {"value":58}
  v101:u64 = const() {"value":0}
  v102:u64 = call(v93,v95,v99,v100,v101,v101,v101) {"function":"f14"}
  v103:u64 = call(v93,v95) {"function":"f11"}
  v104:u64 = int.add.wrap(v97,v99)
  v105:u64 = const() {"value":41}
  v106:u64 = call(v93,v95,v99,v105,v101,v101,v101) {"function":"f13"}
  v107:bool = compare.eq(v106,v99)
  branch v107 b14(v93,v94,v95,v104) b15(v93,v94,v95,v96,v104)
block b14(v108:readbuf,v109:mutbuf,v110:mutbuf,v112:u64)
  ret(v112)
block b15(v114:readbuf,v115:mutbuf,v116:mutbuf,v117:u64,v118:u64)
  v120:u64 = const() {"value":1}
  v121:u64 = const() {"value":44}
  v122:u64 = const() {"value":0}
  v123:u64 = call(v114,v116,v120,v121,v122,v122,v122) {"function":"f14"}
  jump b3(v114,v115,v116,v117,v118)
end
fn f8(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:u64 = const() {"value":0}
  v4:u64 = const() {"value":1}
  v5:u64 = const() {"value":41}
  v6:u64 = call(v0,v2,v4,v5,v3,v3,v3) {"function":"f13"}
  v7:bool = compare.eq(v6,v4)
  branch v7 b1(v0,v1,v2) b3(v0,v1,v2,v3)
block b1(v8:readbuf,v9:mutbuf,v10:mutbuf)
  v16:u64 = const() {"value":0}
  ret(v16)
block b3(v17:readbuf,v18:mutbuf,v19:mutbuf,v20:u64)
  v21:u64 = const() {"value":64}
  v22:bool = compare.lt(v20,v21)
  branch v22 b4(v17,v18,v19,v20) b5(v17,v18,v19,v20,v22)
block b4(v23:readbuf,v24:mutbuf,v25:mutbuf,v26:u64)
  v33:u64 = const() {"value":8}
  v34:usize = int.cast(v33) {"mode":"wrap"}
  v35:u64 = buffer.load.u64.le(v25,v34)
  v36:u64 = const() {"value":0}
  v37:bool = compare.eq(v35,v36)
  jump b5(v23,v24,v25,v26,v37)
block b5(v28:readbuf,v29:mutbuf,v30:mutbuf,v31:u64,v32:bool)
  branch v32 b6(v28,v29,v30,v31) b7(v28,v29,v30)
block b6(v38:readbuf,v39:mutbuf,v40:mutbuf,v41:u64)
  v46:u64 = const() {"value":0}
  v47:u64 = call(v38,v40,v46) {"function":"f22"}
  v48:u64 = call(v39,v40,v47) {"function":"f16"}
  v49:u64 = const() {"value":1}
  v50:u64 = int.add.wrap(v41,v49)
  v51:u64 = const() {"value":41}
  v52:u64 = call(v38,v40,v49,v51,v46,v46,v46) {"function":"f13"}
  v53:bool = compare.eq(v52,v49)
  branch v53 b8(v38,v39,v40,v50) b9(v38,v39,v40,v50)
block b7(v42:readbuf,v43:mutbuf,v44:mutbuf)
  v66:u64 = call(v44) {"function":"f15"}
  v67:u64 = const() {"value":0}
  ret(v67)
block b8(v54:readbuf,v55:mutbuf,v56:mutbuf,v57:u64)
  ret(v57)
block b9(v58:readbuf,v59:mutbuf,v60:mutbuf,v61:u64)
  v62:u64 = const() {"value":1}
  v63:u64 = const() {"value":44}
  v64:u64 = const() {"value":0}
  v65:u64 = call(v58,v60,v62,v63,v64,v64,v64) {"function":"f14"}
  jump b3(v58,v59,v60,v61)
end
fn f9(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":5}
  v5:u64 = const() {"value":176772375922}
  v6:u64 = const() {"value":0}
  v7:u64 = call(v0,v2,v4,v5,v6,v6,v6) {"function":"f13"}
  v8:u64 = const() {"value":1}
  v9:bool = compare.eq(v7,v8)
  branch v9 b1(v0,v1,v2,v3) b2(v0,v1,v2,v3)
block b1(v10:readbuf,v11:mutbuf,v12:mutbuf,v13:u64)
  v18:u64 = const() {"value":3}
  v19:u64 = const() {"value":0}
  v20:u64 = call(v11,v13,v18,v19,v19,v19,v19) {"function":"f17"}
  jump b12(v10,v11,v12)
block b2(v14:readbuf,v15:mutbuf,v16:mutbuf,v17:u64)
  v21:u64 = const() {"value":4}
  v22:u64 = const() {"value":678716786}
  v23:u64 = const() {"value":0}
  v24:u64 = call(v14,v16,v21,v22,v23,v23,v23) {"function":"f13"}
  v25:u64 = const() {"value":1}
  v26:bool = compare.eq(v24,v25)
  branch v26 b3(v14,v15,v16,v17) b4(v14,v15,v16,v17)
block b3(v27:readbuf,v28:mutbuf,v29:mutbuf,v30:u64)
  v35:u64 = const() {"value":0}
  v36:u64 = call(v27,v29,v35) {"function":"f22"}
  v37:u64 = call(v28,v29,v36) {"function":"f16"}
  v38:u64 = const() {"value":1}
  v39:u64 = const() {"value":41}
  v40:u64 = call(v27,v29,v38,v39,v35,v35,v35) {"function":"f14"}
  v41:u64 = const() {"value":3}
  v42:u64 = call(v28,v30,v41,v35,v35,v35,v38) {"function":"f17"}
  jump b12(v27,v28,v29)
block b4(v31:readbuf,v32:mutbuf,v33:mutbuf,v34:u64)
  v43:u64 = const() {"value":5}
  v44:u64 = const() {"value":139325175146}
  v45:u64 = const() {"value":0}
  v46:u64 = call(v31,v33,v43,v44,v45,v45,v45) {"function":"f13"}
  v47:u64 = const() {"value":1}
  v48:bool = compare.eq(v46,v47)
  branch v48 b5(v31,v32,v33,v34) b6(v31,v32,v33,v34)
block b5(v49:readbuf,v50:mutbuf,v51:mutbuf,v52:u64)
  v57:u64 = call(v49,v51) {"function":"f23"}
  v58:u64 = const() {"value":1}
  v59:u64 = const() {"value":40}
  v60:u64 = const() {"value":0}
  v61:u64 = call(v49,v51,v58,v59,v60,v60,v60) {"function":"f14"}
  v62:u64 = call(v49,v50,v51) {"function":"f8"}
  v63:u64 = const() {"value":4}
  v64:u64 = call(v50,v52,v63,v57,v60,v60,v62) {"function":"f17"}
  jump b12(v49,v50,v51)
block b6(v53:readbuf,v54:mutbuf,v55:mutbuf,v56:u64)
  v65:u64 = const() {"value":7}
  v66:u64 = const() {"value":9121975517672034}
  v67:u64 = const() {"value":0}
  v68:u64 = call(v53,v55,v65,v66,v67,v67,v67) {"function":"f13"}
  v69:u64 = const() {"value":1}
  v70:bool = compare.eq(v68,v69)
  branch v70 b7(v53,v54,v55,v56) b8(v53,v54,v55,v56)
block b7(v71:readbuf,v72:mutbuf,v73:mutbuf,v74:u64)
  v79:u64 = const() {"value":0}
  v80:u64 = call(v71,v73,v79) {"function":"f22"}
  v81:u64 = call(v72,v73,v80) {"function":"f16"}
  v82:u64 = const() {"value":1}
  v83:u64 = const() {"value":32}
  v84:u64 = call(v71,v73,v82,v83,v79,v79,v79) {"function":"f14"}
  v85:u64 = call(v71,v73) {"function":"f23"}
  v86:u64 = const() {"value":40}
  v87:u64 = call(v71,v73,v82,v86,v79,v79,v79) {"function":"f14"}
  v88:u64 = call(v71,v72,v73) {"function":"f8"}
  v89:u64 = call(v71,v73,v82,v83,v79,v79,v79) {"function":"f14"}
  v90:u64 = call(v71,v73) {"function":"f23"}
  v91:u64 = call(v71,v73,v82,v86,v79,v79,v79) {"function":"f14"}
  v92:u64 = call(v71,v72,v73) {"function":"f8"}
  v93:u64 = const() {"value":5}
  v94:u64 = int.add.wrap(v88,v92)
  v95:u64 = int.add.wrap(v94,v82)
  v96:u64 = call(v72,v74,v93,v85,v90,v88,v95) {"function":"f17"}
  jump b12(v71,v72,v73)
block b8(v75:readbuf,v76:mutbuf,v77:mutbuf,v78:u64)
  v97:u64 = call(v75,v76,v77,v78) {"function":"f10"}
  jump b12(v75,v76,v77)
block b12(v110:readbuf,v111:mutbuf,v112:mutbuf)
  v114:u64 = const() {"value":0}
  ret(v114)
end
fn f10(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf,v3:u64)
  v4:u64 = const() {"value":0}
  v5:u64 = const() {"value":1}
  v6:u64 = const() {"value":95}
  v7:u64 = call(v0,v2,v5,v6,v4,v4,v4) {"function":"f13"}
  v8:bool = compare.eq(v7,v4)
  branch v8 b1(v0,v1,v2,v3) b3(v0,v1,v2,v3,v4,v4)
block b1(v9:readbuf,v10:mutbuf,v11:mutbuf,v12:u64)
  v21:u64 = const() {"value":1}
  v22:u64 = call(v9,v11,v21) {"function":"f22"}
  v23:u64 = const() {"value":58}
  v24:u64 = const() {"value":0}
  v25:u64 = call(v9,v11,v21,v23,v24,v24,v24) {"function":"f14"}
  v26:u64 = call(v9,v11) {"function":"f11"}
  jump b3(v9,v10,v11,v12,v22,v26)
block b3(v27:readbuf,v28:mutbuf,v29:mutbuf,v30:u64,v31:u64,v32:u64)
  v33:u64 = const() {"value":3}
  v34:u64 = const() {"value":2112800}
  v35:u64 = const() {"value":0}
  v36:u64 = call(v27,v29,v33,v34,v35,v35,v35) {"function":"f14"}
  v37:u64 = call(v27,v29) {"function":"f26"}
  v38:u64 = call(v27,v28,v29) {"function":"f8"}
  v39:u64 = const() {"value":6}
  v40:bool = compare.eq(v37,v39)
  branch v40 b4(v27,v28,v29,v30,v31,v32,v37,v38,v35) b5(v27,v28,v29,v30,v31,v32,v37,v38,v35)
block b4(v41:readbuf,v42:mutbuf,v43:mutbuf,v44:u64,v45:u64,v46:u64,v47:u64,v48:u64,v49:u64)
  v59:u64 = const() {"value":10}
  v60:u64 = const() {"value":7310868735955467040}
  v61:u64 = const() {"value":14882}
  v62:u64 = const() {"value":0}
  v63:u64 = call(v41,v43,v59,v60,v61,v62,v62) {"function":"f14"}
  v64:u64 = const() {"value":4}
  v65:u64 = const() {"value":1702195828}
  v66:u64 = call(v41,v43,v64,v65,v62,v62,v62) {"function":"f13"}
  v67:u64 = const() {"value":1}
  v68:bool = compare.eq(v66,v67)
  branch v68 b6(v41,v42,v43,v44,v45,v46,v47,v48) b7(v41,v42,v43,v44,v45,v46,v47,v48,v49)
block b5(v50:readbuf,v51:mutbuf,v52:mutbuf,v53:u64,v54:u64,v55:u64,v56:u64,v57:u64,v58:u64)
  v134:u64 = const() {"value":7}
  v135:bool = compare.eq(v56,v134)
  branch v135 b12(v50,v51,v52,v53,v54,v55,v56,v57,v58) b13(v50,v51,v52,v53,v54,v55,v56,v57,v58)
block b6(v69:readbuf,v70:mutbuf,v71:mutbuf,v72:u64,v73:u64,v74:u64,v75:u64,v76:u64)
  v87:u64 = const() {"value":1}
  jump b11(v69,v70,v71,v72,v73,v74,v75,v76,v87)
block b7(v78:readbuf,v79:mutbuf,v80:mutbuf,v81:u64,v82:u64,v83:u64,v84:u64,v85:u64,v86:u64)
  v88:u64 = const() {"value":5}
  v89:u64 = const() {"value":435728179558}
  v90:u64 = const() {"value":0}
  v91:u64 = call(v78,v80,v88,v89,v90,v90,v90) {"function":"f13"}
  v92:bool = compare.eq(v91,v90)
  branch v92 b8(v78,v79,v80,v81,v82,v83,v84,v85) b11(v78,v79,v80,v81,v82,v83,v84,v85,v86)
block b8(v93:readbuf,v94:mutbuf,v95:mutbuf,v96:u64,v97:u64,v98:u64,v99:u64,v100:u64)
  v111:u64 = call(v93,v95) {"function":"f12"}
  jump b11(v93,v94,v95,v96,v97,v98,v99,v100,v111)
block b11(v121:readbuf,v122:mutbuf,v123:mutbuf,v124:u64,v125:u64,v126:u64,v127:u64,v128:u64,v129:u64)
  v130:u64 = const() {"value":1}
  v131:u64 = const() {"value":125}
  v132:u64 = const() {"value":0}
  v133:u64 = call(v121,v123,v130,v131,v132,v132,v132) {"function":"f14"}
  jump b18(v121,v122,v123,v124,v125,v126,v127,v128,v129)
block b12(v136:readbuf,v137:mutbuf,v138:mutbuf,v139:u64,v140:u64,v141:u64,v142:u64,v143:u64,v144:u64)
  v154:u64 = const() {"value":16}
  v155:u64 = const() {"value":2478497599672449824}
  v156:u64 = const() {"value":9016892967783703098}
  v157:u64 = const() {"value":0}
  v158:u64 = call(v136,v138,v154,v155,v156,v157,v157) {"function":"f14"}
  jump b18(v136,v137,v138,v139,v140,v141,v142,v143,v144)
block b13(v145:readbuf,v146:mutbuf,v147:mutbuf,v148:u64,v149:u64,v150:u64,v151:u64,v152:u64,v153:u64)
  v159:u64 = const() {"value":13}
  v160:bool = compare.eq(v151,v159)
  branch v160 b14(v145,v146,v147,v148,v149,v150,v151,v152) b18(v145,v146,v147,v148,v149,v150,v151,v152,v153)
block b14(v161:readbuf,v162:mutbuf,v163:mutbuf,v164:u64,v165:u64,v166:u64,v167:u64,v168:u64)
  v179:u64 = const() {"value":15}
  v180:u64 = const() {"value":8386668381597760288}
  v181:u64 = const() {"value":28748080705597289}
  v182:u64 = const() {"value":0}
  v183:u64 = call(v161,v163,v179,v180,v181,v182,v182) {"function":"f14"}
  v184:u64 = call(v161,v163) {"function":"f12"}
  v185:u64 = const() {"value":2}
  v186:u64 = const() {"value":32034}
  v187:u64 = call(v161,v163,v185,v186,v182,v182,v182) {"function":"f14"}
  jump b18(v161,v162,v163,v164,v165,v166,v167,v168,v184)
block b18(v206:readbuf,v207:mutbuf,v208:mutbuf,v209:u64,v210:u64,v211:u64,v212:u64,v213:u64,v214:u64)
  v215:u64 = call(v207,v209,v212,v210,v214,v211,v213) {"function":"f17"}
  v216:u64 = const() {"value":0}
  ret(v216)
end
fn f11(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":7}
  v3:u64 = const() {"value":28839513075836274}
  v4:u64 = const() {"value":0}
  v5:u64 = call(v0,v1,v2,v3,v4,v4,v4) {"function":"f13"}
  v6:u64 = const() {"value":1}
  v7:bool = compare.eq(v5,v6)
  branch v7 b1(v0,v1) b2(v0,v1)
block b1(v8:readbuf,v9:mutbuf)
  v12:u64 = const() {"value":128}
  ret(v12)
block b2(v10:readbuf,v11:mutbuf)
  v13:u64 = const() {"value":6}
  v14:u64 = const() {"value":112654349006189}
  v15:u64 = const() {"value":0}
  v16:u64 = call(v10,v11,v13,v14,v15,v15,v15) {"function":"f13"}
  v17:u64 = const() {"value":1}
  v18:bool = compare.eq(v16,v17)
  branch v18 b3(v10,v11) b4(v10,v11)
block b3(v19:readbuf,v20:mutbuf)
  v23:u64 = const() {"value":128}
  ret(v23)
block b4(v21:readbuf,v22:mutbuf)
  v24:u64 = const() {"value":5}
  v25:u64 = const() {"value":435845428085}
  v26:u64 = const() {"value":0}
  v27:u64 = call(v21,v22,v24,v25,v26,v26,v26) {"function":"f13"}
  v28:u64 = const() {"value":1}
  v29:bool = compare.eq(v27,v28)
  branch v29 b5(v21,v22) b6(v21,v22)
block b5(v30:readbuf,v31:mutbuf)
  v34:u64 = const() {"value":64}
  ret(v34)
block b6(v32:readbuf,v33:mutbuf)
  v35:u64 = const() {"value":3}
  v36:u64 = const() {"value":3421813}
  v37:u64 = const() {"value":0}
  v38:u64 = call(v32,v33,v35,v36,v37,v37,v37) {"function":"f13"}
  v39:u64 = const() {"value":1}
  v40:bool = compare.eq(v38,v39)
  branch v40 b7(v32,v33) b8(v32,v33)
block b7(v41:readbuf,v42:mutbuf)
  v45:u64 = const() {"value":64}
  ret(v45)
block b8(v43:readbuf,v44:mutbuf)
  v46:u64 = const() {"value":3}
  v47:u64 = const() {"value":3289973}
  v48:u64 = const() {"value":0}
  v49:u64 = call(v43,v44,v46,v47,v48,v48,v48) {"function":"f13"}
  v50:u64 = const() {"value":1}
  v51:bool = compare.eq(v49,v50)
  branch v51 b9(v43,v44) b10(v43,v44)
block b9(v52:readbuf,v53:mutbuf)
  v56:u64 = const() {"value":32}
  ret(v56)
block b10(v54:readbuf,v55:mutbuf)
  v57:u64 = const() {"value":2}
  v58:u64 = const() {"value":14453}
  v59:u64 = const() {"value":0}
  v60:u64 = call(v54,v55,v57,v58,v59,v59,v59) {"function":"f13"}
  v61:u64 = const() {"value":1}
  v62:bool = compare.eq(v60,v61)
  branch v62 b11(v54,v55) b12(v54,v55)
block b11(v63:readbuf,v64:mutbuf)
  v67:u64 = const() {"value":8}
  ret(v67)
block b12(v65:readbuf,v66:mutbuf)
  v68:u64 = const() {"value":4}
  v69:u64 = const() {"value":1819242338}
  v70:u64 = const() {"value":0}
  v71:u64 = call(v65,v66,v68,v69,v70,v70,v70) {"function":"f13"}
  v72:u64 = const() {"value":1}
  v73:bool = compare.eq(v71,v72)
  branch v73 b13(v65,v66) b14(v65,v66)
block b13(v74:readbuf,v75:mutbuf)
  v78:u64 = const() {"value":1}
  ret(v78)
block b14(v76:readbuf,v77:mutbuf)
  v79:u64 = call(v77) {"function":"f15"}
  v80:u64 = const() {"value":0}
  ret(v80)
end
fn f12(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  v3:usize = int.cast(v2) {"mode":"wrap"}
  v4:u64 = buffer.load.u64.le(v1,v3)
  jump b1(v0,v1,v4,v4,v2)
block b1(v5:readbuf,v6:mutbuf,v7:u64,v8:u64,v9:u64)
  v10:usize = buffer.len(v5)
  v11:u64 = int.cast(v10) {"mode":"wrap"}
  v12:bool = compare.lt(v8,v11)
  branch v12 b2(v5,v6,v7,v8,v9) b3(v5,v6)
block b2(v13:readbuf,v14:mutbuf,v15:u64,v16:u64,v17:u64)
  v23:usize = int.cast(v16) {"mode":"wrap"}
  v24:u8 = buffer.load(v13,v23)
  v25:u64 = int.cast(v24) {"mode":"wrap"}
  v26:u64 = const() {"value":48}
  v27:bool = compare.lt(v25,v26)
  v28:u64 = const() {"value":57}
  v29:bool = compare.gt(v25,v28)
  v30:bool = bool.or(v27,v29)
  branch v30 b4(v13,v14,v15,v16,v17) b5(v13,v14,v15,v16,v17,v25)
block b3(v18:readbuf,v19:mutbuf)
  v98:u64 = call(v19) {"function":"f15"}
  v99:u64 = const() {"value":0}
  ret(v99)
block b4(v31:readbuf,v32:mutbuf,v33:u64,v34:u64,v35:u64)
  v43:bool = compare.eq(v34,v33)
  branch v43 b6(v31,v32,v34,v35) b8(v31,v32,v34,v35)
block b5(v37:readbuf,v38:mutbuf,v39:u64,v40:u64,v41:u64,v42:u64)
  v65:u64 = const() {"value":1844674407370955161}
  v66:bool = compare.gt(v41,v65)
  v67:bool = compare.eq(v41,v65)
  v68:u64 = const() {"value":53}
  v69:bool = compare.gt(v42,v68)
  v70:bool = bool.and(v67,v69)
  v71:bool = bool.or(v66,v70)
  v72:bool = compare.ne(v40,v39)
  v73:u64 = const() {"value":0}
  v74:bool = compare.eq(v41,v73)
  v75:bool = bool.and(v72,v74)
  v76:bool = bool.or(v71,v75)
  branch v76 b9(v37,v38) b10(v37,v38,v39,v40,v41,v42)
block b6(v44:readbuf,v45:mutbuf,v47:u64,v48:u64)
  v56:u64 = call(v45) {"function":"f15"}
  jump b8(v44,v45,v47,v48)
block b8(v57:readbuf,v58:mutbuf,v60:u64,v61:u64)
  v63:u64 = const() {"value":0}
  v64:usize = int.cast(v63) {"mode":"wrap"}
  _ = buffer.store.u64.le(v58,v64,v60)
  ret(v61)
block b9(v77:readbuf,v78:mutbuf)
  v89:u64 = call(v78) {"function":"f15"}
  v90:u64 = const() {"value":0}
  ret(v90)
block b10(v83:readbuf,v84:mutbuf,v85:u64,v86:u64,v87:u64,v88:u64)
  v91:u64 = const() {"value":10}
  v92:u64 = int.mul.wrap(v87,v91)
  v93:u64 = const() {"value":48}
  v94:u64 = int.sub.wrap(v88,v93)
  v95:u64 = int.add.wrap(v92,v94)
  v96:u64 = const() {"value":1}
  v97:u64 = int.add.wrap(v86,v96)
  jump b1(v83,v84,v85,v97,v95)
end
fn f13(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64)
  v7:u64 = const() {"value":0}
  v8:usize = int.cast(v7) {"mode":"wrap"}
  v9:u64 = buffer.load.u64.le(v1,v8)
  v10:usize = buffer.len(v0)
  v11:u64 = int.cast(v10) {"mode":"wrap"}
  v12:u64 = int.sub.wrap(v11,v9)
  v13:bool = compare.gt(v2,v12)
  branch v13 b1(v0,v1) b2(v0,v1,v2,v3,v4,v5,v6,v9)
block b1(v14:readbuf,v15:mutbuf)
  v30:u64 = const() {"value":0}
  ret(v30)
block b2(v22:readbuf,v23:mutbuf,v24:u64,v25:u64,v26:u64,v27:u64,v28:u64,v29:u64)
  v31:u64 = const() {"value":0}
  jump b3(v22,v23,v24,v26,v27,v28,v29,v31,v25)
block b3(v32:readbuf,v33:mutbuf,v34:u64,v36:u64,v37:u64,v38:u64,v39:u64,v40:u64,v41:u64)
  v42:bool = compare.lt(v40,v34)
  branch v42 b4(v32,v33,v34,v36,v37,v38,v39,v40,v41) b5(v32,v33,v34,v39)
block b4(v43:readbuf,v44:mutbuf,v45:u64,v47:u64,v48:u64,v49:u64,v50:u64,v51:u64,v52:u64)
  v63:u64 = const() {"value":8}
  v64:bool = compare.eq(v51,v63)
  v65:u64 = select(v64,v47,v52)
  v66:u64 = const() {"value":16}
  v67:bool = compare.eq(v51,v66)
  v68:u64 = select(v67,v48,v65)
  v69:u64 = const() {"value":24}
  v70:bool = compare.eq(v51,v69)
  v71:u64 = select(v70,v49,v68)
  v72:u64 = int.add.wrap(v50,v51)
  v73:usize = int.cast(v72) {"mode":"wrap"}
  v74:u8 = buffer.load(v43,v73)
  v75:u64 = int.cast(v74) {"mode":"wrap"}
  v76:u64 = const() {"value":255}
  v77:u64 = bit.and(v71,v76)
  v78:bool = compare.ne(v75,v77)
  branch v78 b6(v43,v44) b7(v43,v44,v45,v47,v48,v49,v50,v51,v71)
block b5(v53:readbuf,v54:mutbuf,v55:u64,v60:u64)
  v104:u64 = const() {"value":0}
  v105:u64 = int.add.wrap(v60,v55)
  v106:usize = int.cast(v104) {"mode":"wrap"}
  _ = buffer.store.u64.le(v54,v106,v105)
  v107:u64 = const() {"value":1}
  ret(v107)
block b6(v79:readbuf,v80:mutbuf)
  v99:u64 = const() {"value":0}
  ret(v99)
block b7(v89:readbuf,v90:mutbuf,v91:u64,v93:u64,v94:u64,v95:u64,v96:u64,v97:u64,v98:u64)
  v100:u64 = const() {"value":8}
  v101:u64 = int.shr.checked(v98,v100)
  v102:u64 = const() {"value":1}
  v103:u64 = int.add.wrap(v97,v102)
  jump b3(v89,v90,v91,v93,v94,v95,v96,v103,v101)
end
fn f14(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64)
  v7:u64 = call(v0,v1,v2,v3,v4,v5,v6) {"function":"f13"}
  v8:u64 = const() {"value":0}
  v9:bool = compare.eq(v7,v8)
  branch v9 b1(v0,v1) b3(v0,v1)
block b1(v10:readbuf,v11:mutbuf)
  v24:u64 = call(v11) {"function":"f15"}
  jump b3(v10,v11)
block b3(v25:readbuf,v26:mutbuf)
  v32:u64 = const() {"value":0}
  ret(v32)
end
fn f15(v0:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf)
  v1:u64 = const() {"value":8}
  v2:usize = int.cast(v1) {"mode":"wrap"}
  v3:u64 = buffer.load.u64.le(v0,v2)
  v4:u64 = const() {"value":0}
  v5:bool = compare.eq(v3,v4)
  branch v5 b1(v0) b3(v0)
block b1(v6:mutbuf)
  v8:u64 = const() {"value":8}
  v9:u64 = const() {"value":4294967295}
  v10:usize = int.cast(v8) {"mode":"wrap"}
  _ = buffer.store.u64.le(v6,v10,v9)
  jump b3(v6)
block b3(v11:mutbuf)
  v12:u64 = const() {"value":0}
  ret(v12)
end
fn f16(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":16}
  v4:usize = int.cast(v3) {"mode":"wrap"}
  v5:u64 = buffer.load.u64.le(v1,v4)
  v6:usize = buffer.len(v0)
  v7:u64 = int.cast(v6) {"mode":"wrap"}
  v8:u64 = int.sub.wrap(v7,v5)
  v9:u64 = const() {"value":8}
  v10:bool = compare.lt(v8,v9)
  branch v10 b1(v0,v1) b2(v0,v1,v2,v5)
block b1(v11:mutbuf,v12:mutbuf)
  v19:u64 = const() {"value":8}
  v20:u64 = const() {"value":4294967294}
  v21:usize = int.cast(v19) {"mode":"wrap"}
  _ = buffer.store.u64.le(v12,v21,v20)
  v22:u64 = const() {"value":0}
  ret(v22)
block b2(v15:mutbuf,v16:mutbuf,v17:u64,v18:u64)
  v23:usize = int.cast(v18) {"mode":"wrap"}
  _ = buffer.store.u64.le(v15,v23,v17)
  v24:u64 = const() {"value":16}
  v25:u64 = const() {"value":8}
  v26:u64 = int.add.wrap(v18,v25)
  v27:usize = int.cast(v24) {"mode":"wrap"}
  _ = buffer.store.u64.le(v16,v27,v26)
  v28:u64 = const() {"value":0}
  ret(v28)
end
fn f17(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64)
  v7:usize = int.cast(v1) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v7,v2)
  v8:u64 = const() {"value":8}
  v9:u64 = int.add.wrap(v1,v8)
  v10:usize = int.cast(v9) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v10,v3)
  v11:u64 = const() {"value":16}
  v12:u64 = int.add.wrap(v1,v11)
  v13:usize = int.cast(v12) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v13,v4)
  v14:u64 = const() {"value":24}
  v15:u64 = int.add.wrap(v1,v14)
  v16:usize = int.cast(v15) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v16,v5)
  v17:u64 = const() {"value":32}
  v18:u64 = int.add.wrap(v1,v17)
  v19:usize = int.cast(v18) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v19,v6)
  v20:u64 = const() {"value":0}
  ret(v20)
end
fn f18(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":0}
  v3:usize = int.cast(v2) {"mode":"wrap"}
  v4:u64 = buffer.load.u64.le(v1,v3)
  jump b1(v0,v1,v4,v4)
block b1(v5:readbuf,v6:mutbuf,v7:u64,v8:u64)
  v9:usize = buffer.len(v5)
  v10:u64 = int.cast(v9) {"mode":"wrap"}
  v11:bool = compare.lt(v8,v10)
  branch v11 b2(v5,v6,v7,v8) b3(v5,v6)
block b2(v12:readbuf,v13:mutbuf,v14:u64,v15:u64)
  v20:usize = int.cast(v15) {"mode":"wrap"}
  v21:u8 = buffer.load(v12,v20)
  v22:u64 = int.cast(v21) {"mode":"wrap"}
  v23:u64 = const() {"value":65}
  v24:bool = compare.lt(v22,v23)
  v25:u64 = const() {"value":90}
  v26:bool = compare.gt(v22,v25)
  v27:bool = bool.or(v24,v26)
  v28:u64 = const() {"value":97}
  v29:bool = compare.lt(v22,v28)
  v30:u64 = const() {"value":122}
  v31:bool = compare.gt(v22,v30)
  v32:bool = bool.or(v29,v31)
  v33:bool = bool.and(v27,v32)
  v34:bool = compare.eq(v15,v14)
  v35:u64 = const() {"value":95}
  v36:bool = compare.ne(v22,v35)
  v37:u64 = const() {"value":48}
  v38:bool = compare.lt(v22,v37)
  v39:u64 = const() {"value":57}
  v40:bool = compare.gt(v22,v39)
  v41:bool = bool.or(v38,v40)
  v42:bool = bool.and(v36,v41)
  v43:bool = bool.or(v34,v42)
  v44:bool = bool.and(v33,v43)
  branch v44 b4(v12,v13,v14,v15) b5(v12,v13,v14,v15)
block b3(v16:readbuf,v17:mutbuf)
  v92:u64 = call(v17) {"function":"f15"}
  v93:u64 = const() {"value":0}
  ret(v93)
block b4(v45:readbuf,v46:mutbuf,v47:u64,v48:u64)
  v55:bool = compare.eq(v48,v47)
  branch v55 b6(v45,v46,v47,v48) b8(v45,v46,v47,v48)
block b5(v50:readbuf,v51:mutbuf,v52:u64,v53:u64)
  v75:u64 = int.sub.wrap(v53,v52)
  v76:u64 = const() {"value":63}
  v77:bool = compare.ge(v75,v76)
  branch v77 b9(v50,v51) b10(v50,v51,v52,v53)
block b6(v56:readbuf,v57:mutbuf,v58:u64,v59:u64)
  v66:u64 = call(v57) {"function":"f15"}
  jump b8(v56,v57,v58,v59)
block b8(v67:readbuf,v68:mutbuf,v69:u64,v70:u64)
  v72:u64 = const() {"value":0}
  v73:usize = int.cast(v72) {"mode":"wrap"}
  _ = buffer.store.u64.le(v68,v73,v70)
  v74:u64 = int.sub.wrap(v70,v69)
  ret(v74)
block b9(v78:readbuf,v79:mutbuf)
  v88:u64 = call(v79) {"function":"f15"}
  v89:u64 = const() {"value":0}
  ret(v89)
block b10(v83:readbuf,v84:mutbuf,v85:u64,v86:u64)
  v90:u64 = const() {"value":1}
  v91:u64 = int.add.wrap(v86,v90)
  jump b1(v83,v84,v85,v91)
end
fn f19(v0:readbuf,v1:u64,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64,v3:u64)
  v4:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4)
block b1(v5:readbuf,v6:u64,v7:u64,v8:u64,v9:u64)
  v10:bool = compare.lt(v9,v8)
  branch v10 b2(v5,v6,v7,v8,v9) b3(v5)
block b2(v11:readbuf,v12:u64,v13:u64,v14:u64,v15:u64)
  v21:u64 = int.add.wrap(v12,v15)
  v22:usize = int.cast(v21) {"mode":"wrap"}
  v23:u8 = buffer.load(v11,v22)
  v24:u64 = int.cast(v23) {"mode":"wrap"}
  v25:u64 = int.add.wrap(v13,v15)
  v26:usize = int.cast(v25) {"mode":"wrap"}
  v27:u8 = buffer.load(v11,v26)
  v28:u64 = int.cast(v27) {"mode":"wrap"}
  v29:bool = compare.ne(v24,v28)
  branch v29 b4(v11) b5(v11,v12,v13,v14,v15)
block b3(v16:readbuf)
  v43:u64 = const() {"value":1}
  ret(v43)
block b4(v30:readbuf)
  v40:u64 = const() {"value":0}
  ret(v40)
block b5(v35:readbuf,v36:u64,v37:u64,v38:u64,v39:u64)
  v41:u64 = const() {"value":1}
  v42:u64 = int.add.wrap(v39,v41)
  jump b1(v35,v36,v37,v38,v42)
end
fn f20(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":0}
  v6:usize = int.cast(v5) {"mode":"wrap"}
  v7:u64 = buffer.load.u64.le(v1,v6)
  v8:u64 = call(v0,v1) {"function":"f18"}
  v9:bool = compare.eq(v8,v5)
  branch v9 b1(v0,v1) b2(v0,v1,v2,v3,v4,v7,v8)
block b1(v10:readbuf,v11:mutbuf)
  v24:u64 = const() {"value":0}
  ret(v24)
block b2(v17:readbuf,v18:mutbuf,v19:u64,v20:u64,v21:u64,v22:u64,v23:u64)
  v25:usize = int.cast(v19) {"mode":"wrap"}
  v26:u64 = buffer.load.u64.le(v18,v25)
  v27:u64 = const() {"value":0}
  jump b3(v17,v18,v19,v20,v21,v22,v23,v26,v27)
block b3(v28:readbuf,v29:mutbuf,v30:u64,v31:u64,v32:u64,v33:u64,v34:u64,v35:u64,v36:u64)
  v37:bool = compare.lt(v36,v35)
  branch v37 b4(v28,v29,v30,v31,v32,v33,v34,v35,v36) b5(v28,v29,v30,v31,v32,v33,v34,v35)
block b4(v38:readbuf,v39:mutbuf,v40:u64,v41:u64,v42:u64,v43:u64,v44:u64,v45:u64,v46:u64)
  v56:u64 = const() {"value":8}
  v57:u64 = int.add.wrap(v40,v56)
  v58:u64 = const() {"value":16}
  v59:u64 = int.mul.wrap(v46,v58)
  v60:u64 = int.add.wrap(v57,v59)
  v61:u64 = int.add.wrap(v60,v56)
  v62:usize = int.cast(v61) {"mode":"wrap"}
  v63:u64 = buffer.load.u64.le(v39,v62)
  v64:bool = compare.eq(v63,v44)
  branch v64 b6(v38,v39,v40,v41,v42,v43,v44,v45,v46,v60) b7(v38,v39,v40,v41,v42,v43,v44,v45,v46,v64)
block b5(v47:readbuf,v48:mutbuf,v49:u64,v50:u64,v51:u64,v52:u64,v53:u64,v54:u64)
  v147:u64 = const() {"value":0}
  v148:bool = compare.eq(v51,v147)
  v149:bool = compare.ge(v54,v50)
  v150:bool = bool.or(v148,v149)
  branch v150 b13(v47,v48) b14(v47,v48,v49,v52,v53,v54)
block b6(v65:readbuf,v66:mutbuf,v67:u64,v68:u64,v69:u64,v70:u64,v71:u64,v72:u64,v73:u64,v74:u64)
  v87:usize = int.cast(v74) {"mode":"wrap"}
  v88:u64 = buffer.load.u64.le(v66,v87)
  v89:u64 = call(v65,v70,v88,v71) {"function":"f19"}
  v90:u64 = const() {"value":0}
  v91:bool = compare.ne(v89,v90)
  jump b7(v65,v66,v67,v68,v69,v70,v71,v72,v73,v91)
block b7(v76:readbuf,v77:mutbuf,v78:u64,v79:u64,v80:u64,v81:u64,v82:u64,v83:u64,v84:u64,v86:bool)
  branch v86 b8(v76,v77,v80,v84) b9(v76,v77,v78,v79,v80,v81,v82,v83,v84)
block b8(v92:readbuf,v93:mutbuf,v96:u64,v100:u64)
  v112:u64 = const() {"value":1}
  v113:bool = compare.eq(v96,v112)
  branch v113 b10(v92,v93,v100) b12(v92,v93,v100)
block b9(v102:readbuf,v103:mutbuf,v104:u64,v105:u64,v106:u64,v107:u64,v108:u64,v109:u64,v110:u64)
  v145:u64 = const() {"value":1}
  v146:u64 = int.add.wrap(v110,v145)
  jump b3(v102,v103,v104,v105,v106,v107,v108,v109,v146)
block b10(v114:readbuf,v115:mutbuf,v122:u64)
  v134:u64 = call(v115) {"function":"f15"}
  jump b12(v114,v115,v122)
block b12(v135:readbuf,v136:mutbuf,v143:u64)
  ret(v143)
block b13(v151:readbuf,v152:mutbuf)
  v169:u64 = call(v152) {"function":"f15"}
  v170:u64 = const() {"value":0}
  ret(v170)
block b14(v160:readbuf,v161:mutbuf,v162:u64,v165:u64,v166:u64,v167:u64)
  v171:u64 = const() {"value":1}
  v172:u64 = int.add.wrap(v167,v171)
  v173:usize = int.cast(v162) {"mode":"wrap"}
  _ = buffer.store.u64.le(v161,v173,v172)
  v174:u64 = const() {"value":8}
  v175:u64 = int.add.wrap(v162,v174)
  v176:u64 = const() {"value":16}
  v177:u64 = int.mul.wrap(v167,v176)
  v178:u64 = int.add.wrap(v175,v177)
  v179:usize = int.cast(v178) {"mode":"wrap"}
  _ = buffer.store.u64.le(v161,v179,v165)
  v180:u64 = int.add.wrap(v162,v176)
  v181:u64 = int.add.wrap(v180,v177)
  v182:usize = int.cast(v181) {"mode":"wrap"}
  _ = buffer.store.u64.le(v161,v182,v166)
  ret(v167)
end
fn f21(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":1}
  v3:bool = compare.eq(v1,v2)
  branch v3 b1(v0) b2(v0,v3)
block b1(v4:mutbuf)
  v10:u64 = const() {"value":32}
  v11:usize = int.cast(v10) {"mode":"wrap"}
  v12:u64 = buffer.load.u64.le(v4,v11)
  v13:u64 = const() {"value":1}
  v14:bool = compare.eq(v12,v13)
  jump b2(v4,v14)
block b2(v7:mutbuf,v9:bool)
  v15:u64 = const() {"value":0}
  v16:u64 = const() {"value":1}
  v17:u64 = select(v9,v15,v16)
  ret(v17)
end
fn f22(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":24}
  v4:usize = int.cast(v3) {"mode":"wrap"}
  v5:u64 = buffer.load.u64.le(v1,v4)
  v6:u64 = const() {"value":0}
  v7:bool = compare.eq(v5,v6)
  branch v7 b1(v0,v1,v2) b2(v0,v1,v2)
block b1(v8:readbuf,v9:mutbuf,v10:u64)
  v14:u64 = const() {"value":0}
  v15:usize = int.cast(v14) {"mode":"wrap"}
  v16:u64 = buffer.load.u64.le(v9,v15)
  v17:u64 = const() {"value":1}
  v18:u64 = int.add.wrap(v16,v17)
  v19:usize = buffer.len(v8)
  v20:u64 = int.cast(v19) {"mode":"wrap"}
  v21:bool = compare.ge(v18,v20)
  branch v21 b3(v8,v9) b4(v8,v9,v10,v16)
block b2(v11:readbuf,v12:mutbuf,v13:u64)
  v170:u64 = const() {"value":8192}
  v171:u64 = const() {"value":1024}
  v172:u64 = call(v11,v12,v170,v171,v13) {"function":"f20"}
  ret(v172)
block b3(v22:readbuf,v23:mutbuf)
  v30:u64 = call(v23) {"function":"f15"}
  v31:u64 = const() {"value":0}
  ret(v31)
block b4(v26:readbuf,v27:mutbuf,v28:u64,v29:u64)
  v32:u64 = const() {"value":1}
  v33:u64 = int.add.wrap(v29,v32)
  v34:usize = int.cast(v33) {"mode":"wrap"}
  v35:u8 = buffer.load(v26,v34)
  v36:u64 = int.cast(v35) {"mode":"wrap"}
  v37:u64 = const() {"value":40}
  v38:usize = int.cast(v37) {"mode":"wrap"}
  v39:u64 = buffer.load.u64.le(v27,v38)
  v40:usize = int.cast(v29) {"mode":"wrap"}
  v41:u8 = buffer.load(v26,v40)
  v42:u64 = int.cast(v41) {"mode":"wrap"}
  v43:u64 = const() {"value":118}
  v44:bool = compare.eq(v42,v43)
  branch v44 b5(v26,v27,v28,v36,v39) b6(v26,v27,v28,v36,v39,v44)
block b5(v45:readbuf,v46:mutbuf,v47:u64,v49:u64,v50:u64)
  v59:u64 = const() {"value":48}
  v60:bool = compare.ge(v49,v59)
  jump b6(v45,v46,v47,v49,v50,v60)
block b6(v52:readbuf,v53:mutbuf,v54:u64,v56:u64,v57:u64,v58:bool)
  branch v58 b7(v52,v53,v54,v56,v57) b8(v52,v53,v54,v57,v58)
block b7(v61:readbuf,v62:mutbuf,v63:u64,v65:u64,v66:u64)
  v75:u64 = const() {"value":57}
  v76:bool = compare.le(v65,v75)
  jump b8(v61,v62,v63,v66,v76)
block b8(v68:readbuf,v69:mutbuf,v70:u64,v73:u64,v74:bool)
  branch v74 b9(v68,v69,v73) b10(v68,v69,v70,v73)
block b9(v77:readbuf,v78:mutbuf,v82:u64)
  v89:u64 = const() {"value":1}
  v90:u64 = const() {"value":118}
  v91:u64 = const() {"value":0}
  v92:u64 = call(v77,v78,v89,v90,v91,v91,v91) {"function":"f14"}
  v93:u64 = call(v77,v78) {"function":"f12"}
  v94:u64 = const() {"value":3520}
  v95:u64 = const() {"value":8192}
  v96:usize = int.cast(v95) {"mode":"wrap"}
  v97:u64 = buffer.load.u64.le(v78,v96)
  v98:u64 = int.sub.wrap(v94,v97)
  v99:bool = compare.ge(v93,v98)
  branch v99 b11(v77,v78) b12(v77,v78,v82,v93)
block b10(v83:readbuf,v84:mutbuf,v85:u64,v88:u64)
  v144:u64 = const() {"value":8192}
  v145:u64 = const() {"value":1024}
  v146:u64 = call(v83,v84,v144,v145,v85) {"function":"f20"}
  v147:usize = int.cast(v144) {"mode":"wrap"}
  v148:u64 = buffer.load.u64.le(v84,v147)
  v149:u64 = int.add.wrap(v88,v148)
  v150:u64 = const() {"value":3520}
  v151:bool = compare.gt(v149,v150)
  branch v151 b16(v83,v84) b17(v83,v84,v146)
block b11(v100:readbuf,v101:mutbuf)
  v114:u64 = call(v101) {"function":"f15"}
  v115:u64 = const() {"value":0}
  ret(v115)
block b12(v107:readbuf,v108:mutbuf,v112:u64,v113:u64)
  v116:u64 = const() {"value":1}
  v117:u64 = int.add.wrap(v113,v116)
  v118:bool = compare.gt(v117,v112)
  branch v118 b13(v107,v108,v113) b15(v107,v108,v113)
block b13(v119:readbuf,v120:mutbuf,v125:u64)
  v133:u64 = const() {"value":40}
  v134:u64 = const() {"value":1}
  v135:u64 = int.add.wrap(v125,v134)
  v136:usize = int.cast(v133) {"mode":"wrap"}
  _ = buffer.store.u64.le(v120,v136,v135)
  jump b15(v119,v120,v125)
block b15(v137:readbuf,v138:mutbuf,v143:u64)
  ret(v143)
block b16(v152:readbuf,v153:mutbuf)
  v166:u64 = call(v153) {"function":"f15"}
  v167:u64 = const() {"value":0}
  ret(v167)
block b17(v159:readbuf,v160:mutbuf,v165:u64)
  v168:u64 = const() {"value":3519}
  v169:u64 = int.sub.wrap(v168,v165)
  ret(v169)
end
fn f23(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":24}
  v3:usize = int.cast(v2) {"mode":"wrap"}
  v4:u64 = buffer.load.u64.le(v1,v3)
  v5:u64 = const() {"value":0}
  v6:bool = compare.eq(v4,v5)
  branch v6 b1(v0,v1) b2(v0,v1)
block b1(v7:readbuf,v8:mutbuf)
  v11:u64 = const() {"value":1}
  v12:u64 = const() {"value":98}
  v13:u64 = const() {"value":0}
  v14:u64 = call(v7,v8,v11,v12,v13,v13,v13) {"function":"f14"}
  v15:u64 = call(v7,v8) {"function":"f12"}
  ret(v15)
block b2(v9:readbuf,v10:mutbuf)
  v16:u64 = const() {"value":2048}
  v17:u64 = const() {"value":256}
  v18:u64 = const() {"value":2}
  v19:u64 = call(v9,v10,v16,v17,v18) {"function":"f20"}
  ret(v19)
end
fn f24(v0:readbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":24}
  v4:u64 = const() {"value":0}
  v5:usize = int.cast(v3) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v5,v4)
  v6:u64 = const() {"value":32}
  v7:usize = int.cast(v6) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v7,v4)
  v8:u64 = const() {"value":40}
  v9:usize = int.cast(v8) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v9,v4)
  v10:u64 = const() {"value":2048}
  v11:usize = int.cast(v10) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v11,v4)
  v12:u64 = const() {"value":8192}
  v13:usize = int.cast(v12) {"mode":"wrap"}
  _ = buffer.store.u64.le(v1,v13,v4)
  v14:usize = int.cast(v4) {"mode":"wrap"}
  v15:u64 = buffer.load.u64.le(v1,v14)
  v16:u64 = const() {"value":1}
  v17:u64 = int.add.wrap(v15,v16)
  v18:usize = buffer.len(v0)
  v19:u64 = int.cast(v18) {"mode":"wrap"}
  v20:bool = compare.ge(v17,v19)
  branch v20 b1(v0,v1) b2(v0,v1,v2,v15)
block b1(v21:readbuf,v22:mutbuf)
  v29:u64 = call(v22) {"function":"f15"}
  v30:u64 = const() {"value":0}
  ret(v30)
block b2(v25:readbuf,v26:mutbuf,v27:u64,v28:u64)
  v31:u64 = const() {"value":1}
  v32:u64 = int.add.wrap(v28,v31)
  v33:usize = int.cast(v32) {"mode":"wrap"}
  v34:u8 = buffer.load(v25,v33)
  v35:u64 = int.cast(v34) {"mode":"wrap"}
  v36:usize = int.cast(v28) {"mode":"wrap"}
  v37:u8 = buffer.load(v25,v36)
  v38:u64 = int.cast(v37) {"mode":"wrap"}
  v39:u64 = const() {"value":102}
  v40:bool = compare.eq(v38,v39)
  branch v40 b3(v25,v26,v27,v35) b4(v25,v26,v27,v35,v40)
block b3(v41:readbuf,v42:mutbuf,v43:u64,v45:u64)
  v53:u64 = const() {"value":48}
  v54:bool = compare.ge(v45,v53)
  jump b4(v41,v42,v43,v45,v54)
block b4(v47:readbuf,v48:mutbuf,v49:u64,v51:u64,v52:bool)
  branch v52 b5(v47,v48,v49,v51) b6(v47,v48,v49,v52)
block b5(v55:readbuf,v56:mutbuf,v57:u64,v59:u64)
  v67:u64 = const() {"value":57}
  v68:bool = compare.le(v59,v67)
  jump b6(v55,v56,v57,v68)
block b6(v61:readbuf,v62:mutbuf,v63:u64,v66:bool)
  branch v66 b7(v61,v62,v63) b8(v61,v62,v63)
block b7(v69:readbuf,v70:mutbuf,v71:u64)
  v79:u64 = const() {"value":1}
  v80:u64 = const() {"value":102}
  v81:u64 = const() {"value":0}
  v82:u64 = call(v69,v70,v79,v80,v81,v81,v81) {"function":"f14"}
  v83:u64 = call(v69,v70) {"function":"f12"}
  v84:u64 = const() {"value":192}
  v85:bool = compare.ge(v83,v84)
  v86:bool = compare.eq(v71,v81)
  v87:bool = compare.ne(v83,v81)
  v88:bool = bool.and(v86,v87)
  v89:bool = bool.or(v85,v88)
  branch v89 b9(v69,v70) b10(v69,v70,v71,v83)
block b8(v74:readbuf,v75:mutbuf,v76:u64)
  v134:u64 = const() {"value":0}
  v135:bool = compare.eq(v76,v134)
  branch v135 b13(v74,v75) b14(v74,v75,v135)
block b9(v90:readbuf,v91:mutbuf)
  v102:u64 = call(v91) {"function":"f15"}
  v103:u64 = const() {"value":0}
  ret(v103)
block b10(v96:readbuf,v97:mutbuf,v98:u64,v101:u64)
  v104:u64 = const() {"value":64}
  v105:u64 = const() {"value":8}
  v106:u64 = int.mul.wrap(v101,v105)
  v107:u64 = int.add.wrap(v104,v106)
  v108:usize = int.cast(v107) {"mode":"wrap"}
  v109:u64 = buffer.load.u64.le(v97,v108)
  v110:u64 = const() {"value":0}
  v111:bool = compare.ne(v109,v110)
  branch v111 b11(v96,v97) b12(v96,v97,v98,v101)
block b11(v112:readbuf,v113:mutbuf)
  v124:u64 = call(v113) {"function":"f15"}
  v125:u64 = const() {"value":0}
  ret(v125)
block b12(v118:readbuf,v119:mutbuf,v120:u64,v123:u64)
  v126:u64 = const() {"value":64}
  v127:u64 = const() {"value":8}
  v128:u64 = int.mul.wrap(v123,v127)
  v129:u64 = int.add.wrap(v126,v128)
  v130:u64 = const() {"value":1}
  v131:u64 = int.add.wrap(v120,v130)
  v132:usize = int.cast(v129) {"mode":"wrap"}
  _ = buffer.store.u64.le(v119,v132,v131)
  v133:u64 = const() {"value":0}
  ret(v133)
block b13(v136:readbuf,v137:mutbuf)
  v148:usize = buffer.len(v136)
  v149:u64 = int.cast(v148) {"mode":"wrap"}
  v150:u64 = const() {"value":131072}
  v151:bool = compare.gt(v149,v150)
  jump b14(v136,v137,v151)
block b14(v142:readbuf,v143:mutbuf,v147:bool)
  branch v147 b15(v142,v143) b16(v142,v143)
block b15(v152:readbuf,v153:mutbuf)
  v162:u64 = call(v153) {"function":"f15"}
  v163:u64 = const() {"value":0}
  ret(v163)
block b16(v157:readbuf,v158:mutbuf)
  v164:u64 = const() {"value":24}
  v165:u64 = const() {"value":1}
  v166:usize = int.cast(v164) {"mode":"wrap"}
  _ = buffer.store.u64.le(v158,v166,v165)
  v167:u64 = call(v157,v158) {"function":"f18"}
  v168:u64 = const() {"value":0}
  ret(v168)
end
fn f25(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":40}
  v4:u64 = const() {"value":16}
  v5:usize = int.cast(v4) {"mode":"wrap"}
  v6:u64 = buffer.load.u64.le(v1,v5)
  jump b1(v0,v1,v2,v3,v6)
block b1(v7:mutbuf,v8:mutbuf,v9:u64,v10:u64,v11:u64)
  v12:bool = compare.lt(v10,v11)
  branch v12 b2(v7,v8,v9,v10,v11) b3(v7,v8)
block b2(v13:mutbuf,v14:mutbuf,v15:u64,v16:u64,v17:u64)
  v23:u64 = int.sub.wrap(v17,v16)
  v24:u64 = const() {"value":40}
  v25:bool = compare.lt(v23,v24)
  branch v25 b4(v13,v14) b5(v13,v14,v15,v16,v17)
block b3(v18:mutbuf,v19:mutbuf)
  v143:u64 = const() {"value":1}
  ret(v143)
block b4(v26:mutbuf,v27:mutbuf)
  v36:u64 = const() {"value":0}
  ret(v36)
block b5(v31:mutbuf,v32:mutbuf,v33:u64,v34:u64,v35:u64)
  v37:u64 = const() {"value":32}
  v38:u64 = int.add.wrap(v34,v37)
  v39:usize = int.cast(v38) {"mode":"wrap"}
  v40:u64 = buffer.load.u64.le(v31,v39)
  v41:u64 = const() {"value":129}
  v42:bool = compare.gt(v40,v41)
  v43:u64 = int.sub.wrap(v35,v34)
  v44:u64 = const() {"value":40}
  v45:u64 = int.sub.wrap(v43,v44)
  v46:u64 = const() {"value":8}
  v47:u64 = int.mul.wrap(v40,v46)
  v48:bool = compare.lt(v45,v47)
  v49:bool = bool.or(v42,v48)
  branch v49 b6(v31,v32) b7(v31,v32,v33,v34,v35,v40)
block b6(v50:mutbuf,v51:mutbuf)
  v62:u64 = const() {"value":0}
  ret(v62)
block b7(v56:mutbuf,v57:mutbuf,v58:u64,v59:u64,v60:u64,v61:u64)
  v63:usize = int.cast(v59) {"mode":"wrap"}
  v64:u64 = buffer.load.u64.le(v56,v63)
  v65:u64 = const() {"value":13}
  v66:bool = compare.eq(v64,v65)
  branch v66 b8(v56,v57,v58,v59,v60,v61) b14(v56,v57,v58,v59,v60,v61)
block b8(v67:mutbuf,v68:mutbuf,v69:u64,v70:u64,v71:u64,v72:u64)
  v79:u64 = const() {"value":16}
  v80:u64 = int.add.wrap(v70,v79)
  v81:usize = int.cast(v80) {"mode":"wrap"}
  v82:u64 = buffer.load.u64.le(v67,v81)
  v83:u64 = const() {"value":192}
  v84:bool = compare.ge(v82,v83)
  branch v84 b10(v67,v68) b11(v67,v68,v69,v70,v71,v72,v82)
block b10(v85:mutbuf,v86:mutbuf)
  v99:u64 = const() {"value":0}
  ret(v99)
block b11(v92:mutbuf,v93:mutbuf,v94:u64,v95:u64,v96:u64,v97:u64,v98:u64)
  v100:u64 = const() {"value":64}
  v101:u64 = const() {"value":8}
  v102:u64 = int.mul.wrap(v98,v101)
  v103:u64 = int.add.wrap(v100,v102)
  v104:usize = int.cast(v103) {"mode":"wrap"}
  v105:u64 = buffer.load.u64.le(v93,v104)
  v106:u64 = const() {"value":2}
  v107:bool = compare.lt(v105,v106)
  v108:bool = compare.gt(v105,v94)
  v109:bool = bool.or(v107,v108)
  branch v109 b12(v92,v93) b13(v92,v93,v94,v95,v96,v97,v105)
block b12(v110:mutbuf,v111:mutbuf)
  v126:u64 = const() {"value":0}
  ret(v126)
block b13(v118:mutbuf,v119:mutbuf,v120:u64,v121:u64,v122:u64,v123:u64,v125:u64)
  v127:u64 = const() {"value":16}
  v128:u64 = int.add.wrap(v121,v127)
  v129:u64 = const() {"value":1}
  v130:u64 = int.sub.wrap(v125,v129)
  v131:usize = int.cast(v128) {"mode":"wrap"}
  _ = buffer.store.u64.le(v118,v131,v130)
  jump b14(v118,v119,v120,v121,v122,v123)
block b14(v132:mutbuf,v133:mutbuf,v134:u64,v135:u64,v136:u64,v137:u64)
  v138:u64 = const() {"value":40}
  v139:u64 = int.add.wrap(v135,v138)
  v140:u64 = const() {"value":8}
  v141:u64 = int.mul.wrap(v137,v140)
  v142:u64 = int.add.wrap(v139,v141)
  jump b1(v132,v133,v134,v142,v136)
end
fn f26(v0:readbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf)
  v2:u64 = const() {"value":6}
  v3:u64 = const() {"value":44480617934691}
  v4:u64 = const() {"value":0}
  v5:u64 = call(v0,v1,v2,v3,v4,v4,v4) {"function":"f13"}
  v6:u64 = const() {"value":1}
  v7:bool = compare.eq(v5,v6)
  branch v7 b1(v0,v1) b2(v0,v1)
block b1(v8:readbuf,v9:mutbuf)
  v12:u64 = const() {"value":6}
  ret(v12)
block b2(v10:readbuf,v11:mutbuf)
  v13:u64 = const() {"value":9}
  v14:u64 = const() {"value":8391157609330404969}
  v15:u64 = const() {"value":40}
  v16:u64 = const() {"value":0}
  v17:u64 = call(v10,v11,v13,v14,v15,v16,v16) {"function":"f13"}
  v18:u64 = const() {"value":1}
  v19:bool = compare.eq(v17,v18)
  branch v19 b3(v10,v11) b4(v10,v11)
block b3(v20:readbuf,v21:mutbuf)
  v24:u64 = const() {"value":7}
  ret(v24)
block b4(v22:readbuf,v23:mutbuf)
  v25:u64 = const() {"value":11}
  v26:u64 = const() {"value":7795293784860161378}
  v27:u64 = const() {"value":2649701}
  v28:u64 = const() {"value":0}
  v29:u64 = call(v22,v23,v25,v26,v27,v28,v28) {"function":"f13"}
  v30:u64 = const() {"value":1}
  v31:bool = compare.eq(v29,v30)
  branch v31 b5(v22,v23) b6(v22,v23)
block b5(v32:readbuf,v33:mutbuf)
  v36:u64 = const() {"value":8}
  ret(v36)
block b6(v34:readbuf,v35:mutbuf)
  v37:u64 = const() {"value":12}
  v38:u64 = const() {"value":7795293784860161378}
  v39:u64 = const() {"value":677667183}
  v40:u64 = const() {"value":0}
  v41:u64 = call(v34,v35,v37,v38,v39,v40,v40) {"function":"f13"}
  v42:u64 = const() {"value":1}
  v43:bool = compare.eq(v41,v42)
  branch v43 b7(v34,v35) b8(v34,v35)
block b7(v44:readbuf,v45:mutbuf)
  v48:u64 = const() {"value":9}
  ret(v48)
block b8(v46:readbuf,v47:mutbuf)
  v49:u64 = const() {"value":13}
  v50:u64 = const() {"value":8299696943125656930}
  v51:u64 = const() {"value":173500690292}
  v52:u64 = const() {"value":0}
  v53:u64 = call(v46,v47,v49,v50,v51,v52,v52) {"function":"f13"}
  v54:u64 = const() {"value":1}
  v55:bool = compare.eq(v53,v54)
  branch v55 b9(v46,v47) b10(v46,v47)
block b9(v56:readbuf,v57:mutbuf)
  v60:u64 = const() {"value":10}
  ret(v60)
block b10(v58:readbuf,v59:mutbuf)
  v61:u64 = const() {"value":19}
  v62:u64 = const() {"value":7795293784860161378}
  v63:u64 = const() {"value":3329345901451043183}
  v64:u64 = const() {"value":2647404}
  v65:u64 = const() {"value":0}
  v66:u64 = call(v58,v59,v61,v62,v63,v64,v65) {"function":"f13"}
  v67:u64 = const() {"value":1}
  v68:bool = compare.eq(v66,v67)
  branch v68 b11(v58,v59) b12(v58,v59)
block b11(v69:readbuf,v70:mutbuf)
  v73:u64 = const() {"value":11}
  ret(v73)
block b12(v71:readbuf,v72:mutbuf)
  v74:u64 = const() {"value":20}
  v75:u64 = const() {"value":8299696943125656930}
  v76:u64 = const() {"value":3762323380845571956}
  v77:u64 = const() {"value":677735470}
  v78:u64 = const() {"value":0}
  v79:u64 = call(v71,v72,v74,v75,v76,v77,v78) {"function":"f13"}
  v80:u64 = const() {"value":1}
  v81:bool = compare.eq(v79,v80)
  branch v81 b13(v71,v72) b14(v71,v72)
block b13(v82:readbuf,v83:mutbuf)
  v86:u64 = const() {"value":12}
  ret(v86)
block b14(v84:readbuf,v85:mutbuf)
  v87:u64 = const() {"value":5}
  v88:u64 = const() {"value":173617733987}
  v89:u64 = const() {"value":0}
  v90:u64 = call(v84,v85,v87,v88,v89,v89,v89) {"function":"f13"}
  v91:u64 = const() {"value":1}
  v92:bool = compare.eq(v90,v91)
  branch v92 b15(v84,v85) b16(v84,v85)
block b15(v93:readbuf,v94:mutbuf)
  v97:u64 = const() {"value":13}
  ret(v97)
block b16(v95:readbuf,v96:mutbuf)
  v98:u64 = const() {"value":7}
  v99:u64 = const() {"value":11386969320613235}
  v100:u64 = const() {"value":0}
  v101:u64 = call(v95,v96,v98,v99,v100,v100,v100) {"function":"f13"}
  v102:u64 = const() {"value":1}
  v103:bool = compare.eq(v101,v102)
  branch v103 b17(v95,v96) b18(v95,v96)
block b17(v104:readbuf,v105:mutbuf)
  v108:u64 = const() {"value":14}
  ret(v108)
block b18(v106:readbuf,v107:mutbuf)
  v109:u64 = const() {"value":9}
  v110:u64 = const() {"value":7236828503246597986}
  v111:u64 = const() {"value":40}
  v112:u64 = const() {"value":0}
  v113:u64 = call(v106,v107,v109,v110,v111,v112,v112) {"function":"f13"}
  v114:u64 = const() {"value":1}
  v115:bool = compare.eq(v113,v114)
  branch v115 b19(v106,v107) b20(v106,v107)
block b19(v116:readbuf,v117:mutbuf)
  v120:u64 = const() {"value":15}
  ret(v120)
block b20(v118:readbuf,v119:mutbuf)
  v121:u64 = const() {"value":8}
  v122:u64 = const() {"value":2914514154040553314}
  v123:u64 = const() {"value":0}
  v124:u64 = call(v118,v119,v121,v122,v123,v123,v123) {"function":"f13"}
  v125:u64 = const() {"value":1}
  v126:bool = compare.eq(v124,v125)
  branch v126 b21(v118,v119) b22(v118,v119)
block b21(v127:readbuf,v128:mutbuf)
  v131:u64 = const() {"value":16}
  ret(v131)
block b22(v129:readbuf,v130:mutbuf)
  v132:u64 = const() {"value":13}
  v133:u64 = const() {"value":3342907191969738345}
  v134:u64 = const() {"value":173684126327}
  v135:u64 = const() {"value":0}
  v136:u64 = call(v129,v130,v132,v133,v134,v135,v135) {"function":"f13"}
  v137:u64 = const() {"value":1}
  v138:bool = compare.eq(v136,v137)
  branch v138 b23(v129,v130) b24(v129,v130)
block b23(v139:readbuf,v140:mutbuf)
  v143:u64 = const() {"value":17}
  ret(v143)
block b24(v141:readbuf,v142:mutbuf)
  v144:u64 = const() {"value":13}
  v145:u64 = const() {"value":3342363011023400553}
  v146:u64 = const() {"value":173684126327}
  v147:u64 = const() {"value":0}
  v148:u64 = call(v141,v142,v144,v145,v146,v147,v147) {"function":"f13"}
  v149:u64 = const() {"value":1}
  v150:bool = compare.eq(v148,v149)
  branch v150 b25(v141,v142) b26(v141,v142)
block b25(v151:readbuf,v152:mutbuf)
  v155:u64 = const() {"value":18}
  ret(v155)
block b26(v153:readbuf,v154:mutbuf)
  v156:u64 = const() {"value":13}
  v157:u64 = const() {"value":3345177735020703337}
  v158:u64 = const() {"value":173684126327}
  v159:u64 = const() {"value":0}
  v160:u64 = call(v153,v154,v156,v157,v158,v159,v159) {"function":"f13"}
  v161:u64 = const() {"value":1}
  v162:bool = compare.eq(v160,v161)
  branch v162 b27(v153,v154) b28(v153,v154)
block b27(v163:readbuf,v164:mutbuf)
  v167:u64 = const() {"value":19}
  ret(v167)
block b28(v165:readbuf,v166:mutbuf)
  v168:u64 = const() {"value":8}
  v169:u64 = const() {"value":2910572622858447202}
  v170:u64 = const() {"value":0}
  v171:u64 = call(v165,v166,v168,v169,v170,v170,v170) {"function":"f13"}
  v172:u64 = const() {"value":1}
  v173:bool = compare.eq(v171,v172)
  branch v173 b29(v165,v166) b30(v165,v166)
block b29(v174:readbuf,v175:mutbuf)
  v178:u64 = const() {"value":20}
  ret(v178)
block b30(v176:readbuf,v177:mutbuf)
  v179:u64 = const() {"value":7}
  v180:u64 = const() {"value":11384820914743650}
  v181:u64 = const() {"value":0}
  v182:u64 = call(v176,v177,v179,v180,v181,v181,v181) {"function":"f13"}
  v183:u64 = const() {"value":1}
  v184:bool = compare.eq(v182,v183)
  branch v184 b31(v176,v177) b32(v176,v177)
block b31(v185:readbuf,v186:mutbuf)
  v189:u64 = const() {"value":21}
  ret(v189)
block b32(v187:readbuf,v188:mutbuf)
  v190:u64 = const() {"value":8}
  v191:u64 = const() {"value":2914514470828271970}
  v192:u64 = const() {"value":0}
  v193:u64 = call(v187,v188,v190,v191,v192,v192,v192) {"function":"f13"}
  v194:u64 = const() {"value":1}
  v195:bool = compare.eq(v193,v194)
  branch v195 b33(v187,v188) b34(v187,v188)
block b33(v196:readbuf,v197:mutbuf)
  v200:u64 = const() {"value":22}
  ret(v200)
block b34(v198:readbuf,v199:mutbuf)
  v201:u64 = const() {"value":16}
  v202:u64 = const() {"value":3345163467139346025}
  v203:u64 = const() {"value":2910562771091679331}
  v204:u64 = const() {"value":0}
  v205:u64 = call(v198,v199,v201,v202,v203,v204,v204) {"function":"f13"}
  v206:u64 = const() {"value":1}
  v207:bool = compare.eq(v205,v206)
  branch v207 b35(v198,v199) b36(v198,v199)
block b35(v208:readbuf,v209:mutbuf)
  v212:u64 = const() {"value":23}
  ret(v212)
block b36(v210:readbuf,v211:mutbuf)
  v213:u64 = const() {"value":16}
  v214:u64 = const() {"value":3346852316999609961}
  v215:u64 = const() {"value":2910562771091679331}
  v216:u64 = const() {"value":0}
  v217:u64 = call(v210,v211,v213,v214,v215,v216,v216) {"function":"f13"}
  v218:u64 = const() {"value":1}
  v219:bool = compare.eq(v217,v218)
  branch v219 b37(v210,v211) b38(v210,v211)
block b37(v220:readbuf,v221:mutbuf)
  v224:u64 = const() {"value":24}
  ret(v224)
block b38(v222:readbuf,v223:mutbuf)
  v225:u64 = const() {"value":11}
  v226:u64 = const() {"value":3343204061216075619}
  v227:u64 = const() {"value":2650469}
  v228:u64 = const() {"value":0}
  v229:u64 = call(v222,v223,v225,v226,v227,v228,v228) {"function":"f13"}
  v230:u64 = const() {"value":1}
  v231:bool = compare.eq(v229,v230)
  branch v231 b39(v222,v223) b40(v222,v223)
block b39(v232:readbuf,v233:mutbuf)
  v236:u64 = const() {"value":25}
  ret(v236)
block b40(v234:readbuf,v235:mutbuf)
  v237:u64 = const() {"value":11}
  v238:u64 = const() {"value":3343204061216075619}
  v239:u64 = const() {"value":2647406}
  v240:u64 = const() {"value":0}
  v241:u64 = call(v234,v235,v237,v238,v239,v240,v240) {"function":"f13"}
  v242:u64 = const() {"value":1}
  v243:bool = compare.eq(v241,v242)
  branch v243 b41(v234,v235) b42(v234,v235)
block b41(v244:readbuf,v245:mutbuf)
  v248:u64 = const() {"value":26}
  ret(v248)
block b42(v246:readbuf,v247:mutbuf)
  v249:u64 = const() {"value":11}
  v250:u64 = const() {"value":3343204061216075619}
  v251:u64 = const() {"value":2651244}
  v252:u64 = const() {"value":0}
  v253:u64 = call(v246,v247,v249,v250,v251,v252,v252) {"function":"f13"}
  v254:u64 = const() {"value":1}
  v255:bool = compare.eq(v253,v254)
  branch v255 b43(v246,v247) b44(v246,v247)
block b43(v256:readbuf,v257:mutbuf)
  v260:u64 = const() {"value":27}
  ret(v260)
block b44(v258:readbuf,v259:mutbuf)
  v261:u64 = const() {"value":11}
  v262:u64 = const() {"value":3343204061216075619}
  v263:u64 = const() {"value":2647404}
  v264:u64 = const() {"value":0}
  v265:u64 = call(v258,v259,v261,v262,v263,v264,v264) {"function":"f13"}
  v266:u64 = const() {"value":1}
  v267:bool = compare.eq(v265,v266)
  branch v267 b45(v258,v259) b46(v258,v259)
block b45(v268:readbuf,v269:mutbuf)
  v272:u64 = const() {"value":28}
  ret(v272)
block b46(v270:readbuf,v271:mutbuf)
  v273:u64 = const() {"value":11}
  v274:u64 = const() {"value":3343204061216075619}
  v275:u64 = const() {"value":2651239}
  v276:u64 = const() {"value":0}
  v277:u64 = call(v270,v271,v273,v274,v275,v276,v276) {"function":"f13"}
  v278:u64 = const() {"value":1}
  v279:bool = compare.eq(v277,v278)
  branch v279 b47(v270,v271) b48(v270,v271)
block b47(v280:readbuf,v281:mutbuf)
  v284:u64 = const() {"value":29}
  ret(v284)
block b48(v282:readbuf,v283:mutbuf)
  v285:u64 = const() {"value":11}
  v286:u64 = const() {"value":3343204061216075619}
  v287:u64 = const() {"value":2647399}
  v288:u64 = const() {"value":0}
  v289:u64 = call(v282,v283,v285,v286,v287,v288,v288) {"function":"f13"}
  v290:u64 = const() {"value":1}
  v291:bool = compare.eq(v289,v290)
  branch v291 b49(v282,v283) b50(v282,v283)
block b49(v292:readbuf,v293:mutbuf)
  v296:u64 = const() {"value":30}
  ret(v296)
block b50(v294:readbuf,v295:mutbuf)
  v297:u64 = const() {"value":18}
  v298:u64 = const() {"value":7362948220632593762}
  v299:u64 = const() {"value":7453001577199856745}
  v300:u64 = const() {"value":10341}
  v301:u64 = const() {"value":0}
  v302:u64 = call(v294,v295,v297,v298,v299,v300,v301) {"function":"f13"}
  v303:u64 = const() {"value":1}
  v304:bool = compare.eq(v302,v303)
  branch v304 b51(v294,v295) b52(v294,v295)
block b51(v305:readbuf,v306:mutbuf)
  v309:u64 = const() {"value":31}
  ret(v309)
block b52(v307:readbuf,v308:mutbuf)
  v310:u64 = const() {"value":16}
  v311:u64 = const() {"value":3347979251993570921}
  v312:u64 = const() {"value":2910562771091679331}
  v313:u64 = const() {"value":0}
  v314:u64 = call(v307,v308,v310,v311,v312,v313,v313) {"function":"f13"}
  v315:u64 = const() {"value":1}
  v316:bool = compare.eq(v314,v315)
  branch v316 b53(v307,v308) b54(v307,v308)
block b53(v317:readbuf,v318:mutbuf)
  v321:u64 = const() {"value":32}
  ret(v321)
block b54(v319:readbuf,v320:mutbuf)
  v322:u64 = const() {"value":16}
  v323:u64 = const() {"value":3345441639286206057}
  v324:u64 = const() {"value":2910562771091679331}
  v325:u64 = const() {"value":0}
  v326:u64 = call(v319,v320,v322,v323,v324,v325,v325) {"function":"f13"}
  v327:u64 = const() {"value":1}
  v328:bool = compare.eq(v326,v327)
  branch v328 b55(v319,v320) b56(v319,v320)
block b55(v329:readbuf,v330:mutbuf)
  v333:u64 = const() {"value":33}
  ret(v333)
block b56(v331:readbuf,v332:mutbuf)
  v334:u64 = const() {"value":18}
  v335:u64 = const() {"value":7146775438518809954}
  v336:u64 = const() {"value":7453001577200709743}
  v337:u64 = const() {"value":10341}
  v338:u64 = const() {"value":0}
  v339:u64 = call(v331,v332,v334,v335,v336,v337,v338) {"function":"f13"}
  v340:u64 = const() {"value":1}
  v341:bool = compare.eq(v339,v340)
  branch v341 b57(v331,v332) b58(v331,v332)
block b57(v342:readbuf,v343:mutbuf)
  v346:u64 = const() {"value":34}
  ret(v346)
block b58(v344:readbuf,v345:mutbuf)
  v347:u64 = const() {"value":19}
  v348:u64 = const() {"value":7795293784860161378}
  v349:u64 = const() {"value":3329345901451043183}
  v350:u64 = const() {"value":2647394}
  v351:u64 = const() {"value":0}
  v352:u64 = call(v344,v345,v347,v348,v349,v350,v351) {"function":"f13"}
  v353:u64 = const() {"value":1}
  v354:bool = compare.eq(v352,v353)
  branch v354 b59(v344,v345) b60(v344,v345)
block b59(v355:readbuf,v356:mutbuf)
  v359:u64 = const() {"value":35}
  ret(v359)
block b60(v357:readbuf,v358:mutbuf)
  v360:u64 = const() {"value":20}
  v361:u64 = const() {"value":8299696943125656930}
  v362:u64 = const() {"value":3762323380845571956}
  v363:u64 = const() {"value":677732910}
  v364:u64 = const() {"value":0}
  v365:u64 = call(v357,v358,v360,v361,v362,v363,v364) {"function":"f13"}
  v366:u64 = const() {"value":1}
  v367:bool = compare.eq(v365,v366)
  branch v367 b61(v357,v358) b62(v357,v358)
block b61(v368:readbuf,v369:mutbuf)
  v372:u64 = const() {"value":36}
  ret(v372)
block b62(v370:readbuf,v371:mutbuf)
  v373:u64 = const() {"value":12}
  v374:u64 = const() {"value":8227644889797652322}
  v375:u64 = const() {"value":677667173}
  v376:u64 = const() {"value":0}
  v377:u64 = call(v370,v371,v373,v374,v375,v376,v376) {"function":"f13"}
  v378:u64 = const() {"value":1}
  v379:bool = compare.eq(v377,v378)
  branch v379 b63(v370,v371) b64(v370,v371)
block b63(v380:readbuf,v381:mutbuf)
  v384:u64 = const() {"value":37}
  ret(v384)
block b64(v382:readbuf,v383:mutbuf)
  v385:u64 = const() {"value":9}
  v386:u64 = const() {"value":7236832901325746028}
  v387:u64 = const() {"value":40}
  v388:u64 = const() {"value":0}
  v389:u64 = call(v382,v383,v385,v386,v387,v388,v388) {"function":"f13"}
  v390:u64 = const() {"value":1}
  v391:bool = compare.eq(v389,v390)
  branch v391 b65(v382,v383) b66(v382,v383)
block b65(v392:readbuf,v393:mutbuf)
  v396:u64 = const() {"value":38}
  ret(v396)
block b66(v394:readbuf,v395:mutbuf)
  v397:u64 = const() {"value":19}
  v398:u64 = const() {"value":7867351378898089314}
  v399:u64 = const() {"value":7526756838665451119}
  v400:u64 = const() {"value":2649705}
  v401:u64 = const() {"value":0}
  v402:u64 = call(v394,v395,v397,v398,v399,v400,v401) {"function":"f13"}
  v403:u64 = const() {"value":1}
  v404:bool = compare.eq(v402,v403)
  branch v404 b67(v394,v395) b68(v394,v395)
block b67(v405:readbuf,v406:mutbuf)
  v409:u64 = const() {"value":39}
  ret(v409)
block b68(v407:readbuf,v408:mutbuf)
  v410:u64 = call(v408) {"function":"f15"}
  v411:u64 = const() {"value":0}
  ret(v411)
end
fn f27(v0:mutbuf,v1:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":1048568}
  v3:usize = int.cast(v2) {"mode":"wrap"}
  v4:u64 = buffer.load.u64.le(v0,v3)
  v5:u64 = const() {"value":40}
  v6:bool = compare.lt(v4,v5)
  branch v6 b2(v0,v1,v6) b1(v0,v1)
block b1(v7:mutbuf,v8:mutbuf)
  v13:u64 = const() {"value":1048568}
  v14:usize = int.cast(v13) {"mode":"wrap"}
  v15:u64 = buffer.load.u64.le(v7,v14)
  v16:u64 = const() {"value":1048576}
  v17:bool = compare.gt(v15,v16)
  jump b2(v7,v8,v17)
block b2(v10:mutbuf,v11:mutbuf,v12:bool)
  branch v12 b4(v10,v11,v12) b3(v10,v11)
block b3(v18:mutbuf,v19:mutbuf)
  v24:u64 = const() {"value":1048568}
  v25:usize = int.cast(v24) {"mode":"wrap"}
  v26:u64 = buffer.load.u64.le(v18,v25)
  v27:u64 = const() {"value":7}
  v28:u64 = bit.and(v26,v27)
  v29:u64 = const() {"value":0}
  v30:bool = compare.ne(v28,v29)
  jump b4(v18,v19,v30)
block b4(v21:mutbuf,v22:mutbuf,v23:bool)
  branch v23 b5(v21,v22) b6(v21,v22)
block b5(v31:mutbuf,v32:mutbuf)
  v35:u64 = const() {"value":4294967295}
  v36:u32 = int.cast(v35) {"mode":"wrap"}
  ret(v36)
block b6(v33:mutbuf,v34:mutbuf)
  v37:usize = buffer.len(v33)
  v38:u64 = int.cast(v37) {"mode":"wrap"}
  v39:u64 = const() {"value":1048576}
  v40:bool = compare.lt(v38,v39)
  branch v40 b8(v33,v34,v40) b7(v33,v34)
block b7(v41:mutbuf,v42:mutbuf)
  v47:usize = buffer.len(v42)
  v48:u64 = int.cast(v47) {"mode":"wrap"}
  v49:u64 = const() {"value":4}
  v50:bool = compare.lt(v48,v49)
  jump b8(v41,v42,v50)
block b8(v44:mutbuf,v45:mutbuf,v46:bool)
  branch v46 b9(v44,v45) b10(v44,v45)
block b9(v51:mutbuf,v52:mutbuf)
  v55:u64 = const() {"value":4294967294}
  v56:u32 = int.cast(v55) {"mode":"wrap"}
  ret(v56)
block b10(v53:mutbuf,v54:mutbuf)
  v57:u64 = const() {"value":0}
  v58:usize = int.cast(v57) {"mode":"wrap"}
  v59:u64 = buffer.load.u64.le(v53,v58)
  v60:u64 = const() {"value":4707197519245953352}
  v61:bool = compare.ne(v59,v60)
  branch v61 b12(v53,v54,v61) b11(v53,v54)
block b11(v62:mutbuf,v63:mutbuf)
  v68:u64 = const() {"value":8}
  v69:usize = int.cast(v68) {"mode":"wrap"}
  v70:u64 = buffer.load.u64.le(v62,v69)
  v71:u64 = const() {"value":1048568}
  v72:usize = int.cast(v71) {"mode":"wrap"}
  v73:u64 = buffer.load.u64.le(v62,v72)
  v74:bool = compare.ne(v70,v73)
  jump b12(v62,v63,v74)
block b12(v65:mutbuf,v66:mutbuf,v67:bool)
  branch v67 b14(v65,v66,v67) b13(v65,v66)
block b13(v75:mutbuf,v76:mutbuf)
  v81:u64 = const() {"value":32}
  v82:usize = int.cast(v81) {"mode":"wrap"}
  v83:u64 = buffer.load.u64.le(v75,v82)
  v84:u64 = const() {"value":1}
  v85:bool = compare.ne(v83,v84)
  jump b14(v75,v76,v85)
block b14(v78:mutbuf,v79:mutbuf,v80:bool)
  branch v80 b15(v78,v79) b16(v78,v79)
block b15(v86:mutbuf,v87:mutbuf)
  v90:u64 = const() {"value":4294967295}
  v91:u32 = int.cast(v90) {"mode":"wrap"}
  ret(v91)
block b16(v88:mutbuf,v89:mutbuf)
  v92:u64 = const() {"value":16}
  v93:usize = int.cast(v92) {"mode":"wrap"}
  v94:u64 = buffer.load.u64.le(v88,v93)
  v95:u64 = const() {"value":24}
  v96:usize = int.cast(v95) {"mode":"wrap"}
  v97:u64 = buffer.load.u64.le(v88,v96)
  v98:u64 = const() {"value":0}
  v99:bool = compare.eq(v97,v98)
  v100:u64 = const() {"value":192}
  v101:bool = compare.gt(v97,v100)
  v102:bool = bool.or(v99,v101)
  v103:bool = compare.eq(v94,v98)
  v104:bool = bool.or(v102,v103)
  v105:u64 = const() {"value":16000}
  v106:bool = compare.gt(v94,v105)
  v107:bool = bool.or(v104,v106)
  branch v107 b17(v88,v89) b18(v88,v89,v94,v97)
block b17(v108:mutbuf,v109:mutbuf)
  v116:u64 = const() {"value":4294967295}
  v117:u32 = int.cast(v116) {"mode":"wrap"}
  ret(v117)
block b18(v112:mutbuf,v113:mutbuf,v114:u64,v115:u64)
  v118:u64 = const() {"value":0}
  jump b19(v112,v113,v114,v115,v118)
block b19(v119:mutbuf,v120:mutbuf,v121:u64,v122:u64,v123:u64)
  v124:u64 = const() {"value":107000}
  v125:bool = compare.lt(v123,v124)
  branch v125 b20(v119,v120,v121,v122,v123) b21(v119,v120,v121,v122)
block b20(v126:mutbuf,v127:mutbuf,v128:u64,v129:u64,v130:u64)
  v136:u64 = const() {"value":858112}
  v137:u64 = int.add.wrap(v136,v130)
  v138:u64 = const() {"value":0}
  v139:usize = int.cast(v137) {"mode":"wrap"}
  _ = buffer.store.u64.le(v126,v139,v138)
  v140:u64 = const() {"value":8}
  v141:u64 = int.add.wrap(v130,v140)
  jump b19(v126,v127,v128,v129,v141)
block b21(v131:mutbuf,v132:mutbuf,v133:u64,v134:u64)
  v142:u64 = call(v131,v134,v133) {"function":"f28"}
  v143:u64 = const() {"value":1}
  v144:bool = compare.ne(v142,v143)
  branch v144 b22(v131,v132) b23(v131,v132)
block b22(v145:mutbuf,v146:mutbuf)
  v155:u64 = const() {"value":4294967295}
  v156:u32 = int.cast(v155) {"mode":"wrap"}
  ret(v156)
block b23(v150:mutbuf,v151:mutbuf)
  v157:u64 = const() {"value":40}
  v158:u64 = const() {"value":0}
  jump b24(v150,v151,v157,v158)
block b24(v159:mutbuf,v160:mutbuf,v164:u64,v165:u64)
  v166:u64 = const() {"value":1048568}
  v167:usize = int.cast(v166) {"mode":"wrap"}
  v168:u64 = buffer.load.u64.le(v159,v167)
  v169:bool = compare.lt(v164,v168)
  branch v169 b25(v159,v160,v164,v165) b26(v159,v160)
block b25(v170:mutbuf,v171:mutbuf,v175:u64,v176:u64)
  v184:usize = int.cast(v175) {"mode":"wrap"}
  v185:u64 = buffer.load.u64.le(v170,v184)
  v186:u64 = const() {"value":8}
  v187:u64 = int.add.wrap(v175,v186)
  v188:usize = int.cast(v187) {"mode":"wrap"}
  v189:u64 = buffer.load.u64.le(v170,v188)
  v190:u64 = const() {"value":16}
  v191:u64 = int.add.wrap(v175,v190)
  v192:usize = int.cast(v191) {"mode":"wrap"}
  v193:u64 = buffer.load.u64.le(v170,v192)
  v194:u64 = const() {"value":24}
  v195:u64 = int.add.wrap(v175,v194)
  v196:usize = int.cast(v195) {"mode":"wrap"}
  v197:u64 = buffer.load.u64.le(v170,v196)
  v198:u64 = const() {"value":32}
  v199:u64 = int.add.wrap(v175,v198)
  v200:usize = int.cast(v199) {"mode":"wrap"}
  v201:u64 = buffer.load.u64.le(v170,v200)
  v202:u64 = const() {"value":40}
  v203:u64 = int.add.wrap(v175,v202)
  v204:u64 = const() {"value":1}
  v205:bool = compare.eq(v185,v204)
  branch v205 b27(v170,v171,v189,v193,v201,v203) b28(v170,v171,v175,v176,v185,v189,v193,v197,v201,v203)
block b26(v177:mutbuf,v178:mutbuf)
  v781:u64 = call(v178,v177) {"function":"f34"}
  v782:u64 = const() {"value":1}
  v783:bool = compare.ne(v781,v782)
  branch v783 b58(v177,v178) b59(v177,v178)
block b27(v206:mutbuf,v207:mutbuf,v214:u64,v215:u64,v217:u64,v218:u64)
  v232:u64 = const() {"value":858112}
  v233:u64 = const() {"value":64}
  v234:u64 = const() {"value":8}
  v235:u64 = int.mul.wrap(v214,v234)
  v236:u64 = int.add.wrap(v233,v235)
  v237:u64 = int.add.wrap(v232,v236)
  v238:usize = int.cast(v237) {"mode":"wrap"}
  v239:u64 = buffer.load.u64.le(v206,v238)
  v240:u64 = call(v206,v239) {"function":"f32"}
  v241:u64 = call(v207,v206,v214,v215) {"function":"f37"}
  jump b55(v206,v207,v214,v217,v218)
block b28(v219:mutbuf,v220:mutbuf,v224:u64,v225:u64,v226:u64,v227:u64,v228:u64,v229:u64,v230:u64,v231:u64)
  v242:u64 = const() {"value":2}
  v243:bool = compare.eq(v226,v242)
  branch v243 b29(v219,v220,v225,v227,v230,v231) b30(v219,v220,v224,v225,v226,v227,v228,v229,v230,v231)
block b29(v244:mutbuf,v245:mutbuf,v250:u64,v252:u64,v255:u64,v256:u64)
  v270:u64 = const() {"value":858112}
  v271:u64 = const() {"value":64}
  v272:u64 = const() {"value":8}
  v273:u64 = int.mul.wrap(v250,v272)
  v274:u64 = int.add.wrap(v271,v273)
  v275:u64 = int.add.wrap(v270,v274)
  v276:usize = int.cast(v275) {"mode":"wrap"}
  v277:u64 = buffer.load.u64.le(v244,v276)
  v278:u64 = const() {"value":1}
  v279:u64 = int.add.wrap(v277,v278)
  v280:u64 = int.add.wrap(v279,v252)
  v281:u64 = call(v244,v280) {"function":"f32"}
  jump b55(v244,v245,v250,v255,v256)
block b30(v257:mutbuf,v258:mutbuf,v262:u64,v263:u64,v264:u64,v265:u64,v266:u64,v267:u64,v268:u64,v269:u64)
  v282:u64 = const() {"value":3}
  v283:bool = compare.eq(v264,v282)
  branch v283 b31(v257,v258,v263,v268,v269) b32(v257,v258,v262,v263,v264,v265,v266,v267,v268,v269)
block b31(v284:mutbuf,v285:mutbuf,v290:u64,v295:u64,v296:u64)
  v310:u64 = const() {"value":1}
  v311:bool = compare.eq(v295,v310)
  branch v311 b33(v284,v285,v290,v295,v296) b35(v284,v285,v290,v295,v296)
block b32(v297:mutbuf,v298:mutbuf,v302:u64,v303:u64,v304:u64,v305:u64,v306:u64,v307:u64,v308:u64,v309:u64)
  v363:u64 = const() {"value":4}
  v364:bool = compare.eq(v304,v363)
  branch v364 b36(v297,v298,v303,v305,v308,v309) b37(v297,v298,v302,v303,v304,v305,v306,v307,v308,v309)
block b33(v312:mutbuf,v313:mutbuf,v318:u64,v323:u64,v324:u64)
  v338:u64 = const() {"value":0}
  v339:u64 = const() {"value":64}
  v340:usize = int.cast(v324) {"mode":"wrap"}
  v341:u64 = buffer.load.u64.le(v312,v340)
  v342:u64 = int.add.wrap(v339,v341)
  v343:u64 = call(v313,v312,v338,v342,v338) {"function":"f35"}
  jump b35(v312,v313,v318,v323,v324)
block b35(v344:mutbuf,v345:mutbuf,v350:u64,v355:u64,v356:u64)
  v357:u64 = const() {"value":2432697279}
  v358:u64 = call(v345,v344,v357) {"function":"f30"}
  v359:u64 = const() {"value":2831252477}
  v360:u64 = call(v345,v344,v359) {"function":"f30"}
  v361:u64 = const() {"value":3596551104}
  v362:u64 = call(v345,v344,v361) {"function":"f30"}
  jump b55(v344,v345,v350,v355,v356)
block b36(v365:mutbuf,v366:mutbuf,v371:u64,v373:u64,v376:u64,v377:u64)
  v391:u64 = const() {"value":858112}
  v392:u64 = const() {"value":64}
  v393:u64 = const() {"value":8}
  v394:u64 = int.mul.wrap(v371,v393)
  v395:u64 = int.add.wrap(v392,v394)
  v396:u64 = int.add.wrap(v391,v395)
  v397:usize = int.cast(v396) {"mode":"wrap"}
  v398:u64 = buffer.load.u64.le(v365,v397)
  v399:u64 = const() {"value":1}
  v400:u64 = int.add.wrap(v398,v399)
  v401:u64 = int.add.wrap(v400,v373)
  v402:u64 = call(v365,v366,v401,v377,v376) {"function":"f39"}
  jump b55(v365,v366,v371,v376,v377)
block b37(v378:mutbuf,v379:mutbuf,v383:u64,v384:u64,v385:u64,v386:u64,v387:u64,v388:u64,v389:u64,v390:u64)
  v403:u64 = const() {"value":5}
  v404:bool = compare.eq(v385,v403)
  branch v404 b38(v378,v379,v384,v386,v387,v388,v389,v390) b39(v378,v379,v383,v384,v385,v386,v387,v389,v390)
block b38(v405:mutbuf,v406:mutbuf,v411:u64,v413:u64,v414:u64,v415:u64,v416:u64,v417:u64)
  v431:u64 = const() {"value":9}
  v432:u64 = const() {"value":64}
  v433:usize = int.cast(v417) {"mode":"wrap"}
  v434:u64 = buffer.load.u64.le(v405,v433)
  v435:u64 = int.add.wrap(v432,v434)
  v436:u64 = const() {"value":0}
  v437:u64 = call(v406,v405,v431,v435,v436) {"function":"f35"}
  v438:u64 = const() {"value":4043309375}
  v439:u64 = call(v406,v405,v438) {"function":"f30"}
  v440:u64 = const() {"value":858112}
  v441:u64 = int.add.wrap(v440,v436)
  v442:usize = int.cast(v441) {"mode":"wrap"}
  v443:u64 = buffer.load.u64.le(v405,v442)
  v444:u64 = call(v406,v405,v436) {"function":"f30"}
  v445:u64 = const() {"value":8}
  v446:u64 = int.mul.wrap(v411,v445)
  v447:u64 = int.add.wrap(v432,v446)
  v448:u64 = int.add.wrap(v440,v447)
  v449:usize = int.cast(v448) {"mode":"wrap"}
  v450:u64 = buffer.load.u64.le(v405,v449)
  v451:u64 = const() {"value":1}
  v452:u64 = int.add.wrap(v450,v451)
  v453:u64 = int.add.wrap(v452,v413)
  v454:u64 = int.add.wrap(v417,v445)
  v455:u64 = call(v405,v406,v453,v454,v415) {"function":"f39"}
  v456:u64 = int.add.wrap(v440,v445)
  v457:usize = int.cast(v456) {"mode":"wrap"}
  v458:u64 = buffer.load.u64.le(v405,v457)
  v459:bool = compare.ne(v458,v436)
  branch v459 b40(v405,v406) b41(v405,v406,v411,v414,v415,v416,v417,v443)
block b39(v418:mutbuf,v419:mutbuf,v423:u64,v424:u64,v425:u64,v426:u64,v427:u64,v429:u64,v430:u64)
  v558:u64 = const() {"value":13}
  v559:bool = compare.eq(v425,v558)
  branch v559 b44(v418,v419,v423,v424,v426,v427,v429,v430) b45(v418,v419,v423,v424,v426,v429,v430,v559)
block b40(v460:mutbuf,v461:mutbuf)
  v488:u64 = const() {"value":858112}
  v489:u64 = const() {"value":8}
  v490:u64 = int.add.wrap(v488,v489)
  v491:usize = int.cast(v490) {"mode":"wrap"}
  v492:u64 = buffer.load.u64.le(v460,v491)
  v493:u32 = int.cast(v492) {"mode":"wrap"}
  ret(v493)
block b41(v474:mutbuf,v475:mutbuf,v480:u64,v483:u64,v484:u64,v485:u64,v486:u64,v487:u64)
  v494:u64 = const() {"value":858112}
  v495:u64 = const() {"value":0}
  v496:u64 = int.add.wrap(v494,v495)
  v497:usize = int.cast(v496) {"mode":"wrap"}
  v498:u64 = buffer.load.u64.le(v474,v497)
  v499:u64 = int.sub.wrap(v498,v487)
  v500:u64 = const() {"value":2}
  v501:u64 = int.shr.checked(v499,v500)
  v502:u64 = const() {"value":262144}
  v503:bool = compare.ge(v501,v502)
  branch v503 b42(v474,v475) b43(v474,v475,v480,v483,v484,v485,v486,v487,v501)
block b42(v504:mutbuf,v505:mutbuf)
  v534:u64 = const() {"value":4294967295}
  v535:u32 = int.cast(v534) {"mode":"wrap"}
  ret(v535)
block b43(v519:mutbuf,v520:mutbuf,v525:u64,v528:u64,v529:u64,v530:u64,v531:u64,v532:u64,v533:u64)
  v536:u64 = const() {"value":1409286144}
  v537:u64 = const() {"value":5}
  v538:u64 = int.shl.checked(v533,v537)
  v539:u64 = bit.or(v536,v538)
  v540:u64 = call(v520,v532,v539) {"function":"f31"}
  v541:u64 = const() {"value":858112}
  v542:u64 = const() {"value":64}
  v543:u64 = const() {"value":8}
  v544:u64 = int.mul.wrap(v525,v543)
  v545:u64 = int.add.wrap(v542,v544)
  v546:u64 = int.add.wrap(v541,v545)
  v547:usize = int.cast(v546) {"mode":"wrap"}
  v548:u64 = buffer.load.u64.le(v519,v547)
  v549:u64 = const() {"value":1}
  v550:u64 = int.add.wrap(v548,v549)
  v551:u64 = int.add.wrap(v550,v528)
  v552:u64 = int.add.wrap(v531,v543)
  v553:u64 = int.mul.wrap(v529,v543)
  v554:u64 = int.add.wrap(v552,v553)
  v555:u64 = int.sub.wrap(v530,v529)
  v556:u64 = int.sub.wrap(v555,v549)
  v557:u64 = call(v519,v520,v551,v554,v556) {"function":"f39"}
  jump b55(v519,v520,v525,v530,v531)
block b44(v560:mutbuf,v561:mutbuf,v565:u64,v566:u64,v568:u64,v569:u64,v571:u64,v572:u64)
  v588:bool = compare.eq(v569,v566)
  jump b45(v560,v561,v565,v566,v568,v571,v572,v588)
block b45(v574:mutbuf,v575:mutbuf,v579:u64,v580:u64,v582:u64,v585:u64,v586:u64,v587:bool)
  branch v587 b46(v574,v575,v579,v580,v582,v585,v586) b47(v574,v575,v579,v580,v585,v586,v587)
block b46(v589:mutbuf,v590:mutbuf,v594:u64,v595:u64,v597:u64,v600:u64,v601:u64)
  v617:u64 = const() {"value":8}
  v618:u64 = int.mul.wrap(v600,v617)
  v619:u64 = int.add.wrap(v601,v618)
  v620:u64 = call(v589,v619,v597) {"function":"f46"}
  v621:u64 = const() {"value":1}
  v622:bool = compare.eq(v620,v621)
  jump b47(v589,v590,v594,v595,v600,v601,v622)
block b47(v603:mutbuf,v604:mutbuf,v608:u64,v609:u64,v614:u64,v615:u64,v616:bool)
  branch v616 b48(v603,v604,v609,v614,v615) b49(v603,v604,v608,v609,v614,v615)
block b48(v623:mutbuf,v624:mutbuf,v629:u64,v634:u64,v635:u64)
  v649:u64 = const() {"value":858112}
  v650:u64 = const() {"value":64}
  v651:u64 = const() {"value":8}
  v652:u64 = int.mul.wrap(v629,v651)
  v653:u64 = int.add.wrap(v650,v652)
  v654:u64 = int.add.wrap(v649,v653)
  v655:usize = int.cast(v654) {"mode":"wrap"}
  v656:u64 = buffer.load.u64.le(v623,v655)
  v657:u64 = const() {"value":1}
  v658:u64 = int.add.wrap(v656,v657)
  v659:u64 = call(v623,v624,v658,v635,v634) {"function":"f39"}
  jump b55(v623,v624,v629,v634,v635)
block b49(v636:mutbuf,v637:mutbuf,v641:u64,v642:u64,v647:u64,v648:u64)
  v660:u64 = call(v636,v637,v641) {"function":"f40"}
  jump b55(v636,v637,v642,v647,v648)
block b55(v726:mutbuf,v727:mutbuf,v732:u64,v737:u64,v738:u64)
  v739:u64 = const() {"value":858112}
  v740:u64 = const() {"value":8}
  v741:u64 = int.add.wrap(v739,v740)
  v742:usize = int.cast(v741) {"mode":"wrap"}
  v743:u64 = buffer.load.u64.le(v726,v742)
  v744:u64 = const() {"value":0}
  v745:bool = compare.ne(v743,v744)
  branch v745 b56(v726,v727) b57(v726,v727,v732,v737,v738)
block b56(v746:mutbuf,v747:mutbuf)
  v772:u64 = const() {"value":858112}
  v773:u64 = const() {"value":8}
  v774:u64 = int.add.wrap(v772,v773)
  v775:usize = int.cast(v774) {"mode":"wrap"}
  v776:u64 = buffer.load.u64.le(v746,v775)
  v777:u32 = int.cast(v776) {"mode":"wrap"}
  ret(v777)
block b57(v759:mutbuf,v760:mutbuf,v765:u64,v770:u64,v771:u64)
  v778:u64 = const() {"value":8}
  v779:u64 = int.mul.wrap(v770,v778)
  v780:u64 = int.add.wrap(v771,v779)
  jump b24(v759,v760,v780,v765)
block b58(v784:mutbuf,v785:mutbuf)
  v798:u64 = const() {"value":4294967295}
  v799:u32 = int.cast(v798) {"mode":"wrap"}
  ret(v799)
block b59(v791:mutbuf,v792:mutbuf)
  v800:u64 = const() {"value":858112}
  v801:u64 = const() {"value":0}
  v802:u64 = int.add.wrap(v800,v801)
  v803:usize = int.cast(v802) {"mode":"wrap"}
  v804:u64 = buffer.load.u64.le(v791,v803)
  v805:u32 = int.cast(v804) {"mode":"wrap"}
  ret(v805)
end
fn f28(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":1}
  v4:u64 = const() {"value":40}
  v5:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4,v5,v5,v5,v5,v5,v5)
block b1(v6:mutbuf,v7:u64,v8:u64,v9:u64,v10:u64,v11:u64,v12:u64,v13:u64,v14:u64,v15:u64,v16:u64)
  v17:u64 = const() {"value":1048568}
  v18:usize = int.cast(v17) {"mode":"wrap"}
  v19:u64 = buffer.load.u64.le(v6,v18)
  v20:bool = compare.lt(v10,v19)
  branch v20 b2(v6,v7,v8,v9,v10,v11,v12,v13,v14,v15,v16) b3(v6,v7,v8,v11,v12,v15)
block b2(v21:mutbuf,v22:u64,v23:u64,v24:u64,v25:u64,v26:u64,v27:u64,v28:u64,v29:u64,v30:u64,v31:u64)
  v43:u64 = const() {"value":1048568}
  v44:usize = int.cast(v43) {"mode":"wrap"}
  v45:u64 = buffer.load.u64.le(v21,v44)
  v46:u64 = int.sub.wrap(v45,v25)
  v47:u64 = const() {"value":40}
  v48:bool = compare.lt(v46,v47)
  branch v48 b4(v21) b5(v21,v22,v23,v24,v25,v26,v27,v28,v29,v30,v31)
block b3(v32:mutbuf,v33:u64,v34:u64,v37:u64,v38:u64,v41:u64)
  v1691:u64 = const() {"value":3}
  v1692:bool = compare.eq(v41,v1691)
  v1693:bool = compare.eq(v37,v34)
  v1694:bool = bool.and(v1692,v1693)
  v1695:bool = compare.eq(v38,v33)
  v1696:bool = bool.and(v1694,v1695)
  v1697:u64 = const() {"value":1}
  v1698:u64 = const() {"value":0}
  v1699:u64 = select(v1696,v1697,v1698)
  ret(v1699)
block b4(v49:mutbuf)
  v71:u64 = const() {"value":0}
  ret(v71)
block b5(v60:mutbuf,v61:u64,v62:u64,v63:u64,v64:u64,v65:u64,v66:u64,v67:u64,v68:u64,v69:u64,v70:u64)
  v72:u64 = const() {"value":32}
  v73:u64 = int.add.wrap(v64,v72)
  v74:usize = int.cast(v73) {"mode":"wrap"}
  v75:u64 = buffer.load.u64.le(v60,v74)
  v76:u64 = const() {"value":40}
  v77:u64 = int.add.wrap(v64,v76)
  v78:u64 = const() {"value":129}
  v79:bool = compare.gt(v75,v78)
  branch v79 b7(v60,v61,v62,v63,v64,v65,v66,v67,v68,v69,v70,v75,v77,v79) b6(v60,v61,v62,v63,v64,v65,v66,v67,v68,v69,v70,v75,v77)
block b6(v80:mutbuf,v81:u64,v82:u64,v83:u64,v84:u64,v85:u64,v86:u64,v87:u64,v88:u64,v89:u64,v90:u64,v91:u64,v92:u64)
  v108:u64 = const() {"value":1048568}
  v109:usize = int.cast(v108) {"mode":"wrap"}
  v110:u64 = buffer.load.u64.le(v80,v109)
  v111:u64 = int.sub.wrap(v110,v92)
  v112:u64 = const() {"value":8}
  v113:u64 = int.mul.wrap(v91,v112)
  v114:bool = compare.lt(v111,v113)
  jump b7(v80,v81,v82,v83,v84,v85,v86,v87,v88,v89,v90,v91,v92,v114)
block b7(v94:mutbuf,v95:u64,v96:u64,v97:u64,v98:u64,v99:u64,v100:u64,v101:u64,v102:u64,v103:u64,v104:u64,v105:u64,v106:u64,v107:bool)
  branch v107 b8(v94) b9(v94,v95,v96,v97,v98,v99,v100,v101,v102,v103,v104,v105,v106)
block b8(v115:mutbuf)
  v141:u64 = const() {"value":0}
  ret(v141)
block b9(v128:mutbuf,v129:u64,v130:u64,v131:u64,v132:u64,v133:u64,v134:u64,v135:u64,v136:u64,v137:u64,v138:u64,v139:u64,v140:u64)
  v142:u64 = const() {"value":0}
  jump b10(v128,v129,v130,v131,v132,v133,v134,v135,v136,v137,v138,v139,v140,v142,v142)
block b10(v143:mutbuf,v144:u64,v145:u64,v146:u64,v147:u64,v148:u64,v149:u64,v150:u64,v151:u64,v152:u64,v153:u64,v154:u64,v155:u64,v156:u64,v157:u64)
  v158:bool = compare.lt(v157,v154)
  branch v158 b11(v143,v144,v145,v146,v147,v148,v149,v150,v151,v152,v153,v154,v155,v156,v157) b12(v143,v144,v145,v146,v147,v148,v149,v150,v151,v152,v153,v154,v155,v156)
block b11(v159:mutbuf,v160:u64,v161:u64,v162:u64,v163:u64,v164:u64,v165:u64,v166:u64,v167:u64,v168:u64,v169:u64,v170:u64,v171:u64,v172:u64,v173:u64)
  v189:u64 = const() {"value":8}
  v190:u64 = int.mul.wrap(v173,v189)
  v191:u64 = int.add.wrap(v171,v190)
  v192:usize = int.cast(v191) {"mode":"wrap"}
  v193:u64 = buffer.load.u64.le(v159,v192)
  v194:bool = compare.gt(v193,v172)
  v195:u64 = select(v194,v193,v172)
  v196:u64 = const() {"value":3520}
  v197:bool = compare.ge(v193,v196)
  branch v197 b13(v159) b14(v159,v160,v161,v162,v163,v164,v165,v166,v167,v168,v169,v170,v171,v195,v173)
block b12(v174:mutbuf,v175:u64,v176:u64,v177:u64,v178:u64,v179:u64,v180:u64,v181:u64,v182:u64,v183:u64,v184:u64,v185:u64,v186:u64,v187:u64)
  v233:usize = int.cast(v178) {"mode":"wrap"}
  v234:u64 = buffer.load.u64.le(v174,v233)
  v235:u64 = const() {"value":8}
  v236:u64 = int.add.wrap(v178,v235)
  v237:usize = int.cast(v236) {"mode":"wrap"}
  v238:u64 = buffer.load.u64.le(v174,v237)
  v239:u64 = const() {"value":16}
  v240:u64 = int.add.wrap(v178,v239)
  v241:usize = int.cast(v240) {"mode":"wrap"}
  v242:u64 = buffer.load.u64.le(v174,v241)
  v243:u64 = const() {"value":24}
  v244:u64 = int.add.wrap(v178,v243)
  v245:usize = int.cast(v244) {"mode":"wrap"}
  v246:u64 = buffer.load.u64.le(v174,v245)
  v247:u64 = const() {"value":1}
  v248:bool = compare.ne(v234,v247)
  v249:u64 = const() {"value":1984}
  v250:bool = compare.ge(v187,v249)
  v251:bool = bool.and(v248,v250)
  branch v251 b15(v174,v175,v176,v177,v178,v179,v180,v181,v182,v183,v184,v185,v186,v187,v234,v238,v242,v246) b17(v174,v175,v176,v177,v178,v179,v180,v181,v182,v183,v184,v185,v186,v234,v238,v242,v246)
block b13(v198:mutbuf)
  v230:u64 = const() {"value":0}
  ret(v230)
block b14(v214:mutbuf,v215:u64,v216:u64,v217:u64,v218:u64,v219:u64,v220:u64,v221:u64,v222:u64,v223:u64,v224:u64,v225:u64,v226:u64,v227:u64,v228:u64)
  v231:u64 = const() {"value":1}
  v232:u64 = int.add.wrap(v228,v231)
  jump b10(v214,v215,v216,v217,v218,v219,v220,v221,v222,v223,v224,v225,v226,v227,v232)
block b15(v252:mutbuf,v253:u64,v254:u64,v255:u64,v256:u64,v257:u64,v258:u64,v259:u64,v260:u64,v261:u64,v262:u64,v263:u64,v264:u64,v265:u64,v267:u64,v268:u64,v269:u64,v270:u64)
  v290:u64 = call(v252,v259,v265) {"function":"f47"}
  jump b17(v252,v253,v254,v255,v256,v257,v258,v259,v260,v261,v262,v263,v264,v267,v268,v269,v270)
block b17(v291:mutbuf,v292:u64,v293:u64,v294:u64,v295:u64,v296:u64,v297:u64,v298:u64,v299:u64,v300:u64,v301:u64,v302:u64,v303:u64,v306:u64,v307:u64,v308:u64,v309:u64)
  v310:u64 = const() {"value":1}
  v311:bool = compare.eq(v306,v310)
  branch v311 b18(v291,v292,v293,v295,v296,v297,v300,v301,v302,v303,v307,v308,v309) b19(v291,v292,v293,v294,v295,v296,v297,v298,v299,v300,v301,v302,v303,v306,v307,v308,v309)
block b18(v312:mutbuf,v313:u64,v314:u64,v316:u64,v317:u64,v318:u64,v321:u64,v322:u64,v323:u64,v324:u64,v328:u64,v329:u64,v330:u64)
  v350:u64 = const() {"value":0}
  v351:bool = compare.ne(v321,v350)
  v352:u64 = const() {"value":3}
  v353:bool = compare.ne(v321,v352)
  v354:bool = bool.and(v351,v353)
  v355:bool = compare.ne(v328,v318)
  v356:bool = bool.or(v354,v355)
  v357:bool = compare.ge(v328,v313)
  v358:bool = bool.or(v356,v357)
  v359:u64 = const() {"value":64}
  v360:bool = compare.gt(v329,v359)
  v361:bool = bool.or(v358,v360)
  v362:bool = compare.ne(v323,v350)
  v363:bool = bool.or(v361,v362)
  branch v363 b20(v312) b21(v312,v313,v314,v316,v317,v318,v322,v323,v324,v328,v329,v330)
block b19(v331:mutbuf,v332:u64,v333:u64,v334:u64,v335:u64,v336:u64,v337:u64,v338:u64,v339:u64,v340:u64,v341:u64,v342:u64,v343:u64,v346:u64,v347:u64,v348:u64,v349:u64)
  v510:u64 = const() {"value":2}
  v511:bool = compare.eq(v346,v510)
  branch v511 b26(v331,v332,v333,v334,v335,v336,v337,v338,v339,v340,v341,v342,v343,v347,v348,v349) b27(v331,v332,v333,v334,v336,v337,v338,v339,v340,v341,v342,v343,v346,v347,v348,v349)
block b20(v364:mutbuf)
  v402:u64 = const() {"value":0}
  ret(v402)
block b21(v383:mutbuf,v384:u64,v385:u64,v387:u64,v388:u64,v389:u64,v393:u64,v394:u64,v395:u64,v399:u64,v400:u64,v401:u64)
  v403:u64 = const() {"value":0}
  v404:bool = compare.eq(v399,v403)
  v405:u64 = const() {"value":3}
  v406:bool = compare.ne(v400,v405)
  v407:u64 = const() {"value":32}
  v408:bool = compare.ne(v401,v407)
  v409:bool = bool.or(v406,v408)
  v410:bool = bool.and(v404,v409)
  branch v410 b22(v383) b23(v383,v384,v385,v387,v388,v389,v393,v394,v395,v399,v401)
block b22(v411:mutbuf)
  v449:u64 = const() {"value":0}
  ret(v449)
block b23(v430:mutbuf,v431:u64,v432:u64,v434:u64,v435:u64,v436:u64,v440:u64,v441:u64,v442:u64,v446:u64,v448:u64)
  v450:u64 = const() {"value":0}
  v451:bool = compare.eq(v448,v450)
  v452:u64 = const() {"value":1}
  v453:u64 = select(v451,v450,v452)
  v454:u64 = int.add.wrap(v436,v452)
  v455:u64 = const() {"value":6200}
  v456:bool = compare.ge(v440,v455)
  branch v456 b24(v430) b25(v430,v431,v432,v453,v434,v435,v454,v446,v450,v452,v440,v441,v442)
block b24(v457:mutbuf)
  v495:u64 = const() {"value":0}
  ret(v495)
block b25(v476:mutbuf,v477:u64,v478:u64,v479:u64,v480:u64,v481:u64,v482:u64,v483:u64,v484:u64,v485:u64,v486:u64,v487:u64,v488:u64)
  v496:u64 = const() {"value":858112}
  v497:u64 = const() {"value":64}
  v498:u64 = const() {"value":8}
  v499:u64 = int.mul.wrap(v483,v498)
  v500:u64 = int.add.wrap(v497,v499)
  v501:u64 = int.add.wrap(v496,v500)
  v502:usize = int.cast(v501) {"mode":"wrap"}
  _ = buffer.store.u64.le(v476,v502,v486)
  v503:u64 = const() {"value":4096}
  v504:u64 = int.mul.wrap(v486,v498)
  v505:u64 = int.add.wrap(v503,v504)
  v506:u64 = int.add.wrap(v496,v505)
  v507:usize = int.cast(v506) {"mode":"wrap"}
  _ = buffer.store.u64.le(v476,v507,v480)
  v508:u64 = const() {"value":1}
  v509:u64 = int.add.wrap(v486,v508)
  jump b76(v476,v477,v478,v479,v481,v482,v483,v484,v485,v509,v487,v488)
block b26(v512:mutbuf,v513:u64,v514:u64,v515:u64,v516:u64,v517:u64,v518:u64,v519:u64,v520:u64,v521:u64,v522:u64,v523:u64,v524:u64,v528:u64,v529:u64,v530:u64)
  v550:u64 = const() {"value":1}
  v551:bool = compare.ne(v521,v550)
  v552:u64 = const() {"value":3}
  v553:bool = compare.ne(v521,v552)
  v554:bool = bool.and(v551,v553)
  v555:u64 = const() {"value":512}
  v556:bool = compare.ge(v528,v555)
  v557:bool = bool.or(v554,v556)
  v558:u64 = const() {"value":64}
  v559:bool = compare.gt(v523,v558)
  v560:bool = bool.or(v557,v559)
  v561:u64 = const() {"value":0}
  v562:bool = compare.ne(v529,v561)
  v563:bool = bool.or(v560,v562)
  v564:bool = compare.ne(v530,v561)
  v565:bool = bool.or(v563,v564)
  branch v565 b28(v512) b29(v512,v513,v514,v515,v516,v517,v518,v519,v520,v522,v523,v524,v528)
block b27(v531:mutbuf,v532:u64,v533:u64,v534:u64,v536:u64,v537:u64,v538:u64,v539:u64,v540:u64,v541:u64,v542:u64,v543:u64,v546:u64,v547:u64,v548:u64,v549:u64)
  v1009:u64 = const() {"value":2}
  v1010:bool = compare.ne(v540,v1009)
  v1011:u64 = const() {"value":3}
  v1012:bool = compare.lt(v546,v1011)
  v1013:bool = bool.or(v1010,v1012)
  v1014:u64 = const() {"value":39}
  v1015:bool = compare.gt(v546,v1014)
  v1016:bool = bool.or(v1013,v1015)
  branch v1016 b46(v531) b47(v531,v532,v533,v534,v536,v537,v538,v539,v540,v541,v542,v543,v546,v547,v548,v549)
block b28(v566:mutbuf)
  v604:u64 = const() {"value":0}
  ret(v604)
block b29(v585:mutbuf,v586:u64,v587:u64,v588:u64,v589:u64,v590:u64,v591:u64,v592:u64,v593:u64,v595:u64,v596:u64,v597:u64,v601:u64)
  v605:u64 = const() {"value":858112}
  v606:u64 = const() {"value":64}
  v607:u64 = const() {"value":8}
  v608:u64 = int.mul.wrap(v592,v607)
  v609:u64 = int.add.wrap(v606,v608)
  v610:u64 = int.add.wrap(v605,v609)
  v611:usize = int.cast(v610) {"mode":"wrap"}
  v612:u64 = buffer.load.u64.le(v585,v611)
  v613:u64 = int.add.wrap(v612,v601)
  v614:u64 = const() {"value":2}
  v615:u64 = int.add.wrap(v613,v614)
  v616:u64 = const() {"value":6200}
  v617:bool = compare.gt(v615,v616)
  branch v617 b30(v585) b31(v585,v586,v587,v588,v589,v590,v591,v592,v593,v595,v596,v597,v601,v615)
block b30(v618:mutbuf)
  v658:u64 = const() {"value":0}
  ret(v658)
block b31(v638:mutbuf,v639:u64,v640:u64,v641:u64,v642:u64,v643:u64,v644:u64,v645:u64,v646:u64,v648:u64,v649:u64,v650:u64,v654:u64,v657:u64)
  v659:bool = compare.gt(v657,v648)
  v660:u64 = select(v659,v657,v648)
  v661:u64 = const() {"value":858112}
  v662:u64 = const() {"value":4096}
  v663:u64 = const() {"value":1}
  v664:u64 = int.sub.wrap(v657,v663)
  v665:u64 = const() {"value":8}
  v666:u64 = int.mul.wrap(v664,v665)
  v667:u64 = int.add.wrap(v662,v666)
  v668:u64 = int.add.wrap(v661,v667)
  v669:usize = int.cast(v668) {"mode":"wrap"}
  v670:u64 = buffer.load.u64.le(v638,v669)
  v671:u64 = const() {"value":0}
  v672:bool = compare.ne(v670,v671)
  branch v672 b33(v638,v639,v640,v641,v642,v643,v644,v645,v646,v660,v649,v650,v657,v672) b32(v638,v639,v640,v641,v642,v643,v644,v645,v646,v660,v649,v650,v654,v657)
block b32(v673:mutbuf,v674:u64,v675:u64,v676:u64,v677:u64,v678:u64,v679:u64,v680:u64,v681:u64,v683:u64,v684:u64,v685:u64,v689:u64,v692:u64)
  v715:u64 = const() {"value":0}
  v716:bool = compare.eq(v681,v715)
  v717:bool = compare.ne(v689,v715)
  v718:bool = bool.and(v716,v717)
  jump b33(v673,v674,v675,v676,v677,v678,v679,v680,v681,v683,v684,v685,v692,v718)
block b33(v694:mutbuf,v695:u64,v696:u64,v697:u64,v698:u64,v699:u64,v700:u64,v701:u64,v702:u64,v704:u64,v705:u64,v706:u64,v713:u64,v714:bool)
  branch v714 b34(v694) b35(v694,v695,v696,v697,v698,v699,v700,v701,v702,v704,v705,v706,v713)
block b34(v719:mutbuf)
  v759:u64 = const() {"value":0}
  ret(v759)
block b35(v739:mutbuf,v740:u64,v741:u64,v742:u64,v743:u64,v744:u64,v745:u64,v746:u64,v747:u64,v749:u64,v750:u64,v751:u64,v758:u64)
  v760:u64 = const() {"value":0}
  v761:bool = compare.eq(v747,v760)
  branch v761 b36(v739,v740,v741,v742,v743,v744,v745,v746,v747,v749,v750,v751,v758) b45(v739,v740,v741,v742,v743,v744,v745,v746,v747,v749,v750,v751,v758)
block b36(v762:mutbuf,v763:u64,v764:u64,v765:u64,v766:u64,v767:u64,v768:u64,v769:u64,v770:u64,v772:u64,v773:u64,v774:u64,v781:u64)
  v802:u64 = const() {"value":858112}
  v803:u64 = const() {"value":4096}
  v804:u64 = const() {"value":64}
  v805:u64 = const() {"value":8}
  v806:u64 = int.mul.wrap(v769,v805)
  v807:u64 = int.add.wrap(v804,v806)
  v808:u64 = int.add.wrap(v802,v807)
  v809:usize = int.cast(v808) {"mode":"wrap"}
  v810:u64 = buffer.load.u64.le(v762,v809)
  v811:u64 = int.mul.wrap(v810,v805)
  v812:u64 = int.add.wrap(v803,v811)
  v813:u64 = int.add.wrap(v802,v812)
  v814:usize = int.cast(v813) {"mode":"wrap"}
  v815:u64 = buffer.load.u64.le(v762,v814)
  v816:u64 = const() {"value":16}
  v817:u64 = int.add.wrap(v815,v816)
  v818:usize = int.cast(v817) {"mode":"wrap"}
  v819:u64 = buffer.load.u64.le(v762,v818)
  v820:bool = compare.ne(v773,v819)
  branch v820 b38(v762) b39(v762,v763,v764,v765,v766,v767,v768,v769,v770,v772,v773,v774,v781)
block b38(v821:mutbuf)
  v861:u64 = const() {"value":0}
  ret(v861)
block b39(v841:mutbuf,v842:u64,v843:u64,v844:u64,v845:u64,v846:u64,v847:u64,v848:u64,v849:u64,v851:u64,v852:u64,v853:u64,v860:u64)
  v862:u64 = const() {"value":0}
  jump b40(v841,v842,v843,v844,v845,v846,v847,v848,v849,v851,v852,v853,v860,v862)
block b40(v863:mutbuf,v864:u64,v865:u64,v866:u64,v867:u64,v868:u64,v869:u64,v870:u64,v871:u64,v873:u64,v874:u64,v875:u64,v882:u64,v883:u64)
  v884:bool = compare.lt(v883,v874)
  branch v884 b41(v863,v864,v865,v866,v867,v868,v869,v870,v871,v873,v874,v875,v882,v883) b45(v863,v864,v865,v866,v867,v868,v869,v870,v871,v873,v874,v875,v882)
block b41(v885:mutbuf,v886:u64,v887:u64,v888:u64,v889:u64,v890:u64,v891:u64,v892:u64,v893:u64,v895:u64,v896:u64,v897:u64,v904:u64,v905:u64)
  v927:u64 = const() {"value":8}
  v928:u64 = int.mul.wrap(v927,v905)
  v929:u64 = int.add.wrap(v897,v928)
  v930:usize = int.cast(v929) {"mode":"wrap"}
  v931:u64 = buffer.load.u64.le(v885,v930)
  v932:bool = compare.ne(v931,v905)
  branch v932 b43(v885) b44(v885,v886,v887,v888,v889,v890,v891,v892,v893,v895,v896,v897,v904,v905)
block b43(v933:mutbuf)
  v975:u64 = const() {"value":0}
  ret(v975)
block b44(v954:mutbuf,v955:u64,v956:u64,v957:u64,v958:u64,v959:u64,v960:u64,v961:u64,v962:u64,v964:u64,v965:u64,v966:u64,v973:u64,v974:u64)
  v976:u64 = const() {"value":1}
  v977:u64 = int.add.wrap(v974,v976)
  jump b40(v954,v955,v956,v957,v958,v959,v960,v961,v962,v964,v965,v966,v973,v977)
block b45(v978:mutbuf,v979:u64,v980:u64,v981:u64,v982:u64,v983:u64,v984:u64,v985:u64,v986:u64,v988:u64,v989:u64,v990:u64,v997:u64)
  v998:u64 = const() {"value":2}
  v999:u64 = const() {"value":1}
  v1000:u64 = int.add.wrap(v986,v999)
  v1001:u64 = const() {"value":858112}
  v1002:u64 = const() {"value":4096}
  v1003:u64 = int.sub.wrap(v997,v999)
  v1004:u64 = const() {"value":8}
  v1005:u64 = int.mul.wrap(v1003,v1004)
  v1006:u64 = int.add.wrap(v1002,v1005)
  v1007:u64 = int.add.wrap(v1001,v1006)
  v1008:usize = int.cast(v1007) {"mode":"wrap"}
  _ = buffer.store.u64.le(v978,v1008,v982)
  jump b76(v978,v979,v980,v981,v983,v984,v985,v1000,v998,v988,v989,v990)
block b46(v1017:mutbuf)
  v1055:u64 = const() {"value":0}
  ret(v1055)
block b47(v1036:mutbuf,v1037:u64,v1038:u64,v1039:u64,v1041:u64,v1042:u64,v1043:u64,v1044:u64,v1045:u64,v1046:u64,v1047:u64,v1048:u64,v1051:u64,v1052:u64,v1053:u64,v1054:u64)
  v1056:u64 = const() {"value":3}
  v1057:bool = compare.eq(v1051,v1056)
  branch v1057 b48(v1036,v1037,v1038,v1039,v1041,v1042,v1043,v1044,v1046,v1047,v1048,v1051,v1052,v1053,v1054) b49(v1036,v1037,v1038,v1039,v1041,v1042,v1043,v1044,v1045,v1046,v1047,v1048,v1051,v1052,v1053,v1054)
block b48(v1058:mutbuf,v1059:u64,v1060:u64,v1061:u64,v1063:u64,v1064:u64,v1065:u64,v1066:u64,v1068:u64,v1069:u64,v1070:u64,v1073:u64,v1074:u64,v1075:u64,v1076:u64)
  v1096:bool = compare.ne(v1069,v1061)
  v1097:u64 = const() {"value":0}
  v1098:bool = compare.ne(v1074,v1097)
  v1099:bool = bool.or(v1096,v1098)
  v1100:bool = compare.ne(v1075,v1097)
  v1101:bool = bool.or(v1099,v1100)
  v1102:bool = compare.ne(v1076,v1097)
  v1103:bool = bool.or(v1101,v1102)
  branch v1103 b50(v1058) b51(v1058,v1059,v1060,v1061,v1063,v1064,v1065,v1066,v1068,v1069,v1070,v1073,v1074,v1075)
block b49(v1077:mutbuf,v1078:u64,v1079:u64,v1080:u64,v1082:u64,v1083:u64,v1084:u64,v1085:u64,v1086:u64,v1087:u64,v1088:u64,v1089:u64,v1092:u64,v1093:u64,v1094:u64,v1095:u64)
  v1144:u64 = const() {"value":4}
  v1145:bool = compare.eq(v1092,v1144)
  branch v1145 b52(v1077,v1078,v1079,v1080,v1082,v1083,v1084,v1085,v1087,v1088,v1089,v1092,v1093,v1094,v1095) b53(v1077,v1078,v1079,v1080,v1082,v1083,v1084,v1085,v1086,v1087,v1088,v1089,v1092,v1093,v1094,v1095)
block b50(v1104:mutbuf)
  v1142:u64 = const() {"value":0}
  ret(v1142)
block b51(v1123:mutbuf,v1124:u64,v1125:u64,v1126:u64,v1128:u64,v1129:u64,v1130:u64,v1131:u64,v1133:u64,v1134:u64,v1135:u64,v1138:u64,v1139:u64,v1140:u64)
  v1143:u64 = const() {"value":3}
  jump b69(v1123,v1124,v1125,v1126,v1128,v1129,v1130,v1131,v1143,v1133,v1134,v1135,v1138,v1139,v1140)
block b52(v1146:mutbuf,v1147:u64,v1148:u64,v1149:u64,v1151:u64,v1152:u64,v1153:u64,v1154:u64,v1156:u64,v1157:u64,v1158:u64,v1161:u64,v1162:u64,v1163:u64,v1164:u64)
  v1184:u64 = const() {"value":512}
  v1185:bool = compare.ge(v1162,v1184)
  v1186:u64 = const() {"value":64}
  v1187:bool = compare.gt(v1157,v1186)
  v1188:bool = bool.or(v1185,v1187)
  v1189:u64 = const() {"value":0}
  v1190:bool = compare.ne(v1163,v1189)
  v1191:bool = bool.or(v1188,v1190)
  v1192:bool = compare.ne(v1164,v1189)
  v1193:bool = bool.or(v1191,v1192)
  branch v1193 b54(v1146) b55(v1146,v1147,v1148,v1149,v1151,v1152,v1153,v1154,v1156,v1157,v1158,v1161,v1162,v1163)
block b53(v1165:mutbuf,v1166:u64,v1167:u64,v1168:u64,v1170:u64,v1171:u64,v1172:u64,v1173:u64,v1174:u64,v1175:u64,v1176:u64,v1177:u64,v1180:u64,v1181:u64,v1182:u64,v1183:u64)
  v1234:u64 = const() {"value":5}
  v1235:bool = compare.eq(v1180,v1234)
  branch v1235 b56(v1165,v1166,v1167,v1168,v1170,v1171,v1172,v1173,v1175,v1176,v1177,v1180,v1181,v1182,v1183) b57(v1165,v1166,v1167,v1168,v1170,v1171,v1172,v1173,v1174,v1175,v1176,v1177,v1180,v1181,v1182,v1183)
block b54(v1194:mutbuf)
  v1232:u64 = const() {"value":0}
  ret(v1232)
block b55(v1213:mutbuf,v1214:u64,v1215:u64,v1216:u64,v1218:u64,v1219:u64,v1220:u64,v1221:u64,v1223:u64,v1224:u64,v1225:u64,v1228:u64,v1229:u64,v1230:u64)
  v1233:u64 = const() {"value":3}
  jump b69(v1213,v1214,v1215,v1216,v1218,v1219,v1220,v1221,v1233,v1223,v1224,v1225,v1228,v1229,v1230)
block b56(v1236:mutbuf,v1237:u64,v1238:u64,v1239:u64,v1241:u64,v1242:u64,v1243:u64,v1244:u64,v1246:u64,v1247:u64,v1248:u64,v1251:u64,v1252:u64,v1253:u64,v1254:u64)
  v1274:u64 = const() {"value":512}
  v1275:bool = compare.ge(v1252,v1274)
  v1276:bool = compare.ge(v1253,v1274)
  v1277:bool = bool.or(v1275,v1276)
  v1278:u64 = const() {"value":64}
  v1279:bool = compare.gt(v1254,v1278)
  v1280:bool = bool.or(v1277,v1279)
  v1281:bool = compare.le(v1247,v1254)
  v1282:bool = bool.or(v1280,v1281)
  v1283:u64 = const() {"value":65}
  v1284:u64 = int.add.wrap(v1254,v1283)
  v1285:bool = compare.gt(v1247,v1284)
  v1286:bool = bool.or(v1282,v1285)
  branch v1286 b58(v1236) b59(v1236,v1237,v1238,v1239,v1241,v1242,v1243,v1244,v1246,v1247,v1248,v1251,v1252,v1253)
block b57(v1255:mutbuf,v1256:u64,v1257:u64,v1258:u64,v1260:u64,v1261:u64,v1262:u64,v1263:u64,v1264:u64,v1265:u64,v1266:u64,v1267:u64,v1270:u64,v1271:u64,v1272:u64,v1273:u64)
  v1327:u64 = const() {"value":1984}
  v1328:bool = compare.ge(v1271,v1327)
  branch v1328 b60(v1255,v1256,v1257,v1258,v1260,v1261,v1262,v1263,v1264,v1265,v1266,v1267,v1270,v1271,v1272,v1273) b62(v1255,v1256,v1257,v1258,v1260,v1261,v1262,v1263,v1264,v1265,v1266,v1267,v1270,v1271,v1272,v1273)
block b58(v1287:mutbuf)
  v1325:u64 = const() {"value":0}
  ret(v1325)
block b59(v1306:mutbuf,v1307:u64,v1308:u64,v1309:u64,v1311:u64,v1312:u64,v1313:u64,v1314:u64,v1316:u64,v1317:u64,v1318:u64,v1321:u64,v1322:u64,v1323:u64)
  v1326:u64 = const() {"value":3}
  jump b69(v1306,v1307,v1308,v1309,v1311,v1312,v1313,v1314,v1326,v1316,v1317,v1318,v1321,v1322,v1323)
block b60(v1329:mutbuf,v1330:u64,v1331:u64,v1332:u64,v1334:u64,v1335:u64,v1336:u64,v1337:u64,v1338:u64,v1339:u64,v1340:u64,v1341:u64,v1344:u64,v1345:u64,v1346:u64,v1347:u64)
  v1367:u64 = call(v1329,v1336,v1345) {"function":"f47"}
  jump b62(v1329,v1330,v1331,v1332,v1334,v1335,v1336,v1337,v1338,v1339,v1340,v1341,v1344,v1345,v1346,v1347)
block b62(v1368:mutbuf,v1369:u64,v1370:u64,v1371:u64,v1373:u64,v1374:u64,v1375:u64,v1376:u64,v1377:u64,v1378:u64,v1379:u64,v1380:u64,v1383:u64,v1384:u64,v1385:u64,v1386:u64)
  v1387:u64 = const() {"value":3520}
  v1388:bool = compare.ge(v1384,v1387)
  branch v1388 b64(v1368,v1369,v1370,v1371,v1373,v1374,v1375,v1376,v1377,v1378,v1379,v1380,v1383,v1384,v1385,v1388) b63(v1368,v1369,v1370,v1371,v1373,v1374,v1375,v1376,v1377,v1378,v1379,v1380,v1383,v1384,v1385,v1386)
block b63(v1389:mutbuf,v1390:u64,v1391:u64,v1392:u64,v1394:u64,v1395:u64,v1396:u64,v1397:u64,v1398:u64,v1399:u64,v1400:u64,v1401:u64,v1404:u64,v1405:u64,v1406:u64,v1407:u64)
  v1429:u64 = call(v1404,v1407,v1406,v1400,v1390) {"function":"f29"}
  v1430:u64 = const() {"value":0}
  v1431:bool = compare.eq(v1429,v1430)
  jump b64(v1389,v1390,v1391,v1392,v1394,v1395,v1396,v1397,v1398,v1399,v1400,v1401,v1404,v1405,v1406,v1431)
block b64(v1409:mutbuf,v1410:u64,v1411:u64,v1412:u64,v1414:u64,v1415:u64,v1416:u64,v1417:u64,v1418:u64,v1419:u64,v1420:u64,v1421:u64,v1424:u64,v1425:u64,v1426:u64,v1428:bool)
  branch v1428 b65(v1409) b69(v1409,v1410,v1411,v1412,v1414,v1415,v1416,v1417,v1418,v1419,v1420,v1421,v1424,v1425,v1426)
block b65(v1432:mutbuf)
  v1470:u64 = const() {"value":0}
  ret(v1470)
block b69(v1509:mutbuf,v1510:u64,v1511:u64,v1512:u64,v1514:u64,v1515:u64,v1516:u64,v1517:u64,v1518:u64,v1519:u64,v1520:u64,v1521:u64,v1524:u64,v1525:u64,v1526:u64)
  v1528:u64 = const() {"value":4}
  v1529:bool = compare.eq(v1524,v1528)
  v1530:u64 = const() {"value":5}
  v1531:bool = compare.eq(v1524,v1530)
  v1532:bool = bool.or(v1529,v1531)
  branch v1532 b70(v1509,v1510,v1511,v1512,v1514,v1515,v1516,v1517,v1518,v1519,v1520,v1521,v1525,v1526) b76(v1509,v1510,v1511,v1512,v1514,v1515,v1516,v1517,v1518,v1519,v1520,v1521)
block b70(v1533:mutbuf,v1534:u64,v1535:u64,v1536:u64,v1538:u64,v1539:u64,v1540:u64,v1541:u64,v1542:u64,v1543:u64,v1544:u64,v1545:u64,v1549:u64,v1550:u64)
  v1571:u64 = const() {"value":858112}
  v1572:u64 = const() {"value":64}
  v1573:u64 = const() {"value":8}
  v1574:u64 = int.mul.wrap(v1540,v1573)
  v1575:u64 = int.add.wrap(v1572,v1574)
  v1576:u64 = int.add.wrap(v1571,v1575)
  v1577:usize = int.cast(v1576) {"mode":"wrap"}
  v1578:u64 = buffer.load.u64.le(v1533,v1577)
  v1579:bool = compare.gt(v1549,v1550)
  v1580:u64 = select(v1579,v1549,v1550)
  v1581:u64 = int.add.wrap(v1578,v1580)
  v1582:u64 = const() {"value":2}
  v1583:u64 = int.add.wrap(v1581,v1582)
  v1584:u64 = const() {"value":6200}
  v1585:bool = compare.gt(v1583,v1584)
  branch v1585 b72(v1533) b73(v1533,v1534,v1535,v1536,v1538,v1539,v1540,v1541,v1542,v1543,v1544,v1545,v1583)
block b72(v1586:mutbuf)
  v1626:u64 = const() {"value":0}
  ret(v1626)
block b73(v1606:mutbuf,v1607:u64,v1608:u64,v1609:u64,v1611:u64,v1612:u64,v1613:u64,v1614:u64,v1615:u64,v1616:u64,v1617:u64,v1618:u64,v1625:u64)
  v1627:bool = compare.gt(v1625,v1616)
  v1628:u64 = select(v1627,v1625,v1616)
  jump b76(v1606,v1607,v1608,v1609,v1611,v1612,v1613,v1614,v1615,v1628,v1617,v1618)
block b76(v1667:mutbuf,v1668:u64,v1669:u64,v1670:u64,v1672:u64,v1673:u64,v1674:u64,v1675:u64,v1676:u64,v1677:u64,v1678:u64,v1679:u64)
  v1686:u64 = const() {"value":1}
  v1687:u64 = int.add.wrap(v1672,v1686)
  v1688:u64 = const() {"value":8}
  v1689:u64 = int.mul.wrap(v1678,v1688)
  v1690:u64 = int.add.wrap(v1679,v1689)
  jump b1(v1667,v1668,v1669,v1670,v1690,v1687,v1673,v1674,v1675,v1676,v1677)
end
fn f29(v0:u64,v1:u64,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:u64,v1:u64,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":37}
  v6:bool = compare.eq(v0,v5)
  branch v6 b1(v1,v2,v3) b2(v0,v1,v2,v3,v4)
block b1(v8:u64,v9:u64,v10:u64)
  v17:u64 = const() {"value":128}
  v18:bool = compare.eq(v8,v17)
  v19:u64 = const() {"value":1}
  v20:bool = compare.eq(v10,v19)
  v21:bool = bool.and(v18,v20)
  v22:u64 = const() {"value":0}
  v23:bool = compare.eq(v9,v22)
  v24:bool = bool.and(v21,v23)
  v25:u64 = select(v24,v19,v22)
  ret(v25)
block b2(v12:u64,v13:u64,v14:u64,v15:u64,v16:u64)
  v26:u64 = const() {"value":38}
  v27:bool = compare.eq(v12,v26)
  branch v27 b3(v13,v14,v15) b4(v12,v13,v14,v15,v16)
block b3(v29:u64,v30:u64,v31:u64)
  v38:u64 = const() {"value":0}
  v39:bool = compare.eq(v29,v38)
  v40:u64 = const() {"value":1}
  v41:bool = compare.eq(v31,v40)
  v42:bool = bool.and(v39,v41)
  v43:bool = compare.eq(v30,v38)
  v44:bool = bool.and(v42,v43)
  v45:u64 = select(v44,v40,v38)
  ret(v45)
block b4(v33:u64,v34:u64,v35:u64,v36:u64,v37:u64)
  v46:u64 = const() {"value":39}
  v47:bool = compare.eq(v33,v46)
  branch v47 b5(v34,v35,v36) b6(v33,v34,v35,v36,v37)
block b5(v49:u64,v50:u64,v51:u64)
  v58:u64 = const() {"value":0}
  v59:bool = compare.eq(v49,v58)
  v60:u64 = const() {"value":4}
  v61:bool = compare.eq(v51,v60)
  v62:bool = bool.and(v59,v61)
  v63:bool = compare.eq(v50,v58)
  v64:bool = bool.and(v62,v63)
  v65:u64 = const() {"value":1}
  v66:u64 = select(v64,v65,v58)
  ret(v66)
block b6(v53:u64,v54:u64,v55:u64,v56:u64,v57:u64)
  v67:u64 = const() {"value":34}
  v68:bool = compare.eq(v53,v67)
  branch v68 b7(v54,v55,v56) b8(v53,v54,v55,v56,v57)
block b7(v70:u64,v71:u64,v72:u64)
  v79:u64 = const() {"value":0}
  v80:bool = compare.eq(v70,v79)
  v81:u64 = const() {"value":5}
  v82:bool = compare.eq(v72,v81)
  v83:bool = bool.and(v80,v82)
  v84:bool = compare.eq(v71,v79)
  v85:bool = bool.and(v83,v84)
  v86:u64 = const() {"value":1}
  v87:u64 = select(v85,v86,v79)
  ret(v87)
block b8(v74:u64,v75:u64,v76:u64,v77:u64,v78:u64)
  v88:u64 = const() {"value":35}
  v89:bool = compare.eq(v74,v88)
  branch v89 b9(v75,v76,v77) b10(v74,v75,v76,v77,v78)
block b9(v91:u64,v92:u64,v93:u64)
  v100:u64 = const() {"value":64}
  v101:bool = compare.eq(v91,v100)
  v102:u64 = const() {"value":2}
  v103:bool = compare.eq(v93,v102)
  v104:bool = bool.and(v101,v103)
  v105:u64 = const() {"value":0}
  v106:bool = compare.eq(v92,v105)
  v107:bool = bool.and(v104,v106)
  v108:u64 = const() {"value":1}
  v109:u64 = select(v107,v108,v105)
  ret(v109)
block b10(v95:u64,v96:u64,v97:u64,v98:u64,v99:u64)
  v110:u64 = const() {"value":36}
  v111:bool = compare.eq(v95,v110)
  branch v111 b11(v96,v97,v98) b12(v95,v96,v97,v98,v99)
block b11(v113:u64,v114:u64,v115:u64)
  v122:u64 = const() {"value":0}
  v123:bool = compare.eq(v113,v122)
  v124:u64 = const() {"value":3}
  v125:bool = compare.eq(v115,v124)
  v126:bool = bool.and(v123,v125)
  v127:bool = compare.eq(v114,v122)
  v128:bool = bool.and(v126,v127)
  v129:u64 = const() {"value":1}
  v130:u64 = select(v128,v129,v122)
  ret(v130)
block b12(v117:u64,v118:u64,v119:u64,v120:u64,v121:u64)
  v131:u64 = const() {"value":31}
  v132:bool = compare.eq(v117,v131)
  branch v132 b13(v118,v119,v120) b14(v117,v118,v119,v120,v121)
block b13(v134:u64,v135:u64,v136:u64)
  v143:u64 = const() {"value":0}
  v144:bool = compare.eq(v134,v143)
  v145:u64 = const() {"value":4}
  v146:bool = compare.eq(v136,v145)
  v147:bool = bool.and(v144,v146)
  v148:bool = compare.eq(v135,v143)
  v149:bool = bool.and(v147,v148)
  v150:u64 = const() {"value":1}
  v151:u64 = select(v149,v150,v143)
  ret(v151)
block b14(v138:u64,v139:u64,v140:u64,v141:u64,v142:u64)
  v152:u64 = const() {"value":10}
  v153:bool = compare.eq(v138,v152)
  v154:u64 = const() {"value":12}
  v155:bool = compare.eq(v138,v154)
  v156:bool = bool.or(v153,v155)
  branch v156 b15(v139,v140,v141) b16(v138,v139,v140,v141,v142)
block b15(v158:u64,v159:u64,v160:u64)
  v167:u64 = const() {"value":0}
  v168:bool = compare.eq(v158,v167)
  v169:u64 = const() {"value":3}
  v170:bool = compare.eq(v160,v169)
  v171:bool = bool.and(v168,v170)
  v172:bool = compare.eq(v159,v167)
  v173:bool = bool.and(v171,v172)
  v174:u64 = const() {"value":1}
  v175:u64 = select(v173,v174,v167)
  ret(v175)
block b16(v162:u64,v163:u64,v164:u64,v165:u64,v166:u64)
  v176:u64 = const() {"value":64}
  v177:bool = compare.ne(v163,v176)
  v178:u64 = const() {"value":32}
  v179:bool = compare.ne(v163,v178)
  v180:bool = bool.and(v177,v179)
  v181:u64 = const() {"value":8}
  v182:bool = compare.ne(v163,v181)
  v183:bool = bool.and(v180,v182)
  v184:u64 = const() {"value":1}
  v185:bool = compare.ne(v163,v184)
  v186:bool = bool.and(v183,v185)
  branch v186 b17() b18(v162,v164,v165,v166)
block b17()
  v197:u64 = const() {"value":0}
  ret(v197)
block b18(v192:u64,v194:u64,v195:u64,v196:u64)
  v198:u64 = const() {"value":6}
  v199:bool = compare.eq(v192,v198)
  branch v199 b19(v195) b20(v192,v194,v195,v196)
block b19(v203:u64)
  v210:u64 = const() {"value":0}
  v211:bool = compare.eq(v203,v210)
  v212:u64 = const() {"value":1}
  v213:u64 = select(v211,v212,v210)
  ret(v213)
block b20(v205:u64,v207:u64,v208:u64,v209:u64)
  v214:u64 = const() {"value":13}
  v215:bool = compare.eq(v205,v214)
  branch v215 b21(v207,v208,v209) b22(v205,v207,v208)
block b21(v218:u64,v219:u64,v220:u64)
  v226:u64 = const() {"value":0}
  v227:bool = compare.gt(v218,v226)
  v228:bool = compare.lt(v218,v220)
  v229:bool = bool.and(v227,v228)
  v230:u64 = const() {"value":64}
  v231:bool = compare.le(v219,v230)
  v232:bool = bool.and(v229,v231)
  v233:u64 = const() {"value":1}
  v234:u64 = select(v232,v233,v226)
  ret(v234)
block b22(v221:u64,v223:u64,v224:u64)
  v235:u64 = const() {"value":0}
  v236:bool = compare.ne(v223,v235)
  branch v236 b23() b24(v221,v224)
block b23()
  v247:u64 = const() {"value":0}
  ret(v247)
block b24(v242:u64,v245:u64)
  v248:u64 = const() {"value":7}
  v249:bool = compare.eq(v242,v248)
  v250:u64 = const() {"value":8}
  v251:bool = compare.eq(v242,v250)
  v252:bool = bool.or(v249,v251)
  branch v252 b25(v245) b26(v242,v245)
block b25(v256:u64)
  v263:u64 = const() {"value":1}
  v264:bool = compare.eq(v256,v263)
  v265:u64 = const() {"value":0}
  v266:u64 = select(v264,v263,v265)
  ret(v266)
block b26(v258:u64,v261:u64)
  v267:u64 = const() {"value":14}
  v268:bool = compare.eq(v258,v267)
  branch v268 b27(v261) b28(v261)
block b27(v272:u64)
  v279:u64 = const() {"value":3}
  v280:bool = compare.eq(v272,v279)
  v281:u64 = const() {"value":1}
  v282:u64 = const() {"value":0}
  v283:u64 = select(v280,v281,v282)
  ret(v283)
block b28(v277:u64)
  v284:u64 = const() {"value":2}
  v285:bool = compare.eq(v277,v284)
  v286:u64 = const() {"value":1}
  v287:u64 = const() {"value":0}
  v288:u64 = select(v285,v286,v287)
  ret(v288)
end
fn f30(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":858112}
  v4:u64 = const() {"value":0}
  v5:u64 = int.add.wrap(v3,v4)
  v6:usize = int.cast(v5) {"mode":"wrap"}
  v7:u64 = buffer.load.u64.le(v1,v6)
  v8:usize = buffer.len(v0)
  v9:u64 = int.cast(v8) {"mode":"wrap"}
  v10:u64 = int.sub.wrap(v9,v7)
  v11:u64 = const() {"value":4}
  v12:bool = compare.lt(v10,v11)
  branch v12 b1(v0,v1) b2(v0,v1,v2,v7)
block b1(v13:mutbuf,v14:mutbuf)
  v21:u64 = const() {"value":858112}
  v22:u64 = const() {"value":8}
  v23:u64 = int.add.wrap(v21,v22)
  v24:u64 = const() {"value":4294967294}
  v25:usize = int.cast(v23) {"mode":"wrap"}
  _ = buffer.store.u64.le(v14,v25,v24)
  v26:u64 = const() {"value":0}
  ret(v26)
block b2(v17:mutbuf,v18:mutbuf,v19:u64,v20:u64)
  v27:u64 = call(v17,v20,v19) {"function":"f31"}
  v28:u64 = const() {"value":858112}
  v29:u64 = const() {"value":0}
  v30:u64 = int.add.wrap(v28,v29)
  v31:u64 = const() {"value":4}
  v32:u64 = int.add.wrap(v20,v31)
  v33:usize = int.cast(v30) {"mode":"wrap"}
  _ = buffer.store.u64.le(v18,v33,v32)
  ret(v29)
end
fn f31(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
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
  v23:u64 = const() {"value":0}
  ret(v23)
end
fn f32(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64)
  v2:u64 = const() {"value":858112}
  v3:u64 = const() {"value":56000}
  v4:u64 = const() {"value":8}
  v5:u64 = int.mul.wrap(v1,v4)
  v6:u64 = int.add.wrap(v3,v5)
  v7:u64 = int.add.wrap(v2,v6)
  v8:u64 = const() {"value":0}
  v9:u64 = int.add.wrap(v2,v8)
  v10:usize = int.cast(v9) {"mode":"wrap"}
  v11:u64 = buffer.load.u64.le(v0,v10)
  v12:u64 = const() {"value":1}
  v13:u64 = int.add.wrap(v11,v12)
  v14:usize = int.cast(v7) {"mode":"wrap"}
  _ = buffer.store.u64.le(v0,v14,v13)
  ret(v8)
end
fn f33(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":858112}
  v5:u64 = const() {"value":16}
  v6:u64 = int.add.wrap(v4,v5)
  v7:usize = int.cast(v6) {"mode":"wrap"}
  v8:u64 = buffer.load.u64.le(v1,v7)
  v9:u64 = const() {"value":5000}
  v10:bool = compare.ge(v8,v9)
  branch v10 b1(v0,v1) b2(v0,v1,v2,v3,v8)
block b1(v11:mutbuf,v12:mutbuf)
  v21:u64 = const() {"value":858112}
  v22:u64 = const() {"value":8}
  v23:u64 = int.add.wrap(v21,v22)
  v24:u64 = const() {"value":4294967294}
  v25:usize = int.cast(v23) {"mode":"wrap"}
  _ = buffer.store.u64.le(v12,v25,v24)
  v26:u64 = const() {"value":0}
  ret(v26)
block b2(v16:mutbuf,v17:mutbuf,v18:u64,v19:u64,v20:u64)
  v27:u64 = const() {"value":858112}
  v28:u64 = const() {"value":107000}
  v29:u64 = const() {"value":16}
  v30:u64 = int.mul.wrap(v20,v29)
  v31:u64 = int.add.wrap(v28,v30)
  v32:u64 = int.add.wrap(v27,v31)
  v33:u64 = const() {"value":0}
  v34:u64 = int.add.wrap(v27,v33)
  v35:usize = int.cast(v34) {"mode":"wrap"}
  v36:u64 = buffer.load.u64.le(v17,v35)
  v37:usize = int.cast(v32) {"mode":"wrap"}
  _ = buffer.store.u64.le(v17,v37,v36)
  v38:u64 = const() {"value":107008}
  v39:u64 = int.add.wrap(v38,v30)
  v40:u64 = int.add.wrap(v27,v39)
  v41:u64 = const() {"value":32}
  v42:u64 = int.shl.checked(v19,v41)
  v43:u64 = bit.or(v18,v42)
  v44:usize = int.cast(v40) {"mode":"wrap"}
  _ = buffer.store.u64.le(v17,v44,v43)
  v45:u64 = int.add.wrap(v27,v29)
  v46:u64 = const() {"value":1}
  v47:u64 = int.add.wrap(v20,v46)
  v48:usize = int.cast(v45) {"mode":"wrap"}
  _ = buffer.store.u64.le(v17,v48,v47)
  v49:u64 = call(v16,v17,v33) {"function":"f30"}
  ret(v33)
end
fn f34(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":858112}
  v3:u64 = const() {"value":16}
  v4:u64 = int.add.wrap(v2,v3)
  v5:usize = int.cast(v4) {"mode":"wrap"}
  v6:u64 = buffer.load.u64.le(v1,v5)
  v7:u64 = const() {"value":0}
  jump b1(v0,v1,v6,v7)
block b1(v8:mutbuf,v9:mutbuf,v10:u64,v11:u64)
  v12:bool = compare.lt(v11,v10)
  branch v12 b2(v8,v9,v10,v11) b3(v8,v9)
block b2(v13:mutbuf,v14:mutbuf,v15:u64,v16:u64)
  v21:u64 = const() {"value":858112}
  v22:u64 = const() {"value":107000}
  v23:u64 = const() {"value":16}
  v24:u64 = int.mul.wrap(v16,v23)
  v25:u64 = int.add.wrap(v22,v24)
  v26:u64 = int.add.wrap(v21,v25)
  v27:usize = int.cast(v26) {"mode":"wrap"}
  v28:u64 = buffer.load.u64.le(v14,v27)
  v29:u64 = const() {"value":107008}
  v30:u64 = int.add.wrap(v29,v24)
  v31:u64 = int.add.wrap(v21,v30)
  v32:usize = int.cast(v31) {"mode":"wrap"}
  v33:u64 = buffer.load.u64.le(v14,v32)
  v34:u64 = const() {"value":56000}
  v35:u64 = const() {"value":65535}
  v36:u64 = bit.and(v33,v35)
  v37:u64 = const() {"value":8}
  v38:u64 = int.mul.wrap(v36,v37)
  v39:u64 = int.add.wrap(v34,v38)
  v40:u64 = int.add.wrap(v21,v39)
  v41:usize = int.cast(v40) {"mode":"wrap"}
  v42:u64 = buffer.load.u64.le(v14,v41)
  v43:u64 = const() {"value":0}
  v44:bool = compare.eq(v42,v43)
  branch v44 b5(v13,v14,v15,v16,v28,v33,v42,v44) b4(v13,v14,v15,v16,v28,v33,v42)
block b3(v17:mutbuf,v18:mutbuf)
  v120:u64 = const() {"value":1}
  ret(v120)
block b4(v45:mutbuf,v46:mutbuf,v47:u64,v48:u64,v49:u64,v50:u64,v51:u64)
  v61:u64 = const() {"value":858112}
  v62:u64 = const() {"value":0}
  v63:u64 = int.add.wrap(v61,v62)
  v64:usize = int.cast(v63) {"mode":"wrap"}
  v65:u64 = buffer.load.u64.le(v46,v64)
  v66:bool = compare.gt(v51,v65)
  jump b5(v45,v46,v47,v48,v49,v50,v51,v66)
block b5(v53:mutbuf,v54:mutbuf,v55:u64,v56:u64,v57:u64,v58:u64,v59:u64,v60:bool)
  branch v60 b7(v53,v54,v55,v56,v57,v58,v59,v60) b6(v53,v54,v55,v56,v57,v58,v59)
block b6(v67:mutbuf,v68:mutbuf,v69:u64,v70:u64,v71:u64,v72:u64,v73:u64)
  v83:u64 = const() {"value":858112}
  v84:u64 = const() {"value":0}
  v85:u64 = int.add.wrap(v83,v84)
  v86:usize = int.cast(v85) {"mode":"wrap"}
  v87:u64 = buffer.load.u64.le(v68,v86)
  v88:bool = compare.ge(v71,v87)
  jump b7(v67,v68,v69,v70,v71,v72,v73,v88)
block b7(v75:mutbuf,v76:mutbuf,v77:u64,v78:u64,v79:u64,v80:u64,v81:u64,v82:bool)
  branch v82 b8(v75,v76) b9(v75,v76,v77,v78,v79,v80,v81)
block b8(v89:mutbuf,v90:mutbuf)
  v103:u64 = const() {"value":0}
  ret(v103)
block b9(v96:mutbuf,v97:mutbuf,v98:u64,v99:u64,v100:u64,v101:u64,v102:u64)
  v104:u64 = const() {"value":1}
  v105:u64 = int.sub.wrap(v102,v104)
  v106:u64 = int.sub.wrap(v105,v100)
  v107:u64 = const() {"value":2}
  v108:u64 = int.shr.checked(v106,v107)
  v109:u64 = const() {"value":67108863}
  v110:u64 = bit.and(v108,v109)
  v111:u64 = const() {"value":335544320}
  v112:u64 = const() {"value":32}
  v113:u64 = int.shr.checked(v101,v112)
  v114:u64 = const() {"value":31}
  v115:u64 = int.shl.checked(v113,v114)
  v116:u64 = bit.or(v111,v115)
  v117:u64 = bit.or(v116,v110)
  v118:u64 = call(v96,v100,v117) {"function":"f31"}
  v119:u64 = int.add.wrap(v99,v104)
  jump b1(v96,v97,v98,v119)
end
fn f35(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":2048}
  v6:bool = compare.ge(v3,v5)
  branch v6 b1(v0,v1,v2,v3,v4) b2(v0,v1,v2,v3,v4)
block b1(v7:mutbuf,v8:mutbuf,v9:u64,v10:u64,v11:u64)
  v17:u64 = const() {"value":2436899823}
  v18:u64 = call(v7,v8,v17) {"function":"f30"}
  v19:u64 = const() {"value":4181721568}
  v20:u64 = bit.or(v19,v9)
  v21:u64 = const() {"value":2048}
  v22:u64 = int.sub.wrap(v10,v21)
  v23:u64 = const() {"value":11}
  v24:u64 = int.shl.checked(v22,v23)
  v25:u64 = bit.or(v20,v24)
  v26:u64 = const() {"value":10}
  v27:u64 = int.shl.checked(v11,v26)
  v28:u64 = bit.or(v25,v27)
  v29:u64 = call(v7,v8,v28) {"function":"f30"}
  jump b3(v7,v8)
block b2(v12:mutbuf,v13:mutbuf,v14:u64,v15:u64,v16:u64)
  v30:u64 = const() {"value":4181722080}
  v31:u64 = bit.or(v30,v14)
  v32:u64 = const() {"value":11}
  v33:u64 = int.shl.checked(v15,v32)
  v34:u64 = bit.or(v31,v33)
  v35:u64 = const() {"value":10}
  v36:u64 = int.shl.checked(v16,v35)
  v37:u64 = bit.or(v34,v36)
  v38:u64 = call(v12,v13,v37) {"function":"f30"}
  jump b3(v12,v13)
block b3(v39:mutbuf,v40:mutbuf)
  v44:u64 = const() {"value":0}
  ret(v44)
end
fn f36(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":2048}
  v6:bool = compare.ge(v3,v5)
  branch v6 b1(v0,v1,v2,v3,v4) b2(v0,v1,v2,v3,v4)
block b1(v7:mutbuf,v8:mutbuf,v9:u64,v10:u64,v11:u64)
  v17:u64 = const() {"value":2436899823}
  v18:u64 = call(v7,v8,v17) {"function":"f30"}
  v19:u64 = const() {"value":4177527264}
  v20:u64 = bit.or(v19,v9)
  v21:u64 = const() {"value":2048}
  v22:u64 = int.sub.wrap(v10,v21)
  v23:u64 = const() {"value":11}
  v24:u64 = int.shl.checked(v22,v23)
  v25:u64 = bit.or(v20,v24)
  v26:u64 = const() {"value":10}
  v27:u64 = int.shl.checked(v11,v26)
  v28:u64 = bit.or(v25,v27)
  v29:u64 = call(v7,v8,v28) {"function":"f30"}
  jump b3(v7,v8)
block b2(v12:mutbuf,v13:mutbuf,v14:u64,v15:u64,v16:u64)
  v30:u64 = const() {"value":4177527776}
  v31:u64 = bit.or(v30,v14)
  v32:u64 = const() {"value":11}
  v33:u64 = int.shl.checked(v15,v32)
  v34:u64 = bit.or(v31,v33)
  v35:u64 = const() {"value":10}
  v36:u64 = int.shl.checked(v16,v35)
  v37:u64 = bit.or(v34,v36)
  v38:u64 = call(v12,v13,v37) {"function":"f30"}
  jump b3(v12,v13)
block b3(v39:mutbuf,v40:mutbuf)
  v44:u64 = const() {"value":0}
  ret(v44)
end
fn f37(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":2847898621}
  v5:u64 = call(v0,v1,v4) {"function":"f30"}
  v6:u64 = const() {"value":2432697341}
  v7:u64 = call(v0,v1,v6) {"function":"f30"}
  v8:u64 = const() {"value":3510641663}
  v9:u64 = const() {"value":858112}
  v10:u64 = const() {"value":1664}
  v11:u64 = const() {"value":8}
  v12:u64 = int.mul.wrap(v2,v11)
  v13:u64 = int.add.wrap(v10,v12)
  v14:u64 = int.add.wrap(v9,v13)
  v15:usize = int.cast(v14) {"mode":"wrap"}
  v16:u64 = buffer.load.u64.le(v1,v15)
  v17:u64 = const() {"value":10}
  v18:u64 = int.shl.checked(v16,v17)
  v19:u64 = int.add.wrap(v8,v18)
  v20:u64 = call(v0,v1,v19) {"function":"f30"}
  v21:u64 = const() {"value":0}
  v22:bool = compare.eq(v2,v21)
  branch v22 b1(v0,v1,v2,v3) b3(v0,v1,v2,v3)
block b1(v23:mutbuf,v24:mutbuf,v25:u64,v26:u64)
  v31:u64 = const() {"value":3531608048}
  v32:u64 = call(v23,v24,v31) {"function":"f30"}
  jump b3(v23,v24,v25,v26)
block b3(v33:mutbuf,v34:mutbuf,v35:u64,v36:u64)
  v37:u64 = const() {"value":0}
  jump b4(v33,v34,v35,v36,v37)
block b4(v38:mutbuf,v39:mutbuf,v40:u64,v41:u64,v42:u64)
  v43:bool = compare.lt(v42,v41)
  branch v43 b5(v38,v39,v40,v41,v42) b6(v38,v39)
block b5(v44:mutbuf,v45:mutbuf,v46:u64,v47:u64,v48:u64)
  v54:u64 = const() {"value":0}
  v55:bool = compare.eq(v46,v54)
  branch v55 b7(v44,v45,v46,v47,v48) b8(v44,v45,v46,v47,v48)
block b6(v49:mutbuf,v50:mutbuf)
  v99:u64 = const() {"value":0}
  ret(v99)
block b7(v56:mutbuf,v57:mutbuf,v58:u64,v59:u64,v60:u64)
  v66:u64 = const() {"value":2}
  v67:u64 = int.mul.wrap(v66,v60)
  v68:u64 = const() {"value":64}
  v69:u64 = int.add.wrap(v68,v60)
  v70:u64 = const() {"value":0}
  v71:u64 = call(v56,v57,v67,v69,v70) {"function":"f36"}
  v72:u64 = const() {"value":1}
  v73:u64 = int.add.wrap(v67,v72)
  v74:u64 = call(v56,v57,v73,v69,v72) {"function":"f36"}
  jump b9(v56,v57,v58,v59,v60)
block b8(v61:mutbuf,v62:mutbuf,v63:u64,v64:u64,v65:u64)
  v75:u64 = const() {"value":4181721097}
  v76:u64 = const() {"value":11}
  v77:u64 = int.shl.checked(v65,v76)
  v78:u64 = bit.or(v75,v77)
  v79:u64 = call(v61,v62,v78) {"function":"f30"}
  v80:u64 = const() {"value":4181722122}
  v81:u64 = int.shl.checked(v65,v76)
  v82:u64 = bit.or(v80,v81)
  v83:u64 = call(v61,v62,v82) {"function":"f30"}
  v84:u64 = const() {"value":9}
  v85:u64 = const() {"value":64}
  v86:u64 = int.add.wrap(v85,v65)
  v87:u64 = const() {"value":0}
  v88:u64 = call(v61,v62,v84,v86,v87) {"function":"f36"}
  v89:u64 = const() {"value":10}
  v90:u64 = const() {"value":1}
  v91:u64 = call(v61,v62,v89,v86,v90) {"function":"f36"}
  jump b9(v61,v62,v63,v64,v65)
block b9(v92:mutbuf,v93:mutbuf,v94:u64,v95:u64,v96:u64)
  v97:u64 = const() {"value":1}
  v98:u64 = int.add.wrap(v96,v97)
  jump b4(v92,v93,v94,v95,v98)
end
fn f38(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v3,v4)
block b1(v5:mutbuf,v6:mutbuf,v7:u64,v8:u64,v9:u64)
  v10:bool = compare.lt(v9,v8)
  branch v10 b2(v5,v6,v7,v8,v9) b3(v5,v6)
block b2(v11:mutbuf,v12:mutbuf,v13:u64,v14:u64,v15:u64)
  v21:u64 = const() {"value":64}
  v22:u64 = const() {"value":8}
  v23:u64 = int.mul.wrap(v22,v15)
  v24:u64 = int.add.wrap(v13,v23)
  v25:usize = int.cast(v24) {"mode":"wrap"}
  v26:u64 = buffer.load.u64.le(v11,v25)
  v27:u64 = int.add.wrap(v21,v26)
  v28:u64 = const() {"value":9}
  v29:u64 = const() {"value":0}
  v30:u64 = call(v12,v11,v28,v27,v29) {"function":"f35"}
  v31:u64 = const() {"value":10}
  v32:u64 = const() {"value":1}
  v33:u64 = call(v12,v11,v31,v27,v32) {"function":"f35"}
  v34:u64 = call(v12,v11,v28,v15,v29) {"function":"f36"}
  v35:u64 = call(v12,v11,v31,v15,v32) {"function":"f36"}
  v36:u64 = int.add.wrap(v15,v32)
  jump b1(v11,v12,v13,v14,v36)
block b3(v16:mutbuf,v17:mutbuf)
  v37:u64 = const() {"value":0}
  ret(v37)
end
fn f39(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":858112}
  v6:u64 = const() {"value":4096}
  v7:u64 = const() {"value":8}
  v8:u64 = int.mul.wrap(v7,v2)
  v9:u64 = int.add.wrap(v6,v8)
  v10:u64 = int.add.wrap(v5,v9)
  v11:usize = int.cast(v10) {"mode":"wrap"}
  v12:u64 = buffer.load.u64.le(v0,v11)
  v13:u64 = const() {"value":0}
  v14:bool = compare.eq(v12,v13)
  branch v14 b2(v0,v1,v2,v3,v4,v12,v14) b1(v0,v1,v2,v3,v4,v12)
block b1(v15:mutbuf,v16:mutbuf,v17:u64,v18:u64,v19:u64,v20:u64)
  v29:u64 = const() {"value":32}
  v30:u64 = int.add.wrap(v20,v29)
  v31:usize = int.cast(v30) {"mode":"wrap"}
  v32:u64 = buffer.load.u64.le(v15,v31)
  v33:bool = compare.ne(v32,v19)
  jump b2(v15,v16,v17,v18,v19,v20,v33)
block b2(v22:mutbuf,v23:mutbuf,v24:u64,v25:u64,v26:u64,v27:u64,v28:bool)
  branch v28 b3(v22,v23) b4(v22,v23,v24,v25,v26,v27)
block b3(v34:mutbuf,v35:mutbuf)
  v46:u64 = const() {"value":858112}
  v47:u64 = const() {"value":8}
  v48:u64 = int.add.wrap(v46,v47)
  v49:u64 = const() {"value":4294967295}
  v50:usize = int.cast(v48) {"mode":"wrap"}
  _ = buffer.store.u64.le(v34,v50,v49)
  v51:u64 = const() {"value":0}
  ret(v51)
block b4(v40:mutbuf,v41:mutbuf,v42:u64,v43:u64,v44:u64,v45:u64)
  v52:u64 = call(v40,v41,v43,v44) {"function":"f38"}
  v53:u64 = const() {"value":0}
  jump b5(v40,v41,v42,v44,v45,v53)
block b5(v54:mutbuf,v55:mutbuf,v56:u64,v58:u64,v59:u64,v60:u64)
  v61:bool = compare.lt(v60,v58)
  branch v61 b6(v54,v55,v56,v58,v59,v60) b7(v54,v55,v56)
block b6(v62:mutbuf,v63:mutbuf,v64:u64,v66:u64,v67:u64,v68:u64)
  v76:u64 = const() {"value":64}
  v77:u64 = const() {"value":40}
  v78:u64 = int.add.wrap(v67,v77)
  v79:u64 = const() {"value":8}
  v80:u64 = int.mul.wrap(v68,v79)
  v81:u64 = int.add.wrap(v78,v80)
  v82:usize = int.cast(v81) {"mode":"wrap"}
  v83:u64 = buffer.load.u64.le(v62,v82)
  v84:u64 = int.add.wrap(v76,v83)
  v85:u64 = const() {"value":9}
  v86:u64 = const() {"value":0}
  v87:u64 = call(v63,v62,v85,v68,v86) {"function":"f35"}
  v88:u64 = const() {"value":10}
  v89:u64 = const() {"value":1}
  v90:u64 = call(v63,v62,v88,v68,v89) {"function":"f35"}
  v91:u64 = call(v63,v62,v85,v84,v86) {"function":"f36"}
  v92:u64 = call(v63,v62,v88,v84,v89) {"function":"f36"}
  v93:u64 = int.add.wrap(v68,v89)
  jump b5(v62,v63,v64,v66,v67,v93)
block b7(v69:mutbuf,v70:mutbuf,v71:u64)
  v94:u64 = const() {"value":0}
  v95:u64 = call(v70,v69,v71,v94) {"function":"f33"}
  ret(v94)
end
fn f40(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:usize = int.cast(v2) {"mode":"wrap"}
  v4:u64 = buffer.load.u64.le(v0,v3)
  v5:u64 = const() {"value":64}
  v6:u64 = const() {"value":8}
  v7:u64 = int.add.wrap(v2,v6)
  v8:usize = int.cast(v7) {"mode":"wrap"}
  v9:u64 = buffer.load.u64.le(v0,v8)
  v10:u64 = int.add.wrap(v5,v9)
  v11:u64 = const() {"value":16}
  v12:u64 = int.add.wrap(v2,v11)
  v13:usize = int.cast(v12) {"mode":"wrap"}
  v14:u64 = buffer.load.u64.le(v0,v13)
  v15:u64 = const() {"value":24}
  v16:u64 = int.add.wrap(v2,v15)
  v17:usize = int.cast(v16) {"mode":"wrap"}
  v18:u64 = buffer.load.u64.le(v0,v17)
  v19:u64 = const() {"value":32}
  v20:u64 = int.add.wrap(v2,v19)
  v21:usize = int.cast(v20) {"mode":"wrap"}
  v22:u64 = buffer.load.u64.le(v0,v21)
  v23:u64 = const() {"value":40}
  v24:u64 = int.add.wrap(v2,v23)
  v25:u64 = const() {"value":6}
  v26:bool = compare.eq(v4,v25)
  branch v26 b1(v0,v1,v10,v14,v18) b2(v0,v1,v4,v10,v14,v18,v22,v24)
block b1(v27:mutbuf,v28:mutbuf,v31:u64,v32:u64,v33:u64)
  v45:u64 = call(v28,v27,v32) {"function":"f41"}
  jump b43(v27,v28,v31,v33)
block b2(v36:mutbuf,v37:mutbuf,v39:u64,v40:u64,v41:u64,v42:u64,v43:u64,v44:u64)
  v46:u64 = const() {"value":13}
  v47:bool = compare.eq(v39,v46)
  branch v47 b3(v36,v37,v40,v41,v42,v43,v44) b4(v36,v37,v39,v40,v42,v43,v44)
block b3(v48:mutbuf,v49:mutbuf,v52:u64,v53:u64,v54:u64,v55:u64,v56:u64)
  v66:u64 = const() {"value":858112}
  v67:u64 = const() {"value":64}
  v68:u64 = const() {"value":8}
  v69:u64 = int.mul.wrap(v53,v68)
  v70:u64 = int.add.wrap(v67,v69)
  v71:u64 = int.add.wrap(v66,v70)
  v72:usize = int.cast(v71) {"mode":"wrap"}
  v73:u64 = buffer.load.u64.le(v48,v72)
  v74:u64 = const() {"value":4096}
  v75:u64 = int.mul.wrap(v68,v73)
  v76:u64 = int.add.wrap(v74,v75)
  v77:u64 = int.add.wrap(v66,v76)
  v78:usize = int.cast(v77) {"mode":"wrap"}
  v79:u64 = buffer.load.u64.le(v48,v78)
  v80:u64 = const() {"value":0}
  v81:bool = compare.eq(v79,v80)
  branch v81 b6(v48,v49,v52,v54,v55,v56,v73,v81) b5(v48,v49,v52,v54,v55,v56,v73,v79)
block b4(v57:mutbuf,v58:mutbuf,v60:u64,v61:u64,v63:u64,v64:u64,v65:u64)
  v152:u64 = const() {"value":38}
  v153:bool = compare.eq(v60,v152)
  branch v153 b9(v57,v58) b10(v57,v58,v60,v61,v63,v64,v65)
block b5(v82:mutbuf,v83:mutbuf,v86:u64,v88:u64,v89:u64,v90:u64,v91:u64,v92:u64)
  v106:u64 = const() {"value":16}
  v107:u64 = int.add.wrap(v92,v106)
  v108:usize = int.cast(v107) {"mode":"wrap"}
  v109:u64 = buffer.load.u64.le(v82,v108)
  v110:bool = compare.ne(v109,v89)
  jump b6(v82,v83,v86,v88,v89,v90,v91,v110)
block b6(v94:mutbuf,v95:mutbuf,v98:u64,v100:u64,v101:u64,v102:u64,v103:u64,v105:bool)
  branch v105 b7(v94,v95) b8(v94,v95,v98,v100,v101,v102,v103)
block b7(v111:mutbuf,v112:mutbuf)
  v133:u64 = const() {"value":858112}
  v134:u64 = const() {"value":8}
  v135:u64 = int.add.wrap(v133,v134)
  v136:u64 = const() {"value":4294967295}
  v137:usize = int.cast(v135) {"mode":"wrap"}
  _ = buffer.store.u64.le(v111,v137,v136)
  v138:u64 = const() {"value":0}
  ret(v138)
block b8(v122:mutbuf,v123:mutbuf,v126:u64,v128:u64,v129:u64,v130:u64,v131:u64)
  v139:u64 = call(v122,v123,v130,v129) {"function":"f38"}
  v140:u64 = const() {"value":2432697312}
  v141:u64 = call(v123,v122,v140) {"function":"f30"}
  v142:u64 = const() {"value":4043310608}
  v143:u64 = call(v123,v122,v142) {"function":"f30"}
  v144:u64 = const() {"value":2}
  v145:u64 = call(v123,v122,v144) {"function":"f42"}
  v146:u64 = const() {"value":1}
  v147:u64 = call(v123,v122,v131,v146) {"function":"f33"}
  v148:u64 = const() {"value":2852127721}
  v149:u64 = call(v123,v122,v148) {"function":"f30"}
  v150:u64 = const() {"value":2432697872}
  v151:u64 = call(v123,v122,v150) {"function":"f30"}
  jump b43(v122,v123,v126,v128)
block b9(v154:mutbuf,v155:mutbuf)
  v172:u64 = const() {"value":0}
  ret(v172)
block b10(v163:mutbuf,v164:mutbuf,v166:u64,v167:u64,v169:u64,v170:u64,v171:u64)
  v173:u64 = const() {"value":8}
  v174:bool = compare.eq(v166,v173)
  branch v174 b11(v163,v164,v167,v169,v171) b12(v163,v164,v166,v167,v169,v170,v171)
block b11(v175:mutbuf,v176:mutbuf,v179:u64,v181:u64,v183:u64)
  v193:u64 = const() {"value":9}
  v194:u64 = const() {"value":64}
  v195:usize = int.cast(v183) {"mode":"wrap"}
  v196:u64 = buffer.load.u64.le(v175,v195)
  v197:u64 = int.add.wrap(v194,v196)
  v198:u64 = const() {"value":1}
  v199:u64 = call(v176,v175,v193,v197,v198) {"function":"f35"}
  jump b43(v175,v176,v179,v181)
block b12(v184:mutbuf,v185:mutbuf,v187:u64,v188:u64,v190:u64,v191:u64,v192:u64)
  v200:u64 = const() {"value":64}
  v201:usize = int.cast(v192) {"mode":"wrap"}
  v202:u64 = buffer.load.u64.le(v184,v201)
  v203:u64 = int.add.wrap(v200,v202)
  v204:u64 = const() {"value":9}
  v205:u64 = const() {"value":0}
  v206:u64 = call(v185,v184,v204,v203,v205) {"function":"f35"}
  v207:u64 = const() {"value":1}
  v208:bool = compare.gt(v191,v207)
  branch v208 b13(v184,v185,v187,v188,v190,v191,v192,v203) b15(v184,v185,v187,v188,v190,v191,v192,v203)
block b13(v209:mutbuf,v210:mutbuf,v212:u64,v213:u64,v215:u64,v216:u64,v217:u64,v218:u64)
  v229:u64 = const() {"value":10}
  v230:u64 = const() {"value":64}
  v231:u64 = const() {"value":8}
  v232:u64 = int.add.wrap(v217,v231)
  v233:usize = int.cast(v232) {"mode":"wrap"}
  v234:u64 = buffer.load.u64.le(v209,v233)
  v235:u64 = int.add.wrap(v230,v234)
  v236:u64 = const() {"value":0}
  v237:u64 = call(v210,v209,v229,v235,v236) {"function":"f35"}
  jump b15(v209,v210,v212,v213,v215,v216,v217,v218)
block b15(v238:mutbuf,v239:mutbuf,v241:u64,v242:u64,v244:u64,v245:u64,v246:u64,v247:u64)
  v248:u64 = const() {"value":2}
  v249:bool = compare.gt(v245,v248)
  branch v249 b16(v238,v239,v241,v242,v244,v246,v247) b18(v238,v239,v241,v242,v244,v246,v247)
block b16(v250:mutbuf,v251:mutbuf,v253:u64,v254:u64,v256:u64,v258:u64,v259:u64)
  v270:u64 = const() {"value":11}
  v271:u64 = const() {"value":64}
  v272:u64 = const() {"value":16}
  v273:u64 = int.add.wrap(v258,v272)
  v274:usize = int.cast(v273) {"mode":"wrap"}
  v275:u64 = buffer.load.u64.le(v250,v274)
  v276:u64 = int.add.wrap(v271,v275)
  v277:u64 = const() {"value":0}
  v278:u64 = call(v251,v250,v270,v276,v277) {"function":"f35"}
  jump b18(v250,v251,v253,v254,v256,v258,v259)
block b18(v279:mutbuf,v280:mutbuf,v282:u64,v283:u64,v285:u64,v287:u64,v288:u64)
  v289:u64 = const() {"value":37}
  v290:bool = compare.eq(v282,v289)
  branch v290 b19(v279,v280,v283,v288) b20(v279,v280,v282,v283,v285,v287,v288)
block b19(v291:mutbuf,v292:mutbuf,v295:u64,v300:u64)
  v311:u64 = const() {"value":10}
  v312:u64 = const() {"value":1}
  v313:u64 = call(v292,v291,v311,v300,v312) {"function":"f35"}
  v314:u64 = const() {"value":9}
  v315:u64 = const() {"value":0}
  v316:u64 = call(v292,v291,v314,v295,v315) {"function":"f36"}
  v317:u64 = call(v292,v291,v311,v295,v312) {"function":"f36"}
  ret(v315)
block b20(v301:mutbuf,v302:mutbuf,v304:u64,v305:u64,v307:u64,v309:u64,v310:u64)
  v318:u64 = const() {"value":34}
  v319:bool = compare.eq(v304,v318)
  v320:u64 = const() {"value":39}
  v321:bool = compare.eq(v304,v320)
  v322:bool = bool.or(v319,v321)
  branch v322 b21(v301,v302,v304,v309,v310) b22(v301,v302,v304,v305,v307,v309,v310)
block b21(v323:mutbuf,v324:mutbuf,v326:u64,v331:u64,v332:u64)
  v343:u64 = const() {"value":39}
  v344:bool = compare.eq(v326,v343)
  v345:u64 = const() {"value":1}
  v346:u64 = const() {"value":0}
  v347:u64 = select(v344,v345,v346)
  v348:u64 = call(v324,v323,v331,v332,v347) {"function":"f48"}
  ret(v346)
block b22(v333:mutbuf,v334:mutbuf,v336:u64,v337:u64,v339:u64,v341:u64,v342:u64)
  v349:u64 = const() {"value":35}
  v350:bool = compare.eq(v336,v349)
  branch v350 b23(v333,v334,v337,v339,v342) b24(v333,v334,v336,v337,v339,v341,v342)
block b23(v351:mutbuf,v352:mutbuf,v355:u64,v357:u64,v360:u64)
  v371:u64 = const() {"value":11}
  v372:u64 = call(v352,v351,v371,v360) {"function":"f43"}
  v373:u64 = const() {"value":3670019369}
  v374:u64 = call(v352,v351,v373) {"function":"f30"}
  jump b43(v351,v352,v355,v357)
block b24(v361:mutbuf,v362:mutbuf,v364:u64,v365:u64,v367:u64,v369:u64,v370:u64)
  v375:u64 = const() {"value":36}
  v376:bool = compare.eq(v364,v375)
  branch v376 b25(v361,v362,v370) b26(v361,v362,v364,v365,v367,v369,v370)
block b25(v377:mutbuf,v378:mutbuf,v386:u64)
  v397:u64 = const() {"value":3670019435}
  v398:u64 = call(v378,v377,v397) {"function":"f30"}
  v399:u64 = const() {"value":12}
  v400:u64 = call(v378,v377,v399,v386) {"function":"f43"}
  v401:u64 = const() {"value":0}
  ret(v401)
block b26(v387:mutbuf,v388:mutbuf,v390:u64,v391:u64,v393:u64,v395:u64,v396:u64)
  v402:u64 = const() {"value":31}
  v403:bool = compare.eq(v390,v402)
  branch v403 b27(v387,v388,v395,v396) b28(v387,v388,v390,v391,v393,v396)
block b27(v404:mutbuf,v405:mutbuf,v412:u64,v413:u64)
  v424:u64 = const() {"value":12}
  v425:u64 = const() {"value":64}
  v426:u64 = const() {"value":24}
  v427:u64 = int.add.wrap(v412,v426)
  v428:usize = int.cast(v427) {"mode":"wrap"}
  v429:u64 = buffer.load.u64.le(v404,v428)
  v430:u64 = int.add.wrap(v425,v429)
  v431:u64 = const() {"value":0}
  v432:u64 = call(v405,v404,v424,v430,v431) {"function":"f35"}
  v433:u64 = const() {"value":13}
  v434:u64 = const() {"value":1}
  v435:u64 = call(v405,v404,v433,v413,v434) {"function":"f35"}
  v436:u64 = call(v405,v404) {"function":"f44"}
  ret(v431)
block b28(v414:mutbuf,v415:mutbuf,v417:u64,v418:u64,v420:u64,v423:u64)
  v437:u64 = const() {"value":9}
  v438:bool = compare.ge(v417,v437)
  v439:u64 = const() {"value":12}
  v440:bool = compare.le(v417,v439)
  v441:bool = bool.and(v438,v440)
  branch v441 b29(v414,v415,v417,v418,v420,v423) b30(v414,v415,v417,v418,v420)
block b29(v442:mutbuf,v443:mutbuf,v445:u64,v446:u64,v448:u64,v451:u64)
  v462:u64 = call(v443,v442,v445,v451) {"function":"f43"}
  v463:u64 = const() {"value":10}
  v464:bool = compare.eq(v445,v463)
  v465:u64 = const() {"value":12}
  v466:bool = compare.eq(v445,v465)
  v467:bool = bool.or(v464,v466)
  branch v467 b31(v442,v443) b43(v442,v443,v446,v448)
block b30(v452:mutbuf,v453:mutbuf,v455:u64,v456:u64,v458:u64)
  v489:u64 = const() {"value":14}
  v490:bool = compare.eq(v455,v489)
  branch v490 b33(v452,v453,v456,v458) b34(v452,v453,v455,v456,v458)
block b31(v468:mutbuf,v469:mutbuf)
  v488:u64 = const() {"value":0}
  ret(v488)
block b33(v491:mutbuf,v492:mutbuf,v495:u64,v497:u64)
  v511:u64 = const() {"value":4043309375}
  v512:u64 = call(v492,v491,v511) {"function":"f30"}
  v513:u64 = const() {"value":2592805193}
  v514:u64 = call(v492,v491,v513) {"function":"f30"}
  jump b43(v491,v492,v495,v497)
block b34(v501:mutbuf,v502:mutbuf,v504:u64,v505:u64,v507:u64)
  v515:u64 = const() {"value":15}
  v516:bool = compare.ge(v504,v515)
  branch v516 b35(v501,v502,v504,v505,v507) b43(v501,v502,v505,v507)
block b35(v517:mutbuf,v518:mutbuf,v520:u64,v521:u64,v523:u64)
  v537:u64 = call(v518,v517,v520,v523) {"function":"f45"}
  jump b43(v517,v518,v521,v523)
block b43(v596:mutbuf,v597:mutbuf,v600:u64,v602:u64)
  v605:u64 = const() {"value":8}
  v606:bool = compare.eq(v602,v605)
  branch v606 b44(v596,v597,v600) b45(v596,v597,v600,v602)
block b44(v607:mutbuf,v608:mutbuf,v611:u64)
  v625:u64 = const() {"value":1392516393}
  v626:u64 = call(v608,v607,v625) {"function":"f30"}
  jump b49(v607,v608,v611)
block b45(v616:mutbuf,v617:mutbuf,v620:u64,v622:u64)
  v627:u64 = const() {"value":32}
  v628:bool = compare.eq(v622,v627)
  branch v628 b46(v616,v617,v620) b49(v616,v617,v620)
block b46(v629:mutbuf,v630:mutbuf,v633:u64)
  v647:u64 = const() {"value":705233897}
  v648:u64 = call(v630,v629,v647) {"function":"f30"}
  jump b49(v629,v630,v633)
block b49(v658:mutbuf,v659:mutbuf,v662:u64)
  v667:u64 = const() {"value":9}
  v668:u64 = const() {"value":0}
  v669:u64 = call(v659,v658,v667,v662,v668) {"function":"f36"}
  v670:u64 = const() {"value":31}
  v671:u64 = const() {"value":1}
  v672:u64 = call(v659,v658,v670,v662,v671) {"function":"f36"}
  ret(v668)
end
fn f41(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":3531603977}
  v4:u64 = const() {"value":65535}
  v5:u64 = bit.and(v2,v4)
  v6:u64 = const() {"value":5}
  v7:u64 = int.shl.checked(v5,v6)
  v8:u64 = bit.or(v3,v7)
  v9:u64 = call(v0,v1,v8) {"function":"f30"}
  v10:u64 = const() {"value":1}
  jump b1(v0,v1,v2,v10)
block b1(v11:mutbuf,v12:mutbuf,v13:u64,v14:u64)
  v15:u64 = const() {"value":4}
  v16:bool = compare.lt(v14,v15)
  branch v16 b2(v11,v12,v13,v14) b3(v11,v12)
block b2(v17:mutbuf,v18:mutbuf,v19:u64,v20:u64)
  v25:u64 = const() {"value":16}
  v26:u64 = int.mul.wrap(v20,v25)
  v27:u64 = int.shr.checked(v19,v26)
  v28:u64 = const() {"value":65535}
  v29:u64 = bit.and(v27,v28)
  v30:u64 = const() {"value":0}
  v31:bool = compare.ne(v29,v30)
  branch v31 b4(v17,v18,v19,v20,v29) b6(v17,v18,v19,v20)
block b3(v21:mutbuf,v22:mutbuf)
  v57:u64 = const() {"value":0}
  ret(v57)
block b4(v32:mutbuf,v33:mutbuf,v34:u64,v35:u64,v36:u64)
  v42:u64 = const() {"value":4068474889}
  v43:u64 = const() {"value":21}
  v44:u64 = int.shl.checked(v35,v43)
  v45:u64 = bit.or(v42,v44)
  v46:u64 = const() {"value":5}
  v47:u64 = int.shl.checked(v36,v46)
  v48:u64 = bit.or(v45,v47)
  v49:u64 = call(v32,v33,v48) {"function":"f30"}
  jump b6(v32,v33,v34,v35)
block b6(v50:mutbuf,v51:mutbuf,v52:u64,v53:u64)
  v55:u64 = const() {"value":1}
  v56:u64 = int.add.wrap(v53,v55)
  jump b1(v50,v51,v52,v56)
end
fn f42(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":1409286272}
  v4:u64 = bit.or(v3,v2)
  v5:u64 = call(v0,v1,v4) {"function":"f30"}
  v6:u64 = const() {"value":3531606720}
  v7:u64 = call(v0,v1,v6) {"function":"f30"}
  v8:u64 = const() {"value":3531606984}
  v9:u64 = call(v0,v1,v8) {"function":"f30"}
  v10:u64 = const() {"value":3556769793}
  v11:u64 = call(v0,v1,v10) {"function":"f30"}
  v12:u64 = const() {"value":0}
  ret(v12)
end
fn f43(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":12}
  v5:u64 = const() {"value":1}
  v6:u64 = call(v0,v1,v4,v3,v5) {"function":"f35"}
  v7:u64 = const() {"value":3943432543}
  v8:u64 = call(v0,v1,v7) {"function":"f30"}
  v9:u64 = const() {"value":3}
  v10:u64 = call(v0,v1,v9) {"function":"f42"}
  v11:u64 = const() {"value":11}
  v12:bool = compare.ge(v2,v11)
  branch v12 b1(v0,v1,v2) b3(v0,v1,v2)
block b1(v13:mutbuf,v14:mutbuf,v15:u64)
  v21:u64 = const() {"value":3406430604}
  v22:u64 = call(v13,v14,v21) {"function":"f30"}
  v23:u64 = const() {"value":4043317663}
  v24:u64 = call(v13,v14,v23) {"function":"f30"}
  v25:u64 = const() {"value":2}
  v26:u64 = call(v13,v14,v25) {"function":"f42"}
  jump b3(v13,v14,v15)
block b3(v27:mutbuf,v28:mutbuf,v29:u64)
  v31:u64 = const() {"value":2869559593}
  v32:u64 = call(v27,v28,v31) {"function":"f30"}
  v33:u64 = const() {"value":9}
  v34:bool = compare.eq(v29,v33)
  branch v34 b4(v27,v28) b5(v27,v28,v29)
block b4(v35:mutbuf,v36:mutbuf)
  v43:u64 = const() {"value":960495913}
  v44:u64 = call(v35,v36,v43) {"function":"f30"}
  jump b12(v35,v36)
block b5(v39:mutbuf,v40:mutbuf,v41:u64)
  v45:u64 = const() {"value":10}
  v46:bool = compare.eq(v41,v45)
  branch v46 b6(v39,v40) b7(v39,v40,v41)
block b6(v47:mutbuf,v48:mutbuf)
  v55:u64 = const() {"value":956301611}
  v56:u64 = call(v47,v48,v55) {"function":"f30"}
  jump b12(v47,v48)
block b7(v51:mutbuf,v52:mutbuf,v53:u64)
  v57:u64 = const() {"value":11}
  v58:bool = compare.eq(v53,v57)
  branch v58 b8(v51,v52) b9(v51,v52)
block b8(v59:mutbuf,v60:mutbuf)
  v67:u64 = const() {"value":4181721385}
  v68:u64 = call(v59,v60,v67) {"function":"f30"}
  jump b12(v59,v60)
block b9(v63:mutbuf,v64:mutbuf)
  v69:u64 = const() {"value":4177527083}
  v70:u64 = call(v63,v64,v69) {"function":"f30"}
  jump b12(v63,v64)
block b12(v79:mutbuf,v80:mutbuf)
  v83:u64 = const() {"value":0}
  ret(v83)
end
fn f44(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":3943498079}
  v3:u64 = call(v0,v1,v2) {"function":"f30"}
  v4:u64 = const() {"value":9}
  v5:u64 = call(v0,v1,v4) {"function":"f42"}
  v6:u64 = const() {"value":3406430637}
  v7:u64 = call(v0,v1,v6) {"function":"f30"}
  v8:u64 = const() {"value":3943498111}
  v9:u64 = call(v0,v1,v8) {"function":"f30"}
  v10:u64 = call(v0,v1,v4) {"function":"f42"}
  v11:u64 = const() {"value":2869559593}
  v12:u64 = call(v0,v1,v11) {"function":"f30"}
  v13:u64 = const() {"value":3019899051}
  v14:u64 = call(v0,v1,v13) {"function":"f30"}
  v15:u64 = const() {"value":956301612}
  v16:u64 = call(v0,v1,v15) {"function":"f30"}
  v17:u64 = const() {"value":2432697641}
  v18:u64 = call(v0,v1,v17) {"function":"f30"}
  v19:u64 = const() {"value":4043310443}
  v20:u64 = call(v0,v1,v19) {"function":"f30"}
  v21:u64 = const() {"value":1426063265}
  v22:u64 = call(v0,v1,v21) {"function":"f30"}
  v23:u64 = const() {"value":0}
  ret(v23)
end
fn f45(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":32}
  v5:bool = compare.eq(v2,v4)
  v6:u64 = const() {"value":33}
  v7:bool = compare.eq(v2,v6)
  v8:bool = bool.or(v5,v7)
  branch v8 b1(v0,v1,v2) b2(v0,v1,v2,v3)
block b1(v9:mutbuf,v10:mutbuf,v11:u64)
  v17:u64 = const() {"value":4043309407}
  v18:u64 = call(v9,v10,v17) {"function":"f30"}
  v19:u64 = const() {"value":1}
  v20:u64 = call(v9,v10,v19) {"function":"f42"}
  v21:u64 = const() {"value":2596931884}
  v22:u64 = call(v9,v10,v21) {"function":"f30"}
  v23:u64 = const() {"value":32}
  v24:bool = compare.eq(v11,v23)
  branch v24 b3(v9,v10) b4(v9,v10)
block b2(v13:mutbuf,v14:mutbuf,v15:u64,v16:u64)
  v41:u64 = const() {"value":15}
  v42:bool = compare.eq(v15,v41)
  v43:u64 = const() {"value":20}
  v44:bool = compare.eq(v15,v43)
  v45:bool = bool.or(v42,v44)
  branch v45 b6(v13,v14) b7(v13,v14,v15,v16)
block b3(v25:mutbuf,v26:mutbuf)
  v33:u64 = const() {"value":2852914153}
  v34:u64 = call(v25,v26,v33) {"function":"f30"}
  jump b39(v25,v26)
block b4(v29:mutbuf,v30:mutbuf)
  v35:u64 = const() {"value":2601166217}
  v36:u64 = call(v29,v30,v35) {"function":"f30"}
  jump b39(v29,v30)
block b6(v46:mutbuf,v47:mutbuf)
  v54:u64 = const() {"value":3926524201}
  v55:u64 = call(v46,v47,v54) {"function":"f30"}
  jump b39(v46,v47)
block b7(v50:mutbuf,v51:mutbuf,v52:u64,v53:u64)
  v56:u64 = const() {"value":16}
  v57:bool = compare.eq(v52,v56)
  v58:u64 = const() {"value":21}
  v59:bool = compare.eq(v52,v58)
  v60:bool = bool.or(v57,v59)
  branch v60 b8(v50,v51) b9(v50,v51,v52,v53)
block b8(v61:mutbuf,v62:mutbuf)
  v69:u64 = const() {"value":2852782377}
  v70:u64 = call(v61,v62,v69) {"function":"f30"}
  jump b39(v61,v62)
block b9(v65:mutbuf,v66:mutbuf,v67:u64,v68:u64)
  v71:u64 = const() {"value":17}
  v72:bool = compare.eq(v67,v71)
  branch v72 b10(v65,v66) b11(v65,v66,v67,v68)
block b10(v73:mutbuf,v74:mutbuf)
  v81:u64 = const() {"value":2869559593}
  v82:u64 = call(v73,v74,v81) {"function":"f30"}
  jump b39(v73,v74)
block b11(v77:mutbuf,v78:mutbuf,v79:u64,v80:u64)
  v83:u64 = const() {"value":18}
  v84:bool = compare.eq(v79,v83)
  branch v84 b12(v77,v78) b13(v77,v78,v79,v80)
block b12(v85:mutbuf,v86:mutbuf)
  v93:u64 = const() {"value":3943301417}
  v94:u64 = call(v85,v86,v93) {"function":"f30"}
  jump b39(v85,v86)
block b13(v89:mutbuf,v90:mutbuf,v91:u64,v92:u64)
  v95:u64 = const() {"value":19}
  v96:bool = compare.eq(v91,v95)
  branch v96 b14(v89,v90) b15(v89,v90,v91,v92)
block b14(v97:mutbuf,v98:mutbuf)
  v105:u64 = const() {"value":2601155881}
  v106:u64 = call(v97,v98,v105) {"function":"f30"}
  jump b39(v97,v98)
block b15(v101:mutbuf,v102:mutbuf,v103:u64,v104:u64)
  v107:u64 = const() {"value":22}
  v108:bool = compare.eq(v103,v107)
  branch v108 b16(v101,v102) b17(v101,v102,v103,v104)
block b16(v109:mutbuf,v110:mutbuf)
  v117:u64 = const() {"value":3389653289}
  v118:u64 = call(v109,v110,v117) {"function":"f30"}
  jump b39(v109,v110)
block b17(v113:mutbuf,v114:mutbuf,v115:u64,v116:u64)
  v119:u64 = const() {"value":23}
  v120:bool = compare.eq(v115,v119)
  v121:u64 = const() {"value":24}
  v122:bool = compare.eq(v115,v121)
  v123:bool = bool.or(v120,v122)
  branch v123 b18(v113,v114,v115,v116) b19(v113,v114,v115)
block b18(v124:mutbuf,v125:mutbuf,v126:u64,v127:u64)
  v132:u64 = const() {"value":4043309407}
  v133:u64 = const() {"value":10}
  v134:u64 = int.shl.checked(v127,v133)
  v135:u64 = bit.or(v132,v134)
  v136:u64 = call(v124,v125,v135) {"function":"f30"}
  v137:u64 = const() {"value":3}
  v138:u64 = call(v124,v125,v137) {"function":"f42"}
  v139:u64 = const() {"value":23}
  v140:bool = compare.eq(v126,v139)
  v141:u64 = const() {"value":2596938025}
  v142:u64 = const() {"value":2596939049}
  v143:u64 = select(v140,v141,v142)
  v144:u64 = call(v124,v125,v143) {"function":"f30"}
  jump b39(v124,v125)
block b19(v128:mutbuf,v129:mutbuf,v130:u64)
  v145:u64 = const() {"value":3943301439}
  v146:u64 = call(v128,v129,v145) {"function":"f30"}
  v147:u64 = const() {"value":0}
  v148:u64 = const() {"value":26}
  v149:bool = compare.eq(v130,v148)
  branch v149 b20(v128,v129) b21(v128,v129,v130,v147)
block b20(v150:mutbuf,v151:mutbuf)
  v160:u64 = const() {"value":1}
  jump b31(v150,v151,v160)
block b21(v155:mutbuf,v156:mutbuf,v157:u64,v159:u64)
  v161:u64 = const() {"value":27}
  v162:bool = compare.eq(v157,v161)
  branch v162 b22(v155,v156) b23(v155,v156,v157,v159)
block b22(v163:mutbuf,v164:mutbuf)
  v173:u64 = const() {"value":3}
  jump b31(v163,v164,v173)
block b23(v168:mutbuf,v169:mutbuf,v170:u64,v172:u64)
  v174:u64 = const() {"value":28}
  v175:bool = compare.eq(v170,v174)
  branch v175 b24(v168,v169) b25(v168,v169,v170,v172)
block b24(v176:mutbuf,v177:mutbuf)
  v186:u64 = const() {"value":9}
  jump b31(v176,v177,v186)
block b25(v181:mutbuf,v182:mutbuf,v183:u64,v185:u64)
  v187:u64 = const() {"value":29}
  v188:bool = compare.eq(v183,v187)
  branch v188 b26(v181,v182) b27(v181,v182,v183,v185)
block b26(v189:mutbuf,v190:mutbuf)
  v199:u64 = const() {"value":8}
  jump b31(v189,v190,v199)
block b27(v194:mutbuf,v195:mutbuf,v196:u64,v198:u64)
  v200:u64 = const() {"value":30}
  v201:bool = compare.eq(v196,v200)
  v202:u64 = const() {"value":2}
  v203:u64 = select(v201,v202,v198)
  jump b31(v194,v195,v203)
block b31(v219:mutbuf,v220:mutbuf,v223:u64)
  v224:u64 = const() {"value":2594113513}
  v225:u64 = const() {"value":1}
  v226:u64 = bit.xor(v223,v225)
  v227:u64 = const() {"value":12}
  v228:u64 = int.shl.checked(v226,v227)
  v229:u64 = bit.or(v224,v228)
  v230:u64 = call(v219,v220,v229) {"function":"f30"}
  jump b39(v219,v220)
block b39(v259:mutbuf,v260:mutbuf)
  v263:u64 = const() {"value":0}
  ret(v263)
end
fn f46(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":1048568}
  v4:usize = int.cast(v3) {"mode":"wrap"}
  v5:u64 = buffer.load.u64.le(v0,v4)
  v6:u64 = int.sub.wrap(v5,v1)
  v7:u64 = const() {"value":48}
  v8:bool = compare.lt(v6,v7)
  branch v8 b2(v0,v1,v2,v8) b1(v0,v1,v2)
block b1(v9:mutbuf,v10:u64,v11:u64)
  v17:usize = int.cast(v10) {"mode":"wrap"}
  v18:u64 = buffer.load.u64.le(v9,v17)
  v19:u64 = const() {"value":3}
  v20:bool = compare.ne(v18,v19)
  jump b2(v9,v10,v11,v20)
block b2(v13:mutbuf,v14:u64,v15:u64,v16:bool)
  branch v16 b3(v13) b4(v13,v14,v15)
block b3(v21:mutbuf)
  v27:u64 = const() {"value":0}
  ret(v27)
block b4(v24:mutbuf,v25:u64,v26:u64)
  v28:u64 = const() {"value":40}
  v29:u64 = int.add.wrap(v25,v28)
  v30:usize = int.cast(v29) {"mode":"wrap"}
  v31:u64 = buffer.load.u64.le(v24,v30)
  v32:bool = compare.eq(v31,v26)
  v33:u64 = const() {"value":1}
  v34:u64 = const() {"value":0}
  v35:u64 = select(v32,v33,v34)
  ret(v35)
end
fn f47(v0:mutbuf,v1:u64,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:u64,v2:u64)
  v3:u64 = const() {"value":1984}
  v4:bool = compare.ge(v2,v3)
  v5:u64 = const() {"value":3520}
  v6:bool = compare.lt(v2,v5)
  v7:bool = bool.and(v4,v6)
  branch v7 b1(v0,v1,v2) b6(v0)
block b1(v8:mutbuf,v9:u64,v10:u64)
  v14:u64 = const() {"value":1}
  v15:u64 = const() {"value":1984}
  v16:u64 = int.sub.wrap(v10,v15)
  v17:u64 = const() {"value":8}
  v18:u64 = int.shr.checked(v16,v17)
  v19:u64 = int.add.wrap(v14,v18)
  v20:u64 = const() {"value":858112}
  v21:u64 = const() {"value":1664}
  v22:u64 = int.add.wrap(v20,v21)
  v23:u64 = int.mul.wrap(v9,v17)
  v24:u64 = int.add.wrap(v22,v23)
  v25:usize = int.cast(v24) {"mode":"wrap"}
  v26:u64 = buffer.load.u64.le(v8,v25)
  v27:bool = compare.lt(v26,v19)
  branch v27 b3(v8,v19,v24) b6(v8)
block b3(v28:mutbuf,v31:u64,v32:u64)
  v38:usize = int.cast(v32) {"mode":"wrap"}
  _ = buffer.store.u64.le(v28,v38,v31)
  jump b6(v28)
block b6(v44:mutbuf)
  v47:u64 = const() {"value":0}
  ret(v47)
end
fn f48(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64,v4:u64)
  v5:u64 = const() {"value":12}
  v6:u64 = const() {"value":64}
  v7:u64 = const() {"value":24}
  v8:u64 = int.add.wrap(v2,v7)
  v9:usize = int.cast(v8) {"mode":"wrap"}
  v10:u64 = buffer.load.u64.le(v1,v9)
  v11:u64 = int.add.wrap(v6,v10)
  v12:u64 = const() {"value":0}
  v13:u64 = call(v0,v1,v5,v11,v12) {"function":"f35"}
  v14:bool = compare.eq(v4,v12)
  branch v14 b1(v0,v1,v2,v3,v4) b2(v0,v1,v3,v4,v3)
block b1(v15:mutbuf,v16:mutbuf,v17:u64,v18:u64,v19:u64)
  v27:u64 = const() {"value":13}
  v28:u64 = const() {"value":64}
  v29:u64 = const() {"value":32}
  v30:u64 = int.add.wrap(v17,v29)
  v31:usize = int.cast(v30) {"mode":"wrap"}
  v32:u64 = buffer.load.u64.le(v16,v31)
  v33:u64 = int.add.wrap(v28,v32)
  v34:u64 = const() {"value":0}
  v35:u64 = call(v15,v16,v27,v33,v34) {"function":"f35"}
  v36:u64 = const() {"value":8}
  v37:u64 = int.add.wrap(v17,v36)
  v38:usize = int.cast(v37) {"mode":"wrap"}
  v39:u64 = buffer.load.u64.le(v16,v38)
  v40:u64 = int.add.wrap(v28,v39)
  jump b3(v15,v16,v18,v19,v40)
block b2(v21:mutbuf,v22:mutbuf,v24:u64,v25:u64,v26:u64)
  v41:u64 = const() {"value":2852914157}
  v42:u64 = call(v21,v22,v41) {"function":"f30"}
  v43:u64 = const() {"value":2852848620}
  v44:u64 = call(v21,v22,v43) {"function":"f30"}
  v45:u64 = const() {"value":2852783083}
  v46:u64 = call(v21,v22,v45) {"function":"f30"}
  v47:u64 = const() {"value":2852717546}
  v48:u64 = call(v21,v22,v47) {"function":"f30"}
  jump b3(v21,v22,v24,v25,v26)
block b3(v49:mutbuf,v50:mutbuf,v52:u64,v53:u64,v54:u64)
  v55:u64 = const() {"value":14}
  v56:u64 = const() {"value":1}
  v57:u64 = call(v49,v50,v55,v52,v56) {"function":"f35"}
  v58:u64 = const() {"value":3943563647}
  v59:u64 = call(v49,v50,v58) {"function":"f30"}
  v60:u64 = const() {"value":9}
  v61:u64 = call(v49,v50,v60) {"function":"f42"}
  v62:u64 = const() {"value":3406496206}
  v63:u64 = call(v49,v50,v62) {"function":"f30"}
  v64:u64 = const() {"value":3943563711}
  v65:u64 = call(v49,v50,v64) {"function":"f30"}
  v66:u64 = call(v49,v50,v60) {"function":"f42"}
  v67:u64 = call(v49,v50,v55,v54,v56) {"function":"f35"}
  v68:u64 = const() {"value":3943563679}
  v69:u64 = call(v49,v50,v68) {"function":"f30"}
  v70:u64 = call(v49,v50,v60) {"function":"f42"}
  v71:u64 = const() {"value":3406561742}
  v72:u64 = call(v49,v50,v71) {"function":"f30"}
  v73:u64 = call(v49,v50,v64) {"function":"f30"}
  v74:u64 = call(v49,v50,v60) {"function":"f42"}
  v75:u64 = const() {"value":2332754217}
  v76:u64 = call(v49,v50,v75) {"function":"f30"}
  v77:u64 = const() {"value":2332819786}
  v78:u64 = call(v49,v50,v77) {"function":"f30"}
  v79:u64 = const() {"value":0}
  v80:bool = compare.ne(v53,v79)
  branch v80 b4(v49,v50) b6(v49,v50)
block b4(v81:mutbuf,v82:mutbuf)
  v93:u64 = const() {"value":3943432575}
  v94:u64 = call(v81,v82,v93) {"function":"f30"}
  v95:u64 = const() {"value":1409286441}
  v96:u64 = call(v81,v82,v95) {"function":"f30"}
  v97:u64 = const() {"value":2332885289}
  v98:u64 = call(v81,v82,v97) {"function":"f30"}
  v99:u64 = const() {"value":2332885322}
  v100:u64 = call(v81,v82,v99) {"function":"f30"}
  v101:u64 = const() {"value":3019899437}
  v102:u64 = call(v81,v82,v101) {"function":"f30"}
  v103:u64 = const() {"value":945814862}
  v104:u64 = call(v81,v82,v103) {"function":"f30"}
  v105:u64 = const() {"value":941620526}
  v106:u64 = call(v81,v82,v105) {"function":"f30"}
  v107:u64 = const() {"value":4043310509}
  v108:u64 = call(v81,v82,v107) {"function":"f30"}
  v109:u64 = const() {"value":1426063265}
  v110:u64 = call(v81,v82,v109) {"function":"f30"}
  v111:u64 = const() {"value":335544332}
  v112:u64 = call(v81,v82,v111) {"function":"f30"}
  jump b6(v81,v82)
block b6(v113:mutbuf,v114:mutbuf)
  v119:u64 = const() {"value":4043317695}
  v120:u64 = call(v113,v114,v119) {"function":"f30"}
  v121:u64 = const() {"value":1409286307}
  v122:u64 = call(v113,v114,v121) {"function":"f30"}
  v123:u64 = const() {"value":4164977998}
  v124:u64 = call(v113,v114,v123) {"function":"f30"}
  v125:u64 = const() {"value":4160783662}
  v126:u64 = call(v113,v114,v125) {"function":"f30"}
  v127:u64 = const() {"value":3506446765}
  v128:u64 = call(v113,v114,v127) {"function":"f30"}
  v129:u64 = const() {"value":402653179}
  v130:u64 = call(v113,v114,v129) {"function":"f30"}
  v131:u64 = const() {"value":3019899053}
  v132:u64 = call(v113,v114,v131) {"function":"f30"}
  v133:u64 = const() {"value":943723854}
  v134:u64 = call(v113,v114,v133) {"function":"f30"}
  v135:u64 = const() {"value":939529518}
  v136:u64 = call(v113,v114,v135) {"function":"f30"}
  v137:u64 = const() {"value":4043310509}
  v138:u64 = call(v113,v114,v137) {"function":"f30"}
  v139:u64 = const() {"value":1426063265}
  v140:u64 = call(v113,v114,v139) {"function":"f30"}
  v141:u64 = const() {"value":0}
  ret(v141)
end
fn f49(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":48}
  v4:u64 = int.shr.checked(v2,v3)
  v5:u64 = const() {"value":32}
  v6:u64 = int.shr.checked(v2,v5)
  v7:u64 = const() {"value":65535}
  v8:u64 = bit.and(v6,v7)
  v9:u64 = const() {"value":16}
  v10:u64 = int.shr.checked(v2,v9)
  v11:u64 = bit.and(v10,v7)
  v12:u64 = bit.and(v2,v7)
  v13:u64 = const() {"value":0}
  v14:bool = compare.eq(v4,v13)
  branch v14 b1(v0,v1,v8) b2(v0,v1,v4,v8,v11,v12)
block b1(v15:mutbuf,v16:mutbuf,v19:u64)
  v29:u64 = call(v16,v19) {"function":"f32"}
  ret(v29)
block b2(v22:mutbuf,v23:mutbuf,v25:u64,v26:u64,v27:u64,v28:u64)
  v30:u64 = const() {"value":1}
  v31:bool = compare.eq(v25,v30)
  v32:u64 = const() {"value":2}
  v33:bool = compare.eq(v25,v32)
  v34:bool = bool.or(v31,v33)
  branch v34 b3(v22,v23,v25,v26) b4(v22,v23,v25,v26,v27,v28)
block b3(v35:mutbuf,v36:mutbuf,v38:u64,v39:u64)
  v49:u64 = const() {"value":1}
  v50:u64 = int.sub.wrap(v38,v49)
  v51:u64 = call(v35,v36,v39,v50) {"function":"f33"}
  ret(v51)
block b4(v42:mutbuf,v43:mutbuf,v45:u64,v46:u64,v47:u64,v48:u64)
  v52:u64 = const() {"value":0}
  v53:u64 = const() {"value":3}
  v54:bool = compare.eq(v45,v53)
  branch v54 b5(v42,v43,v46) b6(v42,v43,v45,v46,v47,v48)
block b5(v55:mutbuf,v56:mutbuf,v59:u64)
  v71:u64 = const() {"value":1409286144}
  v72:u64 = const() {"value":2}
  v73:u64 = const() {"value":5}
  v74:u64 = int.shl.checked(v72,v73)
  v75:u64 = bit.or(v71,v74)
  v76:u64 = bit.or(v75,v59)
  jump b48(v55,v56,v76)
block b6(v63:mutbuf,v64:mutbuf,v66:u64,v67:u64,v68:u64,v69:u64)
  v77:u64 = const() {"value":4}
  v78:bool = compare.eq(v66,v77)
  v79:u64 = const() {"value":5}
  v80:bool = compare.eq(v66,v79)
  v81:bool = bool.or(v78,v80)
  branch v81 b7(v63,v64,v66,v67,v68,v69) b8(v63,v64,v66,v67,v68,v69)
block b7(v82:mutbuf,v83:mutbuf,v85:u64,v86:u64,v87:u64,v88:u64)
  v98:u64 = const() {"value":4}
  v99:bool = compare.eq(v85,v98)
  v100:u64 = const() {"value":3531603968}
  v101:u64 = const() {"value":4068474880}
  v102:u64 = select(v99,v100,v101)
  v103:u64 = const() {"value":21}
  v104:u64 = int.shl.checked(v87,v103)
  v105:u64 = bit.or(v102,v104)
  v106:u64 = const() {"value":5}
  v107:u64 = int.shl.checked(v88,v106)
  v108:u64 = bit.or(v105,v107)
  v109:u64 = bit.or(v108,v86)
  jump b48(v82,v83,v109)
block b8(v90:mutbuf,v91:mutbuf,v93:u64,v94:u64,v95:u64,v96:u64)
  v110:u64 = const() {"value":6}
  v111:bool = compare.eq(v93,v110)
  v112:u64 = const() {"value":7}
  v113:bool = compare.eq(v93,v112)
  v114:bool = bool.or(v111,v113)
  branch v114 b9(v90,v91,v93,v94,v95,v96) b10(v90,v91,v93,v94,v95,v96)
block b9(v115:mutbuf,v116:mutbuf,v118:u64,v119:u64,v120:u64,v121:u64)
  v131:u64 = const() {"value":6}
  v132:bool = compare.eq(v118,v131)
  v133:u64 = const() {"value":2432696320}
  v134:u64 = const() {"value":3506438144}
  v135:u64 = select(v132,v133,v134)
  v136:u64 = const() {"value":10}
  v137:u64 = int.shl.checked(v121,v136)
  v138:u64 = bit.or(v135,v137)
  v139:u64 = const() {"value":5}
  v140:u64 = int.shl.checked(v120,v139)
  v141:u64 = bit.or(v138,v140)
  v142:u64 = bit.or(v141,v119)
  jump b48(v115,v116,v142)
block b10(v123:mutbuf,v124:mutbuf,v126:u64,v127:u64,v128:u64,v129:u64)
  v143:u64 = const() {"value":8}
  v144:bool = compare.eq(v126,v143)
  v145:u64 = const() {"value":9}
  v146:bool = compare.eq(v126,v145)
  v147:bool = bool.or(v144,v146)
  v148:u64 = const() {"value":10}
  v149:bool = compare.eq(v126,v148)
  v150:bool = bool.or(v147,v149)
  v151:u64 = const() {"value":11}
  v152:bool = compare.eq(v126,v151)
  v153:bool = bool.or(v150,v152)
  branch v153 b11(v123,v124,v126,v127,v128,v129) b12(v123,v124,v126,v127,v128,v129)
block b11(v154:mutbuf,v155:mutbuf,v157:u64,v158:u64,v159:u64,v160:u64)
  v170:u64 = const() {"value":2332033024}
  v171:u64 = const() {"value":9}
  v172:bool = compare.eq(v157,v171)
  branch v172 b13(v154,v155,v158,v159,v160) b14(v154,v155,v157,v158,v159,v160,v170)
block b12(v162:mutbuf,v163:mutbuf,v165:u64,v166:u64,v167:u64,v168:u64)
  v242:u64 = const() {"value":12}
  v243:bool = compare.eq(v165,v242)
  branch v243 b19(v162,v163,v166,v167) b20(v162,v163,v165,v166,v167,v168)
block b13(v173:mutbuf,v174:mutbuf,v177:u64,v178:u64,v179:u64)
  v191:u64 = const() {"value":3405774848}
  jump b18(v173,v174,v177,v178,v179,v191)
block b14(v182:mutbuf,v183:mutbuf,v185:u64,v186:u64,v187:u64,v188:u64,v190:u64)
  v192:u64 = const() {"value":10}
  v193:bool = compare.eq(v185,v192)
  branch v193 b15(v182,v183,v186,v187,v188) b16(v182,v183,v185,v186,v187,v188,v190)
block b15(v194:mutbuf,v195:mutbuf,v198:u64,v199:u64,v200:u64)
  v212:u64 = const() {"value":2315255808}
  jump b18(v194,v195,v198,v199,v200,v212)
block b16(v203:mutbuf,v204:mutbuf,v206:u64,v207:u64,v208:u64,v209:u64,v211:u64)
  v213:u64 = const() {"value":11}
  v214:bool = compare.eq(v206,v213)
  v215:u64 = const() {"value":2600500224}
  v216:u64 = select(v214,v215,v211)
  jump b18(v203,v204,v207,v208,v209,v216)
block b18(v226:mutbuf,v227:mutbuf,v230:u64,v231:u64,v232:u64,v234:u64)
  v235:u64 = const() {"value":16}
  v236:u64 = int.shl.checked(v232,v235)
  v237:u64 = bit.or(v234,v236)
  v238:u64 = const() {"value":5}
  v239:u64 = int.shl.checked(v231,v238)
  v240:u64 = bit.or(v237,v239)
  v241:u64 = bit.or(v240,v230)
  jump b48(v226,v227,v241)
block b19(v244:mutbuf,v245:mutbuf,v248:u64,v249:u64)
  v260:u64 = const() {"value":3942645791}
  v261:u64 = const() {"value":16}
  v262:u64 = int.shl.checked(v249,v261)
  v263:u64 = bit.or(v260,v262)
  v264:u64 = const() {"value":5}
  v265:u64 = int.shl.checked(v248,v264)
  v266:u64 = bit.or(v263,v265)
  jump b48(v244,v245,v266)
block b20(v252:mutbuf,v253:mutbuf,v255:u64,v256:u64,v257:u64,v258:u64)
  v267:u64 = const() {"value":13}
  v268:bool = compare.eq(v255,v267)
  branch v268 b21(v252,v253,v256,v257) b22(v252,v253,v255,v256,v257,v258)
block b21(v269:mutbuf,v270:mutbuf,v273:u64,v274:u64)
  v285:u64 = const() {"value":4043309087}
  v286:u64 = const() {"value":10}
  v287:u64 = int.shl.checked(v274,v286)
  v288:u64 = bit.or(v285,v287)
  v289:u64 = const() {"value":5}
  v290:u64 = int.shl.checked(v273,v289)
  v291:u64 = bit.or(v288,v290)
  jump b48(v269,v270,v291)
block b22(v277:mutbuf,v278:mutbuf,v280:u64,v281:u64,v282:u64,v283:u64)
  v292:u64 = const() {"value":14}
  v293:bool = compare.eq(v280,v292)
  v294:u64 = const() {"value":15}
  v295:bool = compare.eq(v280,v294)
  v296:bool = bool.or(v293,v295)
  branch v296 b23(v277,v278,v280,v281,v282,v283) b24(v277,v278,v280,v281,v282,v283)
block b23(v297:mutbuf,v298:mutbuf,v300:u64,v301:u64,v302:u64,v303:u64)
  v313:u64 = const() {"value":14}
  v314:bool = compare.eq(v300,v313)
  v315:u64 = const() {"value":4181721088}
  v316:u64 = const() {"value":4177526784}
  v317:u64 = select(v314,v315,v316)
  v318:u64 = const() {"value":3}
  v319:u64 = int.shr.checked(v303,v318)
  v320:u64 = const() {"value":10}
  v321:u64 = int.shl.checked(v319,v320)
  v322:u64 = bit.or(v317,v321)
  v323:u64 = const() {"value":5}
  v324:u64 = int.shl.checked(v302,v323)
  v325:u64 = bit.or(v322,v324)
  v326:u64 = bit.or(v325,v301)
  jump b48(v297,v298,v326)
block b24(v305:mutbuf,v306:mutbuf,v308:u64,v309:u64,v310:u64,v311:u64)
  v327:u64 = const() {"value":16}
  v328:bool = compare.eq(v308,v327)
  branch v328 b25(v305,v306,v309,v310,v311) b26(v305,v306,v308,v309,v310,v311)
block b25(v329:mutbuf,v330:mutbuf,v333:u64,v334:u64,v335:u64)
  v345:u64 = const() {"value":3107979264}
  v346:u64 = const() {"value":2}
  v347:u64 = int.shr.checked(v335,v346)
  v348:u64 = const() {"value":10}
  v349:u64 = int.shl.checked(v347,v348)
  v350:u64 = bit.or(v345,v349)
  v351:u64 = const() {"value":5}
  v352:u64 = int.shl.checked(v334,v351)
  v353:u64 = bit.or(v350,v352)
  v354:u64 = bit.or(v353,v333)
  jump b48(v329,v330,v354)
block b26(v337:mutbuf,v338:mutbuf,v340:u64,v341:u64,v342:u64,v343:u64)
  v355:u64 = const() {"value":17}
  v356:bool = compare.eq(v340,v355)
  v357:u64 = const() {"value":18}
  v358:bool = compare.eq(v340,v357)
  v359:bool = bool.or(v356,v358)
  branch v359 b27(v337,v338,v340,v341,v342,v343) b28(v337,v338,v340,v341)
block b27(v360:mutbuf,v361:mutbuf,v363:u64,v364:u64,v365:u64,v366:u64)
  v376:u64 = const() {"value":17}
  v377:bool = compare.eq(v363,v376)
  v378:u64 = const() {"value":960495616}
  v379:u64 = const() {"value":956301312}
  v380:u64 = select(v377,v378,v379)
  v381:u64 = const() {"value":10}
  v382:u64 = int.shl.checked(v366,v381)
  v383:u64 = bit.or(v380,v382)
  v384:u64 = const() {"value":5}
  v385:u64 = int.shl.checked(v365,v384)
  v386:u64 = bit.or(v383,v385)
  v387:u64 = bit.or(v386,v364)
  jump b48(v360,v361,v387)
block b28(v368:mutbuf,v369:mutbuf,v371:u64,v372:u64)
  v388:u64 = const() {"value":19}
  v389:bool = compare.eq(v371,v388)
  branch v389 b29(v368,v369,v372) b30(v368,v369,v371)
block b29(v390:mutbuf,v391:mutbuf,v394:u64)
  v406:u64 = const() {"value":3594452992}
  v407:u64 = const() {"value":5}
  v408:u64 = int.shl.checked(v394,v407)
  v409:u64 = bit.or(v406,v408)
  jump b48(v390,v391,v409)
block b30(v398:mutbuf,v399:mutbuf,v401:u64)
  v410:u64 = const() {"value":20}
  v411:bool = compare.eq(v401,v410)
  branch v411 b31(v398,v399) b32(v398,v399,v401)
block b31(v412:mutbuf,v413:mutbuf)
  v428:u64 = const() {"value":3556769793}
  jump b48(v412,v413,v428)
block b32(v420:mutbuf,v421:mutbuf,v423:u64)
  v429:u64 = const() {"value":21}
  v430:bool = compare.eq(v423,v429)
  branch v430 b33(v420,v421) b34(v420,v421,v423)
block b33(v431:mutbuf,v432:mutbuf)
  v447:u64 = const() {"value":3596551104}
  jump b48(v431,v432,v447)
block b34(v439:mutbuf,v440:mutbuf,v442:u64)
  v448:u64 = const() {"value":22}
  v449:bool = compare.eq(v442,v448)
  branch v449 b35(v439,v440) b36(v439,v440)
block b35(v450:mutbuf,v451:mutbuf)
  v466:u64 = const() {"value":3558866944}
  jump b48(v450,v451,v466)
block b36(v458:mutbuf,v459:mutbuf)
  v467:u64 = const() {"value":858120}
  v468:u64 = const() {"value":4294967295}
  v469:usize = int.cast(v467) {"mode":"wrap"}
  _ = buffer.store.u64.le(v459,v469,v468)
  v470:u64 = const() {"value":0}
  ret(v470)
block b48(v559:mutbuf,v560:mutbuf,v566:u64)
  v567:u64 = call(v559,v560,v566) {"function":"f30"}
  ret(v567)
end
fn f50(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = call(v0,v1) {"function":"f51"}
  v3:u64 = call(v0,v1) {"function":"f52"}
  v4:u64 = call(v0,v1) {"function":"f53"}
  v5:u64 = call(v0,v1) {"function":"f54"}
  v6:u64 = call(v0,v1) {"function":"f55"}
  v7:u64 = call(v0,v1) {"function":"f56"}
  v8:u64 = call(v0,v1) {"function":"f57"}
  v9:u64 = call(v0,v1) {"function":"f58"}
  v10:u64 = call(v0,v1) {"function":"f59"}
  v11:u64 = call(v0,v1) {"function":"f60"}
  v12:u64 = call(v0,v1) {"function":"f61"}
  v13:u64 = call(v0,v1) {"function":"f62"}
  v14:u64 = call(v0,v1) {"function":"f63"}
  v15:u64 = call(v0,v1) {"function":"f64"}
  v16:u64 = call(v0,v1) {"function":"f65"}
  v17:u64 = call(v0,v1) {"function":"f66"}
  v18:u64 = call(v0,v1) {"function":"f67"}
  v19:u64 = call(v0,v1) {"function":"f68"}
  v20:u64 = const() {"value":0}
  ret(v20)
end
fn f51(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":1125981511221248}
  v3:u64 = call(v0,v1,v2) {"function":"f49"}
  v4:u64 = const() {"value":1407456487997520}
  v5:u64 = call(v0,v1,v4) {"function":"f49"}
  v6:u64 = const() {"value":1125938561548308}
  v7:u64 = call(v0,v1,v6) {"function":"f49"}
  v8:u64 = const() {"value":4222163306610816}
  v9:u64 = call(v0,v1,v8) {"function":"f49"}
  v10:u64 = const() {"value":4222163306610824}
  v11:u64 = call(v0,v1,v10) {"function":"f49"}
  v12:u64 = const() {"value":1125899906842624}
  v13:u64 = call(v0,v1,v12) {"function":"f49"}
  v14:u64 = const() {"value":1125904201809920}
  v15:u64 = call(v0,v1,v14) {"function":"f49"}
  v16:u64 = const() {"value":1688858451443840}
  v17:u64 = call(v0,v1,v16) {"function":"f49"}
  v18:u64 = const() {"value":1125912791744512}
  v19:u64 = call(v0,v1,v18) {"function":"f49"}
  v20:u64 = const() {"value":1125934266581253}
  v21:u64 = call(v0,v1,v20) {"function":"f49"}
  v22:u64 = const() {"value":5629499534213120}
  v23:u64 = call(v0,v1,v22) {"function":"f49"}
  v24:u64 = const() {"value":3659174697238528}
  v25:u64 = call(v0,v1,v24) {"function":"f49"}
  v26:u64 = const() {"value":844424930131968}
  v27:u64 = call(v0,v1,v26) {"function":"f49"}
  v28:u64 = const() {"value":281646775402496}
  v29:u64 = call(v0,v1,v28) {"function":"f49"}
  v30:u64 = const() {"value":1125938561548288}
  v31:u64 = call(v0,v1,v30) {"function":"f49"}
  v32:u64 = const() {"value":1407413538324608}
  v33:u64 = call(v0,v1,v32) {"function":"f49"}
  v34:u64 = call(v0,v1,v8) {"function":"f49"}
  v35:u64 = call(v0,v1,v10) {"function":"f49"}
  v36:u64 = call(v0,v1,v12) {"function":"f49"}
  v37:u64 = const() {"value":1125904201809923}
  v38:u64 = call(v0,v1,v37) {"function":"f49"}
  v39:u64 = call(v0,v1,v16) {"function":"f49"}
  v40:u64 = call(v0,v1,v18) {"function":"f49"}
  v41:u64 = call(v0,v1,v20) {"function":"f49"}
  v42:u64 = call(v0,v1,v22) {"function":"f49"}
  v43:u64 = call(v0,v1,v24) {"function":"f49"}
  v44:u64 = call(v0,v1,v26) {"function":"f49"}
  v45:u64 = call(v0,v1,v28) {"function":"f49"}
  v46:u64 = call(v0,v1,v30) {"function":"f49"}
  v47:u64 = call(v0,v1,v8) {"function":"f49"}
  v48:u64 = call(v0,v1,v10) {"function":"f49"}
  v49:u64 = call(v0,v1,v12) {"function":"f49"}
  v50:u64 = const() {"value":1125904201809924}
  v51:u64 = call(v0,v1,v50) {"function":"f49"}
  v52:u64 = call(v0,v1,v16) {"function":"f49"}
  v53:u64 = call(v0,v1,v18) {"function":"f49"}
  v54:u64 = call(v0,v1,v20) {"function":"f49"}
  v55:u64 = call(v0,v1,v22) {"function":"f49"}
  v56:u64 = call(v0,v1,v24) {"function":"f49"}
  v57:u64 = call(v0,v1,v26) {"function":"f49"}
  v58:u64 = call(v0,v1,v28) {"function":"f49"}
  v59:u64 = const() {"value":3940735575326720}
  v60:u64 = call(v0,v1,v59) {"function":"f49"}
  v61:u64 = const() {"value":3659260596649984}
  v62:u64 = call(v0,v1,v61) {"function":"f49"}
  v63:u64 = const() {"value":844433520066560}
  v64:u64 = call(v0,v1,v63) {"function":"f49"}
  v65:u64 = const() {"value":281681135140864}
  v66:u64 = call(v0,v1,v65) {"function":"f49"}
  v67:u64 = const() {"value":844429225099264}
  v68:u64 = call(v0,v1,v67) {"function":"f49"}
  v69:u64 = const() {"value":281487861612544}
  v70:u64 = call(v0,v1,v69) {"function":"f49"}
  v71:u64 = const() {"value":3659260596781056}
  v72:u64 = call(v0,v1,v71) {"function":"f49"}
  v73:u64 = const() {"value":844463584837632}
  v74:u64 = call(v0,v1,v73) {"function":"f49"}
  v75:u64 = call(v0,v1,v65) {"function":"f49"}
  v76:u64 = const() {"value":0}
  ret(v76)
end
fn f52(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":3940739870294032}
  v3:u64 = call(v0,v1,v2) {"function":"f49"}
  v4:u64 = const() {"value":4785113260163072}
  v5:u64 = call(v0,v1,v4) {"function":"f49"}
  v6:u64 = const() {"value":3659213354893312}
  v7:u64 = call(v0,v1,v6) {"function":"f49"}
  v8:u64 = const() {"value":844424930131968}
  v9:u64 = call(v0,v1,v8) {"function":"f49"}
  v10:u64 = const() {"value":281474976710656}
  v11:u64 = call(v0,v1,v10) {"function":"f49"}
  v12:u64 = const() {"value":4785113260163073}
  v13:u64 = call(v0,v1,v12) {"function":"f49"}
  v14:u64 = call(v0,v1,v6) {"function":"f49"}
  v15:u64 = call(v0,v1,v8) {"function":"f49"}
  v16:u64 = call(v0,v1,v10) {"function":"f49"}
  v17:u64 = const() {"value":4785113260163074}
  v18:u64 = call(v0,v1,v17) {"function":"f49"}
  v19:u64 = const() {"value":3659213358301184}
  v20:u64 = call(v0,v1,v19) {"function":"f49"}
  v21:u64 = call(v0,v1,v8) {"function":"f49"}
  v22:u64 = call(v0,v1,v10) {"function":"f49"}
  v23:u64 = const() {"value":4785113260163075}
  v24:u64 = call(v0,v1,v23) {"function":"f49"}
  v25:u64 = const() {"value":3659213359611904}
  v26:u64 = call(v0,v1,v25) {"function":"f49"}
  v27:u64 = call(v0,v1,v8) {"function":"f49"}
  v28:u64 = call(v0,v1,v10) {"function":"f49"}
  v29:u64 = const() {"value":4785113260163076}
  v30:u64 = call(v0,v1,v29) {"function":"f49"}
  v31:u64 = const() {"value":3659213358497792}
  v32:u64 = call(v0,v1,v31) {"function":"f49"}
  v33:u64 = call(v0,v1,v8) {"function":"f49"}
  v34:u64 = call(v0,v1,v10) {"function":"f49"}
  v35:u64 = const() {"value":4785113260163077}
  v36:u64 = call(v0,v1,v35) {"function":"f49"}
  v37:u64 = const() {"value":3659213358825472}
  v38:u64 = call(v0,v1,v37) {"function":"f49"}
  v39:u64 = call(v0,v1,v8) {"function":"f49"}
  v40:u64 = call(v0,v1,v10) {"function":"f49"}
  v41:u64 = const() {"value":4785113260163078}
  v42:u64 = call(v0,v1,v41) {"function":"f49"}
  v43:u64 = const() {"value":3659213359546368}
  v44:u64 = call(v0,v1,v43) {"function":"f49"}
  v45:u64 = call(v0,v1,v8) {"function":"f49"}
  v46:u64 = call(v0,v1,v10) {"function":"f49"}
  v47:u64 = const() {"value":4785113260163079}
  v48:u64 = call(v0,v1,v47) {"function":"f49"}
  v49:u64 = const() {"value":3659213351944192}
  v50:u64 = call(v0,v1,v49) {"function":"f49"}
  v51:u64 = call(v0,v1,v8) {"function":"f49"}
  v52:u64 = call(v0,v1,v10) {"function":"f49"}
  v53:u64 = const() {"value":1125938561548289}
  v54:u64 = call(v0,v1,v53) {"function":"f49"}
  v55:u64 = const() {"value":4222163306610848}
  v56:u64 = call(v0,v1,v55) {"function":"f49"}
  v57:u64 = const() {"value":3659260596715520}
  v58:u64 = call(v0,v1,v57) {"function":"f49"}
  v59:u64 = const() {"value":844429225099264}
  v60:u64 = call(v0,v1,v59) {"function":"f49"}
  v61:u64 = const() {"value":281487861612544}
  v62:u64 = call(v0,v1,v61) {"function":"f49"}
  v63:u64 = const() {"value":3940739870294040}
  v64:u64 = call(v0,v1,v63) {"function":"f49"}
  v65:u64 = const() {"value":1970410737631233}
  v66:u64 = call(v0,v1,v65) {"function":"f49"}
  v67:u64 = const() {"value":0}
  v68:u64 = call(v0,v1,v67) {"function":"f49"}
  v69:u64 = call(v0,v1,v57) {"function":"f49"}
  v70:u64 = call(v0,v1,v8) {"function":"f49"}
  v71:u64 = const() {"value":281681135140864}
  v72:u64 = call(v0,v1,v71) {"function":"f49"}
  v73:u64 = call(v0,v1,v4) {"function":"f49"}
  v74:u64 = call(v0,v1,v6) {"function":"f49"}
  v75:u64 = call(v0,v1,v8) {"function":"f49"}
  v76:u64 = call(v0,v1,v71) {"function":"f49"}
  ret(v67)
end
fn f53(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":4785113260163073}
  v3:u64 = call(v0,v1,v2) {"function":"f49"}
  v4:u64 = const() {"value":3659213354893312}
  v5:u64 = call(v0,v1,v4) {"function":"f49"}
  v6:u64 = const() {"value":844424930131968}
  v7:u64 = call(v0,v1,v6) {"function":"f49"}
  v8:u64 = const() {"value":281681135140864}
  v9:u64 = call(v0,v1,v8) {"function":"f49"}
  v10:u64 = const() {"value":4785113260163074}
  v11:u64 = call(v0,v1,v10) {"function":"f49"}
  v12:u64 = const() {"value":3659213358432256}
  v13:u64 = call(v0,v1,v12) {"function":"f49"}
  v14:u64 = call(v0,v1,v6) {"function":"f49"}
  v15:u64 = call(v0,v1,v8) {"function":"f49"}
  v16:u64 = const() {"value":4785113260163075}
  v17:u64 = call(v0,v1,v16) {"function":"f49"}
  v18:u64 = const() {"value":3659213359611904}
  v19:u64 = call(v0,v1,v18) {"function":"f49"}
  v20:u64 = call(v0,v1,v6) {"function":"f49"}
  v21:u64 = call(v0,v1,v8) {"function":"f49"}
  v22:u64 = const() {"value":4785113260163076}
  v23:u64 = call(v0,v1,v22) {"function":"f49"}
  v24:u64 = const() {"value":3659213359415296}
  v25:u64 = call(v0,v1,v24) {"function":"f49"}
  v26:u64 = call(v0,v1,v6) {"function":"f49"}
  v27:u64 = call(v0,v1,v8) {"function":"f49"}
  v28:u64 = const() {"value":4785113260163077}
  v29:u64 = call(v0,v1,v28) {"function":"f49"}
  v30:u64 = const() {"value":3659213359480832}
  v31:u64 = call(v0,v1,v30) {"function":"f49"}
  v32:u64 = call(v0,v1,v6) {"function":"f49"}
  v33:u64 = call(v0,v1,v8) {"function":"f49"}
  v34:u64 = const() {"value":4785113260163078}
  v35:u64 = call(v0,v1,v34) {"function":"f49"}
  v36:u64 = const() {"value":3659213359218688}
  v37:u64 = call(v0,v1,v36) {"function":"f49"}
  v38:u64 = call(v0,v1,v6) {"function":"f49"}
  v39:u64 = call(v0,v1,v8) {"function":"f49"}
  v40:u64 = const() {"value":4785113260163079}
  v41:u64 = call(v0,v1,v40) {"function":"f49"}
  v42:u64 = call(v0,v1,v24) {"function":"f49"}
  v43:u64 = call(v0,v1,v6) {"function":"f49"}
  v44:u64 = call(v0,v1,v8) {"function":"f49"}
  v45:u64 = const() {"value":4785113260163080}
  v46:u64 = call(v0,v1,v45) {"function":"f49"}
  v47:u64 = const() {"value":3659213355941888}
  v48:u64 = call(v0,v1,v47) {"function":"f49"}
  v49:u64 = call(v0,v1,v6) {"function":"f49"}
  v50:u64 = call(v0,v1,v8) {"function":"f49"}
  v51:u64 = const() {"value":1688940055953417}
  v52:u64 = call(v0,v1,v51) {"function":"f49"}
  v53:u64 = const() {"value":4785113260163072}
  v54:u64 = call(v0,v1,v53) {"function":"f49"}
  v55:u64 = const() {"value":3659213355155456}
  v56:u64 = call(v0,v1,v55) {"function":"f49"}
  v57:u64 = const() {"value":844433520066560}
  v58:u64 = call(v0,v1,v57) {"function":"f49"}
  v59:u64 = call(v0,v1,v8) {"function":"f49"}
  v60:u64 = const() {"value":1125947151482880}
  v61:u64 = call(v0,v1,v60) {"function":"f49"}
  v62:u64 = const() {"value":1125951446450186}
  v63:u64 = call(v0,v1,v62) {"function":"f49"}
  v64:u64 = const() {"value":1125955741417472}
  v65:u64 = call(v0,v1,v64) {"function":"f49"}
  v66:u64 = const() {"value":1407430718193712}
  v67:u64 = call(v0,v1,v66) {"function":"f49"}
  v68:u64 = const() {"value":4294967296}
  v69:u64 = call(v0,v1,v68) {"function":"f49"}
  v70:u64 = call(v0,v1,v53) {"function":"f49"}
  v71:u64 = const() {"value":3659213351944192}
  v72:u64 = call(v0,v1,v71) {"function":"f49"}
  v73:u64 = const() {"value":844429225099264}
  v74:u64 = call(v0,v1,v73) {"function":"f49"}
  v75:u64 = const() {"value":281483566645248}
  v76:u64 = call(v0,v1,v75) {"function":"f49"}
  v77:u64 = const() {"value":1970363492270128}
  v78:u64 = call(v0,v1,v77) {"function":"f49"}
  v79:u64 = const() {"value":3659213352534016}
  v80:u64 = call(v0,v1,v79) {"function":"f49"}
  v81:u64 = const() {"value":0}
  ret(v81)
end
fn f54(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":844463584837632}
  v3:u64 = call(v0,v1,v2) {"function":"f49"}
  v4:u64 = const() {"value":281681135140864}
  v5:u64 = call(v0,v1,v4) {"function":"f49"}
  v6:u64 = const() {"value":3096271989178380}
  v7:u64 = call(v0,v1,v6) {"function":"f49"}
  v8:u64 = const() {"value":2251847059046409}
  v9:u64 = call(v0,v1,v8) {"function":"f49"}
  v10:u64 = const() {"value":3377746966020096}
  v11:u64 = call(v0,v1,v10) {"function":"f49"}
  v12:u64 = call(v0,v1,v2) {"function":"f49"}
  v13:u64 = call(v0,v1,v4) {"function":"f49"}
  v14:u64 = const() {"value":1688940055953409}
  v15:u64 = call(v0,v1,v14) {"function":"f49"}
  v16:u64 = const() {"value":281479271677952}
  v17:u64 = call(v0,v1,v16) {"function":"f49"}
  v18:u64 = const() {"value":8589934592}
  v19:u64 = call(v0,v1,v18) {"function":"f49"}
  v20:u64 = const() {"value":4222171896545448}
  v21:u64 = call(v0,v1,v20) {"function":"f49"}
  v22:u64 = const() {"value":12884901888}
  v23:u64 = call(v0,v1,v22) {"function":"f49"}
  v24:u64 = const() {"value":563040147734528}
  v25:u64 = call(v0,v1,v24) {"function":"f49"}
  v26:u64 = const() {"value":1125985806188544}
  v27:u64 = call(v0,v1,v26) {"function":"f49"}
  v28:u64 = const() {"value":1407460782964832}
  v29:u64 = call(v0,v1,v28) {"function":"f49"}
  v30:u64 = const() {"value":1125990101155841}
  v31:u64 = call(v0,v1,v30) {"function":"f49"}
  v32:u64 = const() {"value":1407465077932080}
  v33:u64 = call(v0,v1,v32) {"function":"f49"}
  v34:u64 = const() {"value":1126002986057728}
  v35:u64 = call(v0,v1,v34) {"function":"f49"}
  v36:u64 = const() {"value":1125942856515592}
  v37:u64 = call(v0,v1,v36) {"function":"f49"}
  v38:u64 = const() {"value":17179869184}
  v39:u64 = call(v0,v1,v38) {"function":"f49"}
  v40:u64 = const() {"value":1125899906842624}
  v41:u64 = call(v0,v1,v40) {"function":"f49"}
  v42:u64 = const() {"value":2251804109963288}
  v43:u64 = call(v0,v1,v42) {"function":"f49"}
  v44:u64 = const() {"value":2533283381706776}
  v45:u64 = call(v0,v1,v44) {"function":"f49"}
  v46:u64 = const() {"value":1125934266581055}
  v47:u64 = call(v0,v1,v46) {"function":"f49"}
  v48:u64 = const() {"value":5629499534213120}
  v49:u64 = call(v0,v1,v48) {"function":"f49"}
  v50:u64 = const() {"value":3659174697238528}
  v51:u64 = call(v0,v1,v50) {"function":"f49"}
  v52:u64 = const() {"value":844429225099264}
  v53:u64 = call(v0,v1,v52) {"function":"f49"}
  v54:u64 = const() {"value":281500746514432}
  v55:u64 = call(v0,v1,v54) {"function":"f49"}
  v56:u64 = const() {"value":844480764706816}
  v57:u64 = call(v0,v1,v56) {"function":"f49"}
  v58:u64 = const() {"value":281496451547136}
  v59:u64 = call(v0,v1,v58) {"function":"f49"}
  v60:u64 = const() {"value":1125947151548412}
  v61:u64 = call(v0,v1,v60) {"function":"f49"}
  v62:u64 = const() {"value":1407422128324607}
  v63:u64 = call(v0,v1,v62) {"function":"f49"}
  v64:u64 = const() {"value":1407422128390143}
  v65:u64 = call(v0,v1,v64) {"function":"f49"}
  v66:u64 = const() {"value":1407422128455679}
  v67:u64 = call(v0,v1,v66) {"function":"f49"}
  v68:u64 = const() {"value":3377699721248768}
  v69:u64 = call(v0,v1,v68) {"function":"f49"}
  v70:u64 = const() {"value":844424930131968}
  v71:u64 = call(v0,v1,v70) {"function":"f49"}
  v72:u64 = const() {"value":281651070369792}
  v73:u64 = call(v0,v1,v72) {"function":"f49"}
  v74:u64 = const() {"value":3659217646911488}
  v75:u64 = call(v0,v1,v74) {"function":"f49"}
  v76:u64 = call(v0,v1,v52) {"function":"f49"}
  v77:u64 = call(v0,v1,v72) {"function":"f49"}
  v78:u64 = const() {"value":1970367787302913}
  v79:u64 = call(v0,v1,v78) {"function":"f49"}
  v80:u64 = const() {"value":281492156579840}
  v81:u64 = call(v0,v1,v80) {"function":"f49"}
  v82:u64 = const() {"value":21474836480}
  v83:u64 = call(v0,v1,v82) {"function":"f49"}
  v84:u64 = const() {"value":3377699720658944}
  v85:u64 = call(v0,v1,v84) {"function":"f49"}
  v86:u64 = call(v0,v1,v2) {"function":"f49"}
  v87:u64 = call(v0,v1,v72) {"function":"f49"}
  v88:u64 = const() {"value":2251902894473216}
  v89:u64 = call(v0,v1,v88) {"function":"f49"}
  v90:u64 = const() {"value":3377802801119232}
  v91:u64 = call(v0,v1,v90) {"function":"f49"}
  v92:u64 = const() {"value":0}
  ret(v92)
end
fn f55(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":844437815033856}
  v3:u64 = call(v0,v1,v2) {"function":"f49"}
  v4:u64 = const() {"value":281702609977344}
  v5:u64 = call(v0,v1,v4) {"function":"f49"}
  v6:u64 = const() {"value":281492156579840}
  v7:u64 = call(v0,v1,v6) {"function":"f49"}
  v8:u64 = const() {"value":25769803776}
  v9:u64 = call(v0,v1,v8) {"function":"f49"}
  v10:u64 = const() {"value":1126007281025024}
  v11:u64 = call(v0,v1,v10) {"function":"f49"}
  v12:u64 = const() {"value":1407482257801280}
  v13:u64 = call(v0,v1,v12) {"function":"f49"}
  v14:u64 = const() {"value":1126011575992320}
  v15:u64 = call(v0,v1,v14) {"function":"f49"}
  v16:u64 = const() {"value":1407486552768576}
  v17:u64 = call(v0,v1,v16) {"function":"f49"}
  v18:u64 = const() {"value":3940688329900200}
  v19:u64 = call(v0,v1,v18) {"function":"f49"}
  v20:u64 = const() {"value":3659213351944192}
  v21:u64 = call(v0,v1,v20) {"function":"f49"}
  v22:u64 = const() {"value":844429225099264}
  v23:u64 = call(v0,v1,v22) {"function":"f49"}
  v24:u64 = const() {"value":281505041481728}
  v25:u64 = call(v0,v1,v24) {"function":"f49"}
  v26:u64 = const() {"value":3940757049376936}
  v27:u64 = call(v0,v1,v26) {"function":"f49"}
  v28:u64 = const() {"value":1126011575992328}
  v29:u64 = call(v0,v1,v28) {"function":"f49"}
  v30:u64 = const() {"value":30064771072}
  v31:u64 = call(v0,v1,v30) {"function":"f49"}
  v32:u64 = const() {"value":1126015870959616}
  v33:u64 = call(v0,v1,v32) {"function":"f49"}
  v34:u64 = const() {"value":1125938561548288}
  v35:u64 = call(v0,v1,v34) {"function":"f49"}
  v36:u64 = const() {"value":1407413538390017}
  v37:u64 = call(v0,v1,v36) {"function":"f49"}
  v38:u64 = const() {"value":3096263399112729}
  v39:u64 = call(v0,v1,v38) {"function":"f49"}
  v40:u64 = const() {"value":2251838468980760}
  v41:u64 = call(v0,v1,v40) {"function":"f49"}
  v42:u64 = const() {"value":4222163306610704}
  v43:u64 = call(v0,v1,v42) {"function":"f49"}
  v44:u64 = const() {"value":4222236321054744}
  v45:u64 = call(v0,v1,v44) {"function":"f49"}
  v46:u64 = const() {"value":1125899906842624}
  v47:u64 = call(v0,v1,v46) {"function":"f49"}
  v48:u64 = const() {"value":1407374883618960}
  v49:u64 = call(v0,v1,v48) {"function":"f49"}
  v50:u64 = const() {"value":1125904201809984}
  v51:u64 = call(v0,v1,v50) {"function":"f49"}
  v52:u64 = const() {"value":1407379178586160}
  v53:u64 = call(v0,v1,v52) {"function":"f49"}
  v54:u64 = const() {"value":1125908496777413}
  v55:u64 = call(v0,v1,v54) {"function":"f49"}
  v56:u64 = const() {"value":563014377930752}
  v57:u64 = call(v0,v1,v56) {"function":"f49"}
  v58:u64 = const() {"value":3940688329900040}
  v59:u64 = call(v0,v1,v58) {"function":"f49"}
  v60:u64 = const() {"value":1688888515559424}
  v61:u64 = call(v0,v1,v60) {"function":"f49"}
  v62:u64 = const() {"value":1125942856515591}
  v63:u64 = call(v0,v1,v62) {"function":"f49"}
  v64:u64 = const() {"value":2814788422402058}
  v65:u64 = call(v0,v1,v64) {"function":"f49"}
  v66:u64 = const() {"value":1125990101155841}
  v67:u64 = call(v0,v1,v66) {"function":"f49"}
  v68:u64 = const() {"value":1407465077932176}
  v69:u64 = call(v0,v1,v68) {"function":"f49"}
  v70:u64 = const() {"value":2251890009374729}
  v71:u64 = call(v0,v1,v70) {"function":"f49"}
  v72:u64 = const() {"value":4222214846218328}
  v73:u64 = call(v0,v1,v72) {"function":"f49"}
  v74:u64 = call(v0,v1,v46) {"function":"f49"}
  v75:u64 = const() {"value":1407374883619009}
  v76:u64 = call(v0,v1,v75) {"function":"f49"}
  v77:u64 = call(v0,v1,v50) {"function":"f49"}
  v78:u64 = const() {"value":1407379178586176}
  v79:u64 = call(v0,v1,v78) {"function":"f49"}
  v80:u64 = call(v0,v1,v54) {"function":"f49"}
  v81:u64 = call(v0,v1,v56) {"function":"f49"}
  v82:u64 = call(v0,v1,v58) {"function":"f49"}
  v83:u64 = const() {"value":1688888515559427}
  v84:u64 = call(v0,v1,v83) {"function":"f49"}
  v85:u64 = call(v0,v1,v62) {"function":"f49"}
  v86:u64 = call(v0,v1,v64) {"function":"f49"}
  v87:u64 = const() {"value":1125994396123137}
  v88:u64 = call(v0,v1,v87) {"function":"f49"}
  v89:u64 = const() {"value":1407469372899521}
  v90:u64 = call(v0,v1,v89) {"function":"f49"}
  v91:u64 = const() {"value":0}
  ret(v91)
end
fn f56(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":2251894304407561}
  v3:u64 = call(v0,v1,v2) {"function":"f49"}
  v4:u64 = const() {"value":4222219141185632}
  v5:u64 = call(v0,v1,v4) {"function":"f49"}
  v6:u64 = const() {"value":1125899906842624}
  v7:u64 = call(v0,v1,v6) {"function":"f49"}
  v8:u64 = const() {"value":1407374883619074}
  v9:u64 = call(v0,v1,v8) {"function":"f49"}
  v10:u64 = const() {"value":1125904201809984}
  v11:u64 = call(v0,v1,v10) {"function":"f49"}
  v12:u64 = const() {"value":1407379178586176}
  v13:u64 = call(v0,v1,v12) {"function":"f49"}
  v14:u64 = const() {"value":1125908496777413}
  v15:u64 = call(v0,v1,v14) {"function":"f49"}
  v16:u64 = const() {"value":563014377930752}
  v17:u64 = call(v0,v1,v16) {"function":"f49"}
  v18:u64 = const() {"value":3940688329900040}
  v19:u64 = call(v0,v1,v18) {"function":"f49"}
  v20:u64 = const() {"value":1688888515559429}
  v21:u64 = call(v0,v1,v20) {"function":"f49"}
  v22:u64 = const() {"value":1125942856515591}
  v23:u64 = call(v0,v1,v22) {"function":"f49"}
  v24:u64 = const() {"value":2814788422402058}
  v25:u64 = call(v0,v1,v24) {"function":"f49"}
  v26:u64 = const() {"value":1125998691090433}
  v27:u64 = call(v0,v1,v26) {"function":"f49"}
  v28:u64 = const() {"value":1407473667866882}
  v29:u64 = call(v0,v1,v28) {"function":"f49"}
  v30:u64 = const() {"value":2251898599440393}
  v31:u64 = call(v0,v1,v30) {"function":"f49"}
  v32:u64 = const() {"value":4222223436152936}
  v33:u64 = call(v0,v1,v32) {"function":"f49"}
  v34:u64 = const() {"value":1688849861705728}
  v35:u64 = call(v0,v1,v34) {"function":"f49"}
  v36:u64 = const() {"value":1688854156869632}
  v37:u64 = call(v0,v1,v36) {"function":"f49"}
  v38:u64 = const() {"value":1125908496777216}
  v39:u64 = call(v0,v1,v38) {"function":"f49"}
  v40:u64 = call(v0,v1,v16) {"function":"f49"}
  v41:u64 = const() {"value":1688849861771264}
  v42:u64 = call(v0,v1,v41) {"function":"f49"}
  v43:u64 = const() {"value":1688854156935168}
  v44:u64 = call(v0,v1,v43) {"function":"f49"}
  v45:u64 = const() {"value":1688858451968000}
  v46:u64 = call(v0,v1,v45) {"function":"f49"}
  v47:u64 = call(v0,v1,v16) {"function":"f49"}
  v48:u64 = const() {"value":1688849861574656}
  v49:u64 = call(v0,v1,v48) {"function":"f49"}
  v50:u64 = const() {"value":1688854156607488}
  v51:u64 = call(v0,v1,v50) {"function":"f49"}
  v52:u64 = const() {"value":1688858451771392}
  v53:u64 = call(v0,v1,v52) {"function":"f49"}
  v54:u64 = const() {"value":563031557799936}
  v55:u64 = call(v0,v1,v54) {"function":"f49"}
  v56:u64 = const() {"value":563010082963456}
  v57:u64 = call(v0,v1,v56) {"function":"f49"}
  v58:u64 = const() {"value":4222124651905080}
  v59:u64 = call(v0,v1,v58) {"function":"f49"}
  v60:u64 = const() {"value":1688888517001216}
  v61:u64 = call(v0,v1,v60) {"function":"f49"}
  v62:u64 = const() {"value":4222163306610728}
  v63:u64 = call(v0,v1,v62) {"function":"f49"}
  v64:u64 = const() {"value":4222201961316400}
  v65:u64 = call(v0,v1,v64) {"function":"f49"}
  v66:u64 = const() {"value":1688849861640192}
  v67:u64 = call(v0,v1,v66) {"function":"f49"}
  v68:u64 = const() {"value":1688854156804096}
  v69:u64 = call(v0,v1,v68) {"function":"f49"}
  v70:u64 = const() {"value":1688858451640320}
  v71:u64 = call(v0,v1,v70) {"function":"f49"}
  v72:u64 = const() {"value":1688862746804224}
  v73:u64 = call(v0,v1,v72) {"function":"f49"}
  v74:u64 = const() {"value":1688867041640448}
  v75:u64 = call(v0,v1,v74) {"function":"f49"}
  v76:u64 = const() {"value":1688871336804352}
  v77:u64 = call(v0,v1,v76) {"function":"f49"}
  v78:u64 = const() {"value":1125981511221267}
  v79:u64 = call(v0,v1,v78) {"function":"f49"}
  v80:u64 = const() {"value":1407456488006760}
  v81:u64 = call(v0,v1,v80) {"function":"f49"}
  v82:u64 = const() {"value":1407456488102879}
  v83:u64 = call(v0,v1,v82) {"function":"f49"}
  v84:u64 = const() {"value":1407456488133463}
  v85:u64 = call(v0,v1,v84) {"function":"f49"}
  v86:u64 = const() {"value":1688935760855041}
  v87:u64 = call(v0,v1,v86) {"function":"f49"}
  v88:u64 = const() {"value":1688940055822338}
  v89:u64 = call(v0,v1,v88) {"function":"f49"}
  v90:u64 = const() {"value":1688944350789635}
  v91:u64 = call(v0,v1,v90) {"function":"f49"}
  v92:u64 = const() {"value":1688948645756932}
  v93:u64 = call(v0,v1,v92) {"function":"f49"}
  v94:u64 = const() {"value":1688952940724229}
  v95:u64 = call(v0,v1,v94) {"function":"f49"}
  v96:u64 = const() {"value":0}
  ret(v96)
end
fn f57(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":1688957235691526}
  v3:u64 = call(v0,v1,v2) {"function":"f49"}
  v4:u64 = const() {"value":1688961530658823}
  v5:u64 = call(v0,v1,v4) {"function":"f49"}
  v6:u64 = const() {"value":1688965825626120}
  v7:u64 = call(v0,v1,v6) {"function":"f49"}
  v8:u64 = const() {"value":1688970120593417}
  v9:u64 = call(v0,v1,v8) {"function":"f49"}
  v10:u64 = const() {"value":1688974415560714}
  v11:u64 = call(v0,v1,v10) {"function":"f49"}
  v12:u64 = const() {"value":1125938561556480}
  v13:u64 = call(v0,v1,v12) {"function":"f49"}
  v14:u64 = const() {"value":1407413538324544}
  v15:u64 = call(v0,v1,v14) {"function":"f49"}
  v16:u64 = const() {"value":5348063212208128}
  v17:u64 = call(v0,v1,v16) {"function":"f49"}
  v18:u64 = const() {"value":1125942856515603}
  v19:u64 = call(v0,v1,v18) {"function":"f49"}
  v20:u64 = const() {"value":1407417833301096}
  v21:u64 = call(v0,v1,v20) {"function":"f49"}
  v22:u64 = const() {"value":1407417833397215}
  v23:u64 = call(v0,v1,v22) {"function":"f49"}
  v24:u64 = const() {"value":1407417833427799}
  v25:u64 = call(v0,v1,v24) {"function":"f49"}
  v26:u64 = const() {"value":3377781325561856}
  v27:u64 = call(v0,v1,v26) {"function":"f49"}
  v28:u64 = const() {"value":844424930131968}
  v29:u64 = call(v0,v1,v28) {"function":"f49"}
  v30:u64 = const() {"value":281676840173568}
  v31:u64 = call(v0,v1,v30) {"function":"f49"}
  v32:u64 = const() {"value":1688892810592257}
  v33:u64 = call(v0,v1,v32) {"function":"f49"}
  v34:u64 = const() {"value":3377785620529152}
  v35:u64 = call(v0,v1,v34) {"function":"f49"}
  v36:u64 = call(v0,v1,v28) {"function":"f49"}
  v37:u64 = call(v0,v1,v30) {"function":"f49"}
  v38:u64 = call(v0,v1,v32) {"function":"f49"}
  v39:u64 = const() {"value":3377789915496448}
  v40:u64 = call(v0,v1,v39) {"function":"f49"}
  v41:u64 = call(v0,v1,v28) {"function":"f49"}
  v42:u64 = call(v0,v1,v30) {"function":"f49"}
  v43:u64 = call(v0,v1,v32) {"function":"f49"}
  v44:u64 = const() {"value":3377794210463744}
  v45:u64 = call(v0,v1,v44) {"function":"f49"}
  v46:u64 = call(v0,v1,v28) {"function":"f49"}
  v47:u64 = call(v0,v1,v30) {"function":"f49"}
  v48:u64 = call(v0,v1,v32) {"function":"f49"}
  v49:u64 = const() {"value":3377798505431040}
  v50:u64 = call(v0,v1,v49) {"function":"f49"}
  v51:u64 = call(v0,v1,v28) {"function":"f49"}
  v52:u64 = call(v0,v1,v30) {"function":"f49"}
  v53:u64 = call(v0,v1,v32) {"function":"f49"}
  v54:u64 = const() {"value":3377802800398336}
  v55:u64 = call(v0,v1,v54) {"function":"f49"}
  v56:u64 = call(v0,v1,v28) {"function":"f49"}
  v57:u64 = call(v0,v1,v30) {"function":"f49"}
  v58:u64 = call(v0,v1,v32) {"function":"f49"}
  v59:u64 = const() {"value":3377807095365632}
  v60:u64 = call(v0,v1,v59) {"function":"f49"}
  v61:u64 = call(v0,v1,v28) {"function":"f49"}
  v62:u64 = call(v0,v1,v30) {"function":"f49"}
  v63:u64 = call(v0,v1,v32) {"function":"f49"}
  v64:u64 = const() {"value":3377811390332928}
  v65:u64 = call(v0,v1,v64) {"function":"f49"}
  v66:u64 = call(v0,v1,v28) {"function":"f49"}
  v67:u64 = call(v0,v1,v30) {"function":"f49"}
  v68:u64 = call(v0,v1,v32) {"function":"f49"}
  v69:u64 = const() {"value":3377815685300224}
  v70:u64 = call(v0,v1,v69) {"function":"f49"}
  v71:u64 = call(v0,v1,v28) {"function":"f49"}
  v72:u64 = call(v0,v1,v30) {"function":"f49"}
  v73:u64 = call(v0,v1,v32) {"function":"f49"}
  v74:u64 = const() {"value":0}
  ret(v74)
end
fn f58(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":3377819980267520}
  v3:u64 = call(v0,v1,v2) {"function":"f49"}
  v4:u64 = const() {"value":844424930131968}
  v5:u64 = call(v0,v1,v4) {"function":"f49"}
  v6:u64 = const() {"value":281676840173568}
  v7:u64 = call(v0,v1,v6) {"function":"f49"}
  v8:u64 = const() {"value":1688892810592257}
  v9:u64 = call(v0,v1,v8) {"function":"f49"}
  v10:u64 = const() {"value":3377824275234816}
  v11:u64 = call(v0,v1,v10) {"function":"f49"}
  v12:u64 = call(v0,v1,v4) {"function":"f49"}
  v13:u64 = call(v0,v1,v6) {"function":"f49"}
  v14:u64 = call(v0,v1,v8) {"function":"f49"}
  v15:u64 = const() {"value":1125981511221248}
  v16:u64 = call(v0,v1,v15) {"function":"f49"}
  v17:u64 = const() {"value":1407456487997520}
  v18:u64 = call(v0,v1,v17) {"function":"f49"}
  v19:u64 = const() {"value":4222124651905088}
  v20:u64 = call(v0,v1,v19) {"function":"f49"}
  v21:u64 = const() {"value":3940692624867368}
  v22:u64 = call(v0,v1,v21) {"function":"f49"}
  v23:u64 = const() {"value":1688897106935808}
  v24:u64 = call(v0,v1,v23) {"function":"f49"}
  v25:u64 = const() {"value":3377746965823488}
  v26:u64 = call(v0,v1,v25) {"function":"f49"}
  v27:u64 = call(v0,v1,v4) {"function":"f49"}
  v28:u64 = const() {"value":281672545206272}
  v29:u64 = call(v0,v1,v28) {"function":"f49"}
  v30:u64 = const() {"value":1125951446450191}
  v31:u64 = call(v0,v1,v30) {"function":"f49"}
  v32:u64 = const() {"value":2814797012467724}
  v33:u64 = call(v0,v1,v32) {"function":"f49"}
  v34:u64 = const() {"value":3659221941878784}
  v35:u64 = call(v0,v1,v34) {"function":"f49"}
  v36:u64 = call(v0,v1,v4) {"function":"f49"}
  v37:u64 = call(v0,v1,v28) {"function":"f49"}
  v38:u64 = const() {"value":3940692624867376}
  v39:u64 = call(v0,v1,v38) {"function":"f49"}
  v40:u64 = const() {"value":3377777030594560}
  v41:u64 = call(v0,v1,v40) {"function":"f49"}
  v42:u64 = call(v0,v1,v4) {"function":"f49"}
  v43:u64 = call(v0,v1,v28) {"function":"f49"}
  v44:u64 = const() {"value":563010082963456}
  v45:u64 = call(v0,v1,v44) {"function":"f49"}
  v46:u64 = const() {"value":3940688329900088}
  v47:u64 = call(v0,v1,v46) {"function":"f49"}
  v48:u64 = const() {"value":3377699721117696}
  v49:u64 = call(v0,v1,v48) {"function":"f49"}
  v50:u64 = const() {"value":844459289870336}
  v51:u64 = call(v0,v1,v50) {"function":"f49"}
  v52:u64 = const() {"value":281689725075456}
  v53:u64 = call(v0,v1,v52) {"function":"f49"}
  v54:u64 = const() {"value":2533274790395913}
  v55:u64 = call(v0,v1,v54) {"function":"f49"}
  v56:u64 = const() {"value":4222124651905096}
  v57:u64 = call(v0,v1,v56) {"function":"f49"}
  v58:u64 = const() {"value":3940649675194432}
  v59:u64 = call(v0,v1,v58) {"function":"f49"}
  v60:u64 = const() {"value":1125938561613823}
  v61:u64 = call(v0,v1,v60) {"function":"f49"}
  v62:u64 = const() {"value":1407413538390015}
  v63:u64 = call(v0,v1,v62) {"function":"f49"}
  v64:u64 = call(v0,v1,v48) {"function":"f49"}
  v65:u64 = const() {"value":844463584837632}
  v66:u64 = call(v0,v1,v65) {"function":"f49"}
  v67:u64 = call(v0,v1,v52) {"function":"f49"}
  v68:u64 = const() {"value":3940739869507672}
  v69:u64 = call(v0,v1,v68) {"function":"f49"}
  v70:u64 = const() {"value":3940744164474976}
  v71:u64 = call(v0,v1,v70) {"function":"f49"}
  v72:u64 = const() {"value":3940748459442280}
  v73:u64 = call(v0,v1,v72) {"function":"f49"}
  v74:u64 = const() {"value":4503702707830800}
  v75:u64 = call(v0,v1,v74) {"function":"f49"}
  v76:u64 = const() {"value":4503707002798100}
  v77:u64 = call(v0,v1,v76) {"function":"f49"}
  v78:u64 = const() {"value":4503711297765400}
  v79:u64 = call(v0,v1,v78) {"function":"f49"}
  v80:u64 = const() {"value":4503719887700000}
  v81:u64 = call(v0,v1,v80) {"function":"f49"}
  v82:u64 = const() {"value":1125899906842624}
  v83:u64 = call(v0,v1,v82) {"function":"f49"}
  v84:u64 = const() {"value":1407374883618960}
  v85:u64 = call(v0,v1,v84) {"function":"f49"}
  v86:u64 = const() {"value":2533279086739456}
  v87:u64 = call(v0,v1,v86) {"function":"f49"}
  v88:u64 = const() {"value":0}
  ret(v88)
end
fn f59(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":1125908496777413}
  v3:u64 = call(v0,v1,v2) {"function":"f49"}
  v4:u64 = const() {"value":563018672898048}
  v5:u64 = call(v0,v1,v4) {"function":"f49"}
  v6:u64 = const() {"value":3659174697304064}
  v7:u64 = call(v0,v1,v6) {"function":"f49"}
  v8:u64 = const() {"value":844424930131968}
  v9:u64 = call(v0,v1,v8) {"function":"f49"}
  v10:u64 = const() {"value":281694020042752}
  v11:u64 = call(v0,v1,v10) {"function":"f49"}
  v12:u64 = const() {"value":2251799815061528}
  v13:u64 = call(v0,v1,v12) {"function":"f49"}
  v14:u64 = const() {"value":1125904201809984}
  v15:u64 = call(v0,v1,v14) {"function":"f49"}
  v16:u64 = const() {"value":1407379178586304}
  v17:u64 = call(v0,v1,v16) {"function":"f49"}
  v18:u64 = const() {"value":2533279085428736}
  v19:u64 = call(v0,v1,v18) {"function":"f49"}
  v20:u64 = call(v0,v1,v2) {"function":"f49"}
  v21:u64 = call(v0,v1,v4) {"function":"f49"}
  v22:u64 = call(v0,v1,v6) {"function":"f49"}
  v23:u64 = call(v0,v1,v8) {"function":"f49"}
  v24:u64 = call(v0,v1,v10) {"function":"f49"}
  v25:u64 = const() {"value":1125899906842624}
  v26:u64 = call(v0,v1,v25) {"function":"f49"}
  v27:u64 = const() {"value":1407374883619009}
  v28:u64 = call(v0,v1,v27) {"function":"f49"}
  v29:u64 = const() {"value":2533279086804992}
  v30:u64 = call(v0,v1,v29) {"function":"f49"}
  v31:u64 = call(v0,v1,v2) {"function":"f49"}
  v32:u64 = call(v0,v1,v4) {"function":"f49"}
  v33:u64 = call(v0,v1,v6) {"function":"f49"}
  v34:u64 = call(v0,v1,v8) {"function":"f49"}
  v35:u64 = call(v0,v1,v10) {"function":"f49"}
  v36:u64 = const() {"value":2251799815127065}
  v37:u64 = call(v0,v1,v36) {"function":"f49"}
  v38:u64 = call(v0,v1,v14) {"function":"f49"}
  v39:u64 = const() {"value":1407379178586369}
  v40:u64 = call(v0,v1,v39) {"function":"f49"}
  v41:u64 = call(v0,v1,v18) {"function":"f49"}
  v42:u64 = call(v0,v1,v2) {"function":"f49"}
  v43:u64 = call(v0,v1,v4) {"function":"f49"}
  v44:u64 = call(v0,v1,v6) {"function":"f49"}
  v45:u64 = call(v0,v1,v8) {"function":"f49"}
  v46:u64 = call(v0,v1,v10) {"function":"f49"}
  v47:u64 = call(v0,v1,v25) {"function":"f49"}
  v48:u64 = const() {"value":1407374883619074}
  v49:u64 = call(v0,v1,v48) {"function":"f49"}
  v50:u64 = const() {"value":2533279086870528}
  v51:u64 = call(v0,v1,v50) {"function":"f49"}
  v52:u64 = call(v0,v1,v2) {"function":"f49"}
  v53:u64 = call(v0,v1,v4) {"function":"f49"}
  v54:u64 = call(v0,v1,v6) {"function":"f49"}
  v55:u64 = call(v0,v1,v8) {"function":"f49"}
  v56:u64 = call(v0,v1,v10) {"function":"f49"}
  v57:u64 = const() {"value":2251799815192602}
  v58:u64 = call(v0,v1,v57) {"function":"f49"}
  v59:u64 = call(v0,v1,v14) {"function":"f49"}
  v60:u64 = const() {"value":1407379178586434}
  v61:u64 = call(v0,v1,v60) {"function":"f49"}
  v62:u64 = call(v0,v1,v18) {"function":"f49"}
  v63:u64 = call(v0,v1,v2) {"function":"f49"}
  v64:u64 = call(v0,v1,v4) {"function":"f49"}
  v65:u64 = call(v0,v1,v6) {"function":"f49"}
  v66:u64 = call(v0,v1,v8) {"function":"f49"}
  v67:u64 = call(v0,v1,v10) {"function":"f49"}
  v68:u64 = const() {"value":0}
  ret(v68)
end
fn f60(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":1125899906842624}
  v3:u64 = call(v0,v1,v2) {"function":"f49"}
  v4:u64 = const() {"value":1407374883618912}
  v5:u64 = call(v0,v1,v4) {"function":"f49"}
  v6:u64 = const() {"value":1688854156607488}
  v7:u64 = call(v0,v1,v6) {"function":"f49"}
  v8:u64 = const() {"value":1688858451771392}
  v9:u64 = call(v0,v1,v8) {"function":"f49"}
  v10:u64 = const() {"value":563035852767232}
  v11:u64 = call(v0,v1,v10) {"function":"f49"}
  v12:u64 = const() {"value":1688849861705728}
  v13:u64 = call(v0,v1,v12) {"function":"f49"}
  v14:u64 = const() {"value":1688854156869632}
  v15:u64 = call(v0,v1,v14) {"function":"f49"}
  v16:u64 = const() {"value":1125908496777216}
  v17:u64 = call(v0,v1,v16) {"function":"f49"}
  v18:u64 = const() {"value":563018672898048}
  v19:u64 = call(v0,v1,v18) {"function":"f49"}
  v20:u64 = const() {"value":4222124651905104}
  v21:u64 = call(v0,v1,v20) {"function":"f49"}
  v22:u64 = const() {"value":3940688329900192}
  v23:u64 = call(v0,v1,v22) {"function":"f49"}
  v24:u64 = const() {"value":3659213351944192}
  v25:u64 = call(v0,v1,v24) {"function":"f49"}
  v26:u64 = const() {"value":844429225099264}
  v27:u64 = call(v0,v1,v26) {"function":"f49"}
  v28:u64 = const() {"value":281509336449024}
  v29:u64 = call(v0,v1,v28) {"function":"f49"}
  v30:u64 = const() {"value":1125899906842626}
  v31:u64 = call(v0,v1,v30) {"function":"f49"}
  v32:u64 = const() {"value":1688854156476480}
  v33:u64 = call(v0,v1,v32) {"function":"f49"}
  v34:u64 = const() {"value":1125908496777240}
  v35:u64 = call(v0,v1,v34) {"function":"f49"}
  v36:u64 = const() {"value":562997198061568}
  v37:u64 = call(v0,v1,v36) {"function":"f49"}
  v38:u64 = const() {"value":34359738368}
  v39:u64 = call(v0,v1,v38) {"function":"f49"}
  v40:u64 = const() {"value":563040147734528}
  v41:u64 = call(v0,v1,v40) {"function":"f49"}
  v42:u64 = const() {"value":3940752754409536}
  v43:u64 = call(v0,v1,v42) {"function":"f49"}
  v44:u64 = const() {"value":4503707002798100}
  v45:u64 = call(v0,v1,v44) {"function":"f49"}
  v46:u64 = const() {"value":3940688329900200}
  v47:u64 = call(v0,v1,v46) {"function":"f49"}
  v48:u64 = call(v0,v1,v24) {"function":"f49"}
  v49:u64 = call(v0,v1,v26) {"function":"f49"}
  v50:u64 = const() {"value":281513631416320}
  v51:u64 = call(v0,v1,v50) {"function":"f49"}
  v52:u64 = const() {"value":3659277776453632}
  v53:u64 = call(v0,v1,v52) {"function":"f49"}
  v54:u64 = const() {"value":844424930131968}
  v55:u64 = call(v0,v1,v54) {"function":"f49"}
  v56:u64 = const() {"value":281517926383616}
  v57:u64 = call(v0,v1,v56) {"function":"f49"}
  v58:u64 = const() {"value":3940688329900136}
  v59:u64 = call(v0,v1,v58) {"function":"f49"}
  v60:u64 = const() {"value":3940752753754112}
  v61:u64 = call(v0,v1,v60) {"function":"f49"}
  v62:u64 = const() {"value":38654705664}
  v63:u64 = call(v0,v1,v62) {"function":"f49"}
  v64:u64 = const() {"value":3377802801381376}
  v65:u64 = call(v0,v1,v64) {"function":"f49"}
  v66:u64 = const() {"value":844463584837632}
  v67:u64 = call(v0,v1,v66) {"function":"f49"}
  v68:u64 = call(v0,v1,v56) {"function":"f49"}
  v69:u64 = const() {"value":1125899906842625}
  v70:u64 = call(v0,v1,v69) {"function":"f49"}
  v71:u64 = const() {"value":3940653970161760}
  v72:u64 = call(v0,v1,v71) {"function":"f49"}
  v73:u64 = call(v0,v1,v8) {"function":"f49"}
  v74:u64 = call(v0,v1,v36) {"function":"f49"}
  v75:u64 = call(v0,v1,v2) {"function":"f49"}
  v76:u64 = const() {"value":281706904944640}
  v77:u64 = call(v0,v1,v76) {"function":"f49"}
  v78:u64 = const() {"value":42949672960}
  v79:u64 = call(v0,v1,v78) {"function":"f49"}
  v80:u64 = const() {"value":1125899906842699}
  v81:u64 = call(v0,v1,v80) {"function":"f49"}
  v82:u64 = call(v0,v1,v76) {"function":"f49"}
  v83:u64 = const() {"value":47244640256}
  v84:u64 = call(v0,v1,v83) {"function":"f49"}
  v85:u64 = const() {"value":1688888514969600}
  v86:u64 = call(v0,v1,v85) {"function":"f49"}
  v87:u64 = const() {"value":1125934266581056}
  v88:u64 = call(v0,v1,v87) {"function":"f49"}
  v89:u64 = const() {"value":1125942856515592}
  v90:u64 = call(v0,v1,v89) {"function":"f49"}
  v91:u64 = const() {"value":0}
  ret(v91)
end
fn f61(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":51539607552}
  v3:u64 = call(v0,v1,v2) {"function":"f49"}
  v4:u64 = const() {"value":3659183287173120}
  v5:u64 = call(v0,v1,v4) {"function":"f49"}
  v6:u64 = const() {"value":844429225099264}
  v7:u64 = call(v0,v1,v6) {"function":"f49"}
  v8:u64 = const() {"value":281642480435200}
  v9:u64 = call(v0,v1,v8) {"function":"f49"}
  v10:u64 = const() {"value":1688849860853760}
  v11:u64 = call(v0,v1,v10) {"function":"f49"}
  v12:u64 = const() {"value":5629499534213120}
  v13:u64 = call(v0,v1,v12) {"function":"f49"}
  v14:u64 = const() {"value":3659174697238528}
  v15:u64 = call(v0,v1,v14) {"function":"f49"}
  v16:u64 = const() {"value":844480764706816}
  v17:u64 = call(v0,v1,v16) {"function":"f49"}
  v18:u64 = const() {"value":281530811285504}
  v19:u64 = call(v0,v1,v18) {"function":"f49"}
  v20:u64 = const() {"value":1125947151548412}
  v21:u64 = call(v0,v1,v20) {"function":"f49"}
  v22:u64 = const() {"value":1407422128324607}
  v23:u64 = call(v0,v1,v22) {"function":"f49"}
  v24:u64 = const() {"value":1407422128390143}
  v25:u64 = call(v0,v1,v24) {"function":"f49"}
  v26:u64 = const() {"value":1407422128455679}
  v27:u64 = call(v0,v1,v26) {"function":"f49"}
  v28:u64 = const() {"value":3377699721248768}
  v29:u64 = call(v0,v1,v28) {"function":"f49"}
  v30:u64 = const() {"value":844424930131968}
  v31:u64 = call(v0,v1,v30) {"function":"f49"}
  v32:u64 = const() {"value":281651070369792}
  v33:u64 = call(v0,v1,v32) {"function":"f49"}
  v34:u64 = const() {"value":3659217646911488}
  v35:u64 = call(v0,v1,v34) {"function":"f49"}
  v36:u64 = call(v0,v1,v6) {"function":"f49"}
  v37:u64 = call(v0,v1,v32) {"function":"f49"}
  v38:u64 = const() {"value":1970367787302913}
  v39:u64 = call(v0,v1,v38) {"function":"f49"}
  v40:u64 = const() {"value":281526516318208}
  v41:u64 = call(v0,v1,v40) {"function":"f49"}
  v42:u64 = const() {"value":55834574848}
  v43:u64 = call(v0,v1,v42) {"function":"f49"}
  v44:u64 = const() {"value":3377699720658944}
  v45:u64 = call(v0,v1,v44) {"function":"f49"}
  v46:u64 = const() {"value":844463584837632}
  v47:u64 = call(v0,v1,v46) {"function":"f49"}
  v48:u64 = call(v0,v1,v32) {"function":"f49"}
  v49:u64 = const() {"value":2251804108718080}
  v50:u64 = call(v0,v1,v49) {"function":"f49"}
  v51:u64 = const() {"value":2533283380461568}
  v52:u64 = call(v0,v1,v51) {"function":"f49"}
  v53:u64 = call(v0,v1,v40) {"function":"f49"}
  v54:u64 = const() {"value":60129542144}
  v55:u64 = call(v0,v1,v54) {"function":"f49"}
  v56:u64 = const() {"value":1125899906842625}
  v57:u64 = call(v0,v1,v56) {"function":"f49"}
  v58:u64 = const() {"value":1688854156476544}
  v59:u64 = call(v0,v1,v58) {"function":"f49"}
  v60:u64 = const() {"value":1125934266581105}
  v61:u64 = call(v0,v1,v60) {"function":"f49"}
  v62:u64 = call(v0,v1,v12) {"function":"f49"}
  v63:u64 = call(v0,v1,v14) {"function":"f49"}
  v64:u64 = call(v0,v1,v30) {"function":"f49"}
  v65:u64 = const() {"value":281655365337088}
  v66:u64 = call(v0,v1,v65) {"function":"f49"}
  v67:u64 = const() {"value":3940649675194496}
  v68:u64 = call(v0,v1,v67) {"function":"f49"}
  v69:u64 = const() {"value":1125938561600000}
  v70:u64 = call(v0,v1,v69) {"function":"f49"}
  v71:u64 = const() {"value":1407413538339738}
  v72:u64 = call(v0,v1,v71) {"function":"f49"}
  v73:u64 = const() {"value":3096224743817225}
  v74:u64 = call(v0,v1,v73) {"function":"f49"}
  v75:u64 = const() {"value":3940692624867464}
  v76:u64 = call(v0,v1,v75) {"function":"f49"}
  v77:u64 = const() {"value":2251799813685258}
  v78:u64 = call(v0,v1,v77) {"function":"f49"}
  v79:u64 = const() {"value":5910974510923776}
  v80:u64 = call(v0,v1,v79) {"function":"f49"}
  v81:u64 = const() {"value":64424509440}
  v82:u64 = call(v0,v1,v81) {"function":"f49"}
  v83:u64 = const() {"value":3659178992205824}
  v84:u64 = call(v0,v1,v83) {"function":"f49"}
  v85:u64 = call(v0,v1,v6) {"function":"f49"}
  v86:u64 = const() {"value":281547991154688}
  v87:u64 = call(v0,v1,v86) {"function":"f49"}
  v88:u64 = const() {"value":5066558170726400}
  v89:u64 = call(v0,v1,v88) {"function":"f49"}
  v90:u64 = const() {"value":0}
  ret(v90)
end
fn f62(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":1688849860263937}
  v3:u64 = call(v0,v1,v2) {"function":"f49"}
  v4:u64 = const() {"value":1970329132007425}
  v5:u64 = call(v0,v1,v4) {"function":"f49"}
  v6:u64 = const() {"value":281539401220096}
  v7:u64 = call(v0,v1,v6) {"function":"f49"}
  v8:u64 = const() {"value":68719476736}
  v9:u64 = call(v0,v1,v8) {"function":"f49"}
  v10:u64 = const() {"value":3659178992205824}
  v11:u64 = call(v0,v1,v10) {"function":"f49"}
  v12:u64 = const() {"value":844429225099264}
  v13:u64 = call(v0,v1,v12) {"function":"f49"}
  v14:u64 = const() {"value":281547991154688}
  v15:u64 = call(v0,v1,v14) {"function":"f49"}
  v16:u64 = const() {"value":4785113258786816}
  v17:u64 = call(v0,v1,v16) {"function":"f49"}
  v18:u64 = const() {"value":3377738375364608}
  v19:u64 = call(v0,v1,v18) {"function":"f49"}
  v20:u64 = const() {"value":844424930131968}
  v21:u64 = call(v0,v1,v20) {"function":"f49"}
  v22:u64 = const() {"value":281552286121984}
  v23:u64 = call(v0,v1,v22) {"function":"f49"}
  v24:u64 = call(v0,v1,v2) {"function":"f49"}
  v25:u64 = call(v0,v1,v4) {"function":"f49"}
  v26:u64 = const() {"value":281543696187392}
  v27:u64 = call(v0,v1,v26) {"function":"f49"}
  v28:u64 = const() {"value":73014444032}
  v29:u64 = call(v0,v1,v28) {"function":"f49"}
  v30:u64 = const() {"value":1125899906842625}
  v31:u64 = call(v0,v1,v30) {"function":"f49"}
  v32:u64 = const() {"value":5910974510923776}
  v33:u64 = call(v0,v1,v32) {"function":"f49"}
  v34:u64 = const() {"value":77309411328}
  v35:u64 = call(v0,v1,v34) {"function":"f49"}
  v36:u64 = const() {"value":1125899906842624}
  v37:u64 = call(v0,v1,v36) {"function":"f49"}
  v38:u64 = call(v0,v1,v32) {"function":"f49"}
  v39:u64 = const() {"value":81604378624}
  v40:u64 = call(v0,v1,v39) {"function":"f49"}
  v41:u64 = const() {"value":3659183287173120}
  v42:u64 = call(v0,v1,v41) {"function":"f49"}
  v43:u64 = call(v0,v1,v12) {"function":"f49"}
  v44:u64 = const() {"value":281642480435200}
  v45:u64 = call(v0,v1,v44) {"function":"f49"}
  v46:u64 = call(v0,v1,v16) {"function":"f49"}
  v47:u64 = const() {"value":5066588235563008}
  v48:u64 = call(v0,v1,v47) {"function":"f49"}
  v49:u64 = call(v0,v1,v2) {"function":"f49"}
  v50:u64 = const() {"value":1688854155296769}
  v51:u64 = call(v0,v1,v50) {"function":"f49"}
  v52:u64 = const() {"value":1970333427040257}
  v53:u64 = call(v0,v1,v52) {"function":"f49"}
  v54:u64 = const() {"value":281556581089280}
  v55:u64 = call(v0,v1,v54) {"function":"f49"}
  v56:u64 = const() {"value":85899345920}
  v57:u64 = call(v0,v1,v56) {"function":"f49"}
  v58:u64 = call(v0,v1,v41) {"function":"f49"}
  v59:u64 = call(v0,v1,v12) {"function":"f49"}
  v60:u64 = call(v0,v1,v44) {"function":"f49"}
  v61:u64 = call(v0,v1,v16) {"function":"f49"}
  v62:u64 = const() {"value":4785117553819648}
  v63:u64 = call(v0,v1,v62) {"function":"f49"}
  v64:u64 = const() {"value":3377738375888896}
  v65:u64 = call(v0,v1,v64) {"function":"f49"}
  v66:u64 = call(v0,v1,v20) {"function":"f49"}
  v67:u64 = const() {"value":281698315010048}
  v68:u64 = call(v0,v1,v67) {"function":"f49"}
  v69:u64 = call(v0,v1,v2) {"function":"f49"}
  v70:u64 = call(v0,v1,v50) {"function":"f49"}
  v71:u64 = call(v0,v1,v52) {"function":"f49"}
  v72:u64 = const() {"value":281560876056576}
  v73:u64 = call(v0,v1,v72) {"function":"f49"}
  v74:u64 = const() {"value":90194313216}
  v75:u64 = call(v0,v1,v74) {"function":"f49"}
  v76:u64 = const() {"value":1688970121314304}
  v77:u64 = call(v0,v1,v76) {"function":"f49"}
  v78:u64 = const() {"value":1125938561577007}
  v79:u64 = call(v0,v1,v78) {"function":"f49"}
  v80:u64 = const() {"value":1407413538353010}
  v81:u64 = call(v0,v1,v80) {"function":"f49"}
  v82:u64 = const() {"value":1407413538402147}
  v83:u64 = call(v0,v1,v82) {"function":"f49"}
  v84:u64 = const() {"value":0}
  ret(v84)
end
fn f63(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":1407413538481523}
  v3:u64 = call(v0,v1,v2) {"function":"f49"}
  v4:u64 = const() {"value":4222163306610832}
  v5:u64 = call(v0,v1,v4) {"function":"f49"}
  v6:u64 = const() {"value":1125938561574508}
  v7:u64 = call(v0,v1,v6) {"function":"f49"}
  v8:u64 = const() {"value":1407413538352431}
  v9:u64 = call(v0,v1,v8) {"function":"f49"}
  v10:u64 = const() {"value":1407413538418785}
  v11:u64 = call(v0,v1,v10) {"function":"f49"}
  v12:u64 = const() {"value":1407413538455667}
  v13:u64 = call(v0,v1,v12) {"function":"f49"}
  v14:u64 = const() {"value":4222163306610840}
  v15:u64 = call(v0,v1,v14) {"function":"f49"}
  v16:u64 = const() {"value":1125899906908060}
  v17:u64 = call(v0,v1,v16) {"function":"f49"}
  v18:u64 = const() {"value":1407374883684351}
  v19:u64 = call(v0,v1,v18) {"function":"f49"}
  v20:u64 = const() {"value":1407374883749887}
  v21:u64 = call(v0,v1,v20) {"function":"f49"}
  v22:u64 = const() {"value":1407374883815423}
  v23:u64 = call(v0,v1,v22) {"function":"f49"}
  v24:u64 = const() {"value":1688854156476560}
  v25:u64 = call(v0,v1,v24) {"function":"f49"}
  v26:u64 = const() {"value":1125908496777216}
  v27:u64 = call(v0,v1,v26) {"function":"f49"}
  v28:u64 = const() {"value":1407383473553416}
  v29:u64 = call(v0,v1,v28) {"function":"f49"}
  v30:u64 = const() {"value":1125912791744512}
  v31:u64 = call(v0,v1,v30) {"function":"f49"}
  v32:u64 = const() {"value":1125934266581048}
  v33:u64 = call(v0,v1,v32) {"function":"f49"}
  v34:u64 = const() {"value":5629499534213120}
  v35:u64 = call(v0,v1,v34) {"function":"f49"}
  v36:u64 = const() {"value":3659174697238528}
  v37:u64 = call(v0,v1,v36) {"function":"f49"}
  v38:u64 = const() {"value":844467879804928}
  v39:u64 = call(v0,v1,v38) {"function":"f49"}
  v40:u64 = const() {"value":281659660304384}
  v41:u64 = call(v0,v1,v40) {"function":"f49"}
  v42:u64 = const() {"value":1688935759609856}
  v43:u64 = call(v0,v1,v42) {"function":"f49"}
  v44:u64 = const() {"value":1125990101159936}
  v45:u64 = call(v0,v1,v44) {"function":"f49"}
  v46:u64 = const() {"value":1407465077932112}
  v47:u64 = call(v0,v1,v46) {"function":"f49"}
  v48:u64 = const() {"value":1688944350920704}
  v49:u64 = call(v0,v1,v48) {"function":"f49"}
  v50:u64 = const() {"value":1125998691094528}
  v51:u64 = call(v0,v1,v50) {"function":"f49"}
  v52:u64 = const() {"value":1407473667866706}
  v53:u64 = call(v0,v1,v52) {"function":"f49"}
  v54:u64 = const() {"value":94489280512}
  v55:u64 = call(v0,v1,v54) {"function":"f49"}
  v56:u64 = const() {"value":3377794211315712}
  v57:u64 = call(v0,v1,v56) {"function":"f49"}
  v58:u64 = const() {"value":844437815033856}
  v59:u64 = call(v0,v1,v58) {"function":"f49"}
  v60:u64 = const() {"value":281663955271680}
  v61:u64 = call(v0,v1,v60) {"function":"f49"}
  v62:u64 = const() {"value":1688849861574656}
  v63:u64 = call(v0,v1,v62) {"function":"f49"}
  v64:u64 = const() {"value":1688854156673024}
  v65:u64 = call(v0,v1,v64) {"function":"f49"}
  v66:u64 = const() {"value":2533283381837846}
  v67:u64 = call(v0,v1,v66) {"function":"f49"}
  v68:u64 = const() {"value":1125934266581055}
  v69:u64 = call(v0,v1,v68) {"function":"f49"}
  v70:u64 = call(v0,v1,v34) {"function":"f49"}
  v71:u64 = call(v0,v1,v36) {"function":"f49"}
  v72:u64 = call(v0,v1,v38) {"function":"f49"}
  v73:u64 = call(v0,v1,v60) {"function":"f49"}
  v74:u64 = const() {"value":844429225099264}
  v75:u64 = call(v0,v1,v74) {"function":"f49"}
  v76:u64 = const() {"value":281573760958464}
  v77:u64 = call(v0,v1,v76) {"function":"f49"}
  v78:u64 = const() {"value":2251894304407552}
  v79:u64 = call(v0,v1,v78) {"function":"f49"}
  v80:u64 = const() {"value":281569465991168}
  v81:u64 = call(v0,v1,v80) {"function":"f49"}
  v82:u64 = const() {"value":98784247808}
  v83:u64 = call(v0,v1,v82) {"function":"f49"}
  v84:u64 = call(v0,v1,v62) {"function":"f49"}
  v85:u64 = const() {"value":1125934266581049}
  v86:u64 = call(v0,v1,v85) {"function":"f49"}
  v87:u64 = call(v0,v1,v34) {"function":"f49"}
  v88:u64 = call(v0,v1,v36) {"function":"f49"}
  v89:u64 = const() {"value":844424930131968}
  v90:u64 = call(v0,v1,v89) {"function":"f49"}
  v91:u64 = const() {"value":0}
  ret(v91)
end
fn f64(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":281668250238976}
  v3:u64 = call(v0,v1,v2) {"function":"f49"}
  v4:u64 = const() {"value":1125998691090432}
  v5:u64 = call(v0,v1,v4) {"function":"f49"}
  v6:u64 = const() {"value":1126002986057728}
  v7:u64 = call(v0,v1,v6) {"function":"f49"}
  v8:u64 = const() {"value":1126007281033216}
  v9:u64 = call(v0,v1,v8) {"function":"f49"}
  v10:u64 = const() {"value":1407482257801280}
  v11:u64 = call(v0,v1,v10) {"function":"f49"}
  v12:u64 = const() {"value":1125938561548288}
  v13:u64 = call(v0,v1,v12) {"function":"f49"}
  v14:u64 = const() {"value":1407413538324544}
  v15:u64 = call(v0,v1,v14) {"function":"f49"}
  v16:u64 = const() {"value":3940761343688800}
  v17:u64 = call(v0,v1,v16) {"function":"f49"}
  v18:u64 = const() {"value":2251911484538889}
  v19:u64 = call(v0,v1,v18) {"function":"f49"}
  v20:u64 = const() {"value":103079215104}
  v21:u64 = call(v0,v1,v20) {"function":"f49"}
  v22:u64 = const() {"value":3377789916282880}
  v23:u64 = call(v0,v1,v22) {"function":"f49"}
  v24:u64 = const() {"value":844429225099264}
  v25:u64 = call(v0,v1,v24) {"function":"f49"}
  v26:u64 = const() {"value":281612415664128}
  v27:u64 = call(v0,v1,v26) {"function":"f49"}
  v28:u64 = const() {"value":563095982309376}
  v29:u64 = call(v0,v1,v28) {"function":"f49"}
  v30:u64 = const() {"value":1688935759609856}
  v31:u64 = call(v0,v1,v30) {"function":"f49"}
  v32:u64 = const() {"value":3659178995154944}
  v33:u64 = call(v0,v1,v32) {"function":"f49"}
  v34:u64 = const() {"value":844424930131968}
  v35:u64 = call(v0,v1,v34) {"function":"f49"}
  v36:u64 = call(v0,v1,v2) {"function":"f49"}
  v37:u64 = const() {"value":1688940055953409}
  v38:u64 = call(v0,v1,v37) {"function":"f49"}
  v39:u64 = call(v0,v1,v28) {"function":"f49"}
  v40:u64 = const() {"value":3659178994302976}
  v41:u64 = call(v0,v1,v40) {"function":"f49"}
  v42:u64 = call(v0,v1,v34) {"function":"f49"}
  v43:u64 = call(v0,v1,v2) {"function":"f49"}
  v44:u64 = const() {"value":3377785619873792}
  v45:u64 = call(v0,v1,v44) {"function":"f49"}
  v46:u64 = const() {"value":844437815033856}
  v47:u64 = call(v0,v1,v46) {"function":"f49"}
  v48:u64 = call(v0,v1,v2) {"function":"f49"}
  v49:u64 = const() {"value":3377785621381120}
  v50:u64 = call(v0,v1,v49) {"function":"f49"}
  v51:u64 = const() {"value":844433520066560}
  v52:u64 = call(v0,v1,v51) {"function":"f49"}
  v53:u64 = call(v0,v1,v2) {"function":"f49"}
  v54:u64 = const() {"value":1688948644511744}
  v55:u64 = call(v0,v1,v54) {"function":"f49"}
  v56:u64 = const() {"value":2533313446543381}
  v57:u64 = call(v0,v1,v56) {"function":"f49"}
  v58:u64 = const() {"value":3659213352337408}
  v59:u64 = call(v0,v1,v58) {"function":"f49"}
  v60:u64 = call(v0,v1,v51) {"function":"f49"}
  v61:u64 = call(v0,v1,v2) {"function":"f49"}
  v62:u64 = const() {"value":4785113260163073}
  v63:u64 = call(v0,v1,v62) {"function":"f49"}
  v64:u64 = const() {"value":3659213359415296}
  v65:u64 = call(v0,v1,v64) {"function":"f49"}
  v66:u64 = call(v0,v1,v24) {"function":"f49"}
  v67:u64 = const() {"value":281582350893056}
  v68:u64 = call(v0,v1,v67) {"function":"f49"}
  v69:u64 = const() {"value":3659213354893312}
  v70:u64 = call(v0,v1,v69) {"function":"f49"}
  v71:u64 = call(v0,v1,v34) {"function":"f49"}
  v72:u64 = call(v0,v1,v2) {"function":"f49"}
  v73:u64 = const() {"value":107374182400}
  v74:u64 = call(v0,v1,v73) {"function":"f49"}
  v75:u64 = const() {"value":4785113260163074}
  v76:u64 = call(v0,v1,v75) {"function":"f49"}
  v77:u64 = const() {"value":3659213359742976}
  v78:u64 = call(v0,v1,v77) {"function":"f49"}
  v79:u64 = call(v0,v1,v24) {"function":"f49"}
  v80:u64 = const() {"value":281586645860352}
  v81:u64 = call(v0,v1,v80) {"function":"f49"}
  v82:u64 = call(v0,v1,v69) {"function":"f49"}
  v83:u64 = call(v0,v1,v34) {"function":"f49"}
  v84:u64 = const() {"value":0}
  ret(v84)
end
fn f65(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":281668250238976}
  v3:u64 = call(v0,v1,v2) {"function":"f49"}
  v4:u64 = const() {"value":111669149696}
  v5:u64 = call(v0,v1,v4) {"function":"f49"}
  v6:u64 = const() {"value":4785113260163075}
  v7:u64 = call(v0,v1,v6) {"function":"f49"}
  v8:u64 = const() {"value":3659213359808512}
  v9:u64 = call(v0,v1,v8) {"function":"f49"}
  v10:u64 = const() {"value":844429225099264}
  v11:u64 = call(v0,v1,v10) {"function":"f49"}
  v12:u64 = const() {"value":281590940827648}
  v13:u64 = call(v0,v1,v12) {"function":"f49"}
  v14:u64 = const() {"value":3659213354893312}
  v15:u64 = call(v0,v1,v14) {"function":"f49"}
  v16:u64 = const() {"value":844424930131968}
  v17:u64 = call(v0,v1,v16) {"function":"f49"}
  v18:u64 = call(v0,v1,v2) {"function":"f49"}
  v19:u64 = const() {"value":115964116992}
  v20:u64 = call(v0,v1,v19) {"function":"f49"}
  v21:u64 = const() {"value":4785113260163076}
  v22:u64 = call(v0,v1,v21) {"function":"f49"}
  v23:u64 = const() {"value":3659213359284224}
  v24:u64 = call(v0,v1,v23) {"function":"f49"}
  v25:u64 = call(v0,v1,v10) {"function":"f49"}
  v26:u64 = const() {"value":281595235794944}
  v27:u64 = call(v0,v1,v26) {"function":"f49"}
  v28:u64 = const() {"value":3659213359480832}
  v29:u64 = call(v0,v1,v28) {"function":"f49"}
  v30:u64 = call(v0,v1,v16) {"function":"f49"}
  v31:u64 = call(v0,v1,v2) {"function":"f49"}
  v32:u64 = const() {"value":120259084288}
  v33:u64 = call(v0,v1,v32) {"function":"f49"}
  v34:u64 = const() {"value":4785113260163077}
  v35:u64 = call(v0,v1,v34) {"function":"f49"}
  v36:u64 = const() {"value":3659213354041344}
  v37:u64 = call(v0,v1,v36) {"function":"f49"}
  v38:u64 = call(v0,v1,v16) {"function":"f49"}
  v39:u64 = call(v0,v1,v2) {"function":"f49"}
  v40:u64 = const() {"value":124554051584}
  v41:u64 = call(v0,v1,v40) {"function":"f49"}
  v42:u64 = const() {"value":3377807096020992}
  v43:u64 = call(v0,v1,v42) {"function":"f49"}
  v44:u64 = const() {"value":844433520066560}
  v45:u64 = call(v0,v1,v44) {"function":"f49"}
  v46:u64 = const() {"value":281603825729536}
  v47:u64 = call(v0,v1,v46) {"function":"f49"}
  v48:u64 = const() {"value":3377807096217600}
  v49:u64 = call(v0,v1,v48) {"function":"f49"}
  v50:u64 = const() {"value":844437815033856}
  v51:u64 = call(v0,v1,v50) {"function":"f49"}
  v52:u64 = call(v0,v1,v46) {"function":"f49"}
  v53:u64 = const() {"value":3377811391184896}
  v54:u64 = call(v0,v1,v53) {"function":"f49"}
  v55:u64 = const() {"value":844463584837632}
  v56:u64 = call(v0,v1,v55) {"function":"f49"}
  v57:u64 = call(v0,v1,v2) {"function":"f49"}
  v58:u64 = const() {"value":3659277776453632}
  v59:u64 = call(v0,v1,v58) {"function":"f49"}
  v60:u64 = call(v0,v1,v16) {"function":"f49"}
  v61:u64 = call(v0,v1,v2) {"function":"f49"}
  v62:u64 = const() {"value":4785113260163073}
  v63:u64 = call(v0,v1,v62) {"function":"f49"}
  v64:u64 = const() {"value":3659213359415296}
  v65:u64 = call(v0,v1,v64) {"function":"f49"}
  v66:u64 = call(v0,v1,v16) {"function":"f49"}
  v67:u64 = call(v0,v1,v2) {"function":"f49"}
  v68:u64 = const() {"value":4785113260163074}
  v69:u64 = call(v0,v1,v68) {"function":"f49"}
  v70:u64 = call(v0,v1,v14) {"function":"f49"}
  v71:u64 = call(v0,v1,v16) {"function":"f49"}
  v72:u64 = call(v0,v1,v2) {"function":"f49"}
  v73:u64 = call(v0,v1,v6) {"function":"f49"}
  v74:u64 = call(v0,v1,v8) {"function":"f49"}
  v75:u64 = call(v0,v1,v16) {"function":"f49"}
  v76:u64 = call(v0,v1,v2) {"function":"f49"}
  v77:u64 = call(v0,v1,v21) {"function":"f49"}
  v78:u64 = const() {"value":0}
  ret(v78)
end
fn f66(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":3659213359284224}
  v3:u64 = call(v0,v1,v2) {"function":"f49"}
  v4:u64 = const() {"value":844424930131968}
  v5:u64 = call(v0,v1,v4) {"function":"f49"}
  v6:u64 = const() {"value":281668250238976}
  v7:u64 = call(v0,v1,v6) {"function":"f49"}
  v8:u64 = const() {"value":1126002986057729}
  v9:u64 = call(v0,v1,v8) {"function":"f49"}
  v10:u64 = const() {"value":128849018880}
  v11:u64 = call(v0,v1,v10) {"function":"f49"}
  v12:u64 = const() {"value":1688940055953414}
  v13:u64 = call(v0,v1,v12) {"function":"f49"}
  v14:u64 = const() {"value":133143986176}
  v15:u64 = call(v0,v1,v14) {"function":"f49"}
  v16:u64 = const() {"value":3377789916282880}
  v17:u64 = call(v0,v1,v16) {"function":"f49"}
  v18:u64 = const() {"value":844437815033856}
  v19:u64 = call(v0,v1,v18) {"function":"f49"}
  v20:u64 = call(v0,v1,v6) {"function":"f49"}
  v21:u64 = const() {"value":4785113260163072}
  v22:u64 = call(v0,v1,v21) {"function":"f49"}
  v23:u64 = const() {"value":1688940055953409}
  v24:u64 = call(v0,v1,v23) {"function":"f49"}
  v25:u64 = const() {"value":3659213351944192}
  v26:u64 = call(v0,v1,v25) {"function":"f49"}
  v27:u64 = const() {"value":844429225099264}
  v28:u64 = call(v0,v1,v27) {"function":"f49"}
  v29:u64 = call(v0,v1,v6) {"function":"f49"}
  v30:u64 = const() {"value":3659213352599552}
  v31:u64 = call(v0,v1,v30) {"function":"f49"}
  v32:u64 = call(v0,v1,v4) {"function":"f49"}
  v33:u64 = const() {"value":281608120696832}
  v34:u64 = call(v0,v1,v33) {"function":"f49"}
  v35:u64 = const() {"value":281578055925760}
  v36:u64 = call(v0,v1,v35) {"function":"f49"}
  v37:u64 = const() {"value":137438953472}
  v38:u64 = call(v0,v1,v37) {"function":"f49"}
  v39:u64 = const() {"value":3659277776519168}
  v40:u64 = call(v0,v1,v39) {"function":"f49"}
  v41:u64 = call(v0,v1,v4) {"function":"f49"}
  v42:u64 = call(v0,v1,v6) {"function":"f49"}
  v43:u64 = const() {"value":2533386461249561}
  v44:u64 = call(v0,v1,v43) {"function":"f49"}
  v45:u64 = const() {"value":3940688329900192}
  v46:u64 = call(v0,v1,v45) {"function":"f49"}
  v47:u64 = call(v0,v1,v25) {"function":"f49"}
  v48:u64 = call(v0,v1,v27) {"function":"f49"}
  v49:u64 = const() {"value":281616710631424}
  v50:u64 = call(v0,v1,v49) {"function":"f49"}
  v51:u64 = const() {"value":1125899906842626}
  v52:u64 = call(v0,v1,v51) {"function":"f49"}
  v53:u64 = const() {"value":1688854156869632}
  v54:u64 = call(v0,v1,v53) {"function":"f49"}
  v55:u64 = const() {"value":1688858451902464}
  v56:u64 = call(v0,v1,v55) {"function":"f49"}
  v57:u64 = const() {"value":562997198061568}
  v58:u64 = call(v0,v1,v57) {"function":"f49"}
  v59:u64 = const() {"value":141733920768}
  v60:u64 = call(v0,v1,v59) {"function":"f49"}
  v61:u64 = const() {"value":1688978711117824}
  v62:u64 = call(v0,v1,v61) {"function":"f49"}
  v63:u64 = const() {"value":5910974510923776}
  v64:u64 = call(v0,v1,v63) {"function":"f49"}
  v65:u64 = const() {"value":146028888064}
  v66:u64 = call(v0,v1,v65) {"function":"f49"}
  v67:u64 = const() {"value":1125899906842624}
  v68:u64 = call(v0,v1,v67) {"function":"f49"}
  v69:u64 = const() {"value":1125908496777216}
  v70:u64 = call(v0,v1,v69) {"function":"f49"}
  v71:u64 = const() {"value":1125912791744528}
  v72:u64 = call(v0,v1,v71) {"function":"f49"}
  v73:u64 = const() {"value":150323855360}
  v74:u64 = call(v0,v1,v73) {"function":"f49"}
  v75:u64 = call(v0,v1,v16) {"function":"f49"}
  v76:u64 = call(v0,v1,v18) {"function":"f49"}
  v77:u64 = call(v0,v1,v6) {"function":"f49"}
  v78:u64 = const() {"value":4785078900424704}
  v79:u64 = call(v0,v1,v78) {"function":"f49"}
  v80:u64 = const() {"value":3659178995351552}
  v81:u64 = call(v0,v1,v80) {"function":"f49"}
  v82:u64 = const() {"value":844433520066560}
  v83:u64 = call(v0,v1,v82) {"function":"f49"}
  v84:u64 = const() {"value":281638185467904}
  v85:u64 = call(v0,v1,v84) {"function":"f49"}
  v86:u64 = const() {"value":3659178995941376}
  v87:u64 = call(v0,v1,v86) {"function":"f49"}
  v88:u64 = const() {"value":0}
  ret(v88)
end
fn f67(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":844459289870336}
  v3:u64 = call(v0,v1,v2) {"function":"f49"}
  v4:u64 = const() {"value":281629595533312}
  v5:u64 = call(v0,v1,v4) {"function":"f49"}
  v6:u64 = const() {"value":3659178998562816}
  v7:u64 = call(v0,v1,v6) {"function":"f49"}
  v8:u64 = const() {"value":844433520066560}
  v9:u64 = call(v0,v1,v8) {"function":"f49"}
  v10:u64 = const() {"value":281638185467904}
  v11:u64 = call(v0,v1,v10) {"function":"f49"}
  v12:u64 = const() {"value":3659178998890496}
  v13:u64 = call(v0,v1,v12) {"function":"f49"}
  v14:u64 = const() {"value":844463584837632}
  v15:u64 = call(v0,v1,v14) {"function":"f49"}
  v16:u64 = call(v0,v1,v10) {"function":"f49"}
  v17:u64 = const() {"value":1970329132007511}
  v18:u64 = call(v0,v1,v17) {"function":"f49"}
  v19:u64 = const() {"value":281633890500608}
  v20:u64 = call(v0,v1,v19) {"function":"f49"}
  v21:u64 = const() {"value":154618822656}
  v22:u64 = call(v0,v1,v21) {"function":"f49"}
  v23:u64 = const() {"value":1970329132007472}
  v24:u64 = call(v0,v1,v23) {"function":"f49"}
  v25:u64 = const() {"value":158913789952}
  v26:u64 = call(v0,v1,v25) {"function":"f49"}
  v27:u64 = const() {"value":3659183288221696}
  v28:u64 = call(v0,v1,v27) {"function":"f49"}
  v29:u64 = const() {"value":844437815033856}
  v30:u64 = call(v0,v1,v29) {"function":"f49"}
  v31:u64 = const() {"value":281668250238976}
  v32:u64 = call(v0,v1,v31) {"function":"f49"}
  v33:u64 = const() {"value":3096224743817219}
  v34:u64 = call(v0,v1,v33) {"function":"f49"}
  v35:u64 = const() {"value":2251799813685249}
  v36:u64 = call(v0,v1,v35) {"function":"f49"}
  v37:u64 = const() {"value":1688940055953409}
  v38:u64 = call(v0,v1,v37) {"function":"f49"}
  v39:u64 = const() {"value":1688858450329601}
  v40:u64 = call(v0,v1,v39) {"function":"f49"}
  v41:u64 = const() {"value":281625300566016}
  v42:u64 = call(v0,v1,v41) {"function":"f49"}
  v43:u64 = const() {"value":163208757248}
  v44:u64 = call(v0,v1,v43) {"function":"f49"}
  v45:u64 = const() {"value":3659183287173120}
  v46:u64 = call(v0,v1,v45) {"function":"f49"}
  v47:u64 = const() {"value":844429225099264}
  v48:u64 = call(v0,v1,v47) {"function":"f49"}
  v49:u64 = call(v0,v1,v31) {"function":"f49"}
  v50:u64 = const() {"value":167503724544}
  v51:u64 = call(v0,v1,v50) {"function":"f49"}
  v52:u64 = const() {"value":5910974510923776}
  v53:u64 = call(v0,v1,v52) {"function":"f49"}
  v54:u64 = const() {"value":171798691840}
  v55:u64 = call(v0,v1,v54) {"function":"f49"}
  v56:u64 = const() {"value":1125899906842684}
  v57:u64 = call(v0,v1,v56) {"function":"f49"}
  v58:u64 = const() {"value":281706904944640}
  v59:u64 = call(v0,v1,v58) {"function":"f49"}
  v60:u64 = const() {"value":176093659136}
  v61:u64 = call(v0,v1,v60) {"function":"f49"}
  v62:u64 = const() {"value":1125899906842685}
  v63:u64 = call(v0,v1,v62) {"function":"f49"}
  v64:u64 = call(v0,v1,v58) {"function":"f49"}
  v65:u64 = const() {"value":180388626432}
  v66:u64 = call(v0,v1,v65) {"function":"f49"}
  v67:u64 = const() {"value":1125899906842686}
  v68:u64 = call(v0,v1,v67) {"function":"f49"}
  v69:u64 = call(v0,v1,v58) {"function":"f49"}
  v70:u64 = const() {"value":184683593728}
  v71:u64 = call(v0,v1,v70) {"function":"f49"}
  v72:u64 = const() {"value":1125899906842687}
  v73:u64 = call(v0,v1,v72) {"function":"f49"}
  v74:u64 = call(v0,v1,v58) {"function":"f49"}
  v75:u64 = const() {"value":188978561024}
  v76:u64 = call(v0,v1,v75) {"function":"f49"}
  v77:u64 = const() {"value":1125899906842688}
  v78:u64 = call(v0,v1,v77) {"function":"f49"}
  v79:u64 = call(v0,v1,v58) {"function":"f49"}
  v80:u64 = const() {"value":193273528320}
  v81:u64 = call(v0,v1,v80) {"function":"f49"}
  v82:u64 = const() {"value":1125899906842690}
  v83:u64 = call(v0,v1,v82) {"function":"f49"}
  v84:u64 = call(v0,v1,v58) {"function":"f49"}
  v85:u64 = const() {"value":197568495616}
  v86:u64 = call(v0,v1,v85) {"function":"f49"}
  v87:u64 = const() {"value":1125899906842691}
  v88:u64 = call(v0,v1,v87) {"function":"f49"}
  v89:u64 = call(v0,v1,v58) {"function":"f49"}
  v90:u64 = const() {"value":0}
  ret(v90)
end
fn f68(v0:mutbuf,v1:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":201863462912}
  v3:u64 = call(v0,v1,v2) {"function":"f49"}
  v4:u64 = const() {"value":1125899906842692}
  v5:u64 = call(v0,v1,v4) {"function":"f49"}
  v6:u64 = const() {"value":281706904944640}
  v7:u64 = call(v0,v1,v6) {"function":"f49"}
  v8:u64 = const() {"value":206158430208}
  v9:u64 = call(v0,v1,v8) {"function":"f49"}
  v10:u64 = const() {"value":1125899906842693}
  v11:u64 = call(v0,v1,v10) {"function":"f49"}
  v12:u64 = call(v0,v1,v6) {"function":"f49"}
  v13:u64 = const() {"value":210453397504}
  v14:u64 = call(v0,v1,v13) {"function":"f49"}
  v15:u64 = const() {"value":1125899906842694}
  v16:u64 = call(v0,v1,v15) {"function":"f49"}
  v17:u64 = call(v0,v1,v6) {"function":"f49"}
  v18:u64 = const() {"value":214748364800}
  v19:u64 = call(v0,v1,v18) {"function":"f49"}
  v20:u64 = const() {"value":1125899906842695}
  v21:u64 = call(v0,v1,v20) {"function":"f49"}
  v22:u64 = call(v0,v1,v6) {"function":"f49"}
  v23:u64 = const() {"value":219043332096}
  v24:u64 = call(v0,v1,v23) {"function":"f49"}
  v25:u64 = const() {"value":1125899906842696}
  v26:u64 = call(v0,v1,v25) {"function":"f49"}
  v27:u64 = call(v0,v1,v6) {"function":"f49"}
  v28:u64 = const() {"value":223338299392}
  v29:u64 = call(v0,v1,v28) {"function":"f49"}
  v30:u64 = const() {"value":1125899906842697}
  v31:u64 = call(v0,v1,v30) {"function":"f49"}
  v32:u64 = call(v0,v1,v6) {"function":"f49"}
  v33:u64 = const() {"value":227633266688}
  v34:u64 = call(v0,v1,v33) {"function":"f49"}
  v35:u64 = const() {"value":1125899906842698}
  v36:u64 = call(v0,v1,v35) {"function":"f49"}
  v37:u64 = call(v0,v1,v6) {"function":"f49"}
  v38:u64 = const() {"value":231928233984}
  v39:u64 = call(v0,v1,v38) {"function":"f49"}
  v40:u64 = const() {"value":1125934266581086}
  v41:u64 = call(v0,v1,v40) {"function":"f49"}
  v42:u64 = const() {"value":5629499534213120}
  v43:u64 = call(v0,v1,v42) {"function":"f49"}
  v44:u64 = const() {"value":6192449487634432}
  v45:u64 = call(v0,v1,v44) {"function":"f49"}
  v46:u64 = const() {"value":0}
  ret(v46)
end
