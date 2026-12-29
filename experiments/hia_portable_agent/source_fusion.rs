#![no_std]
use core::arch::x86_64::*;

const MAX_BYTES: usize = 1 << 24;

#[inline(always)]
fn horizontal(c: u8) -> bool { c == 9 || c == 32 }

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

#[repr(C)]
pub struct Stats {
    pub wc: u64,
    pub lint: u64,
}

#[no_mangle]
pub unsafe extern "C" fn paired(p: *const u8, n: usize) -> Stats {
    Stats { wc: vector_stats::<false>(p, n), lint: vector_stats::<true>(p, n) }
}

#[no_mangle]
pub unsafe extern "C" fn fused(p: *const u8, n: usize) -> Stats {
    if n == 0 || n > MAX_BYTES {
        return Stats { wc: 0, lint: 0 };
    }
    let (mut last_word, mut last_blank) = (0u64, 0u64);
    let (mut breaks, mut words, mut tabs) = (0u64, 0u64, 0u64);
    let mut tails = horizontal(*p.add(n-1)) as u64;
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
        let controls = _mm512_cmple_epu8_mask(_mm512_sub_epi8(v, tab), _mm512_set1_epi8(4));
        let word = active & !(blanks | controls);
        let tab_mask = _mm512_cmpeq_epi8_mask(v, tab);
        let end = lines | _mm512_cmpeq_epi8_mask(v, _mm512_set1_epi8(13));
        let blank = tab_mask | blanks;
        breaks += lines.count_ones() as u64;
        words += (word & !((word << 1) | last_word)).count_ones() as u64;
        tabs += tab_mask.count_ones() as u64;
        tails += (end & ((blank << 1) | last_blank)).count_ones() as u64;
        last_word = word >> 63;
        last_blank = blank >> 63;
        i += 64;
    }
    Stats { wc: (breaks << 32) | words, lint: (tabs << 32) | tails }
}
