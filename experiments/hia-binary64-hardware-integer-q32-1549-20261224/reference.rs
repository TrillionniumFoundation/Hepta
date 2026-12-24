use core::arch::asm;
#[inline(always)] fn value<const SIGNED:bool,const SCALE:bool>(x:u64)->u64 {
 let a=if SIGNED{(x as i64) as f64}else{x as f64};
 (if SCALE {a* f64::from_bits(0x3df0000000000000)} else {a}).to_bits()
}
#[inline(always)] fn scoped<const SIGNED:bool,const SCALE:bool>(mut x:u64)->u64 {
 let mut old=0u32;let private=0x1f80u32;
 unsafe{asm!("stmxcsr [{}]",in(reg)&mut old,options(nostack,preserves_flags));asm!("ldmxcsr [{}]",in(reg)&private,options(nostack,preserves_flags));asm!("/* exact input {0} */",inout(reg)x,options(nostack,preserves_flags));}
 let v=value::<SIGNED,SCALE>(x);
 unsafe{asm!("/* result {0} */",in(reg)v,options(nostack,preserves_flags));asm!("ldmxcsr [{}]",in(reg)&old,options(nostack,preserves_flags));}
 v
}
macro_rules! export {
 ($n:ident,$m:ident,$s:literal,$q:literal) => {
 #[unsafe(no_mangle)] pub extern "C" fn $n(x:u64)->u64{value::<$s,$q>(x)}
 #[unsafe(no_mangle)] pub extern "C" fn $m(x:u64)->u64{scoped::<$s,$q>(x)}
 }
}
export!(ref_u64,scope_u64,false,false);
export!(ref_i64,scope_i64,true,false);
export!(ref_u64_q32,scope_u64_q32,false,true);
export!(ref_i64_q32,scope_i64_q32,true,true);
