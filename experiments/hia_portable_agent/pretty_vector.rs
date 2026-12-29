#![no_std]
use core::arch::x86_64::*;

#[inline(always)]
unsafe fn newline(dst: *mut u8, mut p: usize, indent: u32) -> usize {
    *dst.add(p) = b'\n';
    p += 1;
    let spaces = _mm512_set1_epi8(32);
    _mm512_mask_storeu_epi8(dst.add(p).cast(), _bzhi_u64(!0, indent), spaces);
    if indent > 64 {
        _mm512_mask_storeu_epi8(dst.add(p+64).cast(), _bzhi_u64(!0, indent-64), spaces);
    }
    p + indent as usize
}

// The caller provides disjoint arrays and freshly admitted canonical Core data.
#[no_mangle]
pub unsafe extern "C" fn render(src: *const u8, n: usize, dst: *mut u8, cap: usize) -> usize {
    if n == 0 || n > 262144 || cap < 132 { return 0; }
    let limit = cap.min(1048576)-132;
    let (mut i, mut p, mut indent) = (0usize, 0usize, 0u32);
    let quote = _mm_set1_epi8(34);
    let slash = _mm_set1_epi8(92);
    while i < n {
        if p > limit { return 0; }
        let mut b = *src.add(i);
        i += 1;
        *dst.add(p) = b;
        p += 1;
        if b == b'"' {
            loop {
                if i+16 <= n && p+15 <= limit {
                    let x = _mm_loadu_si128(src.add(i).cast());
                    let mask = _mm_cmpeq_epi8_mask(x, quote) | _mm_cmpeq_epi8_mask(x, slash);
                    if mask == 0 {
                        _mm_storeu_si128(dst.add(p).cast(), x);
                        i += 16;
                        p += 16;
                        continue;
                    }
                    let k = 1+_tzcnt_u32(mask as u32);
                    _mm_mask_storeu_epi8(dst.add(p).cast(), _bzhi_u32(!0, k) as u16, x);
                    i += k as usize;
                    p += k as usize;
                    b = *src.add(i-1);
                } else {
                    if i == n || p > limit { return 0; }
                    b = *src.add(i);
                    i += 1;
                    *dst.add(p) = b;
                    p += 1;
                }
                if b == b'"' { break; }
                if b == b'\\' {
                    if i == n || p > limit { return 0; }
                    *dst.add(p) = *src.add(i);
                    p += 1;
                    i += 1;
                }
            }
        } else if b == b':' {
            *dst.add(p) = b' ';
            p += 1;
        } else if b == b',' {
            p = newline(dst, p, indent);
        } else if (b|32) == b'{' {
            if i == n || indent == 128 { return 0; }
            if *src.add(i) == b+2 {
                *dst.add(p) = b+2;
                p += 1;
                i += 1;
            } else {
                indent += 2;
                p = newline(dst, p, indent);
            }
        } else if (b|32) == b'}' {
            if indent == 0 { return 0; }
            indent -= 2;
            p = newline(dst, p-1, indent);
            *dst.add(p) = b;
            p += 1;
        }
    }
    if indent != 0 { return 0; }
    *dst.add(p) = b'\n';
    p+1
}
