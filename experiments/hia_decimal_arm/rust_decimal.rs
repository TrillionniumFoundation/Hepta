#![no_std]
include!("rust_common.rs");
#[no_mangle]
pub unsafe extern "C" fn rust_decimal(p:*const u8,n:usize,s:*const u8,size:usize,d:*mut u8,cap:usize) -> u64 {
    convert::<false>(p,n,s,size,d,cap)
}
