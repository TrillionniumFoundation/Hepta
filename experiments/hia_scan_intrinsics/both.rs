// Copyright 2026 TrillionniumFoundation
// SPDX-License-Identifier: Apache-2.0
#![no_std]
#![deny(unsafe_op_in_unsafe_fn)]

use core::arch::x86_64::*;

#[cfg(words = "1")]
const WORDS: usize = 1;
#[cfg(words = "2")]
const WORDS: usize = 2;
#[cfg(words = "4")]
const WORDS: usize = 4;

#[derive(Default)]
struct Counts {
    lf: u32,
    starts: u32,
}

impl Counts {
    #[inline]
    #[target_feature(enable = "avx512f,avx512bw,popcnt")]
    fn add(&mut self, block: __m512i, live: __mmask64) {
        // The continuation range 80..bf is exactly signed -128..-65.
        let a = _mm512_cmpeq_epi8_mask(block, _mm512_set1_epi8(10));
        let b = _mm512_cmpge_epi8_mask(block, _mm512_set1_epi8(-64));
        self.lf += _popcnt64((a & live) as i64) as u32;
        self.starts += _popcnt64((b & live) as i64) as u32;
    }

    #[inline]
    #[target_feature(enable = "avx512f,avx512bw,popcnt")]
    unsafe fn full(&mut self, p: *const u8) {
        // Each full block has at least 64 live bytes. No alignment required.
        self.add(unsafe { _mm512_loadu_si512(p.cast()) }, u64::MAX);
    }
}

/// # Safety
/// Accepted nonempty input must remain a readable immutable region of n
/// initialized bytes in one allocation. The build targets the local CPU.
#[no_mangle]
#[target_feature(enable = "avx512f,avx512bw,popcnt")]
pub unsafe extern "C" fn both(mut p: *const u8, mut n: usize) -> u64 {
    if n > 65535 { return 1u64 << 32; }
    if n == 0 { return 0; }
    if p.is_null() { return 2u64 << 32; }
    if p.addr().checked_add(n).is_none() { return 3u64 << 32; }

    let mut count = Counts::default();
    // p always points to the start of the n unconsumed bytes or one past
    // the allocation when exhausted. The tests bound every pointer offset.
    unsafe {
        if WORDS > 1 {
            while n >= WORDS * 64 {
                count.full(p);
                count.full(p.add(64));
                if WORDS == 4 {
                    count.full(p.add(128));
                    count.full(p.add(192));
                }
                p = p.add(64 * WORDS);
                n -= 64 * WORDS;
            }
        }
        while n >= 64 {
            count.full(p);
            p = p.add(64);
            n -= 64;
        }
        if n != 0 {
            let live = (1u64 << n) - 1;
            count.add(_mm512_maskz_loadu_epi8(live, p.cast()), live);
        }
    }
    u64::from(count.lf | (count.starts << 16))
}
