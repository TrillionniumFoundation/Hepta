use core::arch::asm;
#[inline(always)] fn pair<const SIGNED:bool,const SCALE:bool>(bits:u64)->(u32,u64){
 let x=f64::from_bits(bits);
 if x.is_nan(){return (1,0)}
 if x.is_infinite(){return (2,0)}
 let q=(if SCALE{x*4294967296.0}else{x}).round_ties_even();
 if !q.is_finite(){return (3,0)}
 if SIGNED{
  if q< -9223372036854775808.0 || q>=9223372036854775808.0{return (3,0)}
  (0,(q as i64) as u64)
 }else{
  if q<0.0 || q>=18446744073709551616.0{return (3,0)}
  (0,q as u64)
 }
}
#[inline(always)] fn val<const S:bool,const Q:bool,const V:bool>(x:u64)->u64 {
 let (s,v)=pair::<S,Q>(x);if V{v}else{s as u64}
}
#[inline(always)] fn scope<const S:bool,const Q:bool,const V:bool>(mut x:u64)->u64 {
 let mut old=0u32;let private=0x1f80u32;
 unsafe{asm!("stmxcsr [{}]",in(reg)&mut old,options(nostack,preserves_flags));asm!("ldmxcsr [{}]",in(reg)&private,options(nostack,preserves_flags));asm!("/* exact input {0} */",inout(reg)x,options(nostack,preserves_flags));}
 let v=val::<S,Q,V>(x);
 unsafe{asm!("/* exact result {0} */",in(reg)v,options(nostack,preserves_flags));asm!("ldmxcsr [{}]",in(reg)&old,options(nostack,preserves_flags));}
 v
}
macro_rules! export {($n:ident,$m:ident,$s:literal,$q:literal,$v:literal,$t:ty)=>{
#[unsafe(no_mangle)]pub extern "C" fn $n(x:u64)->$t{val::<$s,$q,$v>(x) as $t}
#[unsafe(no_mangle)]pub extern "C" fn $m(x:u64)->$t{scope::<$s,$q,$v>(x) as $t}
}}
export!(ref_u64_status,scope_u64_status,false,false,false,u32);
export!(ref_u64_value,scope_u64_value,false,false,true,u64);
export!(ref_u64_q32_status,scope_u64_q32_status,false,true,false,u32);
export!(ref_u64_q32_value,scope_u64_q32_value,false,true,true,u64);
export!(ref_i64_q32_status,scope_i64_q32_status,true,true,false,u32);
export!(ref_i64_q32_value,scope_i64_q32_value,true,true,true,u64);
