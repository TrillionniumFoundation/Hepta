#include <bit>
#include <cmath>
#include <cstdint>
#include <xmmintrin.h>
static inline double canon(double v){return std::isnan(v)?std::bit_cast<double>(UINT64_C(0x7ff8000000000000)):v;}
extern "C" uint64_t binary64_mixed_bits(uint64_t aa,uint64_t bb,uint64_t cc) {
 const unsigned old=_mm_getcsr();_mm_setcsr(0x1f80);
 double a=std::bit_cast<double>(aa),b=std::bit_cast<double>(bb),c=std::bit_cast<double>(cc);
 double p=canon(a*b),s=canon(p+c),d=canon(s-a),q=canon(d/b);
 uint64_t result=std::bit_cast<uint64_t>(canon(std::sqrt(std::bit_cast<double>(std::bit_cast<uint64_t>(q)&UINT64_C(0x7fffffffffffffff)))));
 asm volatile("" : "+r"(result) : : "memory");
 _mm_setcsr(old);return result;
}
