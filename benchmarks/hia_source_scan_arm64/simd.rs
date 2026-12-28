// The caller provides an immutable readable slice, as in scan.rs.
use std::arch::aarch64::*;

unsafe fn scan<const LF: bool>(mut data: *const u8, mut n: usize) -> u64 {
    if n > (1 << 20) { return 1u64 << 32; }
    if n == 0 { return 0; }
    if data.is_null() { return 2u64 << 32; }
    if (data as usize).checked_add(n).is_none() { return 3u64 << 32; }
    let mut count = 0u32;
    while n >= 128 {
        let mut bins = [vdupq_n_u8(0); 8];
        let blocks = (n / 128).min(255);
        for _ in 0..blocks {
            for (j, bin) in bins.iter_mut().enumerate() {
                let x = vld1q_u8(data.add(16*j));
                let hit = if LF { vceqq_u8(x, vdupq_n_u8(10)) }
                          else { vcgtq_s8(vreinterpretq_s8_u8(x), vdupq_n_s8(-65)) };
                *bin = vsubq_u8(*bin, hit);
            }
            data = data.add(128);
        }
        n -= blocks * 128;
        for bin in bins { count += vaddlvq_u8(bin) as u32; }
    }
    for &byte in std::slice::from_raw_parts(data, n) {
        count += (if LF { byte == 10 } else { (byte & 192) != 128 }) as u32;
    }
    count as u64
}

#[no_mangle]
pub unsafe extern "C" fn count_lf(data: *const u8, n: usize) -> u64 {
    scan::<true>(data, n)
}
#[no_mangle]
pub unsafe extern "C" fn count_starts(data: *const u8, n: usize) -> u64 {
    scan::<false>(data, n)
}
