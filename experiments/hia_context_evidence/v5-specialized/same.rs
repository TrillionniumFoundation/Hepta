#![no_std]

#[no_mangle]
pub extern "C" fn rustfast_choose(value: u64, flag: u64) -> u64 {
    let step = (value as u32).wrapping_add(1);
    u64::from(if flag & 1 != 0 {step} else {step.wrapping_add(step)})
}

#[no_mangle]
pub extern "C" fn rustfast_fold(value: u64) -> u64 {
    let n = u64::from(value as u32);
    let half = (n * (n + 1)) >> 1;
    half.min(u64::from(u32::MAX))
}
