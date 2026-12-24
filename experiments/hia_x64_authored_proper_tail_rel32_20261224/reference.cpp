#include <cstdint>
#ifndef FACTOR
#define FACTOR 17
#endif
static __attribute__((noinline)) std::uint64_t helper(std::uint64_t a,std::uint64_t b){return a*std::uint64_t(FACTOR)+b;}
extern "C" std::uint64_t outer(std::uint64_t a,std::uint64_t b,std::uint64_t n){return helper(helper(a,b),n);}
