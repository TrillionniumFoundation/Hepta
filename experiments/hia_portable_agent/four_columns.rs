#![no_std]
#![allow(deprecated)]
use core::arch::x86_64::*;
const INF:u64=0x7ff0000000000000;
#[inline(always)]
unsafe fn raw(p:*const u8)->u64{p.cast::<u64>().read_unaligned()}
#[inline(always)]
unsafe fn bits(x:__m128d)->u64{_mm_cvtsi128_si64(_mm_castpd_si128(x)) as u64}
#[inline(always)]
fn guard(p:*const u8,n:usize)->u64{
    if n>1<<20{return 1;}
    if n!=0 && p.is_null(){return 2;}
    if (p as usize).checked_add(n).is_none(){return 3;}
    0
}
#[inline(always)]
fn overlap(a:*const u8,m:usize,b:*const u8,n:usize)->bool{
    m!=0 && n!=0 && (a as usize)<(b as usize)+n && (b as usize)<(a as usize)+m
}
#[inline(always)]
unsafe fn valid(p:*const u8,bytes:usize)->bool{
    let mut j=0;
    while j<bytes{
        let x=raw(p.add(j))&0x7fffffffffffffff;
        if x!=0{
            let e=x>>52;
            if e<874 || e>1150{return false;}
            let shift=if e<897{926-e}else{29};
            if x & ((1u64<<shift)-1)!=0{return false;}
        }
        j+=8;
    }
    true
}
#[inline(always)]
unsafe fn store(p:*mut u8,answer:u64)->bool{
    if (answer&INF)==INF{return false;}
    p.cast::<u64>().write_unaligned(answer);
    true
}
#[no_mangle]
pub unsafe extern "C" fn r17_gemm2x128(h:*const u8,a:usize,w:*const u8,b:usize,
                                 y:*mut u8,c:usize,n:usize)->u64{
    let status=guard(h,a); if status!=0{return status<<32;}
    let status=guard(w,b); if status!=0{return status<<32;}
    let status=guard(y,c); if status!=0{return status<<32;}
    if overlap(h,a,y,c)||overlap(w,b,y,c){return 4<<32;}
    if n==0 || n>512 || a!=2048 || b!=1024*n || c!=16*n{return 1;}
    if !valid(h,a) || !valid(w,b){return 2;}
    let saved=_mm_getcsr();
    _mm_setcsr(0x1f80);
    let mut status=0;
    let mut col=0;
    while col+4<=n{
        let mut s0=_mm_setzero_pd();
        let (mut s1,mut s2,mut s3)=(s0,s0,s0);
        for k in 0..128{
            let rows=_mm_set_pd(f64::from_bits(raw(h.add(1024+8*k))),f64::from_bits(raw(h.add(8*k))));
            let p=w.add(1024*col+8*k);
            let w0=_mm_set1_pd(f64::from_bits(raw(p.add(0))));
            s0=_mm_add_pd(s0,_mm_mul_pd(rows,w0));
            let w1=_mm_set1_pd(f64::from_bits(raw(p.add(1024))));
            s1=_mm_add_pd(s1,_mm_mul_pd(rows,w1));
            let w2=_mm_set1_pd(f64::from_bits(raw(p.add(2048))));
            s2=_mm_add_pd(s2,_mm_mul_pd(rows,w2));
            let w3=_mm_set1_pd(f64::from_bits(raw(p.add(3072))));
            s3=_mm_add_pd(s3,_mm_mul_pd(rows,w3));
        }
        if !store(y.add(8*(col+0)),bits(s0)) ||
           !store(y.add(8*(n+col+0)),bits(_mm_unpackhi_pd(s0,s0))) ||
           !store(y.add(8*(col+1)),bits(s1)) ||
           !store(y.add(8*(n+col+1)),bits(_mm_unpackhi_pd(s1,s1))) ||
           !store(y.add(8*(col+2)),bits(s2)) ||
           !store(y.add(8*(n+col+2)),bits(_mm_unpackhi_pd(s2,s2))) ||
           !store(y.add(8*(col+3)),bits(s3)) ||
           !store(y.add(8*(n+col+3)),bits(_mm_unpackhi_pd(s3,s3))){status=3;break;}
        col+=4;
    }
    while status==0 && col<n{
        let mut sum=_mm_setzero_pd();
        for k in 0..128{
            let rows=_mm_set_pd(f64::from_bits(raw(h.add(1024+8*k))),f64::from_bits(raw(h.add(8*k))));
            let weight=_mm_set1_pd(f64::from_bits(raw(w.add(col*1024+8*k))));
            sum=_mm_add_pd(sum,_mm_mul_pd(rows,weight));
        }
        if !store(y.add(8*col),bits(sum)) ||
           !store(y.add(8*(n+col)),bits(_mm_unpackhi_pd(sum,sum))){status=3;break;}
        col+=1;
    }
    _mm_setcsr(saved);
    status
}
