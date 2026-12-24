#[unsafe(no_mangle)]
pub extern "C" fn edge_swap(mut a:u64, mut b:u64, mut n:u64)->u64 {
    while n!=0 { let t=a; a=b; b=t; n=n.wrapping_sub(1); }
    a.wrapping_mul(1000).wrapping_add(b)
}
