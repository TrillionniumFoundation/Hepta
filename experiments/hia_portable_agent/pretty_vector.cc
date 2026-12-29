// Hand-vectorized trusted canonical Core display function, same SysV ABI as the HIA product.
#include <cstddef>
#include <immintrin.h>

using byte = unsigned char;
using std::size_t;

static inline size_t newline(byte* dst, size_t p, unsigned indent) {
    dst[p++] = '\n';
    const __m512i spaces = _mm512_set1_epi8(' ');
    _mm512_mask_storeu_epi8(dst+p, _bzhi_u64(~0ULL, indent), spaces);
    if (indent > 64)
        _mm512_mask_storeu_epi8(dst+p+64, _bzhi_u64(~0ULL, indent-64), spaces);
    return p+indent;
}

extern "C" size_t render(const byte* __restrict src, size_t n,
                         byte* __restrict dst, size_t cap) {
    if (!n || n > 262144 || cap < 132) return 0;
    const size_t limit = (cap < 1048576 ? cap : 1048576)-132;
    size_t i = 0, p = 0;
    unsigned indent = 0;
    const __m128i quote = _mm_set1_epi8('"'), slash = _mm_set1_epi8('\\');
    while (i < n) {
        if (p > limit) return 0;
        byte b = src[i++];
        dst[p++] = b;
        if (b == '"') {
            for (;;) {
                if (i+16 <= n && p+15 <= limit) {
                    __m128i x = _mm_loadu_si128(reinterpret_cast<const __m128i*>(src+i));
                    unsigned mask = _mm_cmpeq_epi8_mask(x, quote) | _mm_cmpeq_epi8_mask(x, slash);
                    if (!mask) {
                        _mm_storeu_si128(reinterpret_cast<__m128i*>(dst+p), x);
                        i += 16;
                        p += 16;
                        continue;
                    }
                    unsigned k = 1+_tzcnt_u32(mask);
                    _mm_mask_storeu_epi8(dst+p, _bzhi_u32(~0U, k), x);
                    i += k;
                    p += k;
                    b = src[i-1];
                } else {
                    if (i == n || p > limit) return 0;
                    dst[p++] = b = src[i++];
                }
                if (b == '"') break;
                if (b == '\\') {
                    if (i == n || p > limit) return 0;
                    dst[p++] = src[i++];
                }
            }
        } else if (b == ':') {
            dst[p++] = ' ';
        } else if (b == ',') {
            p = newline(dst, p, indent);
        } else if ((b|32) == '{') {
            if (i == n || indent == 128) return 0;
            if (src[i] == b+2) dst[p++] = src[i++];
            else {
                indent += 2;
                p = newline(dst, p, indent);
            }
        } else if ((b|32) == '}') {
            if (!indent) return 0;
            indent -= 2;
            p = newline(dst, p-1, indent);
            dst[p++] = b;
        }
    }
    if (indent) return 0;
    dst[p++] = '\n';
    return p;
}
