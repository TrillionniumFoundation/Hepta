#include <immintrin.h>
#include <cstdint>

using u8 = std::uint8_t;
using u64 = std::uint64_t;
constexpr u64 max_bytes = 1ULL << 24;

static inline bool horizontal(u8 c) { return c == 9 || c == 32; }

template<bool lint>
static inline __attribute__((always_inline)) u64 vector_stats(const u8* p, u64 length) {
    if (length == 0 || length > max_bytes) return 0;
    u64 carry = 0, high = 0, low = lint && horizontal(p[length-1]);
    const auto tab = _mm512_set1_epi8(9);
    const auto lf = _mm512_set1_epi8(10);
    const auto space = _mm512_set1_epi8(32);
    for (u64 j = 0; j < length; j += 64) {
        u64 rem = length - j;
        u64 active = rem < 64 ? (1ULL << rem) - 1 : ~0ULL;
        auto v = _mm512_maskz_loadu_epi8(active, p+j);
        u64 lines = _mm512_cmpeq_epi8_mask(v, lf);
        u64 blanks = _mm512_cmpeq_epi8_mask(v, space);
        if constexpr (lint) {
            u64 tabs = _mm512_cmpeq_epi8_mask(v, tab);
            u64 end = lines | _mm512_cmpeq_epi8_mask(v, _mm512_set1_epi8(13));
            u64 horizontal = tabs | blanks;
            high += __builtin_popcountll(tabs);
            low += __builtin_popcountll(end & ((horizontal << 1) | carry));
            carry = horizontal >> 63;
        } else {
            u64 controls = _mm512_cmple_epu8_mask(_mm512_sub_epi8(v, tab), _mm512_set1_epi8(4));
            u64 words = active & ~(blanks | controls);
            high += __builtin_popcountll(lines);
            low += __builtin_popcountll(words & ~((words << 1) | carry));
            carry = words >> 63;
        }
    }
    return (high << 32) | low;
}

struct Stats { u64 wc, lint; };
static_assert(sizeof(Stats) == 16);

extern "C" Stats paired(const u8* p, u64 length) {
    return {vector_stats<false>(p, length), vector_stats<true>(p, length)};
}

extern "C" Stats fused(const u8* p, u64 length) {
    if (length == 0 || length > max_bytes) return {};
    u64 last_word = 0, last_blank = 0, breaks = 0, words = 0, tabs = 0;
    u64 tails = horizontal(p[length-1]);
    const auto tab = _mm512_set1_epi8(9);
    const auto lf = _mm512_set1_epi8(10);
    const auto space = _mm512_set1_epi8(32);
    for (u64 j = 0; j < length; j += 64) {
        u64 rem = length - j;
        u64 active = rem < 64 ? (1ULL << rem) - 1 : ~0ULL;
        auto v = _mm512_maskz_loadu_epi8(active, p+j);
        u64 lines = _mm512_cmpeq_epi8_mask(v, lf);
        u64 blanks = _mm512_cmpeq_epi8_mask(v, space);
        u64 controls = _mm512_cmple_epu8_mask(_mm512_sub_epi8(v, tab), _mm512_set1_epi8(4));
        u64 word = active & ~(blanks | controls);
        u64 tab_mask = _mm512_cmpeq_epi8_mask(v, tab);
        u64 end = lines | _mm512_cmpeq_epi8_mask(v, _mm512_set1_epi8(13));
        u64 blank = tab_mask | blanks;
        breaks += __builtin_popcountll(lines);
        words += __builtin_popcountll(word & ~((word << 1) | last_word));
        tabs += __builtin_popcountll(tab_mask);
        tails += __builtin_popcountll(end & ((blank << 1) | last_blank));
        last_word = word >> 63;
        last_blank = blank >> 63;
    }
    return {(breaks << 32) | words, (tabs << 32) | tails};
}
