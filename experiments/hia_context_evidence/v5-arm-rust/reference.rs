#![no_std]
#![allow(dead_code)]
// Matched integer rules. Compile one public entry per object with no LTO.
const SIGN: u64 = 1 << 63;
const INF: u64 = 0x7ff << 52;
fn finite(x: u64) -> bool { (x & (SIGN - 1)) < INF }

#[cfg(part0)]
#[no_mangle]
#[inline(never)]
pub extern "C" fn rust_wsp_quality_gate(m: u64, r: u64, c: u64, j: u64, minimum: u64, scope: u64) -> u64 {
    let ok = finite(m) & finite(r) & finite(c) & finite(j) & finite(minimum);
    (!ok) as u64 | (((m > SIGN) as u64) << 1) | (((r > SIGN) as u64) << 2)
        | (((c > SIGN) as u64) << 3) | ((((j >= SIGN) | (j <= minimum)) as u64) << 4)
        | (((minimum >= SIGN) as u64) << 5) | (((scope != 2) as u64) << 6)
}

#[cfg(part1)]
#[no_mangle]
#[inline(never)]
pub extern "C" fn rust_wsp_clock_select(parent: u64, candidate: u64, tick: u64, want: u64) -> u64 {
    if (tick == want) & (tick < 7) { candidate } else { parent }
}

#[cfg(part2)]
#[no_mangle]
#[inline(never)]
pub extern "C" fn rust_wsp_local_fosd_select(a: u64, b: u64, cdf: u64, mean: u64, scope: u64) -> u64 {
    let allow = (a.wrapping_sub(1) < 3) & ((b == 0) | (b.wrapping_sub(4) < 2))
        & ((cdf < INF) | (cdf == SIGN)) & (mean.wrapping_sub(1) < INF - 1) & (scope == 1);
    if allow { b } else { a }
}

#[cfg(part3)]
#[no_mangle]
#[inline(never)]
pub extern "C" fn rust_weighted(x: u64, gain: u64, bias: u64, charge: u64) -> u64 {
    x.wrapping_mul(gain).wrapping_add(bias).wrapping_sub(charge)
}

#[cfg(part4)]
#[no_mangle]
#[inline(never)]
pub extern "C" fn rust_merge_bits(a: u64, b: u64, mask: u64) -> u64 { (a & mask) | b }
