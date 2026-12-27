#![no_std]
const SIGN:u64=1<<63;
const INF:u64=0x7ff<<52;
fn finite_word(v:u64)->bool { (v & (SIGN-1)) < INF }

#[no_mangle]
pub extern "C" fn rust_wsp_quality_gate(m:u64,r:u64,c:u64,j:u64,minimum:u64,scope:u64)->u64 {
    let ok=finite_word(m)&finite_word(r)&finite_word(c)&finite_word(j)&finite_word(minimum);
    u64::from(!ok) | u64::from(m>SIGN)<<1 | u64::from(r>SIGN)<<2 | u64::from(c>SIGN)<<3 |
    u64::from((j>=SIGN)|(j<=minimum))<<4 | u64::from(minimum>=SIGN)<<5 | u64::from(scope!=2)<<6
}

#[no_mangle]
pub extern "C" fn rust_wsp_clock_select(parent:u64,candidate:u64,tick:u64,want:u64)->u64 {
    if (tick==want)&(tick<7) {candidate} else {parent}
}

#[no_mangle]
pub extern "C" fn rust_wsp_local_fosd_select(a:u64,b:u64,cdf:u64,mean:u64,scope:u64)->u64 {
    let allow=(a.wrapping_sub(1)<3) & ((b==0)|(b.wrapping_sub(4)<2)) &
              ((cdf<INF)|(cdf==SIGN)) & (mean.wrapping_sub(1)<INF-1) & (scope==1);
    if allow {b} else {a}
}
