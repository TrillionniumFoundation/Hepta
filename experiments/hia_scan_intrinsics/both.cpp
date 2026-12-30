// Copyright 2026 TrillionniumFoundation
// SPDX-License-Identifier: Apache-2.0
#include <cstdint>
#include <immintrin.h>
#include <limits>

static_assert(WORDS == 1 || WORDS == 2 || WORDS == 4);

struct Counts {
    uint32_t lf = 0;
    uint32_t starts = 0;

    void add(__m512i block, __mmask64 live = UINT64_MAX) {
        // The continuation range 80..bf is exactly signed -128..-65.
        const auto a = _mm512_cmpeq_epi8_mask(block, _mm512_set1_epi8(10));
        const auto b = _mm512_cmpge_epi8_mask(block, _mm512_set1_epi8(-64));
        lf += _mm_popcnt_u64(a & live);
        starts += _mm_popcnt_u64(b & live);
    }

    void full(const uint8_t *p) { add(_mm512_loadu_si512(p)); }
};

// The caller keeps all n bytes readable for the duration of an accepted call.
extern "C" uint64_t both(const uint8_t *p, uint64_t n) {
    if (n > 65535) return 1ull << 32;
    if (!n) return 0;
    if (!p) return 2ull << 32;
    if (reinterpret_cast<uintptr_t>(p) > std::numeric_limits<uintptr_t>::max() - n)
        return 3ull << 32;

    Counts count;
    if constexpr (WORDS > 1) {
        while (n >= WORDS * 64) {
            count.full(p);
            count.full(p + 64);
            if constexpr (WORDS == 4) {
                count.full(p + 128);
                count.full(p + 192);
            }
            p += 64 * WORDS;
            n -= 64 * WORDS;
        }
    }
    while (n >= 64) {
        count.full(p);
        p += 64;
        n -= 64;
    }
    if (n) {
        const __mmask64 live = (1ull << n) - 1;
        count.add(_mm512_maskz_loadu_epi8(live, p), live);
    }
    return count.lf | (count.starts << 16);
}
