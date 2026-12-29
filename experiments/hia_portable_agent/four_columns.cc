#include <cstdint>
#include <cstring>
#include <immintrin.h>
using u64=std::uint64_t;
using Byte=unsigned char;
constexpr u64 infinity=0x7ff0000000000000ULL, quiet=0x7ff8000000000000ULL;

static inline u64 raw(const Byte* p){
    u64 x;
    std::memcpy(&x,p,8);
    return x;
}
static inline double number(u64 bits){
    double x;
    std::memcpy(&x,&bits,8);
    return x;
}
static inline u64 bits(__m128d x){return _mm_cvtsi128_si64(_mm_castpd_si128(x));}

static inline u64 guard(const Byte* p,u64 length){
    if(length>(1ULL<<20))return 1;
    if(length && !p)return 2;
    if(u64(p)+length<u64(p))return 3;
    return 0;
}
static inline bool overlap(const Byte* a,u64 m,Byte* b,u64 n){
    return m && n && u64(a)<u64(b)+n && u64(b)<u64(a)+m;
}
static inline bool valid(const Byte* p,u64 length){
    for(u64 j=0;j<length;j+=8){
        const u64 x=raw(p+j)&0x7fffffffffffffffULL;
        if(!x)continue;
        const unsigned e=x>>52;
        if(e<874 || e>1150)return false;
        const unsigned shift=e<897 ? 926-e : 29;
        if(x & ((1ULL<<shift)-1))return false;
    }
    return true;
}
static inline bool store(Byte* p,u64 answer){
    if((answer&infinity)==infinity)return false;
    std::memcpy(p,&answer,8);
    return true;
}
extern "C" u64 r17_gemm2x128(const Byte* h,u64 a,const Byte* w,u64 b,Byte* y,u64 c,u64 n){
    if(auto r=guard(h,a))return r<<32;
    if(auto r=guard(w,b))return r<<32;
    if(auto r=guard(y,c))return r<<32;
    if(overlap(h,a,y,c)||overlap(w,b,y,c))return 4ULL<<32;
    if(!n || n>512 || a!=2048 || b!=1024*n || c!=16*n)return 1;
    if(!valid(h,a) || !valid(w,b))return 2;
    const unsigned saved=_mm_getcsr();
    _mm_setcsr(0x1f80);
    bool ok=true;
    u64 col=0;
    for(;col+4<=n;col+=4){
        auto s0=_mm_setzero_pd(),s1=s0,s2=s0,s3=s0;
        for(unsigned k=0;k<1024;k+=8){
            auto rows=_mm_set_pd(number(raw(h+1024+k)),number(raw(h+k)));
            auto p=w+1024*col+k;
            auto w0=_mm_set1_pd(number(raw(p+0)));
            s0=_mm_add_pd(s0,_mm_mul_pd(rows,w0));
            auto w1=_mm_set1_pd(number(raw(p+1024)));
            s1=_mm_add_pd(s1,_mm_mul_pd(rows,w1));
            auto w2=_mm_set1_pd(number(raw(p+2048)));
            s2=_mm_add_pd(s2,_mm_mul_pd(rows,w2));
            auto w3=_mm_set1_pd(number(raw(p+3072)));
            s3=_mm_add_pd(s3,_mm_mul_pd(rows,w3));
        }
        if(!store(y+8*(col+0),bits(s0)) ||
           !store(y+8*(n+col+0),bits(_mm_unpackhi_pd(s0,s0))) ||
           !store(y+8*(col+1),bits(s1)) ||
           !store(y+8*(n+col+1),bits(_mm_unpackhi_pd(s1,s1))) ||
           !store(y+8*(col+2),bits(s2)) ||
           !store(y+8*(n+col+2),bits(_mm_unpackhi_pd(s2,s2))) ||
           !store(y+8*(col+3),bits(s3)) ||
           !store(y+8*(n+col+3),bits(_mm_unpackhi_pd(s3,s3)))){ok=false;break;}
    }
    for(;ok && col<n;++col){
        auto sum=_mm_setzero_pd();
        for(unsigned k=0;k<1024;k+=8){
            auto rows=_mm_set_pd(number(raw(h+1024+k)),number(raw(h+k)));
            auto weight=_mm_set1_pd(number(raw(w+1024*col+k)));
            sum=_mm_add_pd(sum,_mm_mul_pd(rows,weight));
        }
        if(!store(y+8*col,bits(sum)) ||
           !store(y+8*(n+col),bits(_mm_unpackhi_pd(sum,sum)))){ok=false;break;}
    }
    _mm_setcsr(saved);
    return ok ? 0 : 3;
}
