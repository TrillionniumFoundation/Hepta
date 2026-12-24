#include <bit>
#include <cmath>
#include <cstdint>
#include <xmmintrin.h>
static inline uint64_t val(uint64_t a,uint64_t b,uint64_t c){double x=std::fma(std::bit_cast<double>(a),std::bit_cast<double>(b),std::bit_cast<double>(c));return std::isnan(x)?UINT64_C(0x7ff8000000000000):std::bit_cast<uint64_t>(x);}
extern "C" uint64_t fma_ref(uint64_t a,uint64_t b,uint64_t c){return val(a,b,c);}
extern "C" uint64_t fma_scoped(uint64_t a,uint64_t b,uint64_t c){unsigned old=_mm_getcsr();_mm_setcsr(0x1f80);asm volatile("" : "+r"(a),"+r"(b),"+r"(c) : : "memory");uint64_t v=val(a,b,c);asm volatile("" : "+r"(v) : : "memory");_mm_setcsr(old);return v;}
