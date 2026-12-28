// The caller owns a readable immutable byte slice during the call.
use std::arch::x86_64::*;

unsafe fn scan<const LF: bool>(mut p: *const u8, mut n: usize) -> u64 {
    if n > (1 << 20) { return 1u64 << 32; }
    if n == 0 { return 0; }
    if p.is_null() { return 2u64 << 32; }
    if (p as usize).checked_add(n).is_none() { return 3u64 << 32; }
    let mut count = 0u32;
    while n >= 128 {
        #[cfg(target_feature = "avx512bw")]
        {
            let tag = _mm512_set1_epi8(if LF { 10 } else { -65 });
            for j in 0..2 {
                let x = _mm512_loadu_si512(p.add(j*64).cast());
                let hit = if LF { _mm512_cmpeq_epi8_mask(x, tag) } else { _mm512_cmpgt_epi8_mask(x, tag) };
                count += hit.count_ones();
            }
            p = p.add(128);
            n -= 128;
        }
        #[cfg(all(target_feature = "avx2", not(target_feature = "avx512bw")))]
        {
            let mut bins = [_mm256_setzero_si256(); 4];
            let tag = _mm256_set1_epi8(if LF { 10 } else { -65 });
            let blocks = (n / 128).min(255);
            for _ in 0..blocks {
                for (j, bin) in bins.iter_mut().enumerate() {
                    let x = _mm256_loadu_si256(p.add(j*32).cast());
                    let hit = if LF { _mm256_cmpeq_epi8(x, tag) } else { _mm256_cmpgt_epi8(x, tag) };
                    *bin = _mm256_sub_epi8(*bin, hit);
                }
                p = p.add(128);
            }
            let mut sum = _mm256_setzero_si256();
            for v in bins { sum = _mm256_add_epi64(sum, _mm256_sad_epu8(v, _mm256_setzero_si256())); }
            let mut lanes = [0u64; 4];
            _mm256_storeu_si256(lanes.as_mut_ptr().cast(), sum);
            count += lanes.iter().sum::<u64>() as u32;
            n -= blocks * 128;
        }
        #[cfg(not(target_feature = "avx2"))]
        {
            let mut bins = [_mm_setzero_si128(); 4];
            let tag = _mm_set1_epi8(if LF { 10 } else { -65 });
            let blocks = (n / 128).min(127);
            for _ in 0..blocks {
                for j in 0..8 {
                    let x = _mm_loadu_si128(p.add(j*16).cast());
                    let hit = if LF { _mm_cmpeq_epi8(x, tag) } else { _mm_cmpgt_epi8(x, tag) };
                    bins[j % 4] = _mm_sub_epi8(bins[j % 4], hit);
                }
                p = p.add(128);
            }
            let mut sum = _mm_setzero_si128();
            for v in bins { sum = _mm_add_epi64(sum, _mm_sad_epu8(v, _mm_setzero_si128())); }
            let mut lanes = [0u64; 2];
            _mm_storeu_si128(lanes.as_mut_ptr().cast(), sum);
            count += lanes.iter().sum::<u64>() as u32;
            n -= blocks * 128;
        }
    }
    for &x in std::slice::from_raw_parts(p, n) {
        count += (if LF { x == 10 } else { (x & 192) != 128 }) as u32;
    }
    count as u64
}

#[no_mangle]
pub unsafe extern "C" fn count_lf(p: *const u8, n: usize) -> u64 { scan::<true>(p, n) }
#[no_mangle]
pub unsafe extern "C" fn count_starts(p: *const u8, n: usize) -> u64 { scan::<false>(p, n) }
