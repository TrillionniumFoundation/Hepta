// Same unsigned bit-pattern rules. Each PART compiles in an isolated translation unit.
using U = __UINT64_TYPE__;
constexpr U sign=U(1)<<63;
constexpr U inf=U(0x7ff)<<52;
inline bool finite_word(U v) { return (v & (sign-1)) < inf; }

#define EXTERNAL extern "C" __attribute__((noinline, aligned(16)))
#if PART == 0
EXTERNAL U cpp_wsp_quality_gate(U m,U r,U c,U j,U minimum,U scope) {
    bool ok=finite_word(m)&finite_word(r)&finite_word(c)&finite_word(j)&finite_word(minimum);
    return U(!ok) | U(m>sign)<<1 | U(r>sign)<<2 | U(c>sign)<<3 |
           U((j>=sign)|(j<=minimum))<<4 | U(minimum>=sign)<<5 | U(scope!=2)<<6;
}
#elif PART == 1
EXTERNAL U cpp_wsp_clock_select(U parent,U candidate,U tick,U want) {
    return ((tick==want)&(tick<7))?candidate:parent;
}
#elif PART == 2
EXTERNAL U cpp_wsp_local_fosd_select(U a,U b,U cdf,U mean,U scope) {
    bool allow=(a-1<3) & ((b==0)|(b-4<2)) & ((cdf<inf)|(cdf==sign)) &
               (mean-1<inf-1) & (scope==1);
    return allow?b:a;
}
#elif PART == 3
EXTERNAL U cpp_weighted(U x,U gain,U bias,U charge) {
    return x*gain+bias-charge;
}
#elif PART == 4
EXTERNAL U cpp_merge_bits(U a,U b,U mask) {
    return (a&mask)|b;
}
#else
#error Unknown function
#endif
