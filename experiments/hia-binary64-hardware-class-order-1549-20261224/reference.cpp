#include <bit>
#include <cstdint>
#include <cmath>
#include <xmmintrin.h>
static inline uint32_t classify(uint64_t a){
 switch(std::fpclassify(std::bit_cast<double>(a))){case FP_ZERO:return 0;case FP_SUBNORMAL:return 1;case FP_NORMAL:return 2;case FP_INFINITE:return 3;default:return 4;}
}
static inline uint32_t order(uint64_t aa,uint64_t bb){
 double a=std::bit_cast<double>(aa),b=std::bit_cast<double>(bb);
 if(std::isunordered(a,b))return 3;if(a==b)return 1;return a<b?0:2;
}
template<bool O> static inline uint32_t scoped(uint64_t a,uint64_t b){
 unsigned old=_mm_getcsr();_mm_setcsr(0x1f80);asm volatile("" : "+r"(a),"+r"(b) : : "memory");uint32_t v=O?order(a,b):classify(a);asm volatile("" : "+r"(v) : : "memory");_mm_setcsr(old);return v;
}
extern "C" uint32_t ref_classify(uint64_t a){return classify(a);}
extern "C" uint32_t ref_partial_order(uint64_t a,uint64_t b){return order(a,b);}
extern "C" uint32_t scope_classify(uint64_t a){return scoped<false>(a,0);}
extern "C" uint32_t scope_partial_order(uint64_t a,uint64_t b){return scoped<true>(a,b);}
