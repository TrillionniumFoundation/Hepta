#![no_std]
use core::arch::x86_64::*;

#[inline(always)]
unsafe fn classify<const VECTOR: bool>(p: *const u8) -> u8 {
    let marker = p.cast::<u64>().read_unaligned();
    if marker != u64::from_le_bytes(*b"hia-asm.") {
        return if *p > b'#' { 3 } else { 0 };
    }
    let version = *p.add(9);
    if *p.add(8) != b'v' || *p.add(10) != b' ' || version.wrapping_sub(b'1') > 1 {
        return 0;
    }
    if VECTOR {
        let v = _mm512_loadu_si512(p.cast());
        let lines = _mm512_cmpeq_epi8_mask(v, _mm512_set1_epi8(10));
        let high = _mm512_movepi8_mask(v);
        if lines.trailing_zeros() < high.trailing_zeros() { version - b'0' } else { 0 }
    } else {
        for j in 11..64 {
            let c = *p.add(j);
            if c == b'\n' { return version - b'0'; }
            if c >= 128 { break; }
        }
        0
    }
}

#[inline(always)]
unsafe fn batch<const VECTOR: bool>(p: *const u8, n: usize, out: *mut u8) -> usize {
    if n > 4096 { return 0; }
    for i in 0..n { *out.add(i) = classify::<VECTOR>(p.add(64*i)); }
    n
}

#[no_mangle]
pub unsafe extern "C" fn direct(p: *const u8, n: usize, out: *mut u8) -> usize {
    batch::<false>(p,n,out)
}

#[no_mangle]
pub unsafe extern "C" fn vector(p: *const u8, n: usize, out: *mut u8) -> usize {
    batch::<true>(p,n,out)
}
