#[unsafe(no_mangle)]
pub extern "C" fn edge_swap(mut a:u64, mut b:u64, n:u64)->u64 {
    if n&1!=0 { let t=a; a=b; b=t; }
    a.wrapping_mul(1000).wrapping_add(b)
}
