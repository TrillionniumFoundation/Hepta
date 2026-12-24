#![allow(unused_variables)]
#[no_mangle] pub extern "C" fn dag_8(a:u64,b:u64)->u64{
let v0=b.wrapping_add(a);
v0}
#[no_mangle] pub extern "C" fn dag_16(a:u64,b:u64)->u64{
let v0=a.wrapping_sub(b);
b}
#[no_mangle] pub extern "C" fn dag_47(a:u64,b:u64)->u64{
let v0=(b&b);
v0}
#[no_mangle] pub extern "C" fn dag_18(a:u64,b:u64)->u64{
let v0=b.wrapping_sub(a);
a}
#[no_mangle] pub extern "C" fn dag_31(a:u64,b:u64)->u64{
let v0=b.wrapping_mul(a);
b}
#[no_mangle] pub extern "C" fn dag_20(a:u64,b:u64)->u64{
let v0=b.wrapping_sub(a);
v0}
#[no_mangle] pub extern "C" fn dag_62(a:u64,b:u64)->u64{
let v0=(a^a);
v0}
#[no_mangle] pub extern "C" fn dag_3(a:u64,b:u64)->u64{
let v0=a.wrapping_add(b);
a}
#[no_mangle] pub extern "C" fn dag_25(a:u64,b:u64)->u64{
let v0=a.wrapping_mul(a);
b}
#[no_mangle] pub extern "C" fn dag_68(a:u64,b:u64)->u64{
let v0=(b^a);
v0}
#[no_mangle] pub extern "C" fn dag_70(a:u64,b:u64)->u64{
let v0=(b^b);
b}
#[no_mangle] pub extern "C" fn dag_55(a:u64,b:u64)->u64{
let v0=(b|a);
b}
#[no_mangle] pub extern "C" fn dag_164(a:u64,b:u64)->u64{
let v0=a.wrapping_add(b);
let v1=(a^a);
b}
#[no_mangle] pub extern "C" fn dag_110(a:u64,b:u64)->u64{
let v0=a.wrapping_sub(a);
let v1=v0.wrapping_sub(a);
v1}
#[no_mangle] pub extern "C" fn dag_166(a:u64,b:u64)->u64{
let v0=(a^a);
let v1=b.wrapping_mul(v0);
a}
#[no_mangle] pub extern "C" fn dag_140(a:u64,b:u64)->u64{
let v0=a.wrapping_sub(a);
let v1=(b&a);
a}
#[no_mangle] pub extern "C" fn dag_101(a:u64,b:u64)->u64{
let v0=a.wrapping_sub(b);
let v1=v0.wrapping_mul(v0);
v0}
#[no_mangle] pub extern "C" fn dag_93(a:u64,b:u64)->u64{
let v0=a.wrapping_sub(a);
let v1=(v0^b);
v0}
#[no_mangle] pub extern "C" fn dag_91(a:u64,b:u64)->u64{
let v0=b.wrapping_add(a);
let v1=v0.wrapping_add(b);
b}
#[no_mangle] pub extern "C" fn dag_95(a:u64,b:u64)->u64{
let v0=(b|b);
let v1=v0.wrapping_add(b);
b}
#[no_mangle] pub extern "C" fn dag_117(a:u64,b:u64)->u64{
let v0=(b|a);
let v1=a.wrapping_sub(b);
b}
#[no_mangle] pub extern "C" fn dag_99(a:u64,b:u64)->u64{
let v0=b.wrapping_mul(b);
let v1=(a&a);
b}
#[no_mangle] pub extern "C" fn dag_143(a:u64,b:u64)->u64{
let v0=a.wrapping_add(a);
let v1=b.wrapping_add(a);
v1}
#[no_mangle] pub extern "C" fn dag_125(a:u64,b:u64)->u64{
let v0=(a|b);
let v1=(v0^b);
a}
#[no_mangle] pub extern "C" fn dag_249(a:u64,b:u64)->u64{
let v0=b.wrapping_add(b);
let v1=a.wrapping_mul(b);
let v2=(a^v1);
v1}
#[no_mangle] pub extern "C" fn dag_261(a:u64,b:u64)->u64{
let v0=(a&b);
let v1=(b^a);
let v2=(v0^a);
v1}
#[no_mangle] pub extern "C" fn dag_228(a:u64,b:u64)->u64{
let v0=(a&b);
let v1=(b|b);
let v2=(v0&v1);
v1}
#[no_mangle] pub extern "C" fn dag_238(a:u64,b:u64)->u64{
let v0=b.wrapping_add(b);
let v1=v0.wrapping_mul(a);
let v2=v1.wrapping_add(v1);
v0}
#[no_mangle] pub extern "C" fn dag_245(a:u64,b:u64)->u64{
let v0=(b^a);
let v1=(v0^v0);
let v2=b.wrapping_mul(b);
b}
#[no_mangle] pub extern "C" fn dag_194(a:u64,b:u64)->u64{
let v0=a.wrapping_sub(a);
let v1=v0.wrapping_sub(v0);
let v2=v0.wrapping_add(a);
v2}
#[no_mangle] pub extern "C" fn dag_240(a:u64,b:u64)->u64{
let v0=a.wrapping_sub(b);
let v1=a.wrapping_mul(a);
let v2=b.wrapping_mul(v0);
a}
#[no_mangle] pub extern "C" fn dag_184(a:u64,b:u64)->u64{
let v0=(a&a);
let v1=a.wrapping_sub(a);
let v2=a.wrapping_sub(v1);
a}
#[no_mangle] pub extern "C" fn dag_231(a:u64,b:u64)->u64{
let v0=(a&a);
let v1=(v0|v0);
let v2=v0.wrapping_mul(a);
v0}
#[no_mangle] pub extern "C" fn dag_259(a:u64,b:u64)->u64{
let v0=a.wrapping_add(a);
let v1=(v0&v0);
let v2=v0.wrapping_mul(a);
v2}
#[no_mangle] pub extern "C" fn dag_175(a:u64,b:u64)->u64{
let v0=(b^a);
let v1=a.wrapping_add(a);
let v2=v1.wrapping_mul(b);
v0}
#[no_mangle] pub extern "C" fn dag_207(a:u64,b:u64)->u64{
let v0=(b^b);
let v1=(a|a);
let v2=a.wrapping_add(v1);
v1}
#[no_mangle] pub extern "C" fn dag_331(a:u64,b:u64)->u64{
let v0=(a^a);
let v1=(a|b);
let v2=(a|b);
let v3=(v0&b);
v3}
#[no_mangle] pub extern "C" fn dag_327(a:u64,b:u64)->u64{
let v0=a.wrapping_mul(b);
let v1=a.wrapping_add(b);
let v2=v1.wrapping_sub(a);
let v3=v0.wrapping_mul(v0);
a}
#[no_mangle] pub extern "C" fn dag_329(a:u64,b:u64)->u64{
let v0=(b|b);
let v1=b.wrapping_sub(b);
let v2=a.wrapping_add(v1);
let v3=(v1&v1);
v0}
#[no_mangle] pub extern "C" fn dag_277(a:u64,b:u64)->u64{
let v0=b.wrapping_mul(b);
let v1=v0.wrapping_sub(a);
let v2=b.wrapping_add(a);
let v3=v0.wrapping_mul(v0);
b}
#[no_mangle] pub extern "C" fn dag_289(a:u64,b:u64)->u64{
let v0=(a&b);
let v1=(a&v0);
let v2=v1.wrapping_sub(v1);
let v3=v1.wrapping_mul(v2);
a}
#[no_mangle] pub extern "C" fn dag_312(a:u64,b:u64)->u64{
let v0=a.wrapping_mul(a);
let v1=(v0|a);
let v2=(b^a);
let v3=v1.wrapping_mul(v2);
v2}
#[no_mangle] pub extern "C" fn dag_338(a:u64,b:u64)->u64{
let v0=b.wrapping_sub(a);
let v1=(v0&a);
let v2=v1.wrapping_add(v1);
let v3=a.wrapping_mul(v1);
v2}
#[no_mangle] pub extern "C" fn dag_355(a:u64,b:u64)->u64{
let v0=b.wrapping_mul(a);
let v1=a.wrapping_sub(b);
let v2=a.wrapping_add(b);
let v3=v2.wrapping_add(v0);
v1}
#[no_mangle] pub extern "C" fn dag_286(a:u64,b:u64)->u64{
let v0=b.wrapping_mul(a);
let v1=(v0|v0);
let v2=(v0|v1);
let v3=(v0^v1);
a}
#[no_mangle] pub extern "C" fn dag_351(a:u64,b:u64)->u64{
let v0=b.wrapping_mul(a);
let v1=a.wrapping_add(v0);
let v2=a.wrapping_add(b);
let v3=(v1|v0);
v3}
#[no_mangle] pub extern "C" fn dag_370(a:u64,b:u64)->u64{
let v0=(a|a);
let v1=(a|v0);
let v2=(b|a);
let v3=a.wrapping_add(v1);
v2}
#[no_mangle] pub extern "C" fn dag_295(a:u64,b:u64)->u64{
let v0=(a&a);
let v1=(b&v0);
let v2=v1.wrapping_add(v0);
let v3=(v0^a);
v2}
