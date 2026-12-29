#![no_std]
#![allow(deprecated)]
use core::arch::x86_64::*;
const INF:u64=0x7ff0000000000000;
#[inline(always)]
unsafe fn raw(p:*const u8)->u64{p.cast::<u64>().read_unaligned()}
#[inline(always)]
unsafe fn bits(x:__m128d)->u64{_mm_cvtsi128_si64(_mm_castpd_si128(x)) as u64}
#[inline(always)]
unsafe fn scalar<const MUL:bool>(a:u64,b:u64)->u64{
    let saved=_mm_getcsr();
    _mm_setcsr(0x1f80);
    let x=_mm_set_sd(f64::from_bits(a));
    let y=_mm_set_sd(f64::from_bits(b));
    let value=bits(if MUL{_mm_mul_sd(x,y)}else{_mm_add_sd(x,y)});
    _mm_setcsr(saved);
    if (value&0x7fffffffffffffff)>INF{0x7ff8000000000000}else{value}
}
#[no_mangle] pub unsafe extern "C" fn add64(a:u64,b:u64)->u64{scalar::<false>(a,b)}
#[no_mangle] pub unsafe extern "C" fn mul64(a:u64,b:u64)->u64{scalar::<true>(a,b)}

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
#[inline(always)]
unsafe fn run<const PAIRED:bool>(h:*const u8,a:usize,w:*const u8,b:usize,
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
    if PAIRED{
        for col in 0..n{
            let mut sum=_mm_setzero_pd();
            for k in 0..128{
                let rows=_mm_set_pd(f64::from_bits(raw(h.add(1024+8*k))),f64::from_bits(raw(h.add(8*k))));
                let weight=_mm_set1_pd(f64::from_bits(raw(w.add(col*1024+8*k))));
                sum=_mm_add_pd(sum,_mm_mul_pd(rows,weight));
            }
            if !store(y.add(8*col),bits(sum)) ||
               !store(y.add(8*(n+col)),bits(_mm_unpackhi_pd(sum,sum))){status=3;break;}
        }
    }else{
        'rows: for row in 0..2{
            for col in 0..n{
                let mut sum=_mm_setzero_pd();
                for k in 0..128{
                    let x=_mm_set_sd(f64::from_bits(raw(h.add(row*1024+8*k))));
                    let z=_mm_set_sd(f64::from_bits(raw(w.add(col*1024+8*k))));
                    sum=_mm_add_sd(sum,_mm_mul_sd(x,z));
                }
                if !store(y.add(8*(row*n+col)),bits(sum)){status=3;break 'rows;}
            }
        }
    }
    _mm_setcsr(saved);
    status
}
#[no_mangle]
pub unsafe extern "C" fn serial(h:*const u8,a:usize,w:*const u8,b:usize,y:*mut u8,c:usize,n:usize)->u64{
    run::<false>(h,a,w,b,y,c,n)
}
#[no_mangle]
pub unsafe extern "C" fn paired(h:*const u8,a:usize,w:*const u8,b:usize,y:*mut u8,c:usize,n:usize)->u64{
    run::<true>(h,a,w,b,y,c,n)
}
