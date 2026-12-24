use core::arch::asm;
use std::cmp::Ordering;
#[inline(always)] fn class(x:u64)->u32{match f64::from_bits(x).classify(){std::num::FpCategory::Zero=>0,std::num::FpCategory::Subnormal=>1,std::num::FpCategory::Normal=>2,std::num::FpCategory::Infinite=>3,std::num::FpCategory::Nan=>4}}
#[inline(always)] fn order(a:u64,b:u64)->u32{match f64::from_bits(a).partial_cmp(&f64::from_bits(b)){Some(Ordering::Less)=>0,Some(Ordering::Equal)=>1,Some(Ordering::Greater)=>2,None=>3}}
#[inline(always)] fn scoped<const ORDER:bool>(mut a:u64,mut b:u64)->u32{
 let mut old=0u32;let private=0x1f80u32;
 unsafe{asm!("stmxcsr [{}]",in(reg)&mut old,options(nostack,preserves_flags));asm!("ldmxcsr [{}]",in(reg)&private,options(nostack,preserves_flags));asm!("/* exact inputs {0} {1} */",inout(reg)a,inout(reg)b,options(nostack,preserves_flags));}
 let result=if ORDER{order(a,b)}else{class(a)};
 unsafe{asm!("/* exact result {0:e} */",in(reg)result,options(nostack,preserves_flags));asm!("ldmxcsr [{}]",in(reg)&old,options(nostack,preserves_flags));}
 result
}
#[unsafe(no_mangle)]pub extern "C" fn ref_classify(a:u64)->u32{class(a)}
#[unsafe(no_mangle)]pub extern "C" fn ref_partial_order(a:u64,b:u64)->u32{order(a,b)}
#[unsafe(no_mangle)]pub extern "C" fn scope_classify(a:u64)->u32{scoped::<false>(a,0)}
#[unsafe(no_mangle)]pub extern "C" fn scope_partial_order(a:u64,b:u64)->u32{scoped::<true>(a,b)}
