#![no_std]

#[no_mangle]
pub extern "C" fn calculate(input: u64) -> u64 {
    let x = input as u8;
    #[cfg(offset)]
    let result = x.wrapping_add(7);
    #[cfg(affine)]
    let result = x.wrapping_mul(3).wrapping_add(1);
    #[cfg(mix)]
    let result = ((x.wrapping_add(7) ^ 165) & 191).wrapping_sub(19);
    result.into()
}
