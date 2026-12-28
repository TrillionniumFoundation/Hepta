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
    let inc = |byte: u8| {
        let slot = q.add(8 * byte as usize).cast::<u64>();
        slot.write_unaligned(slot.read_unaligned().wrapping_add(1));
    };
    let mut chunks = std::slice::from_raw_parts(p,n).chunks_exact(8);
    for bytes in &mut chunks {
        inc(bytes[0]); inc(bytes[1]); inc(bytes[2]); inc(bytes[3]);
        inc(bytes[4]); inc(bytes[5]); inc(bytes[6]); inc(bytes[7]);
    }
    for &byte in chunks.remainder() { inc(byte); }
    0
}

const fn transitions() -> [[u16; 4]; 256] {
    let mut v = [[0u16; 4]; 256];
    let mut b = 0;
    while b < 256 {
        v[b][0] = match b {
            34 => 257,
            123 | 125 | 91 | 93 | 58 | 44 => b as u16,
            _ => 0,
        };
        v[b][1] = match b { 34 => 2, 92 => 512, _ => 256 };
        v[b][2] = 256;
        b += 1;
    }
    v
}
static STEPS: [[u16; 4]; 256] = transitions();

#[no_mangle]
pub unsafe extern "C" fn json_marks(p: *const u8, n: usize, q: *mut u8, m: usize, mut state: u32) -> u64 {
    let status = boundary(p, n, q, m);
    if status != 0 { return status; }
    if m != n || state > 2 { return 8; }
    if n == 0 { return state as u64; }
    let bytes = std::slice::from_raw_parts(p, n);
    let marks = std::slice::from_raw_parts_mut(q, m);
    for (&byte, result) in bytes.iter().zip(marks) {
        // Initial state and all table successors are in 0..=2.
        let x = *STEPS[byte as usize].get_unchecked(state as usize);
        *result = x as u8;
        state = (x >> 8) as u32;
    }
    state as u64
}
