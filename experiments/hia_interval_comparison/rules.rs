#![no_std]
const SIGN: u64 = 1 << 63;
const ONE: u64 = 0x3ff0000000000000;
const HALF: u64 = 0x3fe0000000000000;

#[no_mangle]
pub extern "C" fn rust_rule(a: u64, mut l: u64, mut u: u64) -> u64 {
    if a > 5 { return 7; }
    if l == SIGN { l = 0; }
    if u == SIGN { u = 0; }
    if l > ONE || u > ONE { return 6; }
    if l > u { return 8; }
    if a < 4 { return a; }
    if l > HALF { 5 } else if u < HALF { 4 } else { a }
}

#[inline]
fn pick(condition: bool, yes: u64, no: u64) -> u64 {
    let mask = 0u64.wrapping_sub(condition as u64);
    (yes & mask) | (no & !mask)
}

#[no_mangle]
pub extern "C" fn rust_select(a: u64, l: u64, u: u64) -> u64 {
    let l = pick(l == SIGN, 0, l);
    let u = pick(u == SIGN, 0, u);
    let t = pick(l > HALF, 5, pick(u < HALF, 4, a));
    let p = pick(a < 4, a, t);
    let q = pick(l > u, 8, p);
    pick(a > 5, 7, pick((l > ONE) | (u > ONE), 6, q))
}
