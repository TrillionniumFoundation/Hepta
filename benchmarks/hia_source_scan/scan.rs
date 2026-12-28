// The caller owns a readable, immutable byte slice during each nonempty call.
unsafe fn scan<const LF: bool>(data: *const u8, n: usize) -> u64 {
    if n > (1 << 20) { return 1u64 << 32; }
    if n == 0 { return 0; }
    if data.is_null() { return 2u64 << 32; }
    if (data as usize).checked_add(n).is_none() { return 3u64 << 32; }
    let bytes = unsafe { std::slice::from_raw_parts(data, n) };
    let mut total = 0u32;
    for &byte in bytes {
        total += (if LF { byte == 10 } else { (byte & 192) != 128 }) as u32;
    }
    total as u64
}

#[no_mangle]
pub unsafe extern "C" fn count_lf(data: *const u8, n: usize) -> u64 {
    unsafe { scan::<true>(data, n) }
}

#[no_mangle]
pub unsafe extern "C" fn count_starts(data: *const u8, n: usize) -> u64 {
    unsafe { scan::<false>(data, n) }
}
