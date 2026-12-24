// Ordinary hardware binary64 mixed workload, exact raw u64 ABI.
#include <bit>
#include <cmath>
#include <cstdint>
static inline double canon(double v) {
    return std::isnan(v)?std::bit_cast<double>(UINT64_C(0x7ff8000000000000)):v;
}
extern "C" uint64_t binary64_mixed_bits(uint64_t aa,uint64_t bb,uint64_t cc) {
    double a=std::bit_cast<double>(aa),b=std::bit_cast<double>(bb),c=std::bit_cast<double>(cc);
    double p=canon(a*b);
    double s=canon(p+c);
    double d=canon(s-a);
    double q=canon(d/b);
    return std::bit_cast<uint64_t>(canon(std::sqrt(std::bit_cast<double>(std::bit_cast<uint64_t>(q)&UINT64_C(0x7fffffffffffffff)))));
}
