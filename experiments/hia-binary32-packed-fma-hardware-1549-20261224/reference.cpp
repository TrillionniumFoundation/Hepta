#include <bit>
#include <cstdint>
#include <immintrin.h>
static inline uint32_t canon(uint32_t x){return (x&UINT32_C(0x7fffffff))>UINT32_C(0x7f800000)?UINT32_C(0x7fc00000):x;}
static inline uint64_t val(uint64_t a,uint64_t b,uint64_t c){__m128 av=_mm_castsi128_ps(_mm_cvtsi64_si128(std::bit_cast<int64_t>(a))),bv=_mm_castsi128_ps(_mm_cvtsi64_si128(std::bit_cast<int64_t>(b))),cv=_mm_castsi128_ps(_mm_cvtsi64_si128(std::bit_cast<int64_t>(c)));uint64_t v=std::bit_cast<uint64_t>(_mm_cvtsi128_si64(_mm_castps_si128(_mm_fmadd_ps(av,bv,cv))));return (uint64_t)canon(v)|((uint64_t)canon(v>>32)<<32);}
extern "C" uint64_t fma_ref(uint64_t a,uint64_t b,uint64_t c){return val(a,b,c);}
extern "C" uint64_t fma_scoped(uint64_t a,uint64_t b,uint64_t c){unsigned old=_mm_getcsr();_mm_setcsr(0x1f80);asm volatile("" : "+r"(a),"+r"(b),"+r"(c) : : "memory");uint64_t v=val(a,b,c);asm volatile("" : "+r"(v) : : "memory");_mm_setcsr(old);return v;}
