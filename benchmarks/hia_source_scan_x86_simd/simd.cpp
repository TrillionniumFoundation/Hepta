// Same per-byte checks, batch widths and flushing schedule as the direct emitter.
#include <immintrin.h>
#include <cstdint>

template<bool LF>
static uint64_t scan(const uint8_t *p, uint64_t n) {
    if (n > (1u << 20)) return 1ull << 32;
    if (!n) return 0;
    if (!p) return 2ull << 32;
    if (reinterpret_cast<uintptr_t>(p) > UINTPTR_MAX - n) return 3ull << 32;
    uint32_t count = 0;
    while (n >= 128) {
#if defined(__AVX512BW__) && defined(__POPCNT__)
        const auto tag = _mm512_set1_epi8(LF ? 10 : -65);
        for (unsigned j = 0; j < 2; ++j) {
            auto x = _mm512_loadu_si512(p + j*64);
            auto hit = LF ? _mm512_cmpeq_epi8_mask(x, tag) : _mm512_cmpgt_epi8_mask(x, tag);
            count += __builtin_popcountll(hit);
        }
        n -= 128;
        p += 128;
#elif defined(__AVX2__)
        __m256i bins[4] = {};
        auto tag = _mm256_set1_epi8(LF ? 10 : -65);
        unsigned blocks = n / 128 > 255 ? 255 : n / 128;
        for (unsigned i = 0; i < blocks; ++i) {
            for (unsigned j = 0; j < 4; ++j) {
                auto x = _mm256_loadu_si256(reinterpret_cast<const __m256i *>(p + j*32));
                auto hit = LF ? _mm256_cmpeq_epi8(x, tag) : _mm256_cmpgt_epi8(x, tag);
                bins[j] = _mm256_sub_epi8(bins[j], hit);
            }
            p += 128;
        }
        auto sum = _mm256_setzero_si256();
        for (auto v : bins) sum = _mm256_add_epi64(sum, _mm256_sad_epu8(v, _mm256_setzero_si256()));
        uint64_t lanes[4];
        _mm256_storeu_si256(reinterpret_cast<__m256i *>(lanes), sum);
        for (auto lane : lanes) count += lane;
        n -= 128 * blocks;
#else
        __m128i bins[4] = {};
        auto tag = _mm_set1_epi8(LF ? 10 : -65);
        unsigned blocks = n / 128 > 127 ? 127 : n / 128;
        for (unsigned i = 0; i < blocks; ++i) {
            for (unsigned j = 0; j < 8; ++j) {
                auto x = _mm_loadu_si128(reinterpret_cast<const __m128i *>(p + j*16));
                auto hit = LF ? _mm_cmpeq_epi8(x, tag) : _mm_cmpgt_epi8(x, tag);
                bins[j % 4] = _mm_sub_epi8(bins[j % 4], hit);
            }
            p += 128;
        }
        auto sum = _mm_setzero_si128();
        for (auto v : bins) sum = _mm_add_epi64(sum, _mm_sad_epu8(v, _mm_setzero_si128()));
        uint64_t lanes[2];
        _mm_storeu_si128(reinterpret_cast<__m128i *>(lanes), sum);
        count += lanes[0] + lanes[1];
        n -= 128 * blocks;
#endif
    }
    for (uint64_t j = 0; j < n; ++j) count += LF ? p[j] == 10 : (p[j] & 192) != 128;
    return count;
}

extern "C" uint64_t count_lf(const uint8_t *p, uint64_t n) { return scan<true>(p, n); }
extern "C" uint64_t count_starts(const uint8_t *p, uint64_t n) { return scan<false>(p, n); }
