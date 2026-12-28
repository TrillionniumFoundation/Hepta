// C++17 counterpart. The counter is the measured cpp_table in a separate TU.
#include <stdint.h>
#include <string.h>
using U=uint64_t;
using B=uint8_t;
extern "C" U cpp_table(const B *,U);

namespace {
struct Alphabet {
    B code[256]{};
    constexpr Alphabet() {
        for (unsigned x=0;x<256;++x) {
            B v=255;
            if (x==' ' || x=='\t' || x=='\r' || x=='\n') v=0;
            else if ((x|32)-'a'<26 || x=='_') v=1;
            else if (x-'0'<10) v=2;
            else if (x=='.') v=3;
            else if (x=='"') v=4;
            else if (x=='(' || x==')' || x=='{' || x=='}' || x=='[' || x==']' ||
                     x==',' || x==':' || x=='=' || x=='-' || x=='>' || x=='*') v=128+x;
            code[x]=v;
        }
    }
};
constexpr Alphabet classes;
static inline U guard(const void *p,U n) {
    if (n>(1u<<20)) return U(1)<<32;
    if (!n) return 0;
    if (!p) return U(2)<<32;
    if (reinterpret_cast<uintptr_t>(p)>UINTPTR_MAX-n) return U(3)<<32;
    return 0;
}
}

extern "C" U cpp_lex(const B *p,U n,B *out,U cap) {
    if (auto s=guard(p,n)) return s;
    if (auto s=guard(out,cap)) return s;
    auto src=reinterpret_cast<uintptr_t>(p),dst=reinterpret_cast<uintptr_t>(out);
    if (n && cap && src+n>dst && dst+cap>src) return U(4)<<32;
    const U count=cpp_table(p,n);
    if (count>n) return UINT32_MAX;
    if (count*12>cap) return UINT32_MAX-1;
    U cursor=0;
    for (U row=0;row<count;++row) {
        unsigned tag;
        U begin;
        do {
            if (cursor>=n) __builtin_trap();
            begin=cursor;
            tag=classes.code[p[cursor++]];
        } while (!tag);
        if (tag==1) {
            while (cursor<n && unsigned(classes.code[p[cursor]]-1)<3) ++cursor;
        } else if (tag==2) {
            while (cursor<n && unsigned(p[cursor]-'0')<10) ++cursor;
        } else if (tag==4) {
            tag=3;
            for (;;) {
                if (cursor>=n) __builtin_trap();
                auto b=p[cursor++];
                if (b=='"') break;
                if (b=='\\') ++cursor;
            }
        }
        uint32_t fields[3]={tag,uint32_t(begin),uint32_t(cursor)};
        memcpy(out+12*row,fields,12);
    }
    return count;
}
