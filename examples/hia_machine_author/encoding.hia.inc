hia-asm.v2 hepta.hia.program.v8 machine_encoding
# x86-64 instruction encoder. Every field and integer below is explicit.
# The function and SSA indices preserve the published identity.
# Commands pass an output buffer and a private eight-byte cursor to shared helpers.
# f6 encodes register pairs. f8 writes a byte. f9 writes little-endian immediates.
# f10 through f13 load and store the packet, result count and cursor.

# The 64-byte packet starts with HIAX6402, then the command and six arguments. Reject before emitting bytes.
fn f0_encode(v0_packet:readbuf,v1_out:mutbuf,v2_state:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(*)
  v3:usize = buffer.len(v0_packet)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const 64
  v6:bool = compare.ne(v4,v5)
  branch v6 b2(v0_packet,v1_out,v2_state,v6) b1(v0_packet,v1_out,v2_state)
block b1(v7_packet:readbuf,v8_out:mutbuf,v9_state:mutbuf)
  v15:usize = buffer.len(v8_out)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const 80
  v18:bool = compare.lt(v16,v17)
  jump b2(v7_packet,v8_out,v9_state,v18)
block b2(v11_packet:readbuf,v12_out:mutbuf,v13_state:mutbuf,v14:bool)
  branch v14 b4(v11_packet,v12_out,v13_state,v14) b3(v11_packet,v12_out,v13_state)
block b3(v19_packet:readbuf,v20_out:mutbuf,v21_state:mutbuf)
  v27:usize = buffer.len(v21_state)
  v28:u64 = int.cast(v27) {"mode":"wrap"}
  v29:u64 = const 8
  v30:bool = compare.lt(v28,v29)
  jump b4(v19_packet,v20_out,v21_state,v30)
block b4(v23_packet:readbuf,v24_out:mutbuf,v25_state:mutbuf,v26:bool)
  branch v26 b5(v23_packet,v24_out,v25_state) b6(v23_packet,v24_out,v25_state)
block b5(v31_packet:readbuf,v32_out:mutbuf,v33_state:mutbuf)
  v37:u64 = const 4294967293 # ABI refusal
  v38:u32 = int.cast(v37) {"mode":"wrap"}
  ret(v38)
block b6(v34_packet:readbuf,v35_out:mutbuf,v36_state:mutbuf)
  v39:u64 = const 0
  v40_magic:u64 = call f11(v34_packet,v39)
  v41:u64 = const 3616447908792060232
  v42:bool = compare.ne(v40_magic,v41)
  branch v42 b7(v34_packet,v35_out,v36_state) b8(v34_packet,v35_out,v36_state)
block b7(v43_packet:readbuf,v44_out:mutbuf,v45_state:mutbuf)
  v49:u64 = const 4294967293 # ABI refusal
  v50:u32 = int.cast(v49) {"mode":"wrap"}
  ret(v50)
block b8(v46_packet:readbuf,v47_out:mutbuf,v48_state:mutbuf)
  v51:u64 = const 8
  v52_cmd:u64 = call f11(v46_packet,v51)
  v53:u64 = const 16
  v54_r:u64 = call f11(v46_packet,v53)
  v55:u64 = const 24
  v56_m:u64 = call f11(v46_packet,v55)
  v57:u64 = const 32
  v58_value:u64 = call f11(v46_packet,v57)
  v59:u64 = const 40
  v60_aux:u64 = call f11(v46_packet,v59)
  v61:u64 = const 48
  v62_mode:u64 = call f11(v46_packet,v61)
  v63:u64 = const 56
  v64_offset:u64 = call f11(v46_packet,v63)
  v65_valid:u64 = call f1_validate(v52_cmd,v54_r,v56_m,v58_value,v60_aux,v62_mode,v64_offset)
  v66:u64 = const 0
  v67:bool = compare.eq(v65_valid,v66)
  branch v67 b9(v46_packet,v47_out,v48_state) b10(v46_packet,v47_out,v48_state,v52_cmd,v54_r,v56_m,v58_value,v60_aux,v62_mode,v64_offset)
block b9(v68_packet:readbuf,v69_out:mutbuf,v70_state:mutbuf)
  v88:u64 = const 4294967293 # ABI refusal
  v89:u32 = int.cast(v88) {"mode":"wrap"}
  ret(v89)
block b10(v78_packet:readbuf,v79_out:mutbuf,v80_state:mutbuf,v81_cmd:u64,v82_r:u64,v83_m:u64,v84_value:u64,v85_aux:u64,v86_mode:u64,v87_offset:u64)
  v90:u64 = const 0
  v91:u64 = const 8
  v92:u64 = call f12(v80_state,v90,v91)
  v93:u64 = const 15
  v94:bool = compare.le(v81_cmd,v93)
  branch v94 b11(v78_packet,v79_out,v80_state,v81_cmd,v82_r,v83_m,v84_value,v85_aux,v86_mode,v87_offset) b12(v78_packet,v79_out,v80_state,v81_cmd,v82_r,v83_m,v84_value,v85_aux,v86_mode,v87_offset)
block b11(v95_packet:readbuf,v96_out:mutbuf,v97_state:mutbuf,v98_cmd:u64,v99_r:u64,v100_m:u64,v101_value:u64,v102_aux:u64,v103_mode:u64,v104_offset:u64)
  v115:u64 = call f3_data(v96_out,v97_state,v98_cmd,v99_r,v100_m,v101_value,v102_aux,v103_mode,v104_offset)
  jump b16(v95_packet,v96_out,v97_state)
block b12(v105_packet:readbuf,v106_out:mutbuf,v107_state:mutbuf,v108_cmd:u64,v109_r:u64,v110_m:u64,v111_value:u64,v112_aux:u64,v113_mode:u64,v114_offset:u64)
  v116:u64 = const 27
  v117:bool = compare.le(v108_cmd,v116)
  branch v117 b13(v105_packet,v106_out,v107_state,v108_cmd,v109_r,v110_m,v111_value,v112_aux,v113_mode,v114_offset) b14(v105_packet,v106_out,v107_state,v108_cmd,v109_r,v111_value,v112_aux)
block b13(v118_packet:readbuf,v119_out:mutbuf,v120_state:mutbuf,v121_cmd:u64,v122_r:u64,v123_m:u64,v124_value:u64,v125_aux:u64,v126_mode:u64,v127_offset:u64)
  v138:u64 = call f4_arithmetic(v119_out,v120_state,v121_cmd,v122_r,v123_m,v124_value,v125_aux,v126_mode,v127_offset)
  jump b16(v118_packet,v119_out,v120_state)
block b14(v128_packet:readbuf,v129_out:mutbuf,v130_state:mutbuf,v131_cmd:u64,v132_r:u64,v134_value:u64,v135_aux:u64)
  v139:u64 = call f5_control(v129_out,v130_state,v131_cmd,v132_r,v134_value,v135_aux)
  jump b16(v128_packet,v129_out,v130_state)
block b16(v150_packet:readbuf,v151_out:mutbuf,v152_state:mutbuf)
  v160:u64 = const 0
  v161:u64 = call f13(v152_state,v160)
  v162:u64 = const 8
  v163:u64 = int.sub.wrap(v161,v162)
  v164:u64 = call f10(v151_out,v160,v163)
  v165:u32 = int.cast(v160) {"mode":"wrap"}
  ret(v165)
end

# Check command, registers, width and command-specific operands. A signed 32-bit displacement is carried in a u64.
fn f1_validate(v0_cmd:u64,v1_r:u64,v2_m:u64,v3_value:u64,v4_aux:u64,v5_mode:u64,v6_offset:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(*)
  v7:u64 = const 0
  v8:bool = compare.eq(v0_cmd,v7)
  v9:u64 = const 37
  v10:bool = compare.gt(v0_cmd,v9)
  v11:bool = bool.or(v8,v10)
  v12:u64 = const 15
  v13:bool = compare.gt(v1_r,v12)
  v14:bool = bool.or(v11,v13)
  v15:bool = compare.gt(v2_m,v12)
  v16:bool = bool.or(v14,v15)
  v17:u64 = const 1
  v18:bool = compare.gt(v5_mode,v17)
  v19:bool = bool.or(v16,v18)
  branch v19 b1() b2(v0_cmd,v3_value,v4_aux,v5_mode,v6_offset)
block b1()
  v34:u64 = const 0
  ret(v34)
block b2(v27_cmd:u64,v30_value:u64,v31_aux:u64,v32_mode:u64,v33_offset:u64)
  v35:u64 = const 1
  v36:bool = compare.eq(v27_cmd,v35)
  branch v36 b3(v31_aux) b4(v27_cmd,v30_value,v31_aux,v32_mode,v33_offset)
block b3(v41_aux:u64)
  v51:u64 = const 1
  v52:bool = compare.eq(v41_aux,v51)
  v53:u64 = const 16
  v54:bool = compare.eq(v41_aux,v53)
  v55:bool = bool.or(v52,v54)
  v56:u64 = const 32
  v57:bool = compare.eq(v41_aux,v56)
  v58:bool = bool.or(v55,v57)
  v59:u64 = const 64
  v60:bool = compare.eq(v41_aux,v59)
  v61:bool = bool.or(v58,v60)
  v62:u64 = const 0
  v63:u64 = select(v61,v51,v62)
  ret(v63)
block b4(v44_cmd:u64,v47_value:u64,v48_aux:u64,v49_mode:u64,v50_offset:u64)
  v64:u64 = const 4
  v65:bool = compare.ge(v44_cmd,v64)
  v66:u64 = const 8
  v67:bool = compare.le(v44_cmd,v66)
  v68:bool = bool.and(v65,v67)
  branch v68 b5(v47_value) b6(v44_cmd,v47_value,v48_aux,v49_mode,v50_offset)
block b5(v72_value:u64)
  v83:u64 = call f2_signed32(v72_value)
  ret(v83)
block b6(v76_cmd:u64,v79_value:u64,v80_aux:u64,v81_mode:u64,v82_offset:u64)
  v84:u64 = const 16
  v85:bool = compare.eq(v76_cmd,v84)
  branch v85 b7(v79_value,v80_aux,v82_offset) b8(v76_cmd,v79_value,v80_aux,v81_mode)
block b7(v89_value:u64,v90_aux:u64,v92_offset:u64)
  v100:u64 = const 5
  v101:bool = compare.gt(v90_aux,v100)
  branch v101 b10(v89_value,v92_offset,v101) b9(v89_value,v92_offset)
block b8(v93_cmd:u64,v96_value:u64,v97_aux:u64,v98_mode:u64)
  v164:u64 = const 17
  v165:bool = compare.eq(v93_cmd,v164)
  branch v165 b15(v96_value,v97_aux,v98_mode) b16(v93_cmd,v96_value,v97_aux)
block b9(v105_value:u64,v108_offset:u64)
  v118:u64 = call f2_signed32(v105_value)
  v119:u64 = const 0
  v120:bool = compare.eq(v118,v119)
  jump b10(v105_value,v108_offset,v120)
block b10(v113_value:u64,v116_offset:u64,v117:bool)
  branch v117 b12(v113_value,v116_offset,v117) b11(v113_value,v116_offset)
block b11(v124_value:u64,v127_offset:u64)
  v137:u64 = const 1
  v138:bool = compare.gt(v127_offset,v137)
  jump b12(v124_value,v127_offset,v138)
block b12(v132_value:u64,v135_offset:u64,v136:bool)
  branch v136 b13() b14(v132_value,v135_offset)
block b13()
  v153:u64 = const 0
  ret(v153)
block b14(v149_value:u64,v152_offset:u64)
  v154:u64 = const 1
  v155:bool = compare.eq(v152_offset,v154)
  v156:u64 = const 127
  v157:bool = compare.gt(v149_value,v156)
  v158:bool = bool.and(v155,v157)
  v159:u64 = const 18446744073709551488
  v160:bool = compare.lt(v149_value,v159)
  v161:bool = bool.and(v158,v160)
  v162:u64 = const 0
  v163:u64 = select(v161,v162,v154)
  ret(v163)
block b15(v169_value:u64,v170_aux:u64,v171_mode:u64)
  v180:u64 = const 2
  v181:bool = compare.le(v170_aux,v180)
  v182:u64 = const 1
  v183:bool = compare.eq(v171_mode,v182)
  v184:u64 = const 64
  v185:bool = compare.lt(v169_value,v184)
  v186:bool = bool.or(v183,v185)
  v187:bool = bool.and(v181,v186)
  v188:u64 = const 0
  v189:u64 = select(v187,v182,v188)
  ret(v189)
block b16(v173_cmd:u64,v176_value:u64,v177_aux:u64)
  v190:u64 = const 26
  v191:bool = compare.eq(v173_cmd,v190)
  v192:u64 = const 27
  v193:bool = compare.eq(v173_cmd,v192)
  v194:bool = bool.or(v191,v193)
  v195:u64 = const 34
  v196:bool = compare.eq(v173_cmd,v195)
  v197:bool = bool.or(v194,v196)
  branch v197 b17(v177_aux) b18(v173_cmd,v176_value)
block b17(v202_aux:u64)
  v212:u64 = const 15
  v213:bool = compare.le(v202_aux,v212)
  v214:u64 = const 1
  v215:u64 = const 0
  v216:u64 = select(v213,v214,v215)
  ret(v216)
block b18(v205_cmd:u64,v208_value:u64)
  v217:u64 = const 37
  v218:bool = compare.eq(v205_cmd,v217)
  branch v218 b19(v208_value) b20()
block b19(v222_value:u64)
  v233:u64 = call f2_signed32(v222_value)
  ret(v233)
block b20()
  v234:u64 = const 1
  ret(v234)
end

# Accept positive and sign-extended negative 32-bit values.
fn f2_signed32(v0_value:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(*)
  v1:u64 = const 2147483647
  v2:bool = compare.le(v0_value,v1)
  v3:u64 = const 18446744071562067968
  v4:bool = compare.ge(v0_value,v3)
  v5:bool = bool.or(v2,v4)
  v6:u64 = const 1
  v7:u64 = const 0
  v8:u64 = select(v5,v6,v7)
  ret(v8)
end

# Commands 1 through 15 encode alignment, moves, memory transfers and two-register ALU operations.
fn f3_data(v0_out:mutbuf,v1_state:mutbuf,v2_cmd:u64,v3_r:u64,v4_m:u64,v5_value:u64,v6_aux:u64,v7_mode:u64,v8_offset:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(*)
  v9:u64 = const 1
  v10:bool = compare.eq(v2_cmd,v9)
  branch v10 b1(v0_out,v1_state,v6_aux,v8_offset) b2(v0_out,v1_state,v2_cmd,v3_r,v4_m,v5_value,v7_mode)
block b1(v11_out:mutbuf,v12_state:mutbuf,v17_aux:u64,v19_offset:u64)
  v29:u64 = const 0
  v30:u64 = int.sub.wrap(v29,v19_offset)
  v31:u64 = const 1
  v32:u64 = int.sub.wrap(v17_aux,v31)
  v33:u64 = bit.and(v30,v32)
  jump b3(v11_out,v12_state,v33)
block b2(v20_out:mutbuf,v21_state:mutbuf,v22_cmd:u64,v23_r:u64,v24_m:u64,v25_value:u64,v27_mode:u64)
  v71:u64 = const 2
  v72:bool = compare.eq(v22_cmd,v71)
  branch v72 b6(v20_out,v21_state,v23_r,v24_m) b7(v20_out,v21_state,v22_cmd,v23_r,v24_m,v25_value,v27_mode)
block b3(v34_out:mutbuf,v35_state:mutbuf,v43:u64)
  v44:u64 = const 0
  v45:bool = compare.ne(v43,v44)
  branch v45 b4(v34_out,v35_state,v43) b5(v34_out,v35_state)
block b4(v46_out:mutbuf,v47_state:mutbuf,v55:u64)
  v66:u64 = const 144
  v67:u64 = call f8(v46_out,v47_state,v66)
  v68:u64 = const 1
  v69:u64 = int.sub.wrap(v55,v68)
  jump b3(v46_out,v47_state,v69)
block b5(v56_out:mutbuf,v57_state:mutbuf)
  v70:u64 = const 0
  ret(v70)
block b6(v73_out:mutbuf,v74_state:mutbuf,v76_r:u64,v77_m:u64)
  v91:u64 = const 137
  v92:u64 = const 0
  v93:u64 = call f6(v73_out,v74_state,v91,v92,v77_m,v76_r)
  ret(v92)
block b7(v82_out:mutbuf,v83_state:mutbuf,v84_cmd:u64,v85_r:u64,v86_m:u64,v87_value:u64,v89_mode:u64)
  v94:u64 = const 3
  v95:bool = compare.eq(v84_cmd,v94)
  branch v95 b8(v82_out,v83_state,v85_r,v87_value,v89_mode) b9(v82_out,v83_state,v84_cmd,v85_r,v86_m,v87_value)
block b8(v96_out:mutbuf,v97_state:mutbuf,v99_r:u64,v101_value:u64,v103_mode:u64)
  v114:u64 = const 1
  v115:bool = compare.eq(v103_mode,v114)
  v116:u64 = const 4294967296
  v117:bool = compare.lt(v101_value,v116)
  v118:bool = bool.and(v115,v117)
  branch v118 b10(v96_out,v97_state,v99_r,v101_value) b11(v96_out,v97_state,v99_r,v101_value)
block b9(v105_out:mutbuf,v106_state:mutbuf,v107_cmd:u64,v108_r:u64,v109_m:u64,v110_value:u64)
  v197:u64 = const 4
  v198:bool = compare.ge(v107_cmd,v197)
  v199:u64 = const 8
  v200:bool = compare.le(v107_cmd,v199)
  v201:bool = bool.and(v198,v200)
  branch v201 b16(v105_out,v106_state,v107_cmd,v108_r,v109_m,v110_value) b17(v105_out,v106_state,v107_cmd,v108_r,v109_m)
block b10(v119_out:mutbuf,v120_state:mutbuf,v122_r:u64,v124_value:u64)
  v137:u64 = const 8
  v138:bool = compare.ge(v122_r,v137)
  branch v138 b12(v119_out,v120_state,v122_r,v124_value) b14(v119_out,v120_state,v122_r,v124_value)
block b11(v128_out:mutbuf,v129_state:mutbuf,v131_r:u64,v133_value:u64)
  v175:u64 = const 72
  v176:u64 = const 3
  v177:u64 = int.shr.checked(v131_r,v176)
  v178:u64 = bit.or(v175,v177)
  v179:u64 = call f8(v128_out,v129_state,v178)
  v180:u64 = const 184
  v181:u64 = const 7
  v182:u64 = bit.and(v131_r,v181)
  v183:u64 = int.add.wrap(v180,v182)
  v184:u64 = call f8(v128_out,v129_state,v183)
  v185:u64 = const 8
  v186:u64 = call f9(v128_out,v129_state,v133_value,v185)
  jump b15(v128_out,v129_state)
block b12(v139_out:mutbuf,v140_state:mutbuf,v142_r:u64,v144_value:u64)
  v157:u64 = const 65
  v158:u64 = call f8(v139_out,v140_state,v157)
  jump b14(v139_out,v140_state,v142_r,v144_value)
block b14(v159_out:mutbuf,v160_state:mutbuf,v162_r:u64,v164_value:u64)
  v168:u64 = const 184
  v169:u64 = const 7
  v170:u64 = bit.and(v162_r,v169)
  v171:u64 = int.add.wrap(v168,v170)
  v172:u64 = call f8(v159_out,v160_state,v171)
  v173:u64 = const 4
  v174:u64 = call f9(v159_out,v160_state,v164_value,v173)
  jump b15(v159_out,v160_state)
block b15(v187_out:mutbuf,v188_state:mutbuf)
  v196:u64 = const 0
  ret(v196)
block b16(v202_out:mutbuf,v203_state:mutbuf,v204_cmd:u64,v205_r:u64,v206_m:u64,v207_value:u64)
  v220:u64 = call f7_memory(v202_out,v203_state,v204_cmd,v205_r,v206_m,v207_value)
  v221:u64 = const 0
  ret(v221)
block b17(v211_out:mutbuf,v212_state:mutbuf,v213_cmd:u64,v214_r:u64,v215_m:u64)
  v222:u64 = const 1
  v223:u64 = const 10
  v224:bool = compare.eq(v213_cmd,v223)
  v225:u64 = const 41
  v226:u64 = select(v224,v225,v222)
  v227:u64 = const 11
  v228:bool = compare.eq(v213_cmd,v227)
  v229:u64 = const 33
  v230:u64 = select(v228,v229,v226)
  v231:u64 = const 12
  v232:bool = compare.eq(v213_cmd,v231)
  v233:u64 = const 9
  v234:u64 = select(v232,v233,v230)
  v235:u64 = const 13
  v236:bool = compare.eq(v213_cmd,v235)
  v237:u64 = const 49
  v238:u64 = select(v236,v237,v234)
  v239:u64 = const 14
  v240:bool = compare.eq(v213_cmd,v239)
  v241:u64 = const 57
  v242:u64 = select(v240,v241,v238)
  v243:u64 = const 15
  v244:bool = compare.eq(v213_cmd,v243)
  v245:u64 = const 133
  v246:u64 = select(v244,v245,v242)
  v247:u64 = const 0
  v248:u64 = call f6(v211_out,v212_state,v246,v247,v215_m,v214_r)
  ret(v247)
end

# Commands 16 through 27 encode immediate ALU, shifts, multiply, divide, sign extension and conditions.
fn f4_arithmetic(v0_out:mutbuf,v1_state:mutbuf,v2_cmd:u64,v3_r:u64,v4_m:u64,v5_value:u64,v6_aux:u64,v7_mode:u64,v8_offset:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(*)
  v9:u64 = const 16
  v10:bool = compare.eq(v2_cmd,v9)
  branch v10 b1(v0_out,v1_state,v3_r,v5_value,v6_aux,v7_mode,v8_offset) b2(v0_out,v1_state,v2_cmd,v3_r,v4_m,v5_value,v6_aux,v7_mode)
block b1(v11_out:mutbuf,v12_state:mutbuf,v14_r:u64,v16_value:u64,v17_aux:u64,v18_mode:u64,v19_offset:u64)
  v29:u64 = const 2
  v30:bool = compare.ge(v17_aux,v29)
  v31:u64 = int.add.wrap(v17_aux,v29)
  v32:u64 = select(v30,v31,v17_aux)
  v33:u64 = const 72
  v34:u64 = const 3
  v35:u64 = int.shr.checked(v14_r,v34)
  v36:u64 = bit.or(v33,v35)
  v37:u64 = call f8(v11_out,v12_state,v36)
  v38:u64 = const 1
  v39:bool = compare.eq(v18_mode,v38)
  v40:u64 = const 131
  v41:u64 = const 129
  v42:u64 = select(v39,v40,v41)
  v43:u64 = call f8(v11_out,v12_state,v42)
  v44:u64 = const 192
  v45:u64 = int.shl.checked(v32,v34)
  v46:u64 = bit.or(v44,v45)
  v47:u64 = const 7
  v48:u64 = bit.and(v14_r,v47)
  v49:u64 = bit.or(v46,v48)
  v50:u64 = call f8(v11_out,v12_state,v49)
  v51:bool = compare.eq(v19_offset,v38)
  v52:u64 = const 4
  v53:u64 = select(v51,v38,v52)
  v54:u64 = call f9(v11_out,v12_state,v16_value,v53)
  v55:u64 = const 0
  ret(v55)
block b2(v20_out:mutbuf,v21_state:mutbuf,v22_cmd:u64,v23_r:u64,v24_m:u64,v25_value:u64,v26_aux:u64,v27_mode:u64)
  v56:u64 = const 17
  v57:bool = compare.eq(v22_cmd,v56)
  branch v57 b3(v20_out,v21_state,v23_r,v25_value,v26_aux,v27_mode) b4(v20_out,v21_state,v22_cmd,v23_r,v24_m,v26_aux)
block b3(v58_out:mutbuf,v59_state:mutbuf,v61_r:u64,v63_value:u64,v64_aux:u64,v65_mode:u64)
  v76:u64 = const 4
  v77:u64 = int.add.wrap(v64_aux,v76)
  v78:u64 = const 2
  v79:bool = compare.eq(v64_aux,v78)
  v80:u64 = const 7
  v81:u64 = select(v79,v80,v77)
  v82:u64 = const 72
  v83:u64 = const 3
  v84:u64 = int.shr.checked(v61_r,v83)
  v85:u64 = bit.or(v82,v84)
  v86:u64 = call f8(v58_out,v59_state,v85)
  v87:u64 = const 1
  v88:bool = compare.eq(v65_mode,v87)
  v89:u64 = const 211
  v90:u64 = const 193
  v91:u64 = select(v88,v89,v90)
  v92:u64 = call f8(v58_out,v59_state,v91)
  v93:u64 = const 192
  v94:u64 = int.shl.checked(v81,v83)
  v95:u64 = bit.or(v93,v94)
  v96:u64 = bit.and(v61_r,v80)
  v97:u64 = bit.or(v95,v96)
  v98:u64 = call f8(v58_out,v59_state,v97)
  v99:u64 = const 0
  v100:bool = compare.eq(v65_mode,v99)
  branch v100 b5(v58_out,v59_state,v63_value) b7(v58_out,v59_state)
block b4(v67_out:mutbuf,v68_state:mutbuf,v69_cmd:u64,v70_r:u64,v71_m:u64,v73_aux:u64)
  v133:u64 = const 18
  v134:bool = compare.eq(v69_cmd,v133)
  branch v134 b8(v67_out,v68_state,v70_r,v71_m) b9(v67_out,v68_state,v69_cmd,v70_r,v71_m,v73_aux)
block b5(v101_out:mutbuf,v102_state:mutbuf,v106_value:u64)
  v121:u64 = call f8(v101_out,v102_state,v106_value)
  jump b7(v101_out,v102_state)
block b7(v122_out:mutbuf,v123_state:mutbuf)
  v132:u64 = const 0
  ret(v132)
block b8(v135_out:mutbuf,v136_state:mutbuf,v138_r:u64,v139_m:u64)
  v153:u64 = const 15
  v154:u64 = const 175
  v155:u64 = call f6(v135_out,v136_state,v153,v154,v138_r,v139_m)
  v156:u64 = const 0
  ret(v156)
block b9(v144_out:mutbuf,v145_state:mutbuf,v146_cmd:u64,v147_r:u64,v148_m:u64,v150_aux:u64)
  v157:u64 = const 19
  v158:bool = compare.ge(v146_cmd,v157)
  v159:u64 = const 24
  v160:bool = compare.le(v146_cmd,v159)
  v161:bool = bool.and(v158,v160)
  branch v161 b10(v144_out,v145_state,v146_cmd,v147_r) b11(v144_out,v145_state,v146_cmd,v147_r,v148_m,v150_aux)
block b10(v162_out:mutbuf,v163_state:mutbuf,v164_cmd:u64,v165_r:u64)
  v180:u64 = const 15
  v181:u64 = int.sub.wrap(v164_cmd,v180)
  v182:u64 = const 23
  v183:bool = compare.eq(v164_cmd,v182)
  v184:u64 = const 3
  v185:u64 = select(v183,v184,v181)
  v186:u64 = const 24
  v187:bool = compare.eq(v164_cmd,v186)
  v188:u64 = const 2
  v189:u64 = select(v187,v188,v185)
  v190:u64 = const 72
  v191:u64 = int.shr.checked(v165_r,v184)
  v192:u64 = bit.or(v190,v191)
  v193:u64 = call f8(v162_out,v163_state,v192)
  v194:u64 = const 247
  v195:u64 = call f8(v162_out,v163_state,v194)
  v196:u64 = const 192
  v197:u64 = int.shl.checked(v189,v184)
  v198:u64 = bit.or(v196,v197)
  v199:u64 = const 7
  v200:u64 = bit.and(v165_r,v199)
  v201:u64 = bit.or(v198,v200)
  v202:u64 = call f8(v162_out,v163_state,v201)
  v203:u64 = const 0
  ret(v203)
block b11(v171_out:mutbuf,v172_state:mutbuf,v173_cmd:u64,v174_r:u64,v175_m:u64,v177_aux:u64)
  v204:u64 = const 25
  v205:bool = compare.eq(v173_cmd,v204)
  branch v205 b12(v171_out,v172_state) b13(v171_out,v172_state,v173_cmd,v174_r,v175_m,v177_aux)
block b12(v206_out:mutbuf,v207_state:mutbuf)
  v224:u64 = const 72
  v225:u64 = call f8(v206_out,v207_state,v224)
  v226:u64 = const 153
  v227:u64 = call f8(v206_out,v207_state,v226)
  v228:u64 = const 0
  ret(v228)
block b13(v215_out:mutbuf,v216_state:mutbuf,v217_cmd:u64,v218_r:u64,v219_m:u64,v221_aux:u64)
  v229:u64 = const 26
  v230:bool = compare.eq(v217_cmd,v229)
  branch v230 b14(v215_out,v216_state,v218_r,v221_aux) b15(v215_out,v216_state,v218_r,v219_m,v221_aux)
block b14(v231_out:mutbuf,v232_state:mutbuf,v234_r:u64,v237_aux:u64)
  v249:u64 = const 64
  v250:u64 = const 3
  v251:u64 = int.shr.checked(v234_r,v250)
  v252:u64 = bit.or(v249,v251)
  v253:u64 = call f8(v231_out,v232_state,v252)
  v254:u64 = const 15
  v255:u64 = call f8(v231_out,v232_state,v254)
  v256:u64 = const 144
  v257:u64 = int.add.wrap(v256,v237_aux)
  v258:u64 = call f8(v231_out,v232_state,v257)
  v259:u64 = const 192
  v260:u64 = const 7
  v261:u64 = bit.and(v234_r,v260)
  v262:u64 = bit.or(v259,v261)
  v263:u64 = call f8(v231_out,v232_state,v262)
  v264:u64 = const 0
  ret(v264)
block b15(v240_out:mutbuf,v241_state:mutbuf,v243_r:u64,v244_m:u64,v246_aux:u64)
  v265:u64 = const 15
  v266:u64 = const 64
  v267:u64 = int.add.wrap(v266,v246_aux)
  v268:u64 = call f6(v240_out,v241_state,v265,v267,v243_r,v244_m)
  v269:u64 = const 0
  ret(v269)
end

# Commands 28 through 37 encode stack operations, return, trap, branch prefixes and rel32 values.
fn f5_control(v0_out:mutbuf,v1_state:mutbuf,v2_cmd:u64,v3_r:u64,v4_value:u64,v5_aux:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(*)
  v6:u64 = const 28
  v7:bool = compare.eq(v2_cmd,v6)
  v8:u64 = const 29
  v9:bool = compare.eq(v2_cmd,v8)
  v10:bool = bool.or(v7,v9)
  branch v10 b1(v0_out,v1_state,v2_cmd,v3_r) b2(v0_out,v1_state,v2_cmd,v4_value,v5_aux)
block b1(v11_out:mutbuf,v12_state:mutbuf,v13_cmd:u64,v14_r:u64)
  v23:u64 = const 8
  v24:bool = compare.ge(v14_r,v23)
  branch v24 b3(v11_out,v12_state,v13_cmd,v14_r) b5(v11_out,v12_state,v13_cmd,v14_r)
block b2(v17_out:mutbuf,v18_state:mutbuf,v19_cmd:u64,v21_value:u64,v22_aux:u64)
  v55:u64 = const 30
  v56:bool = compare.eq(v19_cmd,v55)
  branch v56 b6(v17_out,v18_state) b7(v17_out,v18_state,v19_cmd,v21_value,v22_aux)
block b3(v25_out:mutbuf,v26_state:mutbuf,v27_cmd:u64,v28_r:u64)
  v37:u64 = const 65
  v38:u64 = call f8(v25_out,v26_state,v37)
  jump b5(v25_out,v26_state,v27_cmd,v28_r)
block b5(v39_out:mutbuf,v40_state:mutbuf,v41_cmd:u64,v42_r:u64)
  v45:u64 = const 28
  v46:bool = compare.eq(v41_cmd,v45)
  v47:u64 = const 80
  v48:u64 = const 88
  v49:u64 = select(v46,v47,v48)
  v50:u64 = const 7
  v51:u64 = bit.and(v42_r,v50)
  v52:u64 = int.add.wrap(v49,v51)
  v53:u64 = call f8(v39_out,v40_state,v52)
  v54:u64 = const 0
  ret(v54)
block b6(v57_out:mutbuf,v58_state:mutbuf)
  v69:u64 = const 195
  v70:u64 = call f8(v57_out,v58_state,v69)
  v71:u64 = const 0
  ret(v71)
block b7(v63_out:mutbuf,v64_state:mutbuf,v65_cmd:u64,v67_value:u64,v68_aux:u64)
  v72:u64 = const 31
  v73:bool = compare.eq(v65_cmd,v72)
  branch v73 b8(v63_out,v64_state) b9(v63_out,v64_state,v65_cmd,v67_value,v68_aux)
block b8(v74_out:mutbuf,v75_state:mutbuf)
  v86:u64 = const 201
  v87:u64 = call f8(v74_out,v75_state,v86)
  v88:u64 = const 0
  ret(v88)
block b9(v80_out:mutbuf,v81_state:mutbuf,v82_cmd:u64,v84_value:u64,v85_aux:u64)
  v89:u64 = const 32
  v90:bool = compare.eq(v82_cmd,v89)
  branch v90 b10(v80_out,v81_state) b11(v80_out,v81_state,v82_cmd,v84_value,v85_aux)
block b10(v91_out:mutbuf,v92_state:mutbuf)
  v103:u64 = const 15
  v104:u64 = call f8(v91_out,v92_state,v103)
  v105:u64 = const 11
  v106:u64 = call f8(v91_out,v92_state,v105)
  v107:u64 = const 0
  ret(v107)
block b11(v97_out:mutbuf,v98_state:mutbuf,v99_cmd:u64,v101_value:u64,v102_aux:u64)
  v108:u64 = const 33
  v109:bool = compare.eq(v99_cmd,v108)
  branch v109 b12(v97_out,v98_state) b13(v97_out,v98_state,v99_cmd,v101_value,v102_aux)
block b12(v110_out:mutbuf,v111_state:mutbuf)
  v122:u64 = const 233
  v123:u64 = call f8(v110_out,v111_state,v122)
  v124:u64 = const 0
  ret(v124)
block b13(v116_out:mutbuf,v117_state:mutbuf,v118_cmd:u64,v120_value:u64,v121_aux:u64)
  v125:u64 = const 34
  v126:bool = compare.eq(v118_cmd,v125)
  branch v126 b14(v116_out,v117_state,v121_aux) b15(v116_out,v117_state,v118_cmd,v120_value)
block b14(v127_out:mutbuf,v128_state:mutbuf,v132_aux:u64)
  v139:u64 = const 15
  v140:u64 = call f8(v127_out,v128_state,v139)
  v141:u64 = const 128
  v142:u64 = int.add.wrap(v141,v132_aux)
  v143:u64 = call f8(v127_out,v128_state,v142)
  v144:u64 = const 0
  ret(v144)
block b15(v133_out:mutbuf,v134_state:mutbuf,v135_cmd:u64,v137_value:u64)
  v145:u64 = const 35
  v146:bool = compare.eq(v135_cmd,v145)
  branch v146 b16(v133_out,v134_state) b17(v133_out,v134_state,v135_cmd,v137_value)
block b16(v147_out:mutbuf,v148_state:mutbuf)
  v159:u64 = const 232
  v160:u64 = call f8(v147_out,v148_state,v159)
  v161:u64 = const 0
  ret(v161)
block b17(v153_out:mutbuf,v154_state:mutbuf,v155_cmd:u64,v157_value:u64)
  v162:u64 = const 36
  v163:bool = compare.eq(v155_cmd,v162)
  branch v163 b18(v153_out,v154_state) b19(v153_out,v154_state,v157_value)
block b18(v164_out:mutbuf,v165_state:mutbuf)
  v176:u64 = const 0
  v177:u64 = const 4
  v178:u64 = call f9(v164_out,v165_state,v176,v177)
  ret(v176)
block b19(v170_out:mutbuf,v171_state:mutbuf,v174_value:u64)
  v179:u64 = const 4
  v180:u64 = call f9(v170_out,v171_state,v174_value,v179)
  v181:u64 = const 0
  ret(v181)
end
