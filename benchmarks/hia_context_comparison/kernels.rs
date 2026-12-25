#[no_mangle]
pub extern "C" fn add7(x: u64) -> u64 {
    x.wrapping_add(7)
}

#[no_mangle]
pub extern "C" fn quadratic(x: u64) -> u64 {
    x.wrapping_mul(x).wrapping_add(7)
}

#[no_mangle]
pub extern "C" fn iterate(mut x: u64) -> u64 {
    for _ in 0..32 {
        x = x.wrapping_mul(x).wrapping_add(7);
    }
    x
}
