#![no_std]

#[no_mangle]
pub extern "C" fn affine(x: u64) -> u64 {
    (3 * (x & 255) + 1) & 255
}
