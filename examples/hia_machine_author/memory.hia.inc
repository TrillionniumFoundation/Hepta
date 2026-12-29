# Emit REX and opcode, then ModRM, optional SIB for RSP or R12, and a signed disp32.
fn f7_memory(v0_out:mutbuf,v1_state:mutbuf,v2_cmd:u64,v3_r:u64,v4_base:u64,v5_displacement:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(*)
  v6:u64 = const 8
  v7:bool = compare.eq(v2_cmd,v6)
  v8:u64 = const 64
  v9:u64 = const 72
  v10:u64 = select(v7,v8,v9)
  v11:u64 = const 3
  v12:u64 = int.shr.checked(v3_r,v11)
  v13:u64 = const 2
  v14:u64 = int.shl.checked(v12,v13)
  v15:u64 = bit.or(v10,v14)
  v16:u64 = int.shr.checked(v4_base,v11)
  v17:u64 = bit.or(v15,v16)
  v18:u64 = call f8(v0_out,v1_state,v17)
  v19:u64 = const 139
  v20:u64 = const 5
  v21:bool = compare.eq(v2_cmd,v20)
  v22:u64 = const 137
  v23:u64 = select(v21,v22,v19)
  v24:u64 = const 6
  v25:bool = compare.eq(v2_cmd,v24)
  v26:u64 = const 141
  v27:u64 = select(v25,v26,v23)
  v28:u64 = const 7
  v29:bool = compare.eq(v2_cmd,v28)
  branch v29 b1(v0_out,v1_state,v2_cmd,v3_r,v4_base,v5_displacement) b3(v0_out,v1_state,v2_cmd,v3_r,v4_base,v5_displacement,v27)
block b1(v30_out:mutbuf,v31_state:mutbuf,v32_cmd:u64,v33_r:u64,v34_base:u64,v35_displacement:u64)
  v44:u64 = const 15
  v45:u64 = call f8(v30_out,v31_state,v44)
  v46:u64 = const 182
  jump b3(v30_out,v31_state,v32_cmd,v33_r,v34_base,v35_displacement,v46)
block b3(v47_out:mutbuf,v48_state:mutbuf,v49_cmd:u64,v50_r:u64,v51_base:u64,v52_displacement:u64,v53:u64)
  v54:u64 = const 8
  v55:bool = compare.eq(v49_cmd,v54)
  v56:u64 = const 136
  v57:u64 = select(v55,v56,v53)
  v58:u64 = call f8(v47_out,v48_state,v57)
  v59:u64 = const 128
  v60:u64 = const 7
  v61:u64 = bit.and(v50_r,v60)
  v62:u64 = const 3
  v63:u64 = int.shl.checked(v61,v62)
  v64:u64 = bit.or(v59,v63)
  v65:u64 = bit.and(v51_base,v60)
  v66:u64 = bit.or(v64,v65)
  v67:u64 = call f8(v47_out,v48_state,v66)
  v68:u64 = const 4
  v69:bool = compare.eq(v65,v68)
  branch v69 b4(v47_out,v48_state,v52_displacement) b6(v47_out,v48_state,v52_displacement)
block b4(v70_out:mutbuf,v71_state:mutbuf,v75_displacement:u64)
  v84:u64 = const 36
  v85:u64 = call f8(v70_out,v71_state,v84)
  jump b6(v70_out,v71_state,v75_displacement)
block b6(v86_out:mutbuf,v87_state:mutbuf,v91_displacement:u64)
  v93:u64 = const 4
  v94:u64 = call f9(v86_out,v87_state,v91_displacement,v93)
  v95:u64 = const 0
  ret(v95)
end
