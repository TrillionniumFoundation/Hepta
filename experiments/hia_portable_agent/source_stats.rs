#![no_std]
use core::arch::x86_64::*;

const MAX_BYTES: usize = 1 << 24;

#[inline(always)]
fn horizontal(c: u8) -> bool { c == 9 || c == 32 }

#[no_mangle]
pub unsafe extern "C" fn wc_direct(p: *const u8, n: usize) -> u64 {
    if n > MAX_BYTES { return 0; }
    let (mut lines, mut words, mut previous) = (0u64, 0u64, false);
    for i in 0..n {
        let c = *p.add(i);
        let word = !c.is_ascii_whitespace() && c != 11;
        lines += (c == 10) as u64;
        words += (word & !previous) as u64;
        previous = word;
    }
    (lines << 32) | words
}

#[no_mangle]
pub unsafe extern "C" fn lint_direct(p: *const u8, n: usize) -> u64 {
    if n > MAX_BYTES { return 0; }
    let (mut tabs, mut tails, mut previous) = (0u64, 0u64, false);
    for i in 0..n {
        let c = *p.add(i);
        tabs += (c == 9) as u64;
        tails += (((c == 10) | (c == 13)) & previous) as u64;
        previous = horizontal(c);
    }
    (tabs << 32) | (tails + previous as u64)
}

#[inline(always)]
unsafe fn vector_stats<const LINT: bool>(p: *const u8, n: usize) -> u64 {
    if n == 0 || n > MAX_BYTES { return 0; }
    let (mut carry, mut high) = (0u64, 0u64);
    let mut low = (LINT && horizontal(*p.add(n-1))) as u64;
    let tab = _mm512_set1_epi8(9);
    let lf = _mm512_set1_epi8(10);
    let space = _mm512_set1_epi8(32);
    let mut i = 0;
    while i < n {
        let rem = n-i;
        let active = if rem < 64 { (1u64 << rem)-1 } else { u64::MAX };
        let v = _mm512_maskz_loadu_epi8(active, p.add(i).cast());
        let lines = _mm512_cmpeq_epi8_mask(v, lf);
        let blanks = _mm512_cmpeq_epi8_mask(v, space);
        if LINT {
            let tabs = _mm512_cmpeq_epi8_mask(v, tab);
            let end = lines | _mm512_cmpeq_epi8_mask(v, _mm512_set1_epi8(13));
            let horizontal = tabs | blanks;
            high += tabs.count_ones() as u64;
            low += (end & ((horizontal << 1) | carry)).count_ones() as u64;
            carry = horizontal >> 63;
        } else {
            let controls = _mm512_cmple_epu8_mask(_mm512_sub_epi8(v, tab), _mm512_set1_epi8(4));
            let words = active & !(blanks | controls);
            high += lines.count_ones() as u64;
            low += (words & !((words << 1) | carry)).count_ones() as u64;
            carry = words >> 63;
        }
        i += 64;
    }
    (high << 32) | low
}

#[no_mangle]
pub unsafe extern "C" fn wc_vector(p: *const u8, n: usize) -> u64 {
    vector_stats::<false>(p, n)
}
#[no_mangle]
pub unsafe extern "C" fn lint_vector(p: *const u8, n: usize) -> u64 {
    vector_stats::<true>(p, n)
}
