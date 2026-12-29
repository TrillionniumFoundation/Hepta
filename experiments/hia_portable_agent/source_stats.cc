#include <immintrin.h>
#include <cstdint>

using u8 = std::uint8_t;
using u64 = std::uint64_t;
constexpr u64 max_bytes = 1ULL << 24;

static inline bool horizontal(u8 c) { return c == 9 || c == 32; }
static inline bool ascii_space(u8 c) { return c == 32 || unsigned(c - 9) <= 4; }

extern "C" u64 wc_direct(const u8* p, u64 length) {
    if (length > max_bytes) return 0;
    u64 lines = 0, words = 0;
    bool previous = false;
    for (u64 i = 0; i < length; ++i) {
        bool word = !ascii_space(p[i]);
        lines += p[i] == 10;
        words += word & !previous;
        previous = word;
    }
    return (lines << 32) | words;
}

extern "C" u64 lint_direct(const u8* p, u64 length) {
    if (length > max_bytes) return 0;
    u64 tabs = 0, tails = 0;
    bool previous = false;
    for (u64 i = 0; i < length; ++i) {
        bool end = p[i] == 10 || p[i] == 13;
        tabs += p[i] == 9;
        tails += end & previous;
        previous = horizontal(p[i]);
    }
    return (tabs << 32) | (tails + previous);
}

template<bool lint>
static inline u64 vector_stats(const u8* p, u64 length) {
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

extern "C" u64 wc_vector(const u8* p, u64 n) { return vector_stats<false>(p, n); }
extern "C" u64 lint_vector(const u8* p, u64 n) { return vector_stats<true>(p, n); }
