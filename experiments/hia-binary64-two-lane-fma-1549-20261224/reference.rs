use core::arch::asm;
use core::arch::x86_64::*;
#[repr(C)]pub struct Pair{pub lo:u64,pub hi:u64}
#[inline(always)]fn canon(x:u64)->u64{if (x&0x7fff_ffff_ffff_ffff)>0x7ff0_0000_0000_0000{0x7ff8_0000_0000_0000}else{x}}
#[inline(always)]fn val(a:u64,b:u64,c:u64,d:u64,e:u64,f:u64)->Pair{
 let v=unsafe{
  let av=_mm_castsi128_pd(_mm_set_epi64x(d as i64,a as i64));
  let bv=_mm_castsi128_pd(_mm_set_epi64x(e as i64,b as i64));
  let cv=_mm_castsi128_pd(_mm_set_epi64x(f as i64,c as i64));
  core::mem::transmute::<__m128d,[u64;2]>(_mm_fmadd_pd(av,bv,cv))
 };
 Pair{lo:canon(v[0]),hi:canon(v[1])}
}
#[unsafe(no_mangle)]pub extern "C" fn pair_ref(a:u64,b:u64,c:u64,d:u64,e:u64,f:u64)->Pair{val(a,b,c,d,e,f)}
#[unsafe(no_mangle)]pub extern "C" fn pair_scoped(mut a:u64,mut b:u64,mut c:u64,mut d:u64,mut e:u64,mut f:u64)->Pair{
 let mut old=0u32;let private=0x1f80u32;
 unsafe{asm!("stmxcsr [{}]",in(reg)&mut old,options(nostack,preserves_flags));asm!("ldmxcsr [{}]",in(reg)&private,options(nostack,preserves_flags));asm!("/* exact six inputs {0} {1} {2} {3} {4} {5} */",inout(reg)a,inout(reg)b,inout(reg)c,inout(reg)d,inout(reg)e,inout(reg)f,options(nostack,preserves_flags));}
 let v=val(a,b,c,d,e,f);unsafe{asm!("/* exact pair results {0} {1} */",in(reg)v.lo,in(reg)v.hi,options(nostack,preserves_flags));asm!("ldmxcsr [{}]",in(reg)&old,options(nostack,preserves_flags));}v
}
