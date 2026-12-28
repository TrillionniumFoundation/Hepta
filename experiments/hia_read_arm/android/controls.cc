// Matched, explicit 16-byte and scalar controls. C linkage and no C++ runtime.
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#ifdef __aarch64__
#include <arm_neon.h>
#endif

using U = uint64_t;
using B = uint8_t;
using V = B __attribute__((vector_size(16)));
static inline bool name(B b) { return unsigned((b|32)-'a')<26 || b=='_'; }
static inline bool digit(B b) { return unsigned(b-'0')<10; }

static inline U compact(V v) {
#ifdef __aarch64__
    const auto packed = vshrn_n_u16(vreinterpretq_u16_u8((uint8x16_t)v),4);
    return vget_lane_u64(vreinterpret_u64_u8(packed),0);
#else
    U bits=0;
    for (int i=0; i<16; ++i) bits |= U(v[i]&15)<<(4*i);
    return bits;
#endif
}

struct Sum {
#ifdef __aarch64__
    uint32x4_t accum = vdupq_n_u32(0);
    void update(V v) {
        const auto pairs=vpaddlq_u8((uint8x16_t)(v&B(1)));
        accum=vpadalq_u16(accum,pairs);
    }
    unsigned value() const { return vaddvq_u32(accum); }
#else
    unsigned n=0;
    void update(V v) { for (int i=0;i<16;++i) n+=v[i]&1; }
    unsigned value() const { return n; }
#endif
};

template<bool vectorize>
static inline U counter(const B *p,U n) {
    if (n>(1u<<20)) return U(1)<<32;
    if (!n) return 0;
    if (!p) return U(2)<<32;
    if (reinterpret_cast<uintptr_t>(p)>UINTPTR_MAX-n) return U(3)<<32;
    const B *end=p+n;
    unsigned tokens=0;
    while (p!=end) {
        if constexpr (vectorize) {
            if (end-p>=16) {
                Sum total;
                V previous{};
                U active=UINT64_MAX;
                for (;;) {
                    V x;
                    memcpy(&x,p,sizeof(x));
                    const V a=x&B(127);
                    const V heads=V(((a&B(95))-B(65))<B(26))|V(a==B(95));
                    const V chars=heads|V(((a^B(1))-B(47))<B(11));
                    const V prev=__builtin_shufflevector(previous,chars,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30);
                    const V repeat=prev&chars;
                    const V punct=V((a&B(58))==B(40))|V((a&B(123))==B(58))|V((a&B(63))==B(61));
                    const V candidates=~(repeat|V(a==B(32))|V(a==B(10)));
                    const V bad=V(x>=B(128))|(candidates&~(heads|punct));
                    U stop=compact(bad)&active;
                    if (stop || active!=UINT64_MAX) {
                        U first=stop&-stop;
                        U keep=compact(candidates)&active&(first-1);
                        tokens+=total.value()+(__builtin_popcountll(keep)>>2);
                        if (!stop) return tokens;
                        p+=__builtin_ctzll(stop)>>2;
                        break;
                    }
                    total.update(candidates);
                    previous=chars;
                    p+=16;
                    if (p==end) return tokens+total.value();
                    if (end-p<16) {
                        active=UINT64_MAX<<((16-(end-p))*4);
                        p=end-16;
                    }
                }
                if (end-p>=33 && *p=='{') {
                    ++p;
                    ++tokens;
                    if (!memcmp(p,"\"value\":",8)) { p+=8; tokens+=2; }
                    else if (!memcmp(p,"\"mode\":\"",8)) { p+=7; tokens+=2; }
                    else if (!memcmp(p,"\"function\":\"",12)) { p+=11; tokens+=2; }
                    continue;
                }
            }
        }
        B c=*p++;
        if (c==' ' || c=='\t' || c=='\r' || c=='\n') continue;
        if (name(c)) {
            while (p!=end && (name(*p) || digit(*p) || *p=='.')) ++p;
        } else if (digit(c)) {
            while (p!=end && digit(*p)) ++p;
        } else if (c=='"') {
            for (;;) {
                if (p==end) return UINT32_MAX;
                B b=*p++;
                if (b=='"') break;
                if (b=='\\') {
                    if (p==end) return UINT32_MAX;
                    switch (*p++) {
                        case '\\': case '"': case '/': case 'b':
                        case 'f': case 'n': case 'r': case 't': break;
                        default: return UINT32_MAX;
                    }
                } else if (b<32 || b>126) return UINT32_MAX;
            }
        } else {
            switch (c) {
                case '(': case ')': case '{': case '}': case '[': case ']':
                case ',': case ':': case '=': case '-': case '>': case '*': break;
                default: return UINT32_MAX;
            }
        }
        ++tokens;
    }
    return tokens;
}

extern "C" U cpp_neon(const B *p,U n) { return counter<true>(p,n); }
extern "C" U cpp_scalar(const B *p,U n) { return counter<false>(p,n); }
