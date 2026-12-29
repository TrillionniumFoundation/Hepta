fn f20(v0:mutbuf,v1:mutbuf,v2:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:mutbuf,v1:mutbuf,v2:u64)
  v3:u64 = const() {"value":3623500223248157000}
  v4:u64 = call(v0,v2,v3) {"function":"f16"}
  v5:u64 = const() {"value":8}
  v6:u64 = int.add.wrap(v2,v5)
  v7:u64 = const() {"value":2}
  v8:u64 = call(v0,v6,v7) {"function":"f16"}
  v9:u64 = const() {"value":16}
  v10:u64 = int.add.wrap(v2,v9)
  v11:u64 = call(v0,v10,v2) {"function":"f16"}
  v12:u64 = const() {"value":24}
  v13:u64 = int.add.wrap(v2,v12)
  v14:u64 = const() {"value":232}
  v15:u64 = call(v0,v13,v14) {"function":"f16"}
  v16:u64 = const() {"value":32}
  v17:u64 = int.add.wrap(v2,v16)
  v18:u64 = const() {"value":88}
  v19:u64 = call(v1,v18) {"function":"f14"}
  v20:u64 = call(v0,v17,v19) {"function":"f16"}
  v21:u64 = const() {"value":40}
  v22:u64 = int.add.wrap(v2,v21)
  v23:u64 = const() {"value":104}
  v24:u64 = call(v1,v23) {"function":"f14"}
  v25:u64 = call(v0,v22,v24) {"function":"f16"}
  v26:u64 = const() {"value":48}
  v27:u64 = int.add.wrap(v2,v26)
  v28:u64 = const() {"value":256}
  v29:u64 = call(v0,v27,v28) {"function":"f16"}
  v30:u64 = const() {"value":56}
  v31:u64 = int.add.wrap(v2,v30)
  v32:u64 = call(v1,v21) {"function":"f14"}
  v33:u64 = call(v0,v31,v32) {"function":"f16"}
  v34:u64 = const() {"value":64}
  v35:u64 = int.add.wrap(v2,v34)
  v36:u64 = const() {"value":96}
  v37:u64 = call(v1,v36) {"function":"f14"}
  v38:u64 = call(v0,v35,v37) {"function":"f16"}
  v39:u64 = const() {"value":72}
  v40:u64 = int.add.wrap(v2,v39)
  v41:u64 = call(v0,v40,v9) {"function":"f16"}
  v42:u64 = const() {"value":80}
  v43:u64 = int.add.wrap(v2,v42)
  v44:u64 = const() {"value":1}
  v45:u64 = call(v0,v43,v44) {"function":"f16"}
  v46:u64 = int.add.wrap(v2,v18)
  v47:u64 = const() {"value":14}
  v48:u64 = call(v0,v46,v47) {"function":"f16"}
  v49:u64 = const() {"value":0}
  jump b1(v0,v1,v2,v49)
block b1(v50:mutbuf,v51:mutbuf,v52:u64,v53:u64)
  v55:u64 = const() {"value":16}
  v56:bool = compare.lt(v53,v55)
  branch v56 b2(v50,v51,v52,v53) b3(v50,v51,v52)
block b2(v57:mutbuf,v58:mutbuf,v59:u64,v60:u64)
  v67:u64 = const() {"value":0}
  v68:u64 = const() {"value":96}
  v69:u64 = call(v58,v68) {"function":"f14"}
  v70:bool = compare.lt(v60,v69)
  branch v70 b4(v57,v58,v59,v60) b6(v57,v58,v59,v60,v67)
block b3(v62:mutbuf,v63:mutbuf,v64:u64)
  v99:u64 = const() {"value":224}
  v100:u64 = int.add.wrap(v64,v99)
  v101:u64 = const() {"value":844579400}
  v102:u64 = call(v62,v100,v101) {"function":"f16"}
  v103:u64 = const() {"value":232}
  v104:u64 = int.add.wrap(v64,v103)
  v105:u64 = const() {"value":120}
  v106:u64 = call(v63,v105) {"function":"f14"}
  v107:u64 = call(v62,v104,v106) {"function":"f16"}
  v108:u64 = const() {"value":240}
  v109:u64 = int.add.wrap(v64,v108)
  v110:u64 = const() {"value":256}
  v111:u64 = call(v62,v109,v110) {"function":"f16"}
  v112:u64 = const() {"value":248}
  v113:u64 = int.add.wrap(v64,v112)
  v114:u64 = const() {"value":128}
  v115:u64 = call(v63,v114) {"function":"f14"}
  v116:u64 = call(v62,v113,v115) {"function":"f16"}
  v117:u64 = const() {"value":0}
  ret(v117)
block b4(v71:mutbuf,v72:mutbuf,v73:u64,v74:u64)
  v81:u64 = const() {"value":1}
  v82:u64 = const() {"value":0}
  v83:bool = compare.eq(v74,v82)
  v84:u64 = const() {"value":7}
  v85:u64 = select(v83,v84,v81)
  jump b6(v71,v72,v73,v74,v85)
block b6(v86:mutbuf,v87:mutbuf,v88:u64,v89:u64,v90:u64)
  v91:u64 = const() {"value":96}
  v92:u64 = int.add.wrap(v88,v91)
  v93:u64 = const() {"value":8}
  v94:u64 = int.mul.wrap(v89,v93)
  v95:u64 = int.add.wrap(v92,v94)
  v96:u64 = call(v86,v95,v90) {"function":"f16"}
  v97:u64 = const() {"value":1}
  v98:u64 = int.add.wrap(v89,v97)
  jump b1(v86,v87,v88,v98)
end
