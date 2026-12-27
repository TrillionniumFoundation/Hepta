#![no_std]

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn weighted(_a0: u64, _a1: u64, _a2: u64, _a3: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a1);
    let v1: u64 = v0.wrapping_add(_a2);
    let v2: u64 = v1.wrapping_sub(_a3);
    v2
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn identity(_a0: u64) -> u64 {
    _a0
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn square(_a0: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a0);
    v0
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn constant(_a0: u64) -> u64 {
    let v0: u64 = 18446744073709551615u64;
    v0
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn swap(_a0: u64, _a1: u64) -> u64 {
    let v0: u64 = _a0.wrapping_add(_a1);
    let v1: u64 = v0.wrapping_sub(_a0);
    v1
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn shared(_a0: u64, _a1: u64, _a2: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a1);
    let v1: u64 = v0.wrapping_add(_a2);
    let v2: u64 = v0.wrapping_sub(_a1);
    let v3: u64 = v1.wrapping_mul(v2);
    v3
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn bounds(_a0: u64, _a1: u64, _a2: u64) -> u64 {
    let v0: u64 = 127u64;
    let v1: u64 = 128u64;
    let v2: u64 = 18446744073709551488u64;
    let v3: u64 = 18446744071562067968u64;
    let v4: u64 = 2147483648u64;
    let v5: u64 = 4294967296u64;
    let v6: u64 = v0.wrapping_add(_a0);
    let v7: u64 = _a1.wrapping_sub(v1);
    let v8: u64 = _a2.wrapping_add(v2);
    let v9: u64 = v6.wrapping_sub(v3);
    let v10: u64 = v7.wrapping_mul(v4);
    let v11: u64 = v8.wrapping_add(v5);
    let v12: u64 = v10.wrapping_sub(v9);
    let v13: u64 = v12.wrapping_add(v11);
    v13
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn wide(_a0: u64, _a1: u64, _a2: u64, _a3: u64, _a4: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a4);
    let v1: u64 = _a1.wrapping_mul(_a3);
    let v2: u64 = v0.wrapping_sub(v1);
    let v3: u64 = v2.wrapping_add(_a2);
    v3
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn peak9(_a0: u64, _a1: u64, _a2: u64, _a3: u64, _a4: u64, _a5: u64) -> u64 {
    let v0: u64 = _a0.wrapping_add(_a1);
    let v1: u64 = v0.wrapping_add(_a2);
    let v2: u64 = v1.wrapping_add(_a3);
    let v3: u64 = v2.wrapping_add(v1);
    let v4: u64 = v3.wrapping_add(v0);
    let v5: u64 = v4.wrapping_add(_a0);
    let v6: u64 = v5.wrapping_add(_a1);
    let v7: u64 = v6.wrapping_add(_a2);
    let v8: u64 = v7.wrapping_add(_a3);
    let v9: u64 = v8.wrapping_add(_a4);
    let v10: u64 = v9.wrapping_add(_a5);
    v10
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn reschedule(_a0: u64, _a1: u64, _a2: u64, _a3: u64, _a4: u64, _a5: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a1);
    let v1: u64 = _a1.wrapping_mul(_a2);
    let v2: u64 = _a2.wrapping_mul(_a3);
    let v3: u64 = _a3.wrapping_mul(_a4);
    let v4: u64 = v0.wrapping_add(v1);
    let v5: u64 = v2.wrapping_sub(v3);
    let v6: u64 = v4.wrapping_add(v5);
    let v7: u64 = v6.wrapping_add(_a0);
    let v8: u64 = v7.wrapping_add(_a1);
    let v9: u64 = v8.wrapping_add(_a2);
    let v10: u64 = v9.wrapping_add(_a3);
    let v11: u64 = v10.wrapping_add(_a4);
    let v12: u64 = v11.wrapping_add(_a5);
    v12
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn limit64(_a0: u64, _a1: u64) -> u64 {
    let v0: u64 = _a0.wrapping_add(_a1);
    let v1: u64 = v0.wrapping_add(_a0);
    let v2: u64 = v1.wrapping_add(_a0);
    let v3: u64 = v2.wrapping_add(_a0);
    let v4: u64 = v3.wrapping_add(_a0);
    let v5: u64 = v4.wrapping_add(_a0);
    let v6: u64 = v5.wrapping_add(_a0);
    let v7: u64 = v6.wrapping_add(_a0);
    let v8: u64 = v7.wrapping_add(_a0);
    let v9: u64 = v8.wrapping_add(_a0);
    let v10: u64 = v9.wrapping_add(_a0);
    let v11: u64 = v10.wrapping_add(_a0);
    let v12: u64 = v11.wrapping_add(_a0);
    let v13: u64 = v12.wrapping_add(_a0);
    let v14: u64 = v13.wrapping_add(_a0);
    let v15: u64 = v14.wrapping_add(_a0);
    let v16: u64 = v15.wrapping_add(_a0);
    let v17: u64 = v16.wrapping_add(_a0);
    let v18: u64 = v17.wrapping_add(_a0);
    let v19: u64 = v18.wrapping_add(_a0);
    let v20: u64 = v19.wrapping_add(_a0);
    let v21: u64 = v20.wrapping_add(_a0);
    let v22: u64 = v21.wrapping_add(_a0);
    let v23: u64 = v22.wrapping_add(_a0);
    let v24: u64 = v23.wrapping_add(_a0);
    let v25: u64 = v24.wrapping_add(_a0);
    let v26: u64 = v25.wrapping_add(_a0);
    let v27: u64 = v26.wrapping_add(_a0);
    let v28: u64 = v27.wrapping_add(_a0);
    let v29: u64 = v28.wrapping_add(_a0);
    let v30: u64 = v29.wrapping_add(_a0);
    let v31: u64 = v30.wrapping_add(_a0);
    let v32: u64 = v31.wrapping_add(_a0);
    let v33: u64 = v32.wrapping_add(_a0);
    let v34: u64 = v33.wrapping_add(_a0);
    let v35: u64 = v34.wrapping_add(_a0);
    let v36: u64 = v35.wrapping_add(_a0);
    let v37: u64 = v36.wrapping_add(_a0);
    let v38: u64 = v37.wrapping_add(_a0);
    let v39: u64 = v38.wrapping_add(_a0);
    let v40: u64 = v39.wrapping_add(_a0);
    let v41: u64 = v40.wrapping_add(_a0);
    let v42: u64 = v41.wrapping_add(_a0);
    let v43: u64 = v42.wrapping_add(_a0);
    let v44: u64 = v43.wrapping_add(_a0);
    let v45: u64 = v44.wrapping_add(_a0);
    let v46: u64 = v45.wrapping_add(_a0);
    let v47: u64 = v46.wrapping_add(_a0);
    let v48: u64 = v47.wrapping_add(_a0);
    let v49: u64 = v48.wrapping_add(_a0);
    let v50: u64 = v49.wrapping_add(_a0);
    let v51: u64 = v50.wrapping_add(_a0);
    let v52: u64 = v51.wrapping_add(_a0);
    let v53: u64 = v52.wrapping_add(_a0);
    let v54: u64 = v53.wrapping_add(_a0);
    let v55: u64 = v54.wrapping_add(_a0);
    let v56: u64 = v55.wrapping_add(_a0);
    let v57: u64 = v56.wrapping_add(_a0);
    let v58: u64 = v57.wrapping_add(_a0);
    let v59: u64 = v58.wrapping_add(_a0);
    let v60: u64 = v59.wrapping_add(_a0);
    let v61: u64 = v60.wrapping_add(_a0);
    let v62: u64 = v61.wrapping_add(_a0);
    let v63: u64 = v62.wrapping_add(_a0);
    v63
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag00(_a0: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a0);
    let v1: u64 = 18446744073709551487u64;
    let v2: u64 = v0.wrapping_add(v1);
    let v3: u64 = v0.wrapping_sub(_a0);
    let v4: u64 = v2.wrapping_sub(v3);
    let v5: u64 = 1u64;
    let v6: u64 = v4.wrapping_add(v5);
    let v7: u64 = v4.wrapping_sub(_a0);
    let v8: u64 = v6.wrapping_mul(v7);
    let v9: u64 = 4294967296u64;
    let v10: u64 = v8.wrapping_sub(v9);
    let v11: u64 = v8.wrapping_mul(_a0);
    let v12: u64 = v10.wrapping_sub(v11);
    v12
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag01(_a0: u64, _a1: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a1);
    let v1: u64 = 255u64;
    let v2: u64 = v0.wrapping_add(v1);
    let v3: u64 = v0.wrapping_add(_a0);
    let v4: u64 = v2.wrapping_add(v3);
    let v5: u64 = 1u64;
    let v6: u64 = v4.wrapping_mul(v5);
    let v7: u64 = v4.wrapping_sub(_a1);
    let v8: u64 = v6.wrapping_add(v7);
    let v9: u64 = 255u64;
    let v10: u64 = v8.wrapping_add(v9);
    let v11: u64 = v8.wrapping_add(_a0);
    let v12: u64 = v10.wrapping_mul(v11);
    let v13: u64 = 4294967295u64;
    let v14: u64 = v12.wrapping_sub(v13);
    let v15: u64 = v12.wrapping_add(_a1);
    let v16: u64 = v14.wrapping_add(v15);
    v16
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag02(_a0: u64, _a1: u64, _a2: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a2);
    let v1: u64 = 0u64;
    let v2: u64 = v0.wrapping_add(v1);
    let v3: u64 = v0.wrapping_mul(_a0);
    let v4: u64 = v2.wrapping_sub(v3);
    let v5: u64 = 128u64;
    let v6: u64 = v4.wrapping_add(v5);
    let v7: u64 = v4.wrapping_mul(_a0);
    let v8: u64 = v6.wrapping_sub(v7);
    let v9: u64 = 255u64;
    let v10: u64 = v8.wrapping_add(v9);
    let v11: u64 = v8.wrapping_sub(_a2);
    let v12: u64 = v10.wrapping_sub(v11);
    let v13: u64 = 1u64;
    let v14: u64 = v12.wrapping_add(v13);
    let v15: u64 = v12.wrapping_sub(_a0);
    let v16: u64 = v14.wrapping_sub(v15);
    let v17: u64 = 127u64;
    let v18: u64 = v16.wrapping_add(v17);
    let v19: u64 = v16.wrapping_mul(_a1);
    let v20: u64 = v18.wrapping_mul(v19);
    v20
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag03(_a0: u64, _a1: u64, _a2: u64, _a3: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a3);
    let v1: u64 = 2147483647u64;
    let v2: u64 = v0.wrapping_sub(v1);
    let v3: u64 = v0.wrapping_add(_a3);
    let v4: u64 = v2.wrapping_mul(v3);
    let v5: u64 = 2147483648u64;
    let v6: u64 = v4.wrapping_add(v5);
    let v7: u64 = v4.wrapping_mul(_a3);
    let v8: u64 = v6.wrapping_add(v7);
    let v9: u64 = 1u64;
    let v10: u64 = v8.wrapping_add(v9);
    let v11: u64 = v8.wrapping_sub(_a0);
    let v12: u64 = v10.wrapping_mul(v11);
    v12
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag04(_a0: u64, _a1: u64, _a2: u64, _a3: u64, _a4: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a4);
    let v1: u64 = 18446744073709551487u64;
    let v2: u64 = v0.wrapping_sub(v1);
    let v3: u64 = v0.wrapping_add(_a0);
    let v4: u64 = v2.wrapping_sub(v3);
    let v5: u64 = 2147483647u64;
    let v6: u64 = v4.wrapping_add(v5);
    let v7: u64 = v4.wrapping_mul(_a1);
    let v8: u64 = v6.wrapping_mul(v7);
    let v9: u64 = 2147483647u64;
    let v10: u64 = v8.wrapping_sub(v9);
    let v11: u64 = v8.wrapping_sub(_a3);
    let v12: u64 = v10.wrapping_mul(v11);
    let v13: u64 = 2147483648u64;
    let v14: u64 = v12.wrapping_add(v13);
    let v15: u64 = v12.wrapping_add(_a1);
    let v16: u64 = v14.wrapping_mul(v15);
    v16
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag05(_a0: u64, _a1: u64, _a2: u64, _a3: u64, _a4: u64, _a5: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a5);
    let v1: u64 = 0u64;
    let v2: u64 = v0.wrapping_add(v1);
    let v3: u64 = v0.wrapping_add(_a1);
    let v4: u64 = v2.wrapping_sub(v3);
    let v5: u64 = 18446744073709551615u64;
    let v6: u64 = v4.wrapping_mul(v5);
    let v7: u64 = v4.wrapping_mul(_a5);
    let v8: u64 = v6.wrapping_sub(v7);
    let v9: u64 = 127u64;
    let v10: u64 = v8.wrapping_mul(v9);
    let v11: u64 = v8.wrapping_sub(_a0);
    let v12: u64 = v10.wrapping_mul(v11);
    let v13: u64 = 127u64;
    let v14: u64 = v12.wrapping_add(v13);
    let v15: u64 = v12.wrapping_mul(_a3);
    let v16: u64 = v14.wrapping_add(v15);
    let v17: u64 = 128u64;
    let v18: u64 = v16.wrapping_sub(v17);
    let v19: u64 = v16.wrapping_sub(_a5);
    let v20: u64 = v18.wrapping_mul(v19);
    v20
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag06(_a0: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a0);
    let v1: u64 = 18446744073709551488u64;
    let v2: u64 = v0.wrapping_add(v1);
    let v3: u64 = v0.wrapping_mul(_a0);
    let v4: u64 = v2.wrapping_mul(v3);
    let v5: u64 = 4294967295u64;
    let v6: u64 = v4.wrapping_mul(v5);
    let v7: u64 = v4.wrapping_sub(_a0);
    let v8: u64 = v6.wrapping_add(v7);
    let v9: u64 = 18446744073709551488u64;
    let v10: u64 = v8.wrapping_add(v9);
    let v11: u64 = v8.wrapping_mul(_a0);
    let v12: u64 = v10.wrapping_mul(v11);
    v12
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag07(_a0: u64, _a1: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a1);
    let v1: u64 = 4294967295u64;
    let v2: u64 = v0.wrapping_add(v1);
    let v3: u64 = v0.wrapping_mul(_a1);
    let v4: u64 = v2.wrapping_sub(v3);
    let v5: u64 = 128u64;
    let v6: u64 = v4.wrapping_sub(v5);
    let v7: u64 = v4.wrapping_mul(_a0);
    let v8: u64 = v6.wrapping_mul(v7);
    let v9: u64 = 0u64;
    let v10: u64 = v8.wrapping_add(v9);
    let v11: u64 = v8.wrapping_mul(_a1);
    let v12: u64 = v10.wrapping_sub(v11);
    let v13: u64 = 18446744073709551488u64;
    let v14: u64 = v12.wrapping_mul(v13);
    let v15: u64 = v12.wrapping_add(_a0);
    let v16: u64 = v14.wrapping_mul(v15);
    v16
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag08(_a0: u64, _a1: u64, _a2: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a2);
    let v1: u64 = 128u64;
    let v2: u64 = v0.wrapping_mul(v1);
    let v3: u64 = v0.wrapping_mul(_a0);
    let v4: u64 = v2.wrapping_sub(v3);
    let v5: u64 = 0u64;
    let v6: u64 = v4.wrapping_add(v5);
    let v7: u64 = v4.wrapping_add(_a1);
    let v8: u64 = v6.wrapping_mul(v7);
    let v9: u64 = 128u64;
    let v10: u64 = v8.wrapping_sub(v9);
    let v11: u64 = v8.wrapping_add(_a0);
    let v12: u64 = v10.wrapping_sub(v11);
    let v13: u64 = 18446744073709551488u64;
    let v14: u64 = v12.wrapping_mul(v13);
    let v15: u64 = v12.wrapping_mul(_a0);
    let v16: u64 = v14.wrapping_add(v15);
    let v17: u64 = 2147483647u64;
    let v18: u64 = v16.wrapping_mul(v17);
    let v19: u64 = v16.wrapping_add(_a2);
    let v20: u64 = v18.wrapping_sub(v19);
    v20
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag09(_a0: u64, _a1: u64, _a2: u64, _a3: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a3);
    let v1: u64 = 127u64;
    let v2: u64 = v0.wrapping_add(v1);
    let v3: u64 = v0.wrapping_sub(_a2);
    let v4: u64 = v2.wrapping_sub(v3);
    let v5: u64 = 128u64;
    let v6: u64 = v4.wrapping_mul(v5);
    let v7: u64 = v4.wrapping_mul(_a2);
    let v8: u64 = v6.wrapping_add(v7);
    let v9: u64 = 1u64;
    let v10: u64 = v8.wrapping_add(v9);
    let v11: u64 = v8.wrapping_mul(_a0);
    let v12: u64 = v10.wrapping_add(v11);
    v12
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag10(_a0: u64, _a1: u64, _a2: u64, _a3: u64, _a4: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a4);
    let v1: u64 = 2147483648u64;
    let v2: u64 = v0.wrapping_mul(v1);
    let v3: u64 = v0.wrapping_mul(_a0);
    let v4: u64 = v2.wrapping_mul(v3);
    let v5: u64 = 1u64;
    let v6: u64 = v4.wrapping_sub(v5);
    let v7: u64 = v4.wrapping_sub(_a4);
    let v8: u64 = v6.wrapping_sub(v7);
    let v9: u64 = 0u64;
    let v10: u64 = v8.wrapping_add(v9);
    let v11: u64 = v8.wrapping_sub(_a3);
    let v12: u64 = v10.wrapping_sub(v11);
    let v13: u64 = 4294967295u64;
    let v14: u64 = v12.wrapping_add(v13);
    let v15: u64 = v12.wrapping_sub(_a3);
    let v16: u64 = v14.wrapping_mul(v15);
    v16
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag11(_a0: u64, _a1: u64, _a2: u64, _a3: u64, _a4: u64, _a5: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a5);
    let v1: u64 = 2147483648u64;
    let v2: u64 = v0.wrapping_sub(v1);
    let v3: u64 = v0.wrapping_sub(_a3);
    let v4: u64 = v2.wrapping_add(v3);
    let v5: u64 = 18446744073709551488u64;
    let v6: u64 = v4.wrapping_sub(v5);
    let v7: u64 = v4.wrapping_mul(_a1);
    let v8: u64 = v6.wrapping_sub(v7);
    let v9: u64 = 127u64;
    let v10: u64 = v8.wrapping_mul(v9);
    let v11: u64 = v8.wrapping_add(_a3);
    let v12: u64 = v10.wrapping_sub(v11);
    let v13: u64 = 18446744073709551615u64;
    let v14: u64 = v12.wrapping_add(v13);
    let v15: u64 = v12.wrapping_sub(_a5);
    let v16: u64 = v14.wrapping_add(v15);
    let v17: u64 = 18446744073709551487u64;
    let v18: u64 = v16.wrapping_sub(v17);
    let v19: u64 = v16.wrapping_sub(_a5);
    let v20: u64 = v18.wrapping_mul(v19);
    v20
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag12(_a0: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a0);
    let v1: u64 = 1u64;
    let v2: u64 = v0.wrapping_add(v1);
    let v3: u64 = v0.wrapping_add(_a0);
    let v4: u64 = v2.wrapping_sub(v3);
    let v5: u64 = 18446744073709551488u64;
    let v6: u64 = v4.wrapping_mul(v5);
    let v7: u64 = v4.wrapping_mul(_a0);
    let v8: u64 = v6.wrapping_add(v7);
    let v9: u64 = 2147483647u64;
    let v10: u64 = v8.wrapping_add(v9);
    let v11: u64 = v8.wrapping_add(_a0);
    let v12: u64 = v10.wrapping_add(v11);
    v12
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag13(_a0: u64, _a1: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a1);
    let v1: u64 = 1u64;
    let v2: u64 = v0.wrapping_mul(v1);
    let v3: u64 = v0.wrapping_mul(_a1);
    let v4: u64 = v2.wrapping_mul(v3);
    let v5: u64 = 18446744073709551488u64;
    let v6: u64 = v4.wrapping_mul(v5);
    let v7: u64 = v4.wrapping_add(_a1);
    let v8: u64 = v6.wrapping_add(v7);
    let v9: u64 = 2147483648u64;
    let v10: u64 = v8.wrapping_add(v9);
    let v11: u64 = v8.wrapping_sub(_a1);
    let v12: u64 = v10.wrapping_mul(v11);
    let v13: u64 = 4294967296u64;
    let v14: u64 = v12.wrapping_mul(v13);
    let v15: u64 = v12.wrapping_sub(_a0);
    let v16: u64 = v14.wrapping_mul(v15);
    v16
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag14(_a0: u64, _a1: u64, _a2: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a2);
    let v1: u64 = 255u64;
    let v2: u64 = v0.wrapping_mul(v1);
    let v3: u64 = v0.wrapping_sub(_a2);
    let v4: u64 = v2.wrapping_sub(v3);
    let v5: u64 = 255u64;
    let v6: u64 = v4.wrapping_sub(v5);
    let v7: u64 = v4.wrapping_add(_a1);
    let v8: u64 = v6.wrapping_mul(v7);
    let v9: u64 = 0u64;
    let v10: u64 = v8.wrapping_sub(v9);
    let v11: u64 = v8.wrapping_add(_a2);
    let v12: u64 = v10.wrapping_add(v11);
    let v13: u64 = 18446744073709551487u64;
    let v14: u64 = v12.wrapping_add(v13);
    let v15: u64 = v12.wrapping_add(_a1);
    let v16: u64 = v14.wrapping_add(v15);
    let v17: u64 = 18446744073709551488u64;
    let v18: u64 = v16.wrapping_sub(v17);
    let v19: u64 = v16.wrapping_mul(_a1);
    let v20: u64 = v18.wrapping_sub(v19);
    v20
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag15(_a0: u64, _a1: u64, _a2: u64, _a3: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a3);
    let v1: u64 = 18446744073709551487u64;
    let v2: u64 = v0.wrapping_add(v1);
    let v3: u64 = v0.wrapping_add(_a3);
    let v4: u64 = v2.wrapping_add(v3);
    let v5: u64 = 18446744073709551487u64;
    let v6: u64 = v4.wrapping_mul(v5);
    let v7: u64 = v4.wrapping_mul(_a0);
    let v8: u64 = v6.wrapping_mul(v7);
    let v9: u64 = 128u64;
    let v10: u64 = v8.wrapping_add(v9);
    let v11: u64 = v8.wrapping_add(_a1);
    let v12: u64 = v10.wrapping_add(v11);
    v12
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag16(_a0: u64, _a1: u64, _a2: u64, _a3: u64, _a4: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a4);
    let v1: u64 = 4294967296u64;
    let v2: u64 = v0.wrapping_mul(v1);
    let v3: u64 = v0.wrapping_mul(_a1);
    let v4: u64 = v2.wrapping_add(v3);
    let v5: u64 = 18446744073709551615u64;
    let v6: u64 = v4.wrapping_mul(v5);
    let v7: u64 = v4.wrapping_sub(_a1);
    let v8: u64 = v6.wrapping_mul(v7);
    let v9: u64 = 18446744073709551488u64;
    let v10: u64 = v8.wrapping_sub(v9);
    let v11: u64 = v8.wrapping_sub(_a3);
    let v12: u64 = v10.wrapping_add(v11);
    let v13: u64 = 18446744073709551487u64;
    let v14: u64 = v12.wrapping_add(v13);
    let v15: u64 = v12.wrapping_add(_a3);
    let v16: u64 = v14.wrapping_sub(v15);
    v16
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag17(_a0: u64, _a1: u64, _a2: u64, _a3: u64, _a4: u64, _a5: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a5);
    let v1: u64 = 18446744073709551487u64;
    let v2: u64 = v0.wrapping_add(v1);
    let v3: u64 = v0.wrapping_add(_a2);
    let v4: u64 = v2.wrapping_mul(v3);
    let v5: u64 = 255u64;
    let v6: u64 = v4.wrapping_add(v5);
    let v7: u64 = v4.wrapping_add(_a1);
    let v8: u64 = v6.wrapping_sub(v7);
    let v9: u64 = 128u64;
    let v10: u64 = v8.wrapping_add(v9);
    let v11: u64 = v8.wrapping_sub(_a1);
    let v12: u64 = v10.wrapping_add(v11);
    let v13: u64 = 18446744073709551615u64;
    let v14: u64 = v12.wrapping_sub(v13);
    let v15: u64 = v12.wrapping_add(_a1);
    let v16: u64 = v14.wrapping_sub(v15);
    let v17: u64 = 2147483647u64;
    let v18: u64 = v16.wrapping_add(v17);
    let v19: u64 = v16.wrapping_sub(_a2);
    let v20: u64 = v18.wrapping_sub(v19);
    v20
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag18(_a0: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a0);
    let v1: u64 = 255u64;
    let v2: u64 = v0.wrapping_mul(v1);
    let v3: u64 = v0.wrapping_add(_a0);
    let v4: u64 = v2.wrapping_mul(v3);
    let v5: u64 = 0u64;
    let v6: u64 = v4.wrapping_sub(v5);
    let v7: u64 = v4.wrapping_add(_a0);
    let v8: u64 = v6.wrapping_sub(v7);
    let v9: u64 = 255u64;
    let v10: u64 = v8.wrapping_add(v9);
    let v11: u64 = v8.wrapping_sub(_a0);
    let v12: u64 = v10.wrapping_add(v11);
    v12
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag19(_a0: u64, _a1: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a1);
    let v1: u64 = 127u64;
    let v2: u64 = v0.wrapping_sub(v1);
    let v3: u64 = v0.wrapping_mul(_a1);
    let v4: u64 = v2.wrapping_mul(v3);
    let v5: u64 = 128u64;
    let v6: u64 = v4.wrapping_sub(v5);
    let v7: u64 = v4.wrapping_sub(_a0);
    let v8: u64 = v6.wrapping_mul(v7);
    let v9: u64 = 127u64;
    let v10: u64 = v8.wrapping_mul(v9);
    let v11: u64 = v8.wrapping_mul(_a1);
    let v12: u64 = v10.wrapping_add(v11);
    let v13: u64 = 4294967296u64;
    let v14: u64 = v12.wrapping_mul(v13);
    let v15: u64 = v12.wrapping_sub(_a1);
    let v16: u64 = v14.wrapping_sub(v15);
    v16
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag20(_a0: u64, _a1: u64, _a2: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a2);
    let v1: u64 = 127u64;
    let v2: u64 = v0.wrapping_add(v1);
    let v3: u64 = v0.wrapping_mul(_a2);
    let v4: u64 = v2.wrapping_add(v3);
    let v5: u64 = 128u64;
    let v6: u64 = v4.wrapping_sub(v5);
    let v7: u64 = v4.wrapping_add(_a2);
    let v8: u64 = v6.wrapping_add(v7);
    let v9: u64 = 4294967296u64;
    let v10: u64 = v8.wrapping_sub(v9);
    let v11: u64 = v8.wrapping_add(_a0);
    let v12: u64 = v10.wrapping_sub(v11);
    let v13: u64 = 2147483648u64;
    let v14: u64 = v12.wrapping_mul(v13);
    let v15: u64 = v12.wrapping_mul(_a1);
    let v16: u64 = v14.wrapping_sub(v15);
    let v17: u64 = 4294967295u64;
    let v18: u64 = v16.wrapping_mul(v17);
    let v19: u64 = v16.wrapping_sub(_a2);
    let v20: u64 = v18.wrapping_sub(v19);
    v20
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag21(_a0: u64, _a1: u64, _a2: u64, _a3: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a3);
    let v1: u64 = 2147483647u64;
    let v2: u64 = v0.wrapping_mul(v1);
    let v3: u64 = v0.wrapping_add(_a0);
    let v4: u64 = v2.wrapping_sub(v3);
    let v5: u64 = 127u64;
    let v6: u64 = v4.wrapping_sub(v5);
    let v7: u64 = v4.wrapping_add(_a1);
    let v8: u64 = v6.wrapping_sub(v7);
    let v9: u64 = 18446744073709551488u64;
    let v10: u64 = v8.wrapping_add(v9);
    let v11: u64 = v8.wrapping_add(_a0);
    let v12: u64 = v10.wrapping_sub(v11);
    v12
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag22(_a0: u64, _a1: u64, _a2: u64, _a3: u64, _a4: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a4);
    let v1: u64 = 2147483647u64;
    let v2: u64 = v0.wrapping_add(v1);
    let v3: u64 = v0.wrapping_sub(_a0);
    let v4: u64 = v2.wrapping_sub(v3);
    let v5: u64 = 2147483647u64;
    let v6: u64 = v4.wrapping_sub(v5);
    let v7: u64 = v4.wrapping_sub(_a3);
    let v8: u64 = v6.wrapping_sub(v7);
    let v9: u64 = 128u64;
    let v10: u64 = v8.wrapping_add(v9);
    let v11: u64 = v8.wrapping_add(_a1);
    let v12: u64 = v10.wrapping_mul(v11);
    let v13: u64 = 18446744073709551488u64;
    let v14: u64 = v12.wrapping_add(v13);
    let v15: u64 = v12.wrapping_add(_a3);
    let v16: u64 = v14.wrapping_add(v15);
    v16
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag23(_a0: u64, _a1: u64, _a2: u64, _a3: u64, _a4: u64, _a5: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a5);
    let v1: u64 = 2147483648u64;
    let v2: u64 = v0.wrapping_sub(v1);
    let v3: u64 = v0.wrapping_sub(_a1);
    let v4: u64 = v2.wrapping_add(v3);
    let v5: u64 = 0u64;
    let v6: u64 = v4.wrapping_add(v5);
    let v7: u64 = v4.wrapping_mul(_a3);
    let v8: u64 = v6.wrapping_add(v7);
    let v9: u64 = 1u64;
    let v10: u64 = v8.wrapping_mul(v9);
    let v11: u64 = v8.wrapping_mul(_a2);
    let v12: u64 = v10.wrapping_add(v11);
    let v13: u64 = 2147483648u64;
    let v14: u64 = v12.wrapping_mul(v13);
    let v15: u64 = v12.wrapping_add(_a1);
    let v16: u64 = v14.wrapping_sub(v15);
    let v17: u64 = 127u64;
    let v18: u64 = v16.wrapping_sub(v17);
    let v19: u64 = v16.wrapping_mul(_a2);
    let v20: u64 = v18.wrapping_add(v19);
    v20
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag24(_a0: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a0);
    let v1: u64 = 2147483648u64;
    let v2: u64 = v0.wrapping_sub(v1);
    let v3: u64 = v0.wrapping_add(_a0);
    let v4: u64 = v2.wrapping_add(v3);
    let v5: u64 = 0u64;
    let v6: u64 = v4.wrapping_mul(v5);
    let v7: u64 = v4.wrapping_sub(_a0);
    let v8: u64 = v6.wrapping_mul(v7);
    let v9: u64 = 4294967295u64;
    let v10: u64 = v8.wrapping_add(v9);
    let v11: u64 = v8.wrapping_sub(_a0);
    let v12: u64 = v10.wrapping_mul(v11);
    v12
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag25(_a0: u64, _a1: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a1);
    let v1: u64 = 18446744073709551615u64;
    let v2: u64 = v0.wrapping_sub(v1);
    let v3: u64 = v0.wrapping_mul(_a0);
    let v4: u64 = v2.wrapping_add(v3);
    let v5: u64 = 127u64;
    let v6: u64 = v4.wrapping_add(v5);
    let v7: u64 = v4.wrapping_sub(_a0);
    let v8: u64 = v6.wrapping_mul(v7);
    let v9: u64 = 128u64;
    let v10: u64 = v8.wrapping_mul(v9);
    let v11: u64 = v8.wrapping_mul(_a0);
    let v12: u64 = v10.wrapping_sub(v11);
    let v13: u64 = 18446744073709551488u64;
    let v14: u64 = v12.wrapping_mul(v13);
    let v15: u64 = v12.wrapping_add(_a1);
    let v16: u64 = v14.wrapping_add(v15);
    v16
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag26(_a0: u64, _a1: u64, _a2: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a2);
    let v1: u64 = 4294967295u64;
    let v2: u64 = v0.wrapping_add(v1);
    let v3: u64 = v0.wrapping_sub(_a0);
    let v4: u64 = v2.wrapping_mul(v3);
    let v5: u64 = 4294967295u64;
    let v6: u64 = v4.wrapping_mul(v5);
    let v7: u64 = v4.wrapping_mul(_a2);
    let v8: u64 = v6.wrapping_add(v7);
    let v9: u64 = 0u64;
    let v10: u64 = v8.wrapping_sub(v9);
    let v11: u64 = v8.wrapping_add(_a2);
    let v12: u64 = v10.wrapping_add(v11);
    let v13: u64 = 2147483648u64;
    let v14: u64 = v12.wrapping_add(v13);
    let v15: u64 = v12.wrapping_mul(_a0);
    let v16: u64 = v14.wrapping_add(v15);
    let v17: u64 = 18446744073709551487u64;
    let v18: u64 = v16.wrapping_add(v17);
    let v19: u64 = v16.wrapping_mul(_a1);
    let v20: u64 = v18.wrapping_add(v19);
    v20
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag27(_a0: u64, _a1: u64, _a2: u64, _a3: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a3);
    let v1: u64 = 18446744073709551488u64;
    let v2: u64 = v0.wrapping_mul(v1);
    let v3: u64 = v0.wrapping_add(_a0);
    let v4: u64 = v2.wrapping_sub(v3);
    let v5: u64 = 127u64;
    let v6: u64 = v4.wrapping_mul(v5);
    let v7: u64 = v4.wrapping_add(_a1);
    let v8: u64 = v6.wrapping_sub(v7);
    let v9: u64 = 4294967295u64;
    let v10: u64 = v8.wrapping_mul(v9);
    let v11: u64 = v8.wrapping_add(_a3);
    let v12: u64 = v10.wrapping_add(v11);
    v12
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag28(_a0: u64, _a1: u64, _a2: u64, _a3: u64, _a4: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a4);
    let v1: u64 = 18446744073709551487u64;
    let v2: u64 = v0.wrapping_sub(v1);
    let v3: u64 = v0.wrapping_add(_a3);
    let v4: u64 = v2.wrapping_sub(v3);
    let v5: u64 = 128u64;
    let v6: u64 = v4.wrapping_sub(v5);
    let v7: u64 = v4.wrapping_mul(_a1);
    let v8: u64 = v6.wrapping_sub(v7);
    let v9: u64 = 2147483647u64;
    let v10: u64 = v8.wrapping_mul(v9);
    let v11: u64 = v8.wrapping_sub(_a3);
    let v12: u64 = v10.wrapping_mul(v11);
    let v13: u64 = 0u64;
    let v14: u64 = v12.wrapping_sub(v13);
    let v15: u64 = v12.wrapping_add(_a2);
    let v16: u64 = v14.wrapping_add(v15);
    v16
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag29(_a0: u64, _a1: u64, _a2: u64, _a3: u64, _a4: u64, _a5: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a5);
    let v1: u64 = 4294967296u64;
    let v2: u64 = v0.wrapping_add(v1);
    let v3: u64 = v0.wrapping_mul(_a3);
    let v4: u64 = v2.wrapping_sub(v3);
    let v5: u64 = 255u64;
    let v6: u64 = v4.wrapping_add(v5);
    let v7: u64 = v4.wrapping_sub(_a1);
    let v8: u64 = v6.wrapping_mul(v7);
    let v9: u64 = 4294967296u64;
    let v10: u64 = v8.wrapping_add(v9);
    let v11: u64 = v8.wrapping_sub(_a5);
    let v12: u64 = v10.wrapping_add(v11);
    let v13: u64 = 4294967296u64;
    let v14: u64 = v12.wrapping_sub(v13);
    let v15: u64 = v12.wrapping_mul(_a2);
    let v16: u64 = v14.wrapping_add(v15);
    let v17: u64 = 127u64;
    let v18: u64 = v16.wrapping_sub(v17);
    let v19: u64 = v16.wrapping_add(_a4);
    let v20: u64 = v18.wrapping_add(v19);
    v20
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag30(_a0: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a0);
    let v1: u64 = 255u64;
    let v2: u64 = v0.wrapping_sub(v1);
    let v3: u64 = v0.wrapping_sub(_a0);
    let v4: u64 = v2.wrapping_add(v3);
    let v5: u64 = 4294967295u64;
    let v6: u64 = v4.wrapping_sub(v5);
    let v7: u64 = v4.wrapping_mul(_a0);
    let v8: u64 = v6.wrapping_add(v7);
    let v9: u64 = 0u64;
    let v10: u64 = v8.wrapping_sub(v9);
    let v11: u64 = v8.wrapping_sub(_a0);
    let v12: u64 = v10.wrapping_add(v11);
    v12
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag31(_a0: u64, _a1: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a1);
    let v1: u64 = 127u64;
    let v2: u64 = v0.wrapping_sub(v1);
    let v3: u64 = v0.wrapping_add(_a0);
    let v4: u64 = v2.wrapping_mul(v3);
    let v5: u64 = 18446744073709551615u64;
    let v6: u64 = v4.wrapping_mul(v5);
    let v7: u64 = v4.wrapping_add(_a0);
    let v8: u64 = v6.wrapping_mul(v7);
    let v9: u64 = 2147483647u64;
    let v10: u64 = v8.wrapping_mul(v9);
    let v11: u64 = v8.wrapping_sub(_a0);
    let v12: u64 = v10.wrapping_mul(v11);
    let v13: u64 = 18446744073709551615u64;
    let v14: u64 = v12.wrapping_add(v13);
    let v15: u64 = v12.wrapping_sub(_a0);
    let v16: u64 = v14.wrapping_add(v15);
    v16
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag32(_a0: u64, _a1: u64, _a2: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a2);
    let v1: u64 = 18446744073709551488u64;
    let v2: u64 = v0.wrapping_add(v1);
    let v3: u64 = v0.wrapping_add(_a2);
    let v4: u64 = v2.wrapping_mul(v3);
    let v5: u64 = 2147483648u64;
    let v6: u64 = v4.wrapping_add(v5);
    let v7: u64 = v4.wrapping_mul(_a0);
    let v8: u64 = v6.wrapping_sub(v7);
    let v9: u64 = 4294967295u64;
    let v10: u64 = v8.wrapping_add(v9);
    let v11: u64 = v8.wrapping_sub(_a1);
    let v12: u64 = v10.wrapping_add(v11);
    let v13: u64 = 0u64;
    let v14: u64 = v12.wrapping_add(v13);
    let v15: u64 = v12.wrapping_add(_a2);
    let v16: u64 = v14.wrapping_add(v15);
    let v17: u64 = 18446744073709551488u64;
    let v18: u64 = v16.wrapping_add(v17);
    let v19: u64 = v16.wrapping_add(_a0);
    let v20: u64 = v18.wrapping_add(v19);
    v20
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag33(_a0: u64, _a1: u64, _a2: u64, _a3: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a3);
    let v1: u64 = 1u64;
    let v2: u64 = v0.wrapping_add(v1);
    let v3: u64 = v0.wrapping_sub(_a3);
    let v4: u64 = v2.wrapping_sub(v3);
    let v5: u64 = 18446744073709551615u64;
    let v6: u64 = v4.wrapping_add(v5);
    let v7: u64 = v4.wrapping_add(_a3);
    let v8: u64 = v6.wrapping_add(v7);
    let v9: u64 = 128u64;
    let v10: u64 = v8.wrapping_sub(v9);
    let v11: u64 = v8.wrapping_sub(_a3);
    let v12: u64 = v10.wrapping_add(v11);
    v12
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag34(_a0: u64, _a1: u64, _a2: u64, _a3: u64, _a4: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a4);
    let v1: u64 = 127u64;
    let v2: u64 = v0.wrapping_sub(v1);
    let v3: u64 = v0.wrapping_add(_a2);
    let v4: u64 = v2.wrapping_mul(v3);
    let v5: u64 = 4294967295u64;
    let v6: u64 = v4.wrapping_add(v5);
    let v7: u64 = v4.wrapping_add(_a3);
    let v8: u64 = v6.wrapping_add(v7);
    let v9: u64 = 2147483647u64;
    let v10: u64 = v8.wrapping_sub(v9);
    let v11: u64 = v8.wrapping_mul(_a4);
    let v12: u64 = v10.wrapping_add(v11);
    let v13: u64 = 18446744073709551488u64;
    let v14: u64 = v12.wrapping_add(v13);
    let v15: u64 = v12.wrapping_sub(_a2);
    let v16: u64 = v14.wrapping_sub(v15);
    v16
}

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn dag35(_a0: u64, _a1: u64, _a2: u64, _a3: u64, _a4: u64, _a5: u64) -> u64 {
    let v0: u64 = _a0.wrapping_mul(_a5);
    let v1: u64 = 127u64;
    let v2: u64 = v0.wrapping_mul(v1);
    let v3: u64 = v0.wrapping_sub(_a4);
    let v4: u64 = v2.wrapping_sub(v3);
    let v5: u64 = 18446744073709551615u64;
    let v6: u64 = v4.wrapping_add(v5);
    let v7: u64 = v4.wrapping_sub(_a4);
    let v8: u64 = v6.wrapping_sub(v7);
    let v9: u64 = 18446744073709551488u64;
    let v10: u64 = v8.wrapping_add(v9);
    let v11: u64 = v8.wrapping_mul(_a0);
    let v12: u64 = v10.wrapping_sub(v11);
    let v13: u64 = 18446744073709551615u64;
    let v14: u64 = v12.wrapping_add(v13);
    let v15: u64 = v12.wrapping_sub(_a3);
    let v16: u64 = v14.wrapping_add(v15);
    let v17: u64 = 0u64;
    let v18: u64 = v16.wrapping_mul(v17);
    let v19: u64 = v16.wrapping_add(_a1);
    let v20: u64 = v18.wrapping_sub(v19);
    v20
}
