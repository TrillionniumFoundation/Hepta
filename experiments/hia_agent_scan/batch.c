#include <stddef.h>
#include <stdint.h>

typedef uint64_t (*scan)(const uint8_t *, uint64_t);
typedef struct { uint64_t lf, starts; } result;

/* Each logical document yields a separate pair. Wrappers check status on every call. */
int batch(scan line, scan head, const uint8_t *bytes, const uint32_t *lengths,
          size_t count, result *out, unsigned repeats) {
    const size_t limit = head ? 1048576u : 65535u;
    for (unsigned r = 0; r < repeats; ++r) {
        const uint8_t *p = bytes;
        for (size_t i = 0; i < count; ++i) {
            size_t n = lengths[i];
            uint64_t a = 0, b = 0;
            do {
                const size_t k = n < limit ? n : limit;
                uint64_t x = line(p, k);
                if (x >> 32) return 1;
                if (head) {
                    uint64_t y = head(p, k);
                    if (y >> 32) return 2;
                    a += x;
                    b += y;
                } else {
                    a += x & 65535u;
                    b += x >> 16;
                }
                n -= k;
                p += k;
            } while (n);
            out[i].lf = a;
            out[i].starts = b;
        }
    }
    return 0;
}
