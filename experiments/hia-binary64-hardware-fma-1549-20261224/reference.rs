use core::arch::asm;
#[inline(always)] fn val(a:u64,b:u64,c:u64)->u64{
 let v=f64::from_bits(a).mul_add(f64::from_bits(b),f64::from_bits(c));if v.is_nan(){0x7ff8000000000000}else{v.to_bits()}
}
#[unsafe(no_mangle)]pub extern "C" fn fma_ref(a:u64,b:u64,c:u64)->u64{val(a,b,c)}
#[unsafe(no_mangle)]pub extern "C" fn fma_scoped(mut a:u64,mut b:u64,mut c:u64)->u64{
 let mut old=0u32;let private=0x1f80u32;
 unsafe{asm!("stmxcsr [{}]",in(reg)&mut old,options(nostack,preserves_flags));asm!("ldmxcsr [{}]",in(reg)&private,options(nostack,preserves_flags));asm!("/* exact inputs {0} {1} {2} */",inout(reg)a,inout(reg)b,inout(reg)c,options(nostack,preserves_flags));}
 let v=val(a,b,c);unsafe{asm!("/* exact result {0} */",in(reg)v,options(nostack,preserves_flags));asm!("ldmxcsr [{}]",in(reg)&old,options(nostack,preserves_flags));}v
}
