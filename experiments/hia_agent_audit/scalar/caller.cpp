#include <array>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <dlfcn.h>
#include <time.h>
using Fn = std::uint64_t(*)(std::uint64_t);
static std::uint64_t ns() {
    timespec t{};
    if (clock_gettime(CLOCK_MONOTONIC_RAW, &t) != 0) std::abort();
    return std::uint64_t(t.tv_sec)*1000000000 + t.tv_nsec;
}
static std::uint64_t reference(std::uint64_t x) { return ((x ^ 90u) + 46u) & 255u; }
int main() {
    std::array<Fn,4> fn{};
    std::array<const char*,4> paths{"./original.so","./candidate.so","./rust.so","./cpp.so"};
    for (int k=0;k<4;++k) {
        auto p = dlopen(paths[k], RTLD_NOW|RTLD_LOCAL);
        if (!p) return 1;
        fn[k] = reinterpret_cast<Fn>(dlsym(p,"adjust"));
        if (!fn[k]) return 2;
        for (unsigned x=0;x<256;x++) {
            if (fn[k](x)!=reference(x) || fn[k](~std::uint64_t(255)|x)!=reference(x)) return 3;
        }
    }
    std::array<std::uint64_t,4096> data{};
    unsigned orders[4][4]={{0,1,3,2},{1,2,0,3},{2,3,1,0},{3,0,2,1}};
    for (int dist=0;dist<2;dist++) {
        std::uint64_t expected=0;
        for (unsigned j=0;j<data.size();j++) {
            data[j]=(dist && j%10 ? 0 : (j*197+119)&255u);
            expected+=reference(data[j]);
        }
        for (int r=-4;r<24;r++) {
            for (unsigned i:orders[(r+4)%4]) {
                Fn f=fn[i];
                std::uint64_t sum=0;
                auto start=ns();
                for (unsigned it=0;it<256;it++)
                    for (auto x:data) sum+=f(x);
                auto elapsed=ns()-start;
                if (sum!=expected*256) return 4;
                if (r>=0) std::printf("%d %d %u %llu\n",dist,r,i,
                    static_cast<unsigned long long>(elapsed));
            }
        }
    }
}
