#![no_std]
#[no_mangle]
pub extern "C" fn mixed(raw_x:u64, raw_y:u64, z:u64)->u64 {
    let x=raw_x as u8; let y=raw_y as u32;
    let x32=x as u32; let sum=y.wrapping_add(x32);
    #[cfg(cond_ge)] let condition=x32>=y;
    #[cfg(not(cond_ge))] let condition=x32<y;
    z.wrapping_add(if condition {sum as u64} else {x as u64})
}
