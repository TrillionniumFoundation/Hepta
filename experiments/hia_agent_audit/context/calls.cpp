// Separate order-balanced discovery and evaluation in fresh processes.
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <dlfcn.h>
#include <time.h>

using Word = std::uint64_t;
using Func = Word(*)(Word);
Word ns() {
    timespec ts{};
    if(clock_gettime(CLOCK_MONOTONIC_RAW, &ts)) std::abort();
    return Word(ts.tv_sec)*1000000000 + ts.tv_nsec;
}
Word expected(Word x) {return ((x ^ 90u) + 46u) & 255u;}

int main(int argc, char **argv) {
    if (argc!=2) return 1;
    const bool training = !std::strcmp(argv[1],"search");
    const int selected = !std::strcmp(argv[1],"reg") ? 1 : !std::strcmp(argv[1],"imm") ? 2 : 0;
    if (!training && !selected) return 2;
    const char *files[]={"./base.so","./reg.so","./imm.so"};
    std::array<Func,3> f{};
    for(int k=0;k<3;k++) {
        if (!training && k && k!=selected) continue;
        auto handle = dlopen(files[k],RTLD_NOW|RTLD_LOCAL);
        if (!handle) return 3;
        f[k] = reinterpret_cast<Func>(dlsym(handle,"adjust"));
        if (!f[k]) return 4;
        for(unsigned x=0;x<256;x++)
            for(Word mask : std::array<Word,2>{0,~Word(255)})
                if (f[k](x|mask)!=expected(x)) return 5;
    }
    std::array<Word,4096> data{};
    // Selection sees uniformly permuted bytes. Held-out data include
    // independent high register bits and a 7/8 mass on low byte zero.
    Word state=0x6a09e667f3bcc909ULL;
    Word sum=0;
    for(unsigned j=0;j<data.size();j++) {
        state=state*6364136223846793005ULL+1442695040888963407ULL;
        data[j] = training ? (j*197+119)&255u :
            ((state & ~Word(255)) | (j%8==0 ? (state>>56) : 0));
        sum+=expected(data[j]);
    }
    const int design[][3]={{0,1,2},{1,2,0},{2,0,1},{2,1,0},{1,0,2},{0,2,1}};
    for(int r=training ? -6 : -2;r<(training ? 12 : 32);r++) {
        const unsigned loop=training || r<0 ? 256 : 32768;
        for(int i=0;i<(training ? 3 : 2);i++) {
            int k=training ? design[(r+6)%6][i] : ((r+2+i)%2)*selected;
            auto call=f[k];
            Word observed=0;
            Word start=ns();
            for(unsigned turn=0;turn<loop;turn++)
                for(auto x:data) observed+=call(x);
            Word elapsed=ns()-start;
            if(observed!=sum*loop || !elapsed) return 6;
            if(r>=0) std::printf("%d %d %llu %llu\n",r,k,
               static_cast<unsigned long long>(observed),static_cast<unsigned long long>(elapsed));
        }
    }
}
