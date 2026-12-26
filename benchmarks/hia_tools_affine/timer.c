#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <time.h>

typedef uint64_t (*entry)(uint64_t);

static uint64_t now(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC_RAW, &t)) return 0;
    return (uint64_t)t.tv_sec * UINT64_C(1000000000) + t.tv_nsec;
}

// All entries are called indirectly from the same call sites. Timers
// are outside the loop. Every returned word affects the output checksum.
uint64_t timed(entry f, uint64_t n, int independent, uint64_t *result) {
    uint64_t a = 11, b = 19, c = 33, d = 77, e = 94, g = 145, h = 202, k = 255;
    const uint64_t start = now();
    if (independent) {
        for (uint64_t i = 0; i < n; ++i) {
            a = f(a); b = f(b); c = f(c); d = f(d);
            e = f(e); g = f(g); h = f(h); k = f(k);
        }
    } else {
        for (uint64_t i = 0; i < n; ++i) {
            a = f(a); a = f(a); a = f(a); a = f(a);
            a = f(a); a = f(a); a = f(a); a = f(a);
        }
    }
    const uint64_t end = now();
    *result = a | (b << 8) | (c << 16) | (d << 24) | (e << 32) |
              (g << 40) | (h << 48) | (k << 56);
    return start && end > start ? end - start : 0;
}
