const LIMIT: usize = 1 << 20;

fn boundary(p: *const u8, n: usize, q: *mut u8, m: usize) -> u64 {
    let (a, b) = (p as usize, q as usize);
    if n > LIMIT { return 1 << 32; }
    if n != 0 && p.is_null() { return 2 << 32; }
    if a.checked_add(n).is_none() { return 3 << 32; }
    if m > LIMIT { return 1 << 32; }
    if m != 0 && q.is_null() { return 2 << 32; }
    if b.checked_add(m).is_none() { return 3 << 32; }
    if n != 0 && m != 0 && a < b+m && b < a+n { return 4 << 32; }
    0
}

// The caller supplies valid, disjoint input and output byte ranges.
#[no_mangle]
pub unsafe extern "C" fn histogram(p: *const u8, n: usize, q: *mut u8, m: usize, seed: u32) -> u64 {
    let status = boundary(p, n, q, m);
    if status != 0 { return status; }
    if m != 2048 || seed != 0 { return 8; }
    if n == 0 { return 0; }
    for &byte in std::slice::from_raw_parts(p, n) {
        let slot = q.add(8 * byte as usize).cast::<u64>();
        slot.write_unaligned(slot.read_unaligned().wrapping_add(1));
    }
    0
}

#[no_mangle]
pub unsafe extern "C" fn json_marks(p: *const u8, n: usize, q: *mut u8, m: usize, mut state: u32) -> u64 {
    let status = boundary(p, n, q, m);
    if status != 0 { return status; }
    if m != n || state > 2 { return 8; }
    if n == 0 { return state as u64; }
    let bytes = std::slice::from_raw_parts(p, n);
    let marks = std::slice::from_raw_parts_mut(q, m);
    for (&byte, result) in bytes.iter().zip(marks) {
        let (mark, next) = match (state, byte) {
            (2, _) => (0, 1),
            (1, b'"') => (2, 0),
            (1, b'\\') => (0, 2),
            (1, _) => (0, 1),
            (_, b'"') => (1, 1),
            (_, b'{' | b'}' | b'[' | b']' | b':' | b',') => (byte, 0),
            _ => (0, 0),
        };
        *result = mark;
        state = next;
    }
    state as u64
}
