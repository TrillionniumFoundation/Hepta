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

template<bool product> static inline u64 scalar(u64 a,u64 b){
    const unsigned saved=_mm_getcsr();
    _mm_setcsr(0x1f80);
    auto x=_mm_set_sd(number(a)),y=_mm_set_sd(number(b));
    const u64 answer=bits(product ? _mm_mul_sd(x,y) : _mm_add_sd(x,y));
    _mm_setcsr(saved);
    return (answer&0x7fffffffffffffffULL)>infinity ? quiet : answer;
}
extern "C" u64 add64(u64 a,u64 b){return scalar<false>(a,b);}
extern "C" u64 mul64(u64 a,u64 b){return scalar<true>(a,b);}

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
template<bool paired> static u64 run(const Byte* h,u64 a,const Byte* w,u64 b,Byte* y,u64 c,u64 n){
    if(auto r=guard(h,a))return r<<32;
    if(auto r=guard(w,b))return r<<32;
    if(auto r=guard(y,c))return r<<32;
    if(overlap(h,a,y,c)||overlap(w,b,y,c))return 4ULL<<32;
    if(!n || n>512 || a!=2048 || b!=1024*n || c!=16*n)return 1;
    if(!valid(h,a) || !valid(w,b))return 2;
    const unsigned saved=_mm_getcsr();
    _mm_setcsr(0x1f80);
    bool ok=true;
    if constexpr(paired){
        for(u64 col=0;col<n;++col){
            auto sum=_mm_setzero_pd();
            for(unsigned k=0;k<1024;k+=8){
                auto rows=_mm_set_pd(number(raw(h+1024+k)),number(raw(h+k)));
                auto weight=_mm_set1_pd(number(raw(w+1024*col+k)));
                sum=_mm_add_pd(sum,_mm_mul_pd(rows,weight));
            }
            if(!store(y+8*col,bits(sum)) ||
               !store(y+8*(n+col),bits(_mm_unpackhi_pd(sum,sum)))){ok=false;break;}
        }
    }else{
        for(u64 row=0;row<2 && ok;++row)for(u64 col=0;col<n;++col){
            auto sum=_mm_setzero_pd();
            for(unsigned k=0;k<1024;k+=8){
                const auto x=_mm_set_sd(number(raw(h+row*1024+k)));
                const auto z=_mm_set_sd(number(raw(w+col*1024+k)));
                sum=_mm_add_sd(sum,_mm_mul_sd(x,z));
            }
            if(!store(y+8*(row*n+col),bits(sum))){ok=false;break;}
        }
    }
    _mm_setcsr(saved);
    return ok ? 0 : 3;
}
extern "C" u64 serial(const Byte*h,u64 a,const Byte*w,u64 b,Byte*y,u64 c,u64 n){
    return run<false>(h,a,w,b,y,c,n);
}
extern "C" u64 paired(const Byte*h,u64 a,const Byte*w,u64 b,Byte*y,u64 c,u64 n){
    return run<true>(h,a,w,b,y,c,n);
}
