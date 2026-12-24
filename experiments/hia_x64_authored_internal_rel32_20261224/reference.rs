#![no_std]
#[cfg(factor128)] const FACTOR:u64=128;
#[cfg(not(factor128))] const FACTOR:u64=17;
#[inline(never)] fn helper(a:u64,b:u64)->u64{a.wrapping_mul(FACTOR).wrapping_add(b)}
#[no_mangle] pub extern "C" fn outer(a:u64,b:u64,n:u64)->u64{helper(helper(a,b),n)}
