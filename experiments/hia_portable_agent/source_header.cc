#include <immintrin.h>
#include <cstdint>

using u8 = std::uint8_t;
using u64 = std::uint64_t;

// One immutable row contains the first 64 source bytes padded on the right with LF.
template<bool vector>
static inline u8 classify(const u8* p) {
    u64 marker;
    __builtin_memcpy(&marker, p, 8);
    if (marker != 0x2e6d73612d616968ULL) return p[0] > '#' ? 3 : 0;
    if (p[8] != 'v' || p[10] != ' ' || unsigned(p[9] - '1') > 1) return 0;
    if constexpr (vector) {
        auto block = _mm512_loadu_si512(p);
        u64 lines = _mm512_cmpeq_epi8_mask(block, _mm512_set1_epi8(10));
        u64 high = _mm512_movepi8_mask(block);
        return _tzcnt_u64(lines) < _tzcnt_u64(high) ? p[9] - '0' : 0;
    } else {
        for (int j = 11; j < 64; ++j) {
            if (p[j] == '\n') return p[9] - '0';
            if (p[j] >= 128) break;
        }
        return 0;
    }
}

template<bool vector>
static inline u64 batch(const u8* p, u64 n, u8* out) {
    if (n > 4096) return 0;
    for (u64 i = 0; i < n; ++i) out[i] = classify<vector>(p+64*i);
    return n;
}

extern "C" u64 direct(const u8* p, u64 n, u8* out) { return batch<false>(p,n,out); }
extern "C" u64 vector(const u8* p, u64 n, u8* out) { return batch<true>(p,n,out); }
