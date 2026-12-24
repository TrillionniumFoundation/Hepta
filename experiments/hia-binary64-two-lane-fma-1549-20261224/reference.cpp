#include <bit>
#include <cstdint>
#include <immintrin.h>
struct Pair {uint64_t lo,hi;};
static inline uint64_t canon(uint64_t x){return (x&UINT64_C(0x7fffffffffffffff))>UINT64_C(0x7ff0000000000000)?UINT64_C(0x7ff8000000000000):x;}
static inline Pair val(uint64_t a,uint64_t b,uint64_t c,uint64_t d,uint64_t e,uint64_t f){
 __m128d av=_mm_castsi128_pd(_mm_set_epi64x(std::bit_cast<int64_t>(d),std::bit_cast<int64_t>(a)));
 __m128d bv=_mm_castsi128_pd(_mm_set_epi64x(std::bit_cast<int64_t>(e),std::bit_cast<int64_t>(b)));
 __m128d cv=_mm_castsi128_pd(_mm_set_epi64x(std::bit_cast<int64_t>(f),std::bit_cast<int64_t>(c)));
 Pair v=std::bit_cast<Pair>(_mm_fmadd_pd(av,bv,cv));return {canon(v.lo),canon(v.hi)};
}
extern "C" Pair pair_ref(uint64_t a,uint64_t b,uint64_t c,uint64_t d,uint64_t e,uint64_t f){return val(a,b,c,d,e,f);}
extern "C" Pair pair_scoped(uint64_t a,uint64_t b,uint64_t c,uint64_t d,uint64_t e,uint64_t f){
 unsigned old=_mm_getcsr();_mm_setcsr(0x1f80);asm volatile("" : "+r"(a),"+r"(b),"+r"(c),"+r"(d),"+r"(e),"+r"(f) : : "memory");Pair v=val(a,b,c,d,e,f);asm volatile("" : "+r"(v.lo),"+r"(v.hi) : : "memory");_mm_setcsr(old);return v;
}
