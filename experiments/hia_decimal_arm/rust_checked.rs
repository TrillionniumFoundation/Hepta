#![no_std]
include!("rust_common.rs");
#[no_mangle]
pub unsafe extern "C" fn rust_checked(p:*const u8,n:usize,s:*const u8,size:usize,d:*mut u8,cap:usize) -> u64 {
    convert::<true>(p,n,s,size,d,cap)
}
