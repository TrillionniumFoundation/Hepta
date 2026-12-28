// Android AAPCS64, little-endian and live caller-owned allocations.
#include <cstdint>
#include <cstring>

namespace {
using U=uint64_t;
using W=uint32_t;
using B=uint8_t;
struct Row { W ok; U value; };

static inline U guard(const B *p,U size) {
    if (size>(1u<<20)) return 1;
    if (!size) return 0;
    if (!p) return 2;
    return uintptr_t(p)>UINT64_MAX-size ? 3 : 0;
}
static inline bool overlap(const B *p,U n,B *q,U cap) {
    return n && cap && uintptr_t(p)<uintptr_t(q)+cap && uintptr_t(q)<uintptr_t(p)+n;
}

template<bool Checked>
static inline Row parse(const B *source,U n,U a,U b) {
    if (b>n) return {};
    constexpr U q=UINT64_MAX/10;
    if constexpr (Checked) {
        if (a>=b || (b-a>1 && source[a]=='0')) return {};
        U value=0;
        for (;a<b;++a) {
            const U digit=U(source[a])-'0';
            if (digit>9 || value>q || (value==q && digit>5)) return {};
            value=value*10+digit;
        }
        return {1,value};
    } else {
        U remaining=b-a-1;
        if (remaining>19) return {};
        U value=U(source[a++])-'0';
        if (value>9) return {};
        if (!remaining) return {1,value};
        if (!value) return {};
        if (remaining==19) {
            for (U i=0;i<18;++i) {
                const U digit=U(source[a++])-'0';
                if (digit>9) return {};
                value=value*10+digit;
            }
            const U digit=U(source[a])-'0';
            if (digit>9 || value>q || (value==q && digit>5)) return {};
            return {1,value*10+digit};
        }
        do {
            const U digit=U(source[a++])-'0';
            if (digit>9) return {};
            value=value*10+digit;
        } while (--remaining);
        return {1,value};
    }
}

template<bool Checked>
static inline U convert(const B *p,U n,const B *indices,U size,B *dst,U cap) {
    if (U k=guard(p,n)) return k<<32;
    if (U k=guard(indices,size)) return k<<32;
    if (U k=guard(dst,cap)) return k<<32;
    if (overlap(p,n,dst,cap) || overlap(indices,size,dst,cap)) return U(4)<<32;
    if (size%8) return UINT32_MAX;
    const U count=size/8;
    if (count*12>cap) return UINT32_MAX-1;
    for (U i=0;i<count;++i) {
        W a,b;
        std::memcpy(&a,indices+i*8,4);
        std::memcpy(&b,indices+i*8+4,4);
        Row row=parse<Checked>(p,n,a,b);
        std::memcpy(dst+i*12,&row.ok,4);
        std::memcpy(dst+i*12+4,&row.value,8);
    }
    return count;
}
}

extern "C" U cpp_decimal(const B *p,U n,const B *s,U z,B *d,U cap) {
    return convert<false>(p,n,s,z,d,cap);
}
extern "C" U cpp_checked(const B *p,U n,const B *s,U z,B *d,U cap) {
    return convert<true>(p,n,s,z,d,cap);
}
