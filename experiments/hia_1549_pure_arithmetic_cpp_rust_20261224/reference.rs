#![no_std]
#[unsafe(no_mangle)]
pub extern "C" fn sum_2(a:u64,b:u64)->u64{a.wrapping_add(b)}
#[unsafe(no_mangle)]
pub extern "C" fn sum_8(a:u64,b:u64,c:u64,d:u64,e:u64,f:u64,g:u64,h:u64)->u64{
    a.wrapping_add(b).wrapping_add(c).wrapping_add(d).wrapping_add(e).wrapping_add(f).wrapping_add(g).wrapping_add(h)
}
#[unsafe(no_mangle)]
pub extern "C" fn affine17(a:u64,b:u64)->u64{a.wrapping_mul(17).wrapping_add(b)}
#[unsafe(no_mangle)]
pub extern "C" fn branch_mix(a:u64,b:u64)->u64{if a<b {a.wrapping_add(b)} else {a.wrapping_sub(b)}}
#[unsafe(no_mangle)]
pub extern "C" fn edge_swap(mut a:u64,mut b:u64,mut n:u64)->u64{
    while n!=0 {let t=a;a=b;b=t;n=n.wrapping_sub(1);}
    a.wrapping_mul(1000).wrapping_add(b)
}
