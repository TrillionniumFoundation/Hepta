fn f45(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64,v3:u64)
  v4:u64 = const() {"value":0}
  v5:bool = compare.eq(v3,v4)
  branch v5 b1(v0,v1) b2(v0,v1,v2,v3)
block b1(v6:mutbuf,v7:mutbuf)
  v8:u64 = const() {"value":0}
  ret(v8)
block b2(v9:mutbuf,v10:mutbuf,v11:u64,v12:u64)
  v13:usize = const() {"value":48}
  v14:u8 = buffer.load(v10,v13)
  v15:u8 = const() {"value":0}
  v16:bool = compare.eq(v14,v15)
  branch v16 b1(v9,v10) b3(v9,v10,v11,v12,v14)
block b3(v17:mutbuf,v18:mutbuf,v19:u64,v20:u64,v21:u8)
  v22:u64 = const() {"value":56}
  v23:u64 = call(v18,v22) {"function":"f39"}
  v24:u8 = const() {"value":1}
  v25:bool = compare.eq(v21,v24)
  branch v25 b13(v17,v18,v20,v23) b4(v17,v18,v19,v20,v21,v23)
block b4(v26:mutbuf,v27:mutbuf,v28:u64,v29:u64,v30:u8,v31:u64)
  v32:usize = buffer.len(v26)
  v33:u64 = int.cast(v32) {"mode":"wrap"}
  v34:bool = compare.le(v31,v33)
  branch v34 b5(v26,v27,v28,v29,v30,v31,v33) b14(v26,v27,v28,v29)
block b5(v35:mutbuf,v36:mutbuf,v37:u64,v38:u64,v39:u8,v40:u64,v41:u64)
  v42:u64 = int.sub.wrap(v41,v40)
  v43:bool = compare.le(v38,v42)
  branch v43 b6(v35,v36,v37,v38,v39,v40) b14(v35,v36,v37,v38)
block b6(v44:mutbuf,v45:mutbuf,v46:u64,v47:u64,v48:u8,v49:u64)
  v50:u8 = const() {"value":2}
  v51:bool = compare.eq(v48,v50)
  branch v51 b7(v44,v45,v46,v47,v49) b13(v44,v45,v47,v49)
block b7(v52:mutbuf,v53:mutbuf,v54:u64,v55:u64,v56:u64)
  v57:u64 = const() {"value":4}
  v58:bool = compare.eq(v55,v57)
  branch v58 b8(v52,v53,v54,v55,v56) b9(v52,v53,v54,v55,v56)
block b8(v59:mutbuf,v60:mutbuf,v61:u64,v62:u64,v63:u64)
  v64:u64 = call(v59,v63,v61) {"function":"f38"}
  jump b13(v59,v60,v62,v63)
block b9(v65:mutbuf,v66:mutbuf,v67:u64,v68:u64,v69:u64)
  v70:u64 = const() {"value":8}
  v71:bool = compare.eq(v68,v70)
  v72:u64 = const() {"value":0}
  branch v71 b10(v65,v66,v67,v68,v69) b11(v65,v66,v67,v68,v69,v72)
block b10(v73:mutbuf,v74:mutbuf,v75:u64,v76:u64,v77:u64)
  v78:usize = int.cast(v77) {"mode":"wrap"}
  _ = buffer.store.u64.le(v73,v78,v75)
  jump b13(v73,v74,v76,v77)
block b11(v79:mutbuf,v80:mutbuf,v81:u64,v82:u64,v83:u64,v84:u64)
  v85:bool = compare.lt(v84,v82)
  branch v85 b12(v79,v80,v81,v82,v83,v84) b13(v79,v80,v82,v83)
block b12(v86:mutbuf,v87:mutbuf,v88:u64,v89:u64,v90:u64,v91:u64)
  v92:u64 = int.add.wrap(v90,v91)
  v93:usize = int.cast(v92) {"mode":"wrap"}
  v94:u8 = int.cast(v88) {"mode":"wrap"}
  _ = buffer.store(v86,v93,v94)
  v95:u64 = const() {"value":8}
  v96:u64 = int.shr.checked(v88,v95)
  v97:u64 = const() {"value":1}
  v98:u64 = int.add.wrap(v91,v97)
  jump b11(v86,v87,v96,v89,v90,v98)
block b13(v99:mutbuf,v100:mutbuf,v101:u64,v102:u64)
  v103:u64 = const() {"value":56}
  v104:u64 = int.add.wrap(v102,v101)
  v105:u64 = call(v100,v103,v104) {"function":"f38"}
  v106:u64 = const() {"value":0}
  ret(v106)
block b14(v107:mutbuf,v108:mutbuf,v109:u64,v110:u64)
  v111:u64 = const() {"value":255}
  v112:u64 = bit.and(v109,v111)
  v113:u64 = call(v107,v108,v112) {"function":"f25"}
  v114:u64 = const() {"value":8}
  v115:u64 = int.shr.checked(v109,v114)
  v116:u64 = const() {"value":1}
  v117:u64 = int.sub.wrap(v110,v116)
  v118:u64 = call(v107,v108,v115,v117) {"function":"f45"}
  ret(v118)
end
