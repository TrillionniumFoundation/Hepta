#include <cstdint>
#include <limits>

using Word = std::uint64_t;
constexpr Word unknown = std::numeric_limits<Word>::max();

static inline Word checked_score(Word base, Word fee) noexcept {
    if (base == 0 || base > unknown - fee) return unknown;
    return base + fee;
}

extern "C" __attribute__((noinline)) Word cpp_checked(
        Word direct, Word p, Word l, Word pc, Word lc, Word gain) noexcept {
    if (gain == 0 || direct == unknown || direct <= gain) return 0;
    const Word a = checked_score(p, pc);
    const Word b = checked_score(l, lc);
    const Word budget = direct - gain;
    if (a == b) return 0;
    if (a < b) return a <= budget ? 1 : 0;
    return b <= budget ? 2 : 0;
}

static inline Word mask(bool condition) noexcept {
    return Word{0} - static_cast<Word>(condition);
}

extern "C" __attribute__((noinline)) Word cpp_mask(
        Word direct, Word p, Word l, Word pc, Word lc, Word gain) noexcept {
    const Word remaining = direct - gain;
    const Word limit = remaining & mask((direct != unknown) & (remaining < direct));
    const Word a = p + pc;
    const Word b = l + lc;
    const Word x = a | mask(a <= pc);
    const Word y = b | mask(b <= lc);
    return Word((x < y) & (x <= limit)) | (Word((y < x) & (y <= limit)) << 1);
}
