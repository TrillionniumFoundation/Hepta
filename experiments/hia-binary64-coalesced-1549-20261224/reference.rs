// Ordinary hardware binary64 mixed workload with the same raw ABI and
// canonical positive qNaN after every operation, no fast math.
const NAN:u64=0x7ff8_0000_0000_0000;
#[inline(always)] fn canon(x:f64)->f64 {
    if x.is_nan() { f64::from_bits(NAN) } else {x}
}
#[unsafe(no_mangle)]
pub extern "C" fn binary64_mixed_bits(a:u64,b:u64,c:u64)->u64 {
    let (a,b,c)=(f64::from_bits(a),f64::from_bits(b),f64::from_bits(c));
    let p=canon(a*b);
    let s=canon(p+c);
    let d=canon(s-a);
    let q=canon(d/b);
    canon(f64::from_bits(q.to_bits() & 0x7fff_ffff_ffff_ffff).sqrt()).to_bits()
}
