#include <cstdint>
#include <limits>

extern "C" uint64_t both(const uint8_t *p, uint64_t n) {
    if (n > 65535) return 1ull << 32;
    if (!n) return 0;
    if (!p) return 2ull << 32;
    if (reinterpret_cast<uintptr_t>(p) > std::numeric_limits<uintptr_t>::max() - n)
        return 3ull << 32;
    uint32_t lf = 0, lead = 0;
    for (uint64_t i = 0; i < n; ++i) {
        lf += (p[i] == 10);
        lead += (p[i] & 192) != 128;
    }
    return lf + (lead << 16);
}
