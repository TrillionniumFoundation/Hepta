// Matched explicit NEON control, with the same bounded borrowed-buffer ABI.
#include <arm_neon.h>
#include <cstdint>

template<bool LF>
static uint64_t scan(const uint8_t *data, uint64_t n) {
    if (n > (1u << 20)) return 1ull << 32;
    if (!n) return 0;
    if (!data) return 2ull << 32;
    if (reinterpret_cast<uintptr_t>(data) > UINTPTR_MAX - n) return 3ull << 32;
    uint32_t count = 0;
    while (n >= 128) {
        uint8x16_t bins[8] = {};
        unsigned blocks = n / 128 > 255 ? 255 : n / 128;
        for (unsigned i = 0; i < blocks; ++i) {
            for (unsigned j = 0; j < 8; ++j) {
                uint8x16_t x = vld1q_u8(data + 16*j);
                uint8x16_t hit = LF ? vceqq_u8(x, vdupq_n_u8(10))
                                    : vcgtq_s8(vreinterpretq_s8_u8(x), vdupq_n_s8(-65));
                bins[j] = vsubq_u8(bins[j], hit);
            }
            data += 128;
        }
        n -= 128 * blocks;
        for (auto bin : bins) count += vaddlvq_u8(bin);
    }
    for (uint64_t i = 0; i < n; ++i)
        count += LF ? data[i] == 10 : (data[i] & 192) != 128;
    return count;
}

extern "C" uint64_t count_lf(const uint8_t *data, uint64_t n) {
    return scan<true>(data, n);
}
extern "C" uint64_t count_starts(const uint8_t *data, uint64_t n) {
    return scan<false>(data, n);
}
