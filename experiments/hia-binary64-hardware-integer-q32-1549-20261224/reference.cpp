#include <bit>
#include <cstdint>
#include <xmmintrin.h>
template<bool S,bool Q> static inline uint64_t value(uint64_t x){
 double a;if constexpr(S)a=(double)std::bit_cast<int64_t>(x);else a=(double)x;
 if constexpr(Q)a*=0x1p-32;
 return std::bit_cast<uint64_t>(a);
}
template<bool S,bool Q> static inline uint64_t scoped(uint64_t x){
 unsigned old=_mm_getcsr();_mm_setcsr(0x1f80);
 asm volatile("" : "+r"(x) : : "memory");
 uint64_t v=value<S,Q>(x);asm volatile("" : "+r"(v) : : "memory");_mm_setcsr(old);return v;
}
#define EXPORT(N,S,Q) extern "C" uint64_t ref_##N(uint64_t x){return value<S,Q>(x);} extern "C" uint64_t scope_##N(uint64_t x){return scoped<S,Q>(x);}
EXPORT(u64,false,false)
EXPORT(i64,true,false)
EXPORT(u64_q32,false,true)
EXPORT(i64_q32,true,true)
