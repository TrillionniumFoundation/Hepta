#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <time.h>

typedef uint32_t (*function)(uint32_t, uint32_t);

static uint64_t now(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) return 0;
    return (uint64_t)t.tv_sec * 1000000000 + t.tv_nsec;
}

// Every implementation crosses the same out-of-line C ABI. The clock excludes
// initialization, each per-input check and the final checksum verification.
uint64_t measure(function f, const uint32_t *x, const uint32_t *y, size_t n, size_t repeat) {
    uint64_t expected = 0;
    for (size_t i = 0; i < n; i++) {
        uint32_t m = x[i] < y[i] ? x[i] : y[i];
        if (f(x[i], y[i]) != m) return 0;
        expected += m;
    }
    uint64_t sum = 0, start = now();
    for (size_t j = 0; j < repeat; j++)
        for (size_t i = 0; i < n; i++) sum += f(x[i], y[i]);
    uint64_t end = now();
    return start && end > start && sum == expected * repeat ? end - start : 0;
}
