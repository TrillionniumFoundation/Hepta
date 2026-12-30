#![no_std]
// The caller keeps a valid shared slice alive during the whole call.
#[no_mangle]
pub unsafe extern "C" fn both(p: *const u8, n: usize) -> u64 {
    if n > 65535 { return 1u64 << 32; }
    if n == 0 { return 0; }
    if p.is_null() { return 2u64 << 32; }
    if (p as usize).checked_add(n).is_none() { return 3u64 << 32; }
    let bytes = unsafe { core::slice::from_raw_parts(p, n) };
    let (mut lf, mut head) = (0u32, 0u32);
    for &b in bytes {
        lf += (b == 10) as u32;
        head += ((b & 192) != 128) as u32;
    }
    u64::from(lf + (head << 16))
}
