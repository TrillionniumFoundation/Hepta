use core::arch::asm;
const NAN:u64=0x7ff8_0000_0000_0000;
#[inline(always)] fn canon(x:f64)->f64 {if x.is_nan(){f64::from_bits(NAN)}else{x}}
#[unsafe(no_mangle)]
pub extern "C" fn binary64_mixed_bits(a:u64,b:u64,c:u64)->u64 {
 let mut old=0u32;let private=0x1f80u32;
 unsafe{asm!("stmxcsr [{}]",in(reg)&mut old,options(nostack,preserves_flags));asm!("ldmxcsr [{}]",in(reg)&private,options(nostack,preserves_flags));}
 let (a,b,c)=(f64::from_bits(a),f64::from_bits(b),f64::from_bits(c));
 let p=canon(a*b);let s=canon(p+c);let d=canon(s-a);let q=canon(d/b);
 let result=canon(f64::from_bits(q.to_bits()&0x7fff_ffff_ffff_ffff).sqrt()).to_bits();
 unsafe{asm!("/* exact computed result {0} */",in(reg)result,options(nostack,preserves_flags));asm!("ldmxcsr [{}]",in(reg)&old,options(nostack,preserves_flags));}
 result
}
