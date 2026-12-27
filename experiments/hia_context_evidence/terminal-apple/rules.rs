#![no_std]
const SIGN: u64 = 1 << 63;
const ONE: u64 = 0x3ff0000000000000;
const HALF: u64 = 0x3fe0000000000000;

#[no_mangle]
pub extern "C" fn rust_rule(action: u64, bits: u64) -> u64 {
    if action > 5 { return 7; }
    if bits > ONE && bits != SIGN { return 6; }
    if action < 4 { return action; }
    if bits > HALF && bits <= ONE { 5 } else { 4 }
}

#[inline]
fn pick(condition: bool, yes: u64, no: u64) -> u64 {
    let mask = 0u64.wrapping_sub(condition as u64);
    (yes & mask) | (no & !mask)
}

#[no_mangle]
pub extern "C" fn rust_select(action: u64, bits: u64) -> u64 {
    let p = pick(bits == SIGN, 0, bits);
    let terminal = 4 + (p > HALF) as u64;
    let chosen = pick(action < 4, action, terminal);
    pick(action > 5, 7, pick(p > ONE, 6, chosen))
}
