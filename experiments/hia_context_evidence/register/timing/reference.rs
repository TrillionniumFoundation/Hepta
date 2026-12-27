//! Two independent SysV x86-64 selection strategies over unsigned scalar costs.
#![no_std]

#[inline(always)]
fn checked_score(base: u64, charge: u64) -> u64 {
    if base == 0 { u64::MAX } else { base.checked_add(charge).unwrap_or(u64::MAX) }
}

#[no_mangle]
#[inline(never)]
pub extern "C" fn rust_checked(d: u64, p: u64, l: u64, pc: u64, lc: u64, gain: u64) -> u64 {
    if d == u64::MAX || gain == 0 || gain >= d { return 0; }
    let ceiling = d - gain;
    let a = checked_score(p, pc);
    let b = checked_score(l, lc);
    if a < b && a <= ceiling { 1 } else if b < a && b <= ceiling { 2 } else { 0 }
}

#[inline(always)]
fn mask(condition: bool) -> u64 {
    0_u64.wrapping_sub(condition as u64)
}

#[no_mangle]
#[inline(never)]
pub extern "C" fn rust_mask(d: u64, p: u64, l: u64, pc: u64, lc: u64, gain: u64) -> u64 {
    let remaining = d.wrapping_sub(gain);
    let limit = remaining & mask((d < u64::MAX) & (remaining < d));
    let a = p.wrapping_add(pc);
    let b = l.wrapping_add(lc);
    let x = a | mask(a <= pc);
    let y = b | mask(b <= lc);
    (((x < y) & (x <= limit)) as u64) | ((((y < x) & (y <= limit)) as u64) << 1)
}
