#include <cstdint>
using U = std::uint64_t;
constexpr U sign = U{1} << 63;
constexpr U one = 0x3ff0000000000000ULL;
constexpr U half = 0x3fe0000000000000ULL;

extern "C" U cpp_rule(U a, U l, U u) {
    if (a > 5) return 7;
    if (l == sign) l = 0;
    if (u == sign) u = 0;
    if (l > one || u > one) return 6;
    if (l > u) return 8;
    if (a < 4) return a;
    return l > half ? 5 : (u < half ? 4 : a);
}

static inline U pick(bool condition, U yes, U no) {
    U mask = U{0} - U{condition};
    return (yes & mask) | (no & ~mask);
}

extern "C" U cpp_select(U a, U l, U u) {
    l = pick(l == sign, 0, l);
    u = pick(u == sign, 0, u);
    U t = pick(l > half, 5, pick(u < half, 4, a));
    U p = pick(a < 4, a, t);
    U q = pick(l > u, 8, p);
    return pick(a > 5, 7, pick((l > one) | (u > one), 6, q));
}
