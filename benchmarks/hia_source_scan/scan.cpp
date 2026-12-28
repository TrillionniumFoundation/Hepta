#include <cstdint>
#include <limits>

using std::uint64_t;
using std::uint8_t;
using std::uintptr_t;

template<bool LineFeed>
static uint64_t scan(const uint8_t *data, uint64_t n) {
    if (n > (1u << 20)) return 1ull << 32;
    if (!n) return 0;
    if (!data) return 2ull << 32;
    if (reinterpret_cast<uintptr_t>(data) > std::numeric_limits<uintptr_t>::max() - n)
        return 3ull << 32;
    std::uint32_t total = 0;
    for (uint64_t i = 0; i < n; ++i)
        total += LineFeed ? (data[i] == 10) : ((data[i] & 192) != 128);
    return total;
}

extern "C" uint64_t count_lf(const uint8_t *data, uint64_t n) {
    return scan<true>(data, n);
}

extern "C" uint64_t count_starts(const uint8_t *data, uint64_t n) {
    return scan<false>(data, n);
}
