#[no_mangle] pub extern "C" fn affine3(x:u64,y:u64)->u64 { x.wrapping_mul(3).wrapping_add(y) }
#[no_mangle] pub extern "C" fn affine5(x:u64,y:u64)->u64 { x.wrapping_mul(5).wrapping_add(y) }
#[no_mangle] pub extern "C" fn affine10(x:u64,y:u64)->u64 { x.wrapping_mul(10).wrapping_add(y) }
#[no_mangle] pub extern "C" fn affine17(x:u64,y:u64)->u64 { x.wrapping_mul(17).wrapping_add(y) }
#[no_mangle] pub extern "C" fn affine63(x:u64,y:u64)->u64 { x.wrapping_mul(63).wrapping_add(y) }
#[no_mangle] pub extern "C" fn affine65537(x:u64,y:u64)->u64 { x.wrapping_mul(65537).wrapping_add(y) }
