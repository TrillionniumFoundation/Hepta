#![no_std]

#[no_mangle]
pub extern "C" fn rust_choose(input: u64, flag: u64) -> u64 {
    let x = input as u32;
    let answer = if flag & 1 != 0 {
        x.wrapping_add(1)
    } else {
        x.wrapping_add(x).wrapping_add(2)
    };
    u64::from(answer)
}

#[no_mangle]
pub extern "C" fn rust_fold(input: u64) -> u64 {
    let mut k = input as u32;
    let mut total = 0_u32;
    while k != 0 {
        let next = total.wrapping_add(k);
        total = if total < next { next } else { total };
        k -= 1;
    }
    u64::from(total)
}
