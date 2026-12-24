#include <cstdint>
extern "C" std::uint64_t edge_swap(std::uint64_t a,std::uint64_t b,std::uint64_t n) {
    while(n!=0){auto t=a;a=b;b=t;--n;}
    return a*1000+b;
}
