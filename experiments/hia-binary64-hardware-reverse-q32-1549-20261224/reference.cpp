#include <bit>
#include <cstdint>
#include <cmath>
#include <utility>
#include <xmmintrin.h>
template<bool S,bool Q> static inline std::pair<uint32_t,uint64_t> pair(uint64_t bits){
 double x=std::bit_cast<double>(bits);
 if(std::isnan(x))return {1,0};
 if(std::isinf(x))return {2,0};
 if constexpr(Q)x*=4294967296.0;
 double q=std::nearbyint(x);
 if(!std::isfinite(q))return {3,0};
 if constexpr(S){if(q< -9223372036854775808.0 || q>=9223372036854775808.0)return {3,0};return {0,std::bit_cast<uint64_t>((int64_t)q)};}
 else{if(q<0.0 || q>=18446744073709551616.0)return {3,0};return {0,(uint64_t)q};}
}
template<bool S,bool Q,bool V> static inline uint64_t value(uint64_t x){auto p=pair<S,Q>(x);if constexpr(V)return p.second;else return p.first;}
template<bool S,bool Q,bool V> static inline uint64_t scoped(uint64_t x){
 unsigned old=_mm_getcsr();_mm_setcsr(0x1f80);asm volatile("" : "+r"(x) : : "memory");uint64_t v=value<S,Q,V>(x);asm volatile("" : "+r"(v) : : "memory");_mm_setcsr(old);return v;
}
#define EXPORT(N,S,Q,V,T) extern "C" T ref_##N(uint64_t x){return (T)value<S,Q,V>(x);} extern "C" T scope_##N(uint64_t x){return (T)scoped<S,Q,V>(x);}
EXPORT(u64_status,false,false,false,uint32_t)
EXPORT(u64_value,false,false,true,uint64_t)
EXPORT(u64_q32_status,false,true,false,uint32_t)
EXPORT(u64_q32_value,false,true,true,uint64_t)
EXPORT(i64_q32_status,true,true,false,uint32_t)
EXPORT(i64_q32_value,true,true,true,uint64_t)
