#![no_std]

// Match the one-MiB output reservation and the trusted canonical-wire contract.
#[inline(always)]
unsafe fn indent(dst: *mut u8, p: usize, depth: usize) -> usize {
    *dst.add(p) = b'\n';
    dst.add(p+1).write_bytes(b' ', 2*depth);
    p+1+2*depth
}

#[no_mangle]
pub unsafe extern "C" fn render(src: *const u8, n: usize, dst: *mut u8, cap: usize) -> usize {
    if n == 0 || n > 262144 || cap < 132 { return 0; }
    let limit = cap.min(1048576)-132;
    let (mut i, mut p, mut depth) = (0usize, 0usize, 0usize);
    let (mut quoted, mut escape) = (false, false);
    while i < n {
        if p > limit { return 0; }
        let b = *src.add(i);
        i += 1;
        if quoted {
            *dst.add(p) = b;
            p += 1;
            if escape { escape = false; }
            else if b == b'"' { quoted = false; }
            else if b == b'\\' { escape = true; }
            continue;
        }
        match b {
            b'"' => {
                quoted = true;
                *dst.add(p) = b;
                p += 1;
            }
            b'[' | b'{' => {
                if i == n || depth == 64 { return 0; }
                *dst.add(p) = b;
                p += 1;
                if *src.add(i) == b+2 {
                    *dst.add(p) = b+2;
                    p += 1;
                    i += 1;
                } else {
                    depth += 1;
                    p = indent(dst, p, depth);
                }
            }
            b']' | b'}' => {
                if depth == 0 { return 0; }
                depth -= 1;
                p = indent(dst, p, depth);
                *dst.add(p) = b;
                p += 1;
            }
            b',' => {
                *dst.add(p) = b;
                p = indent(dst, p+1, depth);
            }
            b':' => {
                *dst.add(p) = b;
                *dst.add(p+1) = b' ';
                p += 2;
            }
            _ => {
                *dst.add(p) = b;
                p += 1;
            }
        }
    }
    if depth != 0 || quoted { return 0; }
    *dst.add(p) = b'\n';
    p+1
}
