#[no_mangle]
pub extern "C" fn affine(x: u8) -> u8 {
    x.wrapping_mul(3).wrapping_add(1)
}
