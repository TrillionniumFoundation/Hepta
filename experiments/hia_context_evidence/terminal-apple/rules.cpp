#include <cstdint>
using U = std::uint64_t;
constexpr U sign = U{1} << 63;
constexpr U one = 0x3ff0000000000000ULL;
constexpr U half = 0x3fe0000000000000ULL;

extern "C" U cpp_rule(U action, U bits) {
    if (action > 5) return 7;
    if (bits > one && bits != sign) return 6;
    if (action < 4) return action;
    return bits > half && bits <= one ? 5 : 4;
}

static inline U pick(bool condition, U yes, U no) {
    U mask = U{0} - U{condition};
    return (yes & mask) | (no & ~mask);
}

extern "C" U cpp_select(U action, U bits) {
    U p = pick(bits == sign, 0, bits);
    U terminal = 4 + U{p > half};
    U chosen = pick(action < 4, action, terminal);
    return pick(action > 5, 7, pick(p > one, 6, chosen));
}
