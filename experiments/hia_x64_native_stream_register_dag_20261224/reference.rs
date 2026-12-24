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
#[no_mangle] pub extern "C" fn dag_357(a:u64,b:u64)->u64{
let v0=a.wrapping_sub(a);
let v1=v0.wrapping_sub(v0);
let v2=(b|a);
let v3=a.wrapping_sub(v2);
a}
#[no_mangle] pub extern "C" fn dag_351(a:u64,b:u64)->u64{
let v0=b.wrapping_mul(a);
let v1=a.wrapping_add(v0);
let v2=a.wrapping_add(b);
let v3=(v1|v0);
v3}
#[no_mangle] pub extern "C" fn dag_334(a:u64,b:u64)->u64{
let v0=b.wrapping_add(a);
let v1=a.wrapping_mul(b);
let v2=b.wrapping_mul(v0);
let v3=a.wrapping_mul(v1);
v1}
#[no_mangle] pub extern "C" fn dag_275(a:u64,b:u64)->u64{
let v0=b.wrapping_add(a);
let v1=(a|a);
let v2=(b^v0);
let v3=(v0|v0);
v3}
#[no_mangle] pub extern "C" fn dag_297(a:u64,b:u64)->u64{
let v0=(b|b);
let v1=(a&v0);
let v2=b.wrapping_mul(a);
let v3=(v2^b);
a}
#[no_mangle] pub extern "C" fn dag_308(a:u64,b:u64)->u64{
let v0=(b|a);
let v1=(a&v0);
let v2=v0.wrapping_sub(v1);
let v3=(a|v2);
b}
#[no_mangle] pub extern "C" fn dag_405(a:u64,b:u64)->u64{
let v0=a.wrapping_add(b);
let v1=v0.wrapping_add(b);
let v2=(a^v1);
let v3=v1.wrapping_add(b);
let v4=b.wrapping_mul(b);
b}
#[no_mangle] pub extern "C" fn dag_482(a:u64,b:u64)->u64{
let v0=(a^b);
let v1=(v0^a);
let v2=(v1^a);
let v3=(v2^a);
let v4=(v3^a);
v4}
#[no_mangle] pub extern "C" fn dag_484(a:u64,b:u64)->u64{
let v0=a.wrapping_add(b);
let v1=b.wrapping_add(a);
let v2=a.wrapping_add(a);
let v3=b.wrapping_add(b);
let v4=v0.wrapping_add(v1);
v4}
#[no_mangle] pub extern "C" fn dag_464(a:u64,b:u64)->u64{
let v0=a.wrapping_add(a);
let v1=(a&v0);
let v2=(v1|v0);
let v3=(v0^a);
let v4=v2.wrapping_add(v0);
v0}
#[no_mangle] pub extern "C" fn dag_410(a:u64,b:u64)->u64{
let v0=(a^a);
let v1=a.wrapping_add(b);
let v2=v1.wrapping_add(b);
let v3=v0.wrapping_mul(b);
let v4=(v3&b);
v1}
#[no_mangle] pub extern "C" fn dag_478(a:u64,b:u64)->u64{
let v0=(a&b);
let v1=(v0&a);
let v2=(v1&a);
let v3=(v2&a);
let v4=(v3&a);
v4}
#[no_mangle] pub extern "C" fn dag_820(a:u64,b:u64)->u64{
let v0=b.wrapping_mul(a);
let v1=v0.wrapping_add(v0);
let v2=v1.wrapping_sub(v0);
let v3=(v1&v2);
let v4=v3.wrapping_sub(v2);
let v5=v3.wrapping_add(v2);
let v6=(v1&v5);
let v7=v1.wrapping_mul(b);
v4}
#[no_mangle] pub extern "C" fn dag_794(a:u64,b:u64)->u64{
let v0=(a&a);
let v1=(v0&a);
let v2=(a^b);
let v3=(v0|v0);
let v4=(v0^b);
let v5=(v3^a);
let v6=(v3&v1);
let v7=(v4|v6);
v4}
#[no_mangle] pub extern "C" fn dag_755(a:u64,b:u64)->u64{
let v0=(a|a);
let v1=(b^b);
let v2=(b|a);
let v3=b.wrapping_sub(a);
let v4=(v3&b);
let v5=(v0^v0);
let v6=v4.wrapping_add(v5);
let v7=(v2^v3);
v4}
#[no_mangle] pub extern "C" fn dag_747(a:u64,b:u64)->u64{
let v0=b.wrapping_add(a);
let v1=b.wrapping_mul(a);
let v2=v1.wrapping_sub(a);
let v3=(b|b);
let v4=(b^v3);
let v5=v2.wrapping_add(a);
let v6=v1.wrapping_sub(v2);
let v7=(v5|v4);
v7}
#[no_mangle] pub extern "C" fn dag_745(a:u64,b:u64)->u64{
let v0=(b&b);
let v1=b.wrapping_add(b);
let v2=v0.wrapping_mul(v0);
let v3=v0.wrapping_add(a);
let v4=(a&b);
let v5=v1.wrapping_add(v2);
let v6=v5.wrapping_mul(b);
let v7=(v0|b);
v6}
#[no_mangle] pub extern "C" fn dag_749(a:u64,b:u64)->u64{
let v0=a.wrapping_add(a);
let v1=(b|v0);
let v2=a.wrapping_sub(a);
let v3=(v1|v0);
let v4=v2.wrapping_add(a);
let v5=(v3&v3);
let v6=a.wrapping_sub(b);
let v7=v0.wrapping_mul(v4);
v4}
#[no_mangle] pub extern "C" fn dag_951(a:u64,b:u64)->u64{
let v0=(a^b);
let v1=(v0^b);
let v2=(v1^a);
let v3=(v2^b);
let v4=(v3^a);
let v5=(v4^b);
let v6=(v5^a);
let v7=(v6^b);
let v8=(v7^a);
let v9=(v8^b);
let v10=(v9^a);
let v11=(v10^b);
v11}
#[no_mangle] pub extern "C" fn dag_920(a:u64,b:u64)->u64{
let v0=a.wrapping_mul(a);
let v1=a.wrapping_add(v0);
let v2=(v1&a);
let v3=(b&a);
let v4=(v3&v0);
let v5=(a|v1);
let v6=v2.wrapping_mul(v4);
let v7=(v0^v6);
let v8=(v1&v3);
let v9=(b^v2);
let v10=(v2^v5);
let v11=(a^v4);
v2}
#[no_mangle] pub extern "C" fn dag_911(a:u64,b:u64)->u64{
let v0=(b|a);
let v1=a.wrapping_sub(b);
let v2=(v1^v0);
let v3=v2.wrapping_add(v0);
let v4=v3.wrapping_sub(v2);
let v5=(a|v3);
let v6=a.wrapping_add(v2);
let v7=v3.wrapping_add(v4);
let v8=(v3^v5);
let v9=(v8|v2);
let v10=(v4&v6);
let v11=v0.wrapping_sub(v9);
v4}
#[no_mangle] pub extern "C" fn dag_933(a:u64,b:u64)->u64{
let v0=b.wrapping_add(b);
let v1=b.wrapping_mul(b);
let v2=(b&v1);
let v3=(v2|v0);
let v4=(v1^a);
let v5=a.wrapping_mul(a);
let v6=v5.wrapping_add(v3);
let v7=v6.wrapping_add(v4);
let v8=(v6|v0);
let v9=v4.wrapping_sub(v6);
let v10=(v5&v2);
let v11=v4.wrapping_sub(v0);
v6}
#[no_mangle] pub extern "C" fn dag_924(a:u64,b:u64)->u64{
let v0=a.wrapping_sub(b);
let v1=(b|a);
let v2=v0.wrapping_sub(v1);
let v3=(v1&a);
let v4=(a|v2);
let v5=v1.wrapping_sub(v3);
let v6=(v4&v1);
let v7=v0.wrapping_mul(v2);
let v8=(v5|v6);
let v9=(v1|v3);
let v10=(a^v2);
let v11=(v1&a);
v7}
#[no_mangle] pub extern "C" fn dag_936(a:u64,b:u64)->u64{
let v0=a.wrapping_sub(b);
let v1=a.wrapping_add(b);
let v2=(b&v1);
let v3=v0.wrapping_mul(v1);
let v4=(v2&v0);
let v5=(a^v3);
let v6=v1.wrapping_mul(v5);
let v7=(v4|v3);
let v8=v2.wrapping_add(v0);
let v9=v8.wrapping_add(v2);
let v10=v6.wrapping_add(v5);
let v11=(v1^v4);
v6}
#[no_mangle] pub extern "C" fn dag_996(a:u64,b:u64)->u64{
let v0=b.wrapping_mul(b);
let v1=(v0&v0);
let v2=a.wrapping_add(a);
let v3=(b&v0);
let v4=(a&v1);
let v5=(v1^v0);
let v6=a.wrapping_add(v0);
let v7=(v6&a);
let v8=(v7^v1);
let v9=v3.wrapping_mul(v2);
let v10=(v1|v8);
let v11=b.wrapping_sub(v1);
let v12=v10.wrapping_add(v8);
let v13=v2.wrapping_mul(v0);
let v14=(v13|v0);
let v15=v1.wrapping_mul(v2);
v8}
#[no_mangle] pub extern "C" fn dag_980(a:u64,b:u64)->u64{
let v0=(a|b);
let v1=(b|b);
let v2=(v0&v1);
let v3=(v1&a);
let v4=v2.wrapping_mul(v1);
let v5=(v4^v0);
let v6=v3.wrapping_add(v5);
let v7=v3.wrapping_add(v5);
let v8=v1.wrapping_mul(a);
let v9=v3.wrapping_sub(v5);
let v10=(v7|v5);
let v11=(v9&v7);
let v12=(v7|a);
let v13=(v11&a);
let v14=v5.wrapping_sub(v7);
let v15=(v1^b);
v14}
#[no_mangle] pub extern "C" fn dag_985(a:u64,b:u64)->u64{
let v0=(b&a);
let v1=a.wrapping_add(v0);
let v2=(v1^a);
let v3=(a^v2);
let v4=b.wrapping_sub(v2);
let v5=(v4&v4);
let v6=(v1^v1);
let v7=b.wrapping_mul(v5);
let v8=(v4|v5);
let v9=v1.wrapping_add(b);
let v10=b.wrapping_mul(v1);
let v11=(v4^b);
let v12=(b^v0);
let v13=v6.wrapping_mul(v6);
let v14=v13.wrapping_mul(v0);
let v15=v12.wrapping_add(v3);
v12}
#[no_mangle] pub extern "C" fn dag_988(a:u64,b:u64)->u64{
let v0=(a^a);
let v1=b.wrapping_add(v0);
let v2=v1.wrapping_add(v0);
let v3=(v0|v1);
let v4=(v3|v1);
let v5=v1.wrapping_mul(v4);
let v6=v0.wrapping_sub(v5);
let v7=(v2|v4);
let v8=(v4&b);
let v9=(v4&v5);
let v10=v8.wrapping_add(v3);
let v11=v2.wrapping_mul(v6);
let v12=v10.wrapping_mul(v11);
let v13=(v8&b);
let v14=v1.wrapping_add(v10);
let v15=(v13&v12);
b}
#[no_mangle] pub extern "C" fn dag_963(a:u64,b:u64)->u64{
let v0=(b|a);
let v1=(b^a);
let v2=(v0^v1);
let v3=(v0|b);
let v4=v0.wrapping_add(v0);
let v5=(v4&v1);
let v6=(b^v2);
let v7=a.wrapping_sub(v2);
let v8=(v7|v0);
let v9=v1.wrapping_add(v3);
let v10=(v2&v3);
let v11=v0.wrapping_sub(v2);
let v12=(a^v7);
let v13=v1.wrapping_mul(v0);
let v14=v10.wrapping_sub(v5);
let v15=(v6|v4);
v3}
#[no_mangle] pub extern "C" fn dag_986(a:u64,b:u64)->u64{
let v0=a.wrapping_sub(a);
let v1=(a&v0);
let v2=(a&b);
let v3=b.wrapping_add(b);
let v4=v1.wrapping_add(v1);
let v5=v0.wrapping_mul(v4);
let v6=(v1|b);
let v7=(v1|v4);
let v8=b.wrapping_add(b);
let v9=(v5^v7);
let v10=(a|v5);
let v11=(v2|a);
let v12=v4.wrapping_mul(v6);
let v13=v10.wrapping_mul(v3);
let v14=v4.wrapping_add(v6);
let v15=(a^v1);
b}
#[no_mangle] pub extern "C" fn dag_1012(a:u64,b:u64)->u64{
let v0=(b&b);
let v1=(a&b);
let v2=v0.wrapping_sub(v1);
let v3=v0.wrapping_mul(a);
let v4=v3.wrapping_add(a);
let v5=v4.wrapping_mul(v3);
let v6=(v5^a);
let v7=v0.wrapping_mul(v1);
let v8=(v1^v6);
let v9=b.wrapping_add(b);
let v10=v2.wrapping_sub(b);
let v11=v4.wrapping_add(v5);
let v12=(v7^v9);
let v13=(v9|v6);
let v14=b.wrapping_add(v11);
let v15=v3.wrapping_mul(b);
let v16=v4.wrapping_add(v9);
let v17=v5.wrapping_sub(v16);
let v18=v4.wrapping_add(v7);
let v19=(v14^v12);
let v20=v18.wrapping_sub(v10);
let v21=(v18^v3);
let v22=v0.wrapping_add(v18);
let v23=(v5|a);
v14}
#[no_mangle] pub extern "C" fn dag_1035(a:u64,b:u64)->u64{
let v0=(a^b);
let v1=a.wrapping_sub(v0);
let v2=(b&b);
let v3=a.wrapping_add(v0);
let v4=b.wrapping_add(v0);
let v5=(b|v4);
let v6=(a^v2);
let v7=a.wrapping_mul(v6);
let v8=v4.wrapping_add(v5);
let v9=v6.wrapping_add(a);
let v10=v5.wrapping_sub(v9);
let v11=v9.wrapping_sub(v2);
let v12=(a|v9);
let v13=(v3|v7);
let v14=(v13^v2);
let v15=(v4|v6);
let v16=(v11|v14);
let v17=(v4^v8);
let v18=(v14|v6);
let v19=(v0^v2);
let v20=v12.wrapping_mul(v19);
let v21=(v9^v19);
let v22=v12.wrapping_sub(v18);
let v23=(v22|v5);
v17}
#[no_mangle] pub extern "C" fn dag_1049(a:u64,b:u64)->u64{
let v0=a.wrapping_add(a);
let v1=(a|b);
let v2=a.wrapping_add(a);
let v3=a.wrapping_add(a);
let v4=(v3&v3);
let v5=(v2|b);
let v6=(v0&v1);
let v7=v6.wrapping_sub(b);
let v8=v1.wrapping_add(a);
let v9=(v5|v5);
let v10=(v8^v3);
let v11=(v0&v8);
let v12=v9.wrapping_add(v0);
let v13=(v4|v6);
let v14=(v6^b);
let v15=v9.wrapping_mul(v10);
let v16=v0.wrapping_sub(v4);
let v17=(v15^v9);
let v18=v2.wrapping_add(v4);
let v19=(v14&v2);
let v20=a.wrapping_add(v17);
let v21=(v16|v4);
let v22=(v11|v13);
let v23=(v8|v10);
v11}
#[no_mangle] pub extern "C" fn dag_1007(a:u64,b:u64)->u64{
let v0=b.wrapping_mul(a);
let v1=a.wrapping_sub(v0);
let v2=v1.wrapping_mul(v1);
let v3=(v0^v0);
let v4=(v3&v3);
let v5=(v1^v3);
let v6=v1.wrapping_mul(v3);
let v7=(v4&v2);
let v8=v1.wrapping_sub(v2);
let v9=(b|v3);
let v10=(v3^v7);
let v11=v3.wrapping_add(v1);
let v12=v7.wrapping_add(v7);
let v13=(v1&v7);
let v14=v6.wrapping_add(v13);
let v15=v3.wrapping_mul(v8);
let v16=v8.wrapping_sub(v4);
let v17=(v16|v0);
let v18=v1.wrapping_mul(v2);
let v19=v12.wrapping_sub(a);
let v20=v0.wrapping_add(v11);
let v21=(v5&v18);
let v22=v2.wrapping_mul(v9);
let v23=v16.wrapping_add(v5);
v14}
#[no_mangle] pub extern "C" fn dag_1023(a:u64,b:u64)->u64{
let v0=(a|a);
let v1=(v0^b);
let v2=b.wrapping_sub(b);
let v3=v1.wrapping_mul(b);
let v4=(b|b);
let v5=(v2^v1);
let v6=a.wrapping_add(v2);
let v7=(v1|b);
let v8=(b&v0);
let v9=(v6^v1);
let v10=a.wrapping_sub(a);
let v11=b.wrapping_sub(b);
let v12=v3.wrapping_sub(v8);
let v13=v0.wrapping_mul(v0);
let v14=v9.wrapping_sub(b);
let v15=(v9&v11);
let v16=(v11&v9);
let v17=v5.wrapping_add(v15);
let v18=v10.wrapping_mul(v13);
let v19=(v3&v1);
let v20=v10.wrapping_add(v3);
let v21=(v1&v4);
let v22=(v1&v8);
let v23=v12.wrapping_sub(v21);
v10}
#[no_mangle] pub extern "C" fn dag_1058(a:u64,b:u64)->u64{
let v0=(a|b);
let v1=(v0|b);
let v2=(v1|a);
let v3=(v2|b);
let v4=(v3|a);
let v5=(v4|b);
let v6=(v5|a);
let v7=(v6|b);
let v8=(v7|a);
let v9=(v8|b);
let v10=(v9|a);
let v11=(v10|b);
let v12=(v11|a);
let v13=(v12|b);
let v14=(v13|a);
let v15=(v14|b);
let v16=(v15|a);
let v17=(v16|b);
let v18=(v17|a);
let v19=(v18|b);
let v20=(v19|a);
let v21=(v20|b);
let v22=(v21|a);
let v23=(v22|b);
v23}
#[no_mangle] pub extern "C" fn dag_1087(a:u64,b:u64)->u64{
let v0=a.wrapping_sub(a);
let v1=(v0&b);
let v2=(v0|a);
let v3=v2.wrapping_add(v1);
let v4=a.wrapping_add(v3);
let v5=(v1^v3);
let v6=v5.wrapping_add(v4);
let v7=(v2|v1);
let v8=v6.wrapping_add(v6);
let v9=(v8&v0);
let v10=(v3^v3);
let v11=v3.wrapping_sub(b);
let v12=v2.wrapping_add(v11);
let v13=(v3|v6);
let v14=(v12|v9);
let v15=(v2^v6);
let v16=v12.wrapping_sub(v5);
let v17=v13.wrapping_add(v11);
let v18=v11.wrapping_sub(v7);
let v19=v13.wrapping_mul(v4);
let v20=v6.wrapping_sub(v3);
let v21=(v0|b);
let v22=v9.wrapping_mul(v17);
let v23=(v22&v1);
let v24=(v19&v18);
let v25=(v23^v0);
let v26=v5.wrapping_mul(v21);
let v27=(v7|v0);
let v28=(v27|b);
let v29=(v21&v27);
let v30=v11.wrapping_mul(v18);
let v31=(v20|v7);
v4}
#[no_mangle] pub extern "C" fn dag_1088(a:u64,b:u64)->u64{
let v0=a.wrapping_sub(a);
let v1=(v0&b);
let v2=(b^b);
let v3=b.wrapping_add(v1);
let v4=v0.wrapping_add(b);
let v5=v1.wrapping_add(v1);
let v6=v5.wrapping_sub(b);
let v7=(v2&v6);
let v8=v2.wrapping_sub(v6);
let v9=v7.wrapping_mul(v4);
let v10=v6.wrapping_add(v5);
let v11=v4.wrapping_add(v3);
let v12=v1.wrapping_add(v5);
let v13=v3.wrapping_sub(v12);
let v14=v5.wrapping_add(v13);
let v15=v2.wrapping_mul(v9);
let v16=(v4&v6);
let v17=(v6|v0);
let v18=v1.wrapping_sub(v8);
let v19=a.wrapping_sub(v18);
let v20=(b|v9);
let v21=v16.wrapping_add(v17);
let v22=(v4&v18);
let v23=(v7|v5);
let v24=(v13^v18);
let v25=(v7|v23);
let v26=(b&v2);
let v27=v7.wrapping_add(b);
let v28=v12.wrapping_add(v13);
let v29=(v19^v19);
let v30=b.wrapping_sub(v13);
let v31=(v22^v23);
v15}
#[no_mangle] pub extern "C" fn dag_1062(a:u64,b:u64)->u64{
let v0=b.wrapping_mul(b);
let v1=v0.wrapping_add(a);
let v2=a.wrapping_add(v0);
let v3=v1.wrapping_add(b);
let v4=(v1&v0);
let v5=v3.wrapping_sub(v0);
let v6=(b^a);
let v7=v0.wrapping_mul(v5);
let v8=(v2|v1);
let v9=v6.wrapping_sub(v8);
let v10=v4.wrapping_add(v0);
let v11=(v7^v9);
let v12=v5.wrapping_sub(v6);
let v13=(v10^v3);
let v14=(v3|v10);
let v15=(v3&v7);
let v16=(v14|v8);
let v17=a.wrapping_sub(v6);
let v18=v11.wrapping_add(b);
let v19=(b&v8);
let v20=(v11|v7);
let v21=v5.wrapping_add(v17);
let v22=(v8|v5);
let v23=v3.wrapping_mul(v15);
let v24=(b^v4);
let v25=(v15|v19);
let v26=v21.wrapping_mul(v14);
let v27=(v18^v20);
let v28=v7.wrapping_sub(v22);
let v29=v17.wrapping_sub(b);
let v30=v5.wrapping_mul(v10);
let v31=v9.wrapping_add(v10);
v2}
#[no_mangle] pub extern "C" fn dag_1068(a:u64,b:u64)->u64{
let v0=b.wrapping_sub(a);
let v1=(a&a);
let v2=(v0^v0);
let v3=(a&v2);
let v4=v0.wrapping_sub(v1);
let v5=v3.wrapping_mul(v3);
let v6=(v3&v5);
let v7=(v4&b);
let v8=(v2&v0);
let v9=v5.wrapping_sub(v8);
let v10=(v8^v0);
let v11=v7.wrapping_sub(v10);
let v12=b.wrapping_mul(v10);
let v13=(v4|v12);
let v14=v4.wrapping_mul(v6);
let v15=a.wrapping_sub(v7);
let v16=v10.wrapping_mul(v9);
let v17=(v14|v11);
let v18=(v10&v3);
let v19=v12.wrapping_mul(v5);
let v20=v3.wrapping_add(a);
let v21=v1.wrapping_add(v15);
let v22=v19.wrapping_mul(v3);
let v23=(v14^v22);
let v24=(v6|v20);
let v25=(b|v1);
let v26=(v1^a);
let v27=v18.wrapping_add(v21);
let v28=v17.wrapping_sub(v19);
let v29=(v8&v3);
let v30=v3.wrapping_add(v28);
let v31=(v13|v8);
v20}
#[no_mangle] pub extern "C" fn dag_1080(a:u64,b:u64)->u64{
let v0=a.wrapping_mul(b);
let v1=b.wrapping_add(a);
let v2=b.wrapping_add(v0);
let v3=v1.wrapping_mul(b);
let v4=a.wrapping_add(v1);
let v5=v0.wrapping_mul(v1);
let v6=(v4^v4);
let v7=(v0&v6);
let v8=v0.wrapping_sub(a);
let v9=v8.wrapping_sub(v0);
let v10=v4.wrapping_mul(v0);
let v11=v0.wrapping_mul(b);
let v12=(v5^v4);
let v13=v10.wrapping_mul(v11);
let v14=v12.wrapping_mul(v3);
let v15=(v14^v3);
let v16=(v10|v9);
let v17=v11.wrapping_sub(v5);
let v18=v6.wrapping_add(b);
let v19=(v11^v12);
let v20=(v9&v15);
let v21=v17.wrapping_sub(v9);
let v22=v4.wrapping_add(v20);
let v23=v10.wrapping_sub(v13);
let v24=(a|v13);
let v25=v10.wrapping_mul(a);
let v26=v12.wrapping_sub(v5);
let v27=(v12&a);
let v28=(a&v13);
let v29=(v3&v14);
let v30=(v29|v24);
let v31=(v23^b);
v30}
#[no_mangle] pub extern "C" fn dag_1093(a:u64,b:u64)->u64{
let v0=a.wrapping_mul(a);
let v1=(b^a);
let v2=(a|v0);
let v3=(v2^v2);
let v4=b.wrapping_add(b);
let v5=v0.wrapping_add(v2);
let v6=(a|b);
let v7=(v3|v2);
let v8=(a^a);
let v9=v3.wrapping_add(v2);
let v10=(b^v4);
let v11=(v3^v0);
let v12=v1.wrapping_add(v1);
let v13=(v6&v2);
let v14=v7.wrapping_sub(v5);
let v15=v2.wrapping_sub(v14);
let v16=v1.wrapping_sub(v5);
let v17=b.wrapping_mul(v7);
let v18=(a&v14);
let v19=v10.wrapping_sub(v3);
let v20=v2.wrapping_add(v17);
let v21=(v4|v11);
let v22=(v2&v9);
let v23=(v4&v14);
let v24=v9.wrapping_sub(v13);
let v25=(v18&v24);
let v26=v8.wrapping_mul(v2);
let v27=(v18^v9);
let v28=v15.wrapping_sub(v6);
let v29=(v5^v18);
let v30=v20.wrapping_add(v0);
let v31=(v8^v1);
v6}
