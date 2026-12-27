#![no_std]

#[no_mangle]
pub extern "C" fn calculate(x: u32, y: u32) -> u32 {
    x.min(y)
}
