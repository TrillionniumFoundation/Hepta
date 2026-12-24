use core::arch::asm;
use core::arch::x86_64::*;
#[inline(always)]fn canon(x:u32)->u32{if x&0x7fffffff>0x7f800000{0x7fc00000}else{x}}
#[inline(always)]fn val(a:u64,b:u64,c:u64)->u64{
 let v=unsafe{let av=_mm_castsi128_ps(_mm_cvtsi64_si128(a as i64));let bv=_mm_castsi128_ps(_mm_cvtsi64_si128(b as i64));let cv=_mm_castsi128_ps(_mm_cvtsi64_si128(c as i64));_mm_cvtsi128_si64(_mm_castps_si128(_mm_fmadd_ps(av,bv,cv))) as u64};
 canon(v as u32) as u64|((canon((v>>32) as u32) as u64)<<32)
}
#[unsafe(no_mangle)]pub extern "C" fn fma_ref(a:u64,b:u64,c:u64)->u64{val(a,b,c)}
#[unsafe(no_mangle)]pub extern "C" fn fma_scoped(mut a:u64,mut b:u64,mut c:u64)->u64{
 let mut old=0u32;let private=0x1f80u32;unsafe{asm!("stmxcsr [{}]",in(reg)&mut old,options(nostack,preserves_flags));asm!("ldmxcsr [{}]",in(reg)&private,options(nostack,preserves_flags));asm!("/* exact inputs {0} {1} {2} */",inout(reg)a,inout(reg)b,inout(reg)c,options(nostack,preserves_flags));}
 let v=val(a,b,c);unsafe{asm!("/* exact result {0} */",in(reg)v,options(nostack,preserves_flags));asm!("ldmxcsr [{}]",in(reg)&old,options(nostack,preserves_flags));}v
}
